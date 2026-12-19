"""Generated fixtures traverse the official contracts in an isolated namespace."""

import json

import polars as pl
import pytest

from dermascan.data_package import build_package
from dermascan.freeze_protocol import freeze_candidate
from dermascan.io import sha256, write_json
from dermascan.model_pipeline import evaluate_model
from dermascan.official_results import checked_result, model_states
from dermascan.prediction_provenance import export_binding
from dermascan.scientific_references import (
    ReferenceRegistry,
    ReferenceResolver,
    SplitRef,
    activate,
    file_ref,
)

pytestmark = pytest.mark.parametrize("protocol_fixture", ["synthetic"], indirect=True)


@pytest.fixture
def registration(protocol_fixture, config, predictions, tmp_path):
    candidate, protocol, approvals, release = protocol_fixture
    freeze_candidate(protocol, *approvals, release, p3_approval=protocol.parent / "P3.json")
    package = tmp_path / "package"
    build_package(release, package)
    weights = tmp_path / "generated-weights"
    weights.write_bytes(b"SYNTHETIC generated fixture, not a medical model")
    info = {
        "model_version": config.model_version,
        "dataset_version": config.dataset_version,
        "weights_sha256": sha256(weights),
        "preprocessing": {"scope": "generated fixture only"},
        "classes": config.classes,
        "package_manifest_sha256": sha256(package / "package_manifest.json"),
    }
    info_path = tmp_path / "model-info.json"
    write_json(info_path, info)
    paths = {}
    for key, partition, reference in [
        ("calibration_predictions", "calibration", package / "calibration.parquet"),
        ("test_predictions", "test_inputs", release / "test.parquet"),
    ]:
        path = tmp_path / f"{partition}-pred.parquet"
        predictions(pl.read_parquet(reference)).write_parquet(path)
        sidecar = path.with_suffix(".provenance.json")
        write_json(
            sidecar,
            {
                **export_binding(package, partition, config.classes, info, weights),
                "prediction_sha256": sha256(path),
            },
        )
        paths[key] = path
        paths["calibration_provenance" if partition == "calibration" else "test_provenance"] = (
            sidecar
        )
    cfg = tmp_path / "config.json"
    write_json(cfg, config.model_dump())
    output = tmp_path / "evaluation"
    evaluate_model(
        release, package, paths["calibration_predictions"], paths["test_predictions"], cfg, output
    )
    catalogue = tmp_path / "catalogue.parquet"
    pl.concat(
        [
            pl.read_parquet(candidate / f"{p}.parquet")
            for p in ["train", "validation", "test", "external"]
        ]
    ).write_parquet(catalogue)
    refs = {
        k: file_ref(tmp_path, p)
        for k, p in {
            **paths,
            "weights": weights,
            "model_info": info_path,
            "config": cfg,
            "validation_artifact": output / "validation_artifact.json",
            "metrics": output / "metrics.json",
            "pipeline_provenance": output / "pipeline_provenance.json",
        }.items()
    }
    registry = ReferenceRegistry(
        namespace="synthetic",
        catalogue_version="SYNTHETIC-fixture",
        catalogue=file_ref(tmp_path, catalogue),
        approved=SplitRef(
            manifest=file_ref(tmp_path, release / "split_manifest.json"),
            seal=file_ref(tmp_path, release / "freeze_seal.json"),
            protocol=file_ref(tmp_path, protocol),
            approvals=[file_ref(tmp_path, p) for p in [*approvals, protocol.parent / "P3.json"]],
            package=file_ref(tmp_path, package / "package_manifest.json"),
        ),
        models={"M0": refs},
    )
    activate(tmp_path, registry)
    return tmp_path, registry


def test_generated_evaluation_detected_and_redacted_through_existing_engine(registration):
    root, _ = registration
    result = model_states(root, ReferenceResolver(root, "synthetic").resolve())
    assert result["status"] == "verified" and result["synthetic"] is True
    assert result["models"][0]["result"]["metrics"]["n"] > 0
    assert "image_id" not in json.dumps(result) and str(root) not in json.dumps(result)
    assert [m["status"] for m in result["models"][1:]] == ["not_evaluated"] * 3


@pytest.mark.parametrize(
    "key",
    [
        "weights",
        "model_info",
        "config",
        "calibration_provenance",
        "test_predictions",
        "validation_artifact",
        "metrics",
        "pipeline_provenance",
    ],
)
def test_changed_registered_evaluation_never_displays_scores(registration, key):
    root, registry = registration
    resolver = ReferenceResolver(root, "synthetic")
    snapshot = resolver.resolve()
    assert checked_result(root, snapshot, "M0")["status"] == "verified"
    path = root / registry.models["M0"][key].path
    path.write_bytes(path.read_bytes() + b" ")
    result = model_states(root, resolver.resolve())
    assert result["models"][0]["status"] == "invalid"
    assert "result" not in result["models"][0]


def test_rehashed_but_incompatible_preprocessing_is_rejected(registration):
    root, registry = registration
    path = root / registry.models["M0"]["model_info"].path
    value = json.loads(path.read_text())
    write_json(path, {**value, "preprocessing": {"scope": "changed"}})
    refs = {**registry.models["M0"], "model_info": file_ref(root, path)}
    activate(root, registry.model_copy(update={"models": {"M0": refs}}))
    result = model_states(root, ReferenceResolver(root, "synthetic").resolve())
    assert result["models"][0]["status"] == "invalid"


def test_rehashed_fabricated_metric_is_rejected_by_engine_reproduction(registration):
    root, registry = registration
    path = root / registry.models["M0"]["metrics"].path
    value = json.loads(path.read_text())
    value["metrics"]["accuracy"] = 0.123
    write_json(path, value)
    refs = {**registry.models["M0"], "metrics": file_ref(root, path)}
    activate(root, registry.model_copy(update={"models": {"M0": refs}}))
    result = model_states(root, ReferenceResolver(root, "synthetic").resolve())
    assert result["models"][0]["status"] == "invalid"
