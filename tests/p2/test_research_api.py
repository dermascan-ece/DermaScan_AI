"""Local API permissions, immutable scientific boundary and concurrent synthetic review."""

import json
from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient

from dermascan.io import write_json
from dermascan.research_api import BOUND_ARTIFACTS, create_app
from dermascan.review_store import ReviewConflict, ReviewStore

# Arbitrary generated unit records, registered explicitly; never actual approvals.
CATALOGUE = "fixture/catalogue.parquet"
TRAIN = "fixture/split/train.parquet"


def register_unit_candidate(root):
    from collections import Counter

    import polars as pl

    from dermascan.io import fingerprint, sha256
    from dermascan.scientific_references import ReferenceRegistry, SplitRef, activate, file_ref

    catalogue = root / CATALOGUE
    frame = pl.read_parquet(catalogue).with_columns(pl.lit("clinical").alias("image_type"))
    if "patient_id" not in frame.columns:
        frame = frame.with_columns(
            pl.lit(None, dtype=pl.String).alias("patient_id")
            if "lesion_id" in frame.columns
            else pl.col("image_id").alias("patient_id")
        )
    for name in ["lesion_id", "skin_tone", "skin_tone_source"]:
        if name not in frame.columns:
            frame = frame.with_columns(pl.lit(None, dtype=pl.String).alias(name))
    if "role" not in frame.columns:
        frame = frame.with_columns(pl.lit("internal").alias("role"))
    if "image_hash" not in frame.columns:
        frame = frame.with_columns(
            pl.col("image_id")
            .map_elements(lambda v: fingerprint(v), return_dtype=pl.String)
            .alias("image_hash")
        )
    frame.write_parquet(catalogue)
    training = (
        pl.read_parquet(root / TRAIN)["image_id"] if (root / TRAIN).exists() else frame["image_id"]
    )
    valid = frame.filter(pl.col("usage_status") == "reviewed")
    valid = valid.with_columns(
        pl.lit("clinical").alias("image_type"),
        pl.lit("fixture-group").alias("group_id"),
        pl.when(pl.col("image_id").is_in(training.implode()))
        .then(pl.lit("train"))
        .otherwise(pl.lit("test"))
        .alias("split"),
    )
    directory = (root / TRAIN).parent
    directory.mkdir(parents=True, exist_ok=True)
    counts, files = {}, {}
    for partition in ["train", "validation", "test", "external"]:
        part = valid.filter(pl.col("split") == partition)
        name = f"{partition}.parquet"
        part.write_parquet(directory / name)
        files[name] = sha256(directory / name)
        counts[partition] = {
            "images": len(part),
            "groups": part["group_id"].n_unique(),
            "classes": dict(Counter(part["original_label"])),
        }
    write_json(
        directory / "split_manifest.json", {"files": files, "counts": counts, "frozen": False}
    )
    activate(
        root,
        ReferenceRegistry(
            namespace="real",
            catalogue_version="SYNTHETIC-unit-records",
            catalogue=file_ref(root, catalogue),
            artifacts={
                **{
                    key: file_ref(root, root / name)
                    for name, key in BOUND_ARTIFACTS.items()
                    if (root / name).is_file()
                },
                "mask_parent_catalogue": file_ref(root, catalogue),
            },
            candidate=SplitRef(manifest=file_ref(root, directory / "split_manifest.json")),
        ),
    )


@pytest.fixture
def client(tmp_path):
    return TestClient(
        create_app(root=tmp_path, state=tmp_path / "state"), raise_server_exceptions=False
    )


@pytest.mark.parametrize("value", [b"", b"truncated"])
def test_corrupt_pseudonym_key_prevents_startup(tmp_path, value):
    state = tmp_path / "state"
    state.mkdir()
    (state / "pseudonym.key").write_bytes(value)
    with pytest.raises(ValueError, match="pseudonym key"):
        create_app(tmp_path, state)


