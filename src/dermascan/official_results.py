"""Read registered evaluations through the existing scientific engine contracts."""

import json
import threading
from functools import lru_cache
from pathlib import Path
from typing import Any

import polars as pl

from dermascan.dashboard_inputs import metrics_view
from dermascan.evaluation import (
    EvaluationConfig,
    _signature,
    aggregate_export,
    align,
    evaluate,
    fit_artifact,
)
from dermascan.evaluation_guard import OfficialContext
from dermascan.io import fingerprint, sha256
from dermascan.prediction_provenance import ModelInfo
from dermascan.scientific_references import ModelName, ReferenceSnapshot

REQUIRED = {
    "weights",
    "model_info",
    "config",
    "calibration_predictions",
    "test_predictions",
    "calibration_provenance",
    "test_provenance",
    "validation_artifact",
    "metrics",
    "pipeline_provenance",
}
_RESULT_LOCK = threading.RLock()


@lru_cache(maxsize=12)
def _reproduced(
    signature: str,
    release: Path,
    package: Path,
    predictions: Path,
    metrics_path: Path,
    artifact_json: str,
) -> None:
    """Recompute once per full hash-bound registration; never tune on test."""
    del signature  # Cache identity includes every registered file hash and reference token.
    artifact = json.loads(artifact_json)
    expected = evaluate(
        pl.read_parquet(release / "test.parquet"),
        pl.read_parquet(predictions),
        artifact,
        context=OfficialContext(release, package, predictions),
    )
    actual = json.loads(metrics_path.read_text(encoding="utf-8"))
    # Execution timestamp and software metadata can differ during independent reproduction.
    for key in ["evaluation_date", "provenance", "input_file_hashes"]:
        actual.pop(key, None)
        expected.pop(key, None)
    if actual != expected:
        raise ValueError("Registered metrics are not reproducible by the scientific engine")


