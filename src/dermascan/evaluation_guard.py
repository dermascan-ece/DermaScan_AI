"""File-backed official context, checked again by direct Python evaluation calls."""

import json
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

import polars as pl

from dermascan.data_package import verify_package_source
from dermascan.io import fingerprint, safe_path, sha256
from dermascan.prediction_provenance import verify_prediction_provenance
from dermascan.split import verify_split
from dermascan.statistical_inputs import verify_scientific_parameters


def same_frame(left: pl.DataFrame, right: pl.DataFrame) -> bool:
    return set(left.columns) == set(right.columns) and fingerprint(
        left.select(sorted(left.columns)).sort("image_id").to_dicts()
    ) == fingerprint(right.select(sorted(right.columns)).sort("image_id").to_dicts())


def synthetic_frame(frame: pl.DataFrame) -> bool:
    return (
        not frame.is_empty()
        and "image_type" in frame.columns
        and set(frame["image_type"]) == {"synthetic"}
    )


@dataclass(frozen=True)
class OfficialContext:
    release: Path
    package: Path
    prediction: Path

    def verify(
        self, truth: pl.DataFrame, predictions: pl.DataFrame, config: dict[str, Any], partition: str
    ) -> dict[str, Any]:
        source = verify_split(self.release, require_frozen=True)
        verify_scientific_parameters(source, config)
        verify_package_source(self.package, self.release)
        approved = source["approved_mapping"]
        if (
            config["classes"] != approved["classes"]
            or set(config["positive_labels"]) != set(approved["positive_labels"])
            or config["endpoint"] != approved["endpoint"]
            or config["dataset_version"] != source["approved_dataset_version"]
        ):
            raise ValueError("Direct evaluation endpoint, mapping or data version is not approved")
        reference = (
            self.package / "calibration.parquet"
            if partition == "calibration"
            else self.release / "test.parquet"
        )
        if not same_frame(truth, pl.read_parquet(reference)) or not same_frame(
            predictions, pl.read_parquet(self.prediction)
        ):
            raise ValueError("Direct evaluation inputs are not registered file contents")
        info = verify_prediction_provenance(
            self.prediction,
            self.package,
            partition,
            config["model_version"],
            config["dataset_version"],
            config["classes"],
        )
        return {
            "split_manifest_sha256": sha256(self.release / "split_manifest.json"),
            "package_manifest_sha256": sha256(self.package / "package_manifest.json"),
            "calibration_reference_sha256": sha256(self.package / "calibration.parquet"),
            "model_info": info,
        }