def test_atomic_reports_survive_concurrent_writers(tmp_path):
    target = tmp_path / "report.json"
    with ThreadPoolExecutor(max_workers=12) as pool:
        list(
            pool.map(lambda i: write_json(target, {"writer": i, "payload": "x" * 5000}), range(100))
        )
    assert json.loads(target.read_text())["writer"] in range(100)
    assert not list(tmp_path.glob("*.tmp"))


def test_ledger_concurrency_rejects_stale_session(tmp_path):
    store = ReviewStore(tmp_path / "demo.sqlite", "SYNTHETIC-only")
    pair = {"left": "shape-a", "right": "shape-b"}

    def save(name):
        try:
            store.append(
                pair,
                name,
                "uncertain",
                "Synthetic only",
                0.5,
                "2026-12-11T00:00:00+00:00",
                expected_revision=0,
            )
            return True
        except ReviewConflict:
            return False

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(save, ["SYNTHETIC A", "SYNTHETIC B"]))
    assert sorted(results) == [False, True]
    assert len(store.records()) == 1
    records, revision = store.snapshot()
    assert revision == 1 and len(records) == 1


@pytest.mark.parametrize(
    "route", ["overview", "catalogue", "graph", "reviews", "masks", "evaluation"]
)
def test_synthetic_endpoints_are_explicit_and_private_path_free(client, route):
    response = client.get(f"/api/v1/{route}?mode=synthetic")
    assert response.status_code == 200
    assert response.json()["synthetic"] is True
    assert "storage_path" not in response.text and "C:\\Users" not in response.text


@pytest.mark.parametrize(
    "path",
    [
        "catalogue?size=101",
        "catalogue?page=0",
        "graph?mode=bad",
        "reports/unknown",
        "images/C:%5CUsers%5Cfile?mode=real",
    ],
)
def test_invalid_or_arbitrary_reads_do_not_expose_files(client, path):
    response = client.get("/api/v1/" + path)
    assert response.status_code in {404, 422, 503}
    assert "Traceback" not in response.text


def test_no_freeze_or_clinical_endpoint(client):
    docs = client.get("/api/docs")
    assert docs.status_code == 200 and docs.json() == client.get("/api/openapi.json").json()
    assert "cdn.jsdelivr.net" not in docs.text
    assert client.post("/api/v1/freeze", headers={"X-P2-Research": "1"}).status_code in {404, 405}
    assert client.post("/analyze", headers={"X-P2-Research": "1"}).status_code in {404, 405}
    assert client.get("/api/v1/evaluation").json()["status"] == "not_evaluated"


def test_subgraph_remaps_all_relationships_and_reports_real_component_counts(client):
    value = client.get("/api/v1/graph/subgraph?mode=synthetic&component=0&offset=2&limit=5").json()
    assert len(value["nodes"]) == 5 and value["has_more"] is True
    for pair in value["edges"] + value["bridge_edges"]:
        assert all(0 <= index < len(value["nodes"]) for index in pair)
    components = client.get("/api/v1/graph/components?mode=synthetic").json()["components"]
    assert components == [{"id": 0, "nodes": 96, "critical_nodes": 96}]


def test_catalogue_statistics_are_bounded_and_match_synthetic_rows(client):
    response = client.get("/api/v1/catalogue/statistics?mode=synthetic")
    assert response.status_code == 200
    value = response.json()
    assert value["synthetic"] is True
    assert value["scope"] == "training"
    assert value["rows"] == 96
    assert value["measures"]["brightness"]["n"] == 96
    assert sum(value["measures"]["brightness"]["counts"]) == 96
    assert "items" not in value


def test_masks_can_measure_the_selected_synthetic_image(client):
    response = client.get("/api/v1/masks?mode=synthetic&image=shape-2")
    assert response.status_code == 200
    value = response.json()
    assert value["image"] == "shape-2"
    assert value["detail"]["width"] == 256
    assert value["detail"]["height"] == 256


def test_stale_review_protocol_does_not_record_a_vote(client):
    page = client.get("/api/v1/reviews?mode=synthetic").json()
    vote = {
        "pair_id": page["items"][0]["id"],
        "reviewer": "SYNTHETIC-only",
        "decision": "uncertain",
        "reason": "Generated fixture only",
        "confidence": 0.5,
        "revision": 0,
        "protocol_token": "f" * 64,
    }
    response = client.post(
        "/api/v1/reviews?mode=synthetic", headers={"X-P2-Research": "1"}, json=vote
    )
    assert response.status_code == 409
    assert client.get("/api/v1/reviews?mode=synthetic").json()["records"] == 0


