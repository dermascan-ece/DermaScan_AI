"""Isolated generated records only: no medical approvals or human decisions."""

import json
import os
from concurrent.futures import ThreadPoolExecutor

import polars as pl
import pytest
from fastapi.testclient import TestClient

from dermascan.data_package import build_package
from dermascan.freeze_protocol import freeze_candidate
from dermascan.io import write_json
from dermascan.research_api import create_app
from dermascan.research_pipeline import pipeline_states, recorded_run
from dermascan.scientific_references import (
    REGISTRY,
    ReferenceRegistry,
    ReferenceResolver,
    SplitRef,
    activate,
    file_ref,
)
from dermascan.split import freeze_split


@pytest.fixture
def registered(catalogue, tmp_path):
    frame = catalogue.with_columns(
        pl.lit("generated fixture terms").alias("license"),
        pl.lit(256).alias("image_width"),
        pl.lit(256).alias("image_height"),
        pl.lit(100.0).alias("brightness"),
        pl.lit("").alias("quality_flags"),
    )
    path = tmp_path / "catalogue.parquet"
    frame.write_parquet(path)
    split = tmp_path / "candidate"
    freeze_split(frame, split, candidate=True, synthetic=True)
    registry = ReferenceRegistry(
        namespace="synthetic",
        catalogue_version="SYNTHETIC-only",
        catalogue=file_ref(tmp_path, path),
        candidate=SplitRef(manifest=file_ref(tmp_path, split / "split_manifest.json")),
    )
    activate(tmp_path, registry)
    return tmp_path, frame, registry


def test_missing_reference_never_falls_back_to_historical_training(tmp_path):
    old = tmp_path / "data/splits/v0.4.0/allhash_guard_unique/train.parquet"
    old.parent.mkdir(parents=True)
    pl.DataFrame({"image_id": ["OLD_HELDOUT_SECRET"]}).write_parquet(old)
    client = TestClient(create_app(tmp_path, tmp_path / "state"))
    assert client.get("/api/v1/references").json()["status"] == "unavailable"
    response = client.get("/api/v1/catalogue")
    assert response.status_code == 503 and "OLD_HELDOUT_SECRET" not in response.text


@pytest.mark.parametrize(
    "route",
    [
        "graph",
        "graph/components",
        "graph/subgraph",
        "reviews",
        "reviews/history?pair_id=x&mode=real",
        "masks",
        "pipeline",
        "reports?mode=synthetic",
        "reports/science?mode=synthetic",
    ],
)
def test_stale_reference_rejected_across_scientific_routes(registered, route):
    root, _, _ = registered
    client = TestClient(create_app(root, root / "state"))
    client.app.state.data.references = ReferenceResolver(root, "synthetic")
    response = client.get("/api/v1/" + route, headers={"X-P2-Reference": "0" * 64})
    assert response.status_code == 409
    assert "items" not in response.json()


def test_reference_activation_while_graph_read_discards_response(registered, monkeypatch):
    from threading import Event

    root, _, registry = registered
    client = TestClient(create_app(root, root / "state"))
    client.app.state.data.references = ReferenceResolver(root, "synthetic")
    entered, release = Event(), Event()

    def graph(_mode):
        entered.set()
        assert release.wait(20)
        return {"nodes": [{"id": "SYNTHETIC-OLD-GENERATION"}], "edges": []}

    monkeypatch.setattr(client.app.state.data, "graph", graph)
    with ThreadPoolExecutor(max_workers=1) as pool:
        future = pool.submit(client.get, "/api/v1/graph")
        assert entered.wait(20)
        try:
            activate(root, registry.model_copy(update={"catalogue_version": "SYNTHETIC-next"}))
        finally:
            release.set()
        response = future.result(timeout=30)
    assert response.status_code == 409
    assert "SYNTHETIC-OLD-GENERATION" not in response.text


@pytest.mark.parametrize(
    "route",
    [
        "reviews?mode=real",
        "graph?mode=real",
        "masks?mode=real",
        "masks?mode=synthetic",
        "images/x?mode=real&purpose=review",
    ],
)
def test_server_side_p3_audience_cannot_be_promoted_by_parameters(tmp_path, monkeypatch, route):
    monkeypatch.setenv("DERMASCAN_RESEARCH_AUDIENCE", "p3")
    client = TestClient(create_app(tmp_path, tmp_path / "state"))
    assert client.get("/api/v1/" + route + "&reviewer=P2&audience=p2").status_code == 403


