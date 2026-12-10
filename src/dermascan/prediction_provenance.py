"""Required model/data lineage for official P3 exports and evaluations."""

import json
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from dermascan.data_package import verify_package
from dermascan.io import sha256


class ModelInfo(BaseModel):
    model_config = ConfigDict(extra="forbid")
    model_version: str = Field(min_length=1)
    dataset_version: str = Field(min_length=1)
    weights_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    preprocessing: dict[str, Any] = Field(min_length=1)
    classes: list[str] = Field(min_length=2)
    package_manifest_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")


def export_binding(
    package: Path, partition: str, classes: list[str], model_info: dict[str, Any], weights: Path
) -> dict[str, Any]:
    handoff = verify_package(package)
    info = ModelInfo.model_validate(model_info)
    mapping = json.loads((package / "class_mapping.json").read_text(encoding="utf-8"))
    if not handoff["training_allowed"] or not mapping["clinical_endpoint_approved"]:
        raise ValueError(
            "An approved package and clinical mapping are required for an official export"
        )
    if classes != mapping["classes"] or info.classes != classes:
        raise ValueError("Model class order differs from the approved mapping")
    if info.dataset_version != handoff.get(
        "dataset_version"
    ) or info.package_manifest_sha256 != sha256(package / "package_manifest.json"):
        raise ValueError("Model dataset/package version differs from the approved package")
    if sha256(weights) != info.weights_sha256:
        raise ValueError("Model weights SHA-256 differs from the declared model version")
    filename = partition + ".parquet"
    if (
        partition not in {"validation_tuning", "calibration", "test_inputs"}
        or filename not in handoff["files"]
    ):
        raise ValueError("Unknown approved prediction reference partition")
    return {
        "official_ready": True,
        "model_info": info.model_dump(),
        "partition": partition,
        "reference_file_sha256": handoff["files"][filename],
        "source_split_manifest_sha256": handoff["source_split_manifest_sha256"],
    }


def verify_prediction_provenance(
    predictions: Path,
    package: Path,
    partition: str,
    model_version: str,
    dataset_version: str,
    classes: list[str],
) -> dict[str, Any]:
    handoff = verify_package(package)
    sidecar = predictions.with_suffix(".provenance.json")
    if not sidecar.is_file():
        raise ValueError("Official predictions require their bound provenance sidecar")
    receipt = json.loads(sidecar.read_text(encoding="utf-8"))
    info = ModelInfo.model_validate(receipt.get("model_info", {}))
    if receipt.get("official_ready") is not True or receipt.get("prediction_sha256") != sha256(
        predictions
    ):
        raise ValueError("Predictions changed or were not exported with official lineage")
    if (
        info.model_version != model_version
        or info.dataset_version != dataset_version
        or info.classes != classes
    ):
        raise ValueError("Prediction model version, dataset version or class order differs")
    if (
        not handoff["training_allowed"]
        or handoff.get("dataset_version") != dataset_version
        or info.package_manifest_sha256 != sha256(package / "package_manifest.json")
    ):
        raise ValueError("Prediction package/version is not the approved evaluation package")
    if (
        receipt.get("partition") != partition
        or receipt.get("reference_file_sha256") != handoff["files"].get(partition + ".parquet")
        or receipt.get("source_split_manifest_sha256") != handoff["source_split_manifest_sha256"]
    ):
        raise ValueError("Prediction reference is not registered in the approved package")
    return info.model_dump()