def test_csrf_hosts_and_oversized_requests(client):
    assert client.post("/api/v1/reviews", json={}).status_code == 403
    assert (
        client.post(
            "/api/v1/reviews",
            headers={"X-P2-Research": "1", "Origin": "https://evil.example"},
            json={},
        ).status_code
        == 403
    )
    assert client.get("/api/v1/health", headers={"Host": "evil.example"}).status_code == 400
    assert (
        client.post(
            "/api/v1/reviews", headers={"X-P2-Research": "1"}, content=b"x" * 17000
        ).status_code
        == 413
    )


def test_two_sessions_conflict_reload_consensus_export(client):
    route = "/api/v1/reviews?mode=synthetic"
    page = client.get(route).json()
    vote = {
        "pair_id": page["items"][0]["id"],
        "reviewer": "SYNTHETIC A",
        "decision": "uncertain",
        "reason": "Generated shapes only",
        "confidence": 0.5,
        "revision": page["revision"],
    }
    headers = {"X-P2-Research": "1"}
    assert client.post(route, headers=headers, json=vote).status_code == 200
    assert (
        client.post(route, headers=headers, json={**vote, "reviewer": "SYNTHETIC B"}).status_code
        == 409
    )
    fresh = client.get(route).json()
    assert (
        client.post(
            route,
            headers=headers,
            json={
                **vote,
                "reviewer": "SYNTHETIC B",
                "decision": "independent",
                "revision": fresh["revision"],
            },
        ).status_code
        == 200
    )
    export = client.get("/api/v1/reviews/export?mode=synthetic").json()
    assert len(export["records"]) == 2 and export["consensus"][0]["status"] == "conflict"
    history = client.get(
        "/api/v1/reviews/history", params={"pair_id": vote["pair_id"], "reviewer": "SYNTHETIC A"}
    ).json()
    assert history["individual_reviewed_pairs"] == 1 and len(history["items"]) == 2
    assert history["items"][0]["reviewer"].startswith("P2-")
    assert client.get("/api/v1/reviews/export?mode=real").status_code == 403
    assert client.post("/api/v1/reviews?mode=real", headers=headers, json=vote).status_code == 403


def test_unregistered_historical_catalogue_does_not_authorize_individual_rows(tmp_path):
    import polars as pl

    catalogue = tmp_path / "data/unified/v0.5.0/unified_catalogue.parquet"
    catalogue.parent.mkdir(parents=True)
    pl.DataFrame({"image_id": ["PRIVATE"], "original_label": ["HELDOUT_SECRET"]}).write_parquet(
        catalogue
    )
    client = TestClient(create_app(tmp_path, tmp_path / "state"))
    response = client.get("/api/v1/catalogue")
    assert response.status_code == 503
    assert "PRIVATE" not in response.text and "HELDOUT_SECRET" not in response.text


def test_corrupt_json_gives_sanitized_error_without_path(client):
    root = client.app.state.data.root
    path = root / "reports/real/unified-v0.5.0/data_summary.json"
    path.parent.mkdir(parents=True)
    path.write_text("{broken")
    response = client.get("/api/v1/overview")
    assert response.status_code == 503 and str(root) not in response.text


def test_export_is_consistent_when_writer_changes_ledger_after_snapshot(tmp_path, monkeypatch):
    store = ReviewStore(tmp_path / "ledger.sqlite", "SYNTHETIC-only")
    pair = {"left": "shape-a", "right": "shape-b"}
    store.append(
        pair, "SYNTHETIC A", "uncertain", "Generated only", 0.5, "2026-12-11T00:00:00+00:00"
    )
    original = store.snapshot

    def race():
        rows, revision = original()
        store.append(
            pair,
            "SYNTHETIC " + str(revision),
            "uncertain",
            "Generated only",
            0.5,
            "2026-12-11T00:00:00+00:00",
        )
        return rows, revision

    monkeypatch.setattr(store, "snapshot", race)
    result = store.export(tmp_path / "export.json", [pair])
    assert len(result["records"]) == result["consensus"][0]["reviewer_count"] == 1