@pytest.mark.parametrize("flag", ["true", "1", "on", "yes", "y", "t"])
@pytest.mark.parametrize("name", ["mask", "contour"])
def test_p3_rejects_all_true_image_derivative_spellings(tmp_path, monkeypatch, name, flag):
    monkeypatch.setenv("DERMASCAN_RESEARCH_AUDIENCE", "p3")
    client = TestClient(create_app(tmp_path, tmp_path / "state"))
    response = client.get(f"/api/v1/images/shape-1?mode=synthetic&{name}={flag}")
    assert response.status_code == 403


def test_invalid_audience_is_rejected_and_role_is_frozen(tmp_path, monkeypatch):
    monkeypatch.setenv("DERMASCAN_RESEARCH_AUDIENCE", "operator")
    with pytest.raises(ValueError, match="exactly p2 or p3"):
        create_app(tmp_path, tmp_path / "invalid-state")
    monkeypatch.setenv("DERMASCAN_RESEARCH_AUDIENCE", "p2")
    app = create_app(tmp_path, tmp_path / "state")
    monkeypatch.setenv("DERMASCAN_RESEARCH_AUDIENCE", "p3")
    assert TestClient(app).get("/api/v1/masks?mode=synthetic").status_code == 200


def test_remote_peer_cannot_use_operator_adapter(tmp_path):
    client = TestClient(create_app(tmp_path, tmp_path / "state"), client=("192.0.2.1", 1234))
    assert client.get("/api/v1/health").status_code == 403


def test_artifact_mutation_invalidates_cached_generation(registered):
    root, _, registry = registered
    artifact = root / "historical.json"
    write_json(artifact, {"synthetic": True})
    activate(root, registry.model_copy(update={"artifacts": {"history": file_ref(root, artifact)}}))
    resolver = ReferenceResolver(root, "synthetic")
    assert resolver.resolve().status == "candidate"
    artifact.write_text("{}")
    assert resolver.resolve().status == "invalid"


def test_historical_pair_cannot_reference_replaced_photograph(registered):
    root, frame, registry = registered
    queue = root / "reports/v0.4.0/review/queue.json"
    historical = root / "data/unified/v0.3.0/ham_conservative.parquet"
    historical.parent.mkdir(parents=True)
    first, second = frame["image_id"][:2]
    write_json(queue, [{"left": first, "right": second}])
    frame.write_parquet(historical)

    def bind():
        activate(
            root,
            registry.model_copy(
                update={
                    "artifacts": {
                        "review_historical": file_ref(root, queue),
                        "mask_parent_catalogue": file_ref(root, historical),
                    }
                }
            ),
        )

    bind()
    app = create_app(root, root / "state")
    app.state.data.references = ReferenceResolver(root, "synthetic")
    assert len(app.state.data.pairs("real")) == 1
    frame.with_columns(
        pl.when(pl.col("image_id") == first)
        .then(pl.lit("f" * 64))
        .otherwise(pl.col("image_hash"))
        .alias("image_hash")
    ).write_parquet(historical)
    bind()
    with pytest.raises(ValueError, match="photograph changed"):
        app.state.data.pairs("real")
    assert json.loads(queue.read_text()) == [{"left": first, "right": second}]


def test_review_validation_failure_rolls_back_insert(tmp_path):
    from dermascan.review_store import ReviewConflict, ReviewStore

    store = ReviewStore(tmp_path / "synthetic.sqlite3", "SYNTHETIC-only")

    def changed():
        raise ReviewConflict("Synthetic reference changed")

    with pytest.raises(ReviewConflict):
        store.append(
            {"left": "shape-0", "right": "shape-1"},
            "SYNTHETIC-only",
            "uncertain",
            "Generated regression",
            0.1,
            "2026-12-15T00:00:00+00:00",
            validate=changed,
        )
    assert store.snapshot() == ([], 0)


def test_activation_during_review_transaction_rolls_back(registered):
    from threading import Event

    from dermascan.review_store import ReviewConflict, ReviewStore

    root, _, registry = registered
    resolver = ReferenceResolver(root, "synthetic")
    initial = resolver.resolve().token
    entered, release = Event(), Event()
    store = ReviewStore(root / "synthetic-race.sqlite3", "SYNTHETIC-only")

    def validate():
        entered.set()
        assert release.wait(20)
        if resolver.resolve(force=True).token != initial:
            raise ReviewConflict("Synthetic generation changed")

    with ThreadPoolExecutor(max_workers=1) as pool:
        future = pool.submit(
            store.append,
            {"left": "shape-0", "right": "shape-1"},
            "SYNTHETIC-only",
            "uncertain",
            "Generated concurrency regression",
            0.1,
            "2026-12-15T00:00:00+00:00",
            validate=validate,
        )
        assert entered.wait(20)
        try:
            activate(root, registry.model_copy(update={"catalogue_version": "SYNTHETIC-next"}))
        finally:
            release.set()
        with pytest.raises(ReviewConflict):
            future.result(timeout=30)
    assert store.snapshot() == ([], 0)