@dataclass(frozen=True)
class ExternalContext(OfficialContext):
    """Separately reviewed external cohort; no freeze or patient independence invented.

    Two actual P2 attestations bind the cohort manifest. Labels remain with P2.
    The inherited release/package bind the already fitted internal calibration.
    """

    cohort_manifest: Path
    approvals: tuple[Path, Path]

    def cohort(self) -> tuple[dict[str, Any], Path]:
        value = json.loads(self.cohort_manifest.read_text(encoding="utf-8"))
        for field in [
            "cohort_version",
            "source_url",
            "license_review",
            "overlap_assessment",
            "pretraining_assessment",
        ]:
            if not isinstance(value.get(field), str) or not value[field].strip():
                raise ValueError(
                    "External cohort requires documented provenance, license and overlap assessment"
                )
        if value.get("independence_status") not in {
            "unknown",
            "suspected_overlap",
            "documented_independent",
        }:
            raise ValueError("External independence status must be explicit")
        signers = []
        for role, path in zip(["P2-A", "P2-B"], self.approvals, strict=True):
            review = json.loads(path.read_text(encoding="utf-8"))
            if (
                review.get("role") != role
                or review.get("protocol_sha256") != sha256(self.cohort_manifest)
                or review.get("approved") is not True
                or not review.get("notes", "").strip()
                or not review.get("reviewer", "").strip()
            ):
                raise ValueError("External cohort requires two bound, documented P2 approvals")
            if datetime.fromisoformat(review["reviewed_at"]).tzinfo is None:
                raise ValueError("External approval requires a timezone")
            signers.append(review["reviewer"].strip().casefold())
        if len(set(signers)) != 2:
            raise ValueError("External reviewers must be distinct")
        reference = safe_path(self.cohort_manifest.parent, value["reference_file"])
        if sha256(reference) != value["reference_sha256"]:
            raise ValueError("External reference changed")
        frame = pl.read_parquet(reference)
        if (
            frame.is_empty()
            or set(frame["split"]) != {"external"}
            or "usage_status" not in frame.columns
            or set(frame["usage_status"]) != {"reviewed"}
        ):
            raise ValueError("External observations must be reviewed, never quarantined")
        return value, reference

    def export_binding(self, model_info: dict[str, Any], weights: Path) -> dict[str, Any]:
        from dermascan.prediction_provenance import export_binding

        _, reference = self.cohort()
        verify_package_source(self.package, self.release)
        binding = export_binding(
            self.package, "calibration", model_info["classes"], model_info, weights
        )
        return {
            **binding,
            "partition": "external",
            "reference_file_sha256": sha256(reference),
            "external_manifest_sha256": sha256(self.cohort_manifest),
        }

    def verify(
        self, truth: pl.DataFrame, predictions: pl.DataFrame, config: dict[str, Any], partition: str
    ) -> dict[str, Any]:
        if partition != "test_inputs":
            raise ValueError("External data may never fit calibration or thresholds")
        value, reference = self.cohort()
        source = verify_split(self.release, require_frozen=True)
        verify_scientific_parameters(source, config)
        verify_package_source(self.package, self.release)
        approved = source["approved_mapping"]
        if (
            config["classes"] != approved["classes"]
            or set(config["positive_labels"]) != set(approved["positive_labels"])
            or config["endpoint"] != approved["endpoint"]
            or config["dataset_version"] != source["approved_dataset_version"]
        ):
            raise ValueError("External mapping must match approved model endpoint")
        if not same_frame(truth, pl.read_parquet(reference)) or not same_frame(
            predictions, pl.read_parquet(self.prediction)
        ):
            raise ValueError("External inputs differ from registered files")
        from dermascan.prediction_provenance import ModelInfo

        receipt = json.loads(
            self.prediction.with_suffix(".provenance.json").read_text(encoding="utf-8")
        )
        info = ModelInfo.model_validate(receipt["model_info"])
        if (
            receipt.get("official_ready") is not True
            or receipt.get("prediction_sha256") != sha256(self.prediction)
            or receipt.get("partition") != "external"
            or receipt.get("reference_file_sha256") != sha256(reference)
            or receipt.get("external_manifest_sha256") != sha256(self.cohort_manifest)
            or receipt.get("source_split_manifest_sha256")
            != sha256(self.release / "split_manifest.json")
            or info.package_manifest_sha256 != sha256(self.package / "package_manifest.json")
            or info.model_version != config["model_version"]
            or info.dataset_version != config["dataset_version"]
            or info.classes != config["classes"]
        ):
            raise ValueError("External prediction lineage is inconsistent")
        return {
            "split_manifest_sha256": sha256(self.release / "split_manifest.json"),
            "package_manifest_sha256": sha256(self.package / "package_manifest.json"),
            "calibration_reference_sha256": sha256(self.package / "calibration.parquet"),
            "model_info": info.model_dump(),
        }


def guard_inputs(
    truth: pl.DataFrame,
    predictions: pl.DataFrame,
    config: dict[str, Any],
    partition: str,
    context: OfficialContext | None,
) -> dict[str, Any] | None:
    if context is not None:
        return context.verify(truth, predictions, config, partition)
    if not config["synthetic"] or not synthetic_frame(truth):
        raise ValueError(
            "Direct real evaluation requires OfficialContext; use evaluate-model with approved release and prediction provenance"
        )
    return None