def test_failed_atomic_replace_preserves_previous_report(tmp_path, monkeypatch):
    from pathlib import Path

    target = tmp_path / "report.json"
    write_json(target, {"original": True})

    def blocked(*_args, **_kwargs):
        raise PermissionError("fixture sharing violation")

    monkeypatch.setattr(Path, "replace", blocked)
    with pytest.raises(PermissionError):
        write_json(target, {"original": False})
    assert json.loads(target.read_text()) == {"original": True}
    assert not list(tmp_path.glob("*.tmp"))


def test_transient_windows_sharing_violation_is_retried(tmp_path, monkeypatch):
    from pathlib import Path

    original = Path.replace
    attempts = []

    def transient(source, destination):
        attempts.append(1)
        if len(attempts) == 1:
            error = PermissionError("fixture Windows sharing violation")
            error.winerror = 32
            raise error
        return original(source, destination)

    monkeypatch.setattr(Path, "replace", transient)
    monkeypatch.setattr("dermascan.io.time.sleep", lambda _: None)
    target = tmp_path / "report.json"
    write_json(target, {"complete": True})
    assert len(attempts) == 2 and json.loads(target.read_text()) == {"complete": True}


def test_real_graph_excludes_quarantine_and_never_exports_diagnoses(tmp_path):
    import polars as pl

    rows = [
        {
            "image_id": f"private-{i}",
            "dataset": "fixture",
            "original_label": "SECRET_DIAGNOSIS",
            "usage_status": "quarantine" if i == 2 else "reviewed",
            "license": "fixture",
            "lesion_id": "private-lesion",
        }
        for i in range(3)
    ]
    target = tmp_path / CATALOGUE
    target.parent.mkdir(parents=True)
    pl.DataFrame(rows).write_parquet(target)
    register_unit_candidate(tmp_path)
    c = TestClient(create_app(tmp_path, tmp_path / "state"))
    response = c.get("/api/v1/graph")
    assert response.status_code == 200
    graph = response.json()
    assert len(graph["nodes"]) == 2 and len(graph["edges"]) == 1
    assert "SECRET_DIAGNOSIS" not in response.text and "private-" not in response.text
    rows[2]["usage_status"] = "reviewed"
    pl.DataFrame(rows).write_parquet(target)
    (tmp_path / TRAIN).unlink()  # The newly reviewed record shares the training lesion.
    register_unit_candidate(tmp_path)
    assert len(c.get("/api/v1/graph").json()["nodes"]) == 3


def test_real_masks_require_provenance_parent_hash_and_confined_path(tmp_path):
    import polars as pl
    from PIL import Image, ImageDraw

    from dermascan.io import sha256

    row = {
        "image_id": "fixture-parent",
        "dataset": "fixture",
        "original_label": "TRAIN",
        "usage_status": "reviewed",
        "license": "fixture",
        "image_width": 40,
        "image_height": 30,
        "brightness": 1.0,
        "quality_flags": "",
    }
    for relative in [CATALOGUE, TRAIN]:
        target = tmp_path / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        pl.DataFrame([row]).write_parquet(target)
    mask = Image.new("L", (40, 30))
    ImageDraw.Draw(mask).rectangle((10, 10, 20, 20), fill=255)
    path = tmp_path / "mask.png"
    mask.save(path)
    catalogue = tmp_path / "data/unified/v0.3.0/auxiliary_masks.parquet"
    catalogue.parent.mkdir(parents=True)
    record = {
        "parent_image_id": "fixture-parent",
        "storage_path": str(path),
        "sha256": sha256(path),
    }
    pl.DataFrame([record]).write_parquet(catalogue)
    provenance = tmp_path / "reports/v0.4.0/mask_provenance.json"
    write_json(
        provenance,
        {"research_use_rights_verified": True, "local_mask_catalogue_sha256": sha256(catalogue)},
    )
    register_unit_candidate(tmp_path)
    c = TestClient(create_app(tmp_path, tmp_path / "state"))
    response = c.get("/api/v1/masks")
    assert response.status_code == 200 and response.json()["detail"]["foreground_pixels"] == 121
    url = f"/api/v1/images/{response.json()['image']}?mode=real&mask=true"
    assert c.get(url + "&contour=true").status_code == 200
    record["storage_path"] = str(tmp_path.parent / "outside-mask.png")
    pl.DataFrame([record]).write_parquet(catalogue)
    assert c.get(url).status_code == 503  # Changed registered artifact fails closed.
    write_json(
        provenance,
        {"research_use_rights_verified": True, "local_mask_catalogue_sha256": sha256(catalogue)},
    )
    register_unit_candidate(tmp_path)  # Explicitly rebind the generated fixture only.
    assert c.get(url).status_code == 409  # Even a bound catalogue cannot escape the root.