def test_concurrent_cached_readers_still_verify_every_partition(registered, monkeypatch):
    from threading import Lock

    import dermascan.scientific_references as module

    root, _, _ = registered
    resolver = ReferenceResolver(root, "synthetic")
    resolver.resolve().require()
    original, calls, lock = module.sha256, [], Lock()

    def counted(path):
        with lock:
            calls.append(path.name)
        return original(path)

    monkeypatch.setattr(module, "sha256", counted)
    with ThreadPoolExecutor(max_workers=4) as pool:
        snapshots = list(pool.map(lambda _: resolver.resolve(), range(4)))
    assert len({s.token for s in snapshots}) == 1
    for name in ["train.parquet", "validation.parquet", "test.parquet", "external.parquet"]:
        assert calls.count(name) == 4


def test_candidate_changes_invalidate_authorized_rows_and_stale_clients(registered):
    root, frame, registry = registered
    client = TestClient(create_app(root, root / "state"))
    # Test the same authorization machinery with explicitly synthetic records.
    client.app.state.data.references = ReferenceResolver(root, "synthetic")
    first = client.get("/api/v1/catalogue").json()
    token = client.get("/api/v1/references").json()["token"]
    before = {r["id"] for r in first["items"]}
    split = root / "candidate-2"
    freeze_split(frame, split, seed=103, candidate=True, synthetic=True)
    changed = registry.model_copy(
        update={"candidate": SplitRef(manifest=file_ref(root, split / "split_manifest.json"))}
    )
    activate(root, changed)
    response = client.get("/api/v1/catalogue", headers={"X-P2-Reference": token})
    assert response.status_code == 409
    after = client.get("/api/v1/catalogue").json()
    assert before != {r["id"] for r in after["items"]}
    allowed = {
        client.app.state.data.pseudo(i)
        for i in pl.read_parquet(split / "train.parquet")["image_id"]
    }
    assert {r["id"] for r in after["items"]}.issubset(allowed)
    heldout = pl.read_parquet(split / "test.parquet")["image_id"]
    assert not allowed.intersection(client.app.state.data.pseudo(i) for i in heldout)