def checked_result(root: Path, snapshot: ReferenceSnapshot, name: ModelName) -> dict[str, Any]:
    snapshot.require()
    if (
        snapshot.status != "approved"
        or not snapshot.package
        or not snapshot.split
        or not snapshot.registry
    ):
        raise ValueError("An approved release and P3 package are required")
    refs = snapshot.registry.models[name]
    if set(refs) != REQUIRED:
        raise ValueError("Incomplete evaluation registration")
    files = {key: ref.checked(root) for key, ref in refs.items()}
    for prediction, sidecar_key in [
        ("calibration_predictions", "calibration_provenance"),
        ("test_predictions", "test_provenance"),
    ]:
        if files[prediction].with_suffix(".provenance.json") != files[sidecar_key]:
            raise ValueError("Prediction sidecar must be the registered provenance file")

    def read(key: str) -> dict:
        return json.loads(files[key].read_text(encoding="utf-8"))

    cfg = EvaluationConfig.model_validate(read("config"))
    if cfg.synthetic != (snapshot.registry.namespace == "synthetic"):
        raise ValueError("Synthetic and real evaluation spaces cannot be mixed")
    info = ModelInfo.model_validate(read("model_info")).model_dump()
    if info["weights_sha256"] != sha256(files["weights"]):
        raise ValueError("Actual model weights differ")
    calibration = pl.read_parquet(snapshot.package / "calibration.parquet")
    test = pl.read_parquet(snapshot.split / "test.parquet")
    cal_pred = pl.read_parquet(files["calibration_predictions"])
    test_pred = pl.read_parquet(files["test_predictions"])
    contexts = [
        OfficialContext(snapshot.split, snapshot.package, files["calibration_predictions"]),
        OfficialContext(snapshot.split, snapshot.package, files["test_predictions"]),
    ]
    for context, truth, pred, partition in [
        (contexts[0], calibration, cal_pred, "calibration"),
        (contexts[1], test, test_pred, "test_inputs"),
    ]:
        binding = context.verify(truth, pred, cfg.model_dump(), partition)
        if binding["model_info"] != info:
            raise ValueError("Weights, preprocessing or versions differ")
        align(truth, pred, cfg.classes)
    artifact = read("validation_artifact")
    # Refitting uses only the approved calibration reserve, never test labels.
    expected_artifact = fit_artifact(calibration, cal_pred, cfg, context=contexts[0])
    if artifact != expected_artifact:
        raise ValueError("Calibration artifact is not reproducible from its registered reserve")
    value = metrics_view(read("metrics"))
    if value.get("input_file_hashes") != {
        files[key].name: sha256(files[key])
        for key in ["calibration_predictions", "test_predictions", "config"]
    }:
        raise ValueError("Report input file hashes differ")
    if (
        value["provenance"]["config"] != cfg.model_dump()
        or value["provenance"]["validation_artifact_hash"] != artifact["artifact_hash"]
        or value["provenance"]["reference_signature"] != _signature(test)
        or value["synthetic"] != cfg.synthetic
        or value["model_version"] != cfg.model_version
        or value["dataset_version"] != cfg.dataset_version
        or value["endpoint"] != cfg.endpoint
        or value["metrics"]["n"] != len(test)
        or value["calibration"]["temperature"] != artifact["temperature"]
    ):
        raise ValueError("Evaluation report is not bound to the approved inputs")
    provenance = read("pipeline_provenance")
    expected = {
        "model_version": cfg.model_version,
        "synthetic": cfg.synthetic,
        "split_manifest_sha256": sha256(snapshot.split / "split_manifest.json"),
        "package_manifest_sha256": sha256(snapshot.package / "package_manifest.json"),
        "calibration_predictions_sha256": sha256(files["calibration_predictions"]),
        "test_predictions_sha256": sha256(files["test_predictions"]),
        "calibration_source": "hash-bound package reserve",
        "test_threshold_tuning": False,
    }
    if any(provenance.get(k) != v for k, v in expected.items()):
        raise ValueError("Evaluation pipeline provenance differs")
    signature = fingerprint(
        {"reference": snapshot.token, "files": {k: v.sha256 for k, v in refs.items()}}
    )
    with _RESULT_LOCK:
        _reproduced(
            signature,
            snapshot.split,
            snapshot.package,
            files["test_predictions"],
            files["metrics"],
            json.dumps(artifact, sort_keys=True),
        )
    for ref in refs.values():
        ref.checked(root)
    exported = aggregate_export(value)
    # Do not publish calibration identity keys, private files or model preprocessing.
    exported["provenance"] = {
        "reference_token": snapshot.token,
        "validation_artifact_hash": artifact["artifact_hash"],
        "model_info_sha256": refs["model_info"].sha256,
        "metrics_sha256": refs["metrics"].sha256,
        "config_sha256": refs["config"].sha256,
    }
    return {
        "name": name,
        "status": "verified",
        "result": exported,
        "registration_sha256": signature,
    }


def model_states(root: Path, snapshot: ReferenceSnapshot) -> dict[str, Any]:
    models = []
    registered = snapshot.registry.models if snapshot.registry else {}
    names: set[ModelName] = {"M0", "M1", "M2", "M3"}
    for name in sorted(names | set(registered)):
        if name not in registered:
            models.append({"name": name, "status": "not_evaluated"})
            continue
        if snapshot.status != "approved":
            models.append(
                {"name": name, "status": "blocked", "reason": "approved_reference_required"}
            )
            continue
        try:
            provenance_path = registered[name]["pipeline_provenance"].checked(root)
            provenance = json.loads(provenance_path.read_text(encoding="utf-8"))
            if snapshot.split and provenance.get("split_manifest_sha256") != sha256(
                snapshot.split / "split_manifest.json"
            ):
                models.append(
                    {"name": name, "status": "stale", "reason": "evaluation_reference_changed"}
                )
                continue
            models.append(checked_result(root, snapshot, name))
        except (
            OSError,
            ValueError,
            KeyError,
            TypeError,
            AttributeError,
            IndexError,
            pl.exceptions.PolarsError,
        ):
            models.append(
                {"name": name, "status": "invalid", "reason": "lineage_or_artifact_invalid"}
            )
    return {
        "synthetic": snapshot.registry.namespace == "synthetic" if snapshot.registry else False,
        "status": "verified" if any(m["status"] == "verified" for m in models) else "not_evaluated",
        "reference": snapshot.public(),
        "models": models,
        "metrics": None,
    }