def test_projection_and_export_never_fit_heldout_or_quarantine(tmp_path):
    import polars as pl

    rows = [
        {
            "image_id": str(i),
            "dataset": "fixture",
            "original_label": "TRAIN" if i < 3 else "SECRET",
            "usage_status": "quarantine" if i == 4 else "reviewed",
            "license": "fixture",
            "image_width": 100 + i,
            "image_height": 110 + i,
            "brightness": float(i),
            "contrast": float(i * i),
            "blur_variance": float(i + 2),
            "quality_flags": "",
        }
        for i in range(5)
    ]
    for path, frame in [
        (CATALOGUE, pl.DataFrame(rows)),
        (TRAIN, pl.DataFrame(rows).filter(pl.col("image_id") != "3")),
    ]:
        target = tmp_path / path
        target.parent.mkdir(parents=True, exist_ok=True)
        frame.write_parquet(target)
    register_unit_candidate(tmp_path)
    c = TestClient(create_app(tmp_path, tmp_path / "state"))
    for route in ["projection", "catalogue/export"]:
        response = c.get("/api/v1/" + route)
        assert response.status_code == 200 and "SECRET" not in response.text
        result = response.json()
        assert len(result.get("nodes", result.get("items"))) == 3
    projected = c.get("/api/v1/projection").json()
    assert projected["fit_scope"] == "training_only"
    assert len(projected["coordinates"]) == 3
    constant = pl.DataFrame(rows).with_columns(
        pl.lit(1.0).alias(c)
        for c in ["image_width", "image_height", "brightness", "contrast", "blur_variance"]
    )
    constant.write_parquet(tmp_path / CATALOGUE)
    register_unit_candidate(tmp_path)
    assert c.get("/api/v1/projection").status_code == 409


def test_real_image_is_hash_bound_and_exif_free(tmp_path):
    import io

    import polars as pl
    from PIL import Image

    from dermascan.io import sha256

    path = tmp_path / "fixture.jpg"
    exif = Image.Exif()
    exif[270] = "PRIVATE FIXTURE METADATA"
    Image.new("RGB", (40, 30), "teal").save(path, exif=exif)
    row = {
        "image_id": "private-identifier",
        "image_path": "fixture.jpg",
        "image_hash": sha256(path),
        "dataset": "fixture",
        "original_label": "TRAIN",
        "usage_status": "reviewed",
        "license": "fixture",
        "image_width": 40,
        "image_height": 30,
        "brightness": 1.0,
        "quality_flags": "",
    }
    for relative in [CATALOGUE, TRAIN]:
        target = tmp_path / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        pl.DataFrame([row]).write_parquet(target)
    register_unit_candidate(tmp_path)
    c = TestClient(create_app(tmp_path, tmp_path / "state"))
    identifier = c.get("/api/v1/catalogue").json()["items"][0]["id"]
    response = c.get(f"/api/v1/images/{identifier}?mode=real")
    assert response.status_code == 200
    assert not Image.open(io.BytesIO(response.content)).getexif()
    path.write_bytes(b"corrupt fixture")
    assert c.get(f"/api/v1/images/{identifier}?mode=real").status_code == 409
