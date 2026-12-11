"""One-command official evaluation, bound to approved release and calibration."""

from pathlib import Path
from typing import Any

import polars as pl

from dermascan.data_package import verify_package_source
from dermascan.evaluation import EvaluationConfig, align, evaluate, fit_artifact, save_export
from dermascan.evaluation_guard import OfficialContext
from dermascan.io import fingerprint, sha256, write_json
from dermascan.prediction_provenance import verify_prediction_provenance
from dermascan.reporting import report
from dermascan.split import verify_split
from dermascan.statistical_inputs import verify_scientific_parameters


def evaluate_model(
    split: Path,
    package: Path,
    calibration_predictions: Path,
    test_predictions: Path,
    config_path: Path,
    output: Path,
    mlflow_directory: Path | None = None,
) -> dict[str, Any]:
    source = verify_split(split, require_frozen=True)
    handoff = verify_package_source(package, split)
    if not handoff["training_allowed"] or handoff["source_split_manifest_sha256"] != sha256(
        split / "split_manifest.json"
    ):
        raise ValueError("An approved package bound to this frozen split is required")
    config = EvaluationConfig.model_validate_json(config_path.read_text(encoding="utf-8"))
    verify_scientific_parameters(source, config.model_dump())
    approved = source.get("approved_mapping")
    if (
        not approved
        or config.classes != approved["classes"]
        or set(config.positive_labels) != set(approved["positive_labels"])
        or config.endpoint != approved["endpoint"]
        or config.dataset_version != source.get("approved_dataset_version")
    ):
        raise ValueError("Evaluation endpoint and classes must match the approved protocol")
    if output.exists():
        raise ValueError("Evaluation output is immutable; document a new run directory")
    model_info = verify_prediction_provenance(
        calibration_predictions,
        package,
        "calibration",
        config.model_version,
        config.dataset_version,
        config.classes,
    )
    test_info = verify_prediction_provenance(
        test_predictions,
        package,
        "test_inputs",
        config.model_version,
        config.dataset_version,
        config.classes,
    )
    if model_info != test_info:
        raise ValueError(
            "Calibration and test predictions must use the same weights and preprocessing"
        )
    calibration = pl.read_parquet(package / "calibration.parquet")
    test = pl.read_parquet(split / "test.parquet")
    val_predictions = pl.read_parquet(calibration_predictions)
    final_predictions = pl.read_parquet(test_predictions)
    # Validate both contracts before fitting or emitting an official report.
    align(calibration, val_predictions, config.classes)
    align(test, final_predictions, config.classes)
    artifact = fit_artifact(
        calibration,
        val_predictions,
        config,
        context=OfficialContext(split, package, calibration_predictions),
    )
    artifact["release_binding"] = {
        "split_manifest_sha256": sha256(split / "split_manifest.json"),
        "package_manifest_sha256": sha256(package / "package_manifest.json"),
        "calibration_reference_sha256": sha256(package / "calibration.parquet"),
        "model_info": model_info,
    }
    artifact["artifact_hash"] = fingerprint(
        {k: v for k, v in artifact.items() if k != "artifact_hash"}
    )
    result = evaluate(
        test, final_predictions, artifact, context=OfficialContext(split, package, test_predictions)
    )
    output.mkdir(parents=True)
    write_json(output / "validation_artifact.json", artifact)
    save_export(output, result, [calibration_predictions, test_predictions, config_path])
    report(result, output)
    run_id = None
    if mlflow_directory:
        from dermascan.tracking import track

        run_id = track(result, mlflow_directory)
    provenance = {
        "model_version": config.model_version,
        "synthetic": config.synthetic,
        "split_manifest_sha256": sha256(split / "split_manifest.json"),
        "package_manifest_sha256": sha256(package / "package_manifest.json"),
        "calibration_predictions_sha256": sha256(calibration_predictions),
        "test_predictions_sha256": sha256(test_predictions),
        "mlflow_run_id": run_id,
        "calibration_source": "hash-bound package reserve",
        "test_threshold_tuning": False,
    }
    write_json(output / "pipeline_provenance.json", provenance)
    return provenance