@pytest.mark.parametrize("target", ["catalogue", "partition", "manifest", "registry"])
def test_corruption_after_cache_population_fails_closed_even_if_mtime_restored(registered, target):
    root, _, registry = registered
    resolver = ReferenceResolver(root, "synthetic")
    assert resolver.resolve().status == "candidate"
    paths = {
        "catalogue": root / registry.catalogue.path,
        "partition": root / "candidate/train.parquet",
        "manifest": root / "candidate/split_manifest.json",
        "registry": root / REGISTRY,
    }
    path = paths[target]
    stamp = path.stat()
    data = bytearray(path.read_bytes())
    data[len(data) // 2] ^= 1
    path.write_bytes(data)
    os.utime(path, ns=(stamp.st_atime_ns, stamp.st_mtime_ns))
    assert resolver.resolve().status == "invalid"
    path.write_bytes(
        bytes(data[: len(data) // 2])
        + bytes([data[len(data) // 2] ^ 1])
        + bytes(data[len(data) // 2 + 1 :])
    )
    assert resolver.resolve().status == "candidate"


def test_namespace_cannot_use_another_spaces_registry(registered):
    root, _, _ = registered
    assert ReferenceResolver(root).resolve().status == "invalid"


def test_generated_cohort_cannot_be_promoted_by_renaming_its_namespace(registered):
    root, _, registry = registered
    write_json(root / REGISTRY, registry.model_copy(update={"namespace": "real"}).model_dump())
    assert ReferenceResolver(root, "real").resolve().status == "invalid"


@pytest.mark.parametrize(
    "field,value",
    [
        ("usage_status", "quarantine"),
        ("license", ""),
        ("patient_id", "changed-patient"),
        ("skin_tone", "changed-annotation"),
        ("skin_tone_source", "changed-provenance"),
    ],
)
def test_current_catalogue_cannot_silently_change_signed_cohort_metadata(registered, field, value):
    root, _, registry = registered
    path = root / registry.catalogue.path
    frame = pl.read_parquet(path).with_columns(pl.lit(value).alias(field))
    frame.write_parquet(path)
    write_json(
        root / REGISTRY,
        registry.model_copy(update={"catalogue": file_ref(root, path)}).model_dump(),
    )
    assert ReferenceResolver(root, "synthetic").resolve().status == "invalid"


def test_invalid_approved_pointer_blocks_valid_candidate(registered):
    root, _, registry = registered
    write_json(
        root / REGISTRY, registry.model_copy(update={"approved": registry.candidate}).model_dump()
    )
    assert ReferenceResolver(root, "synthetic").resolve().status == "invalid"


def test_invalid_activation_preserves_previous_registry(registered):
    root, _, registry = registered
    before = (root / REGISTRY).read_bytes()
    with pytest.raises(ValueError):
        activate(root, registry.model_copy(update={"approved": registry.candidate}))
    assert (root / REGISTRY).read_bytes() == before


def test_concurrent_resolution_is_consistent(registered):
    root, _, _ = registered
    resolver = ReferenceResolver(root, "synthetic")
    with ThreadPoolExecutor(max_workers=8) as pool:
        snapshots = list(pool.map(lambda _: resolver.resolve(), range(24)))
    assert {s.status for s in snapshots} == {"candidate"}
    assert len({s.token for s in snapshots}) == 1


def test_corruption_during_response_discards_previously_authorized_rows(registered, monkeypatch):
    root, _, _ = registered
    client = TestClient(create_app(root, root / "state"))
    data = client.app.state.data
    data.references = ReferenceResolver(root, "synthetic")
    original = data.rows

    def race(mode):
        result = original(mode)
        path = root / "candidate/train.parquet"
        path.write_bytes(path.read_bytes() + b"changed during response")
        return result

    monkeypatch.setattr(data, "rows", race)
    response = client.get("/api/v1/catalogue")
    assert response.status_code == 409
    assert "positive" not in response.text and "items" not in response.json()


@pytest.mark.parametrize("protocol_fixture", ["synthetic"], indirect=True)
def test_approved_chain_requires_bound_protocol_approvals_seal_and_package(
    protocol_fixture, tmp_path
):
    candidate, protocol, approvals, release = protocol_fixture
    freeze_candidate(protocol, *approvals, release, p3_approval=protocol.parent / "P3.json")
    package = tmp_path / "package"
    build_package(release, package)
    catalogue = tmp_path / "catalogue.parquet"
    pl.concat(
        [
            pl.read_parquet(candidate / f"{p}.parquet")
            for p in ["train", "validation", "test", "external"]
        ]
    ).write_parquet(catalogue)
    registry = ReferenceRegistry(
        namespace="synthetic",
        catalogue_version="SYNTHETIC-fixture",
        catalogue=file_ref(tmp_path, catalogue),
        candidate=SplitRef(manifest=file_ref(tmp_path, candidate / "split_manifest.json")),
        approved=SplitRef(
            manifest=file_ref(tmp_path, release / "split_manifest.json"),
            seal=file_ref(tmp_path, release / "freeze_seal.json"),
            protocol=file_ref(tmp_path, protocol),
            approvals=[file_ref(tmp_path, p) for p in [*approvals, protocol.parent / "P3.json"]],
            package=file_ref(tmp_path, package / "package_manifest.json"),
        ),
    )
    assert activate(tmp_path, registry)["approved"]
    resolver = ReferenceResolver(tmp_path, "synthetic")
    assert resolver.resolve().status == "approved"
    approvals[0].write_text("{}")
    assert resolver.resolve().status == "invalid"


def test_pipeline_presence_is_available_and_recorded_execution_is_verified(registered):
    root, _, registry = registered
    output = root / "audit.json"
    write_json(output, {"synthetic": True})
    registry = registry.model_copy(update={"artifacts": {"audit": file_ref(root, output)}})
    activate(root, registry)
    snapshot = ReferenceResolver(root, "synthetic").resolve()
    models = {"models": [{"status": "not_evaluated"}]}

    def states():
        return {s["id"]: s for s in pipeline_states(root, snapshot, models)["steps"]}

    assert states()["audit"]["status"] == "available"
    assert states()["freeze"]["status"] == "human_pending"
    assert states()["evaluation"]["status"] == "blocked"
    with recorded_run(root, "audit", snapshot.token, [output]):
        assert states()["audit"]["status"] == "running"
    assert states()["audit"]["status"] == "verified"
    output.write_text("{}")
    assert states()["audit"]["status"] == "invalid"
    with pytest.raises(RuntimeError), recorded_run(root, "audit", snapshot.token, [output]):
        raise RuntimeError("Simulated interruption")
    assert states()["audit"]["status"] == "invalid"
    run = root / "data/research/runs/audit.json"
    value = json.loads(run.read_text())
    write_json(run, {**value, "reference_token": "old"})
    assert states()["audit"]["status"] == "stale"
