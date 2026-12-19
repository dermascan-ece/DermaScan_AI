"""Architecture-independent evaluation with validation-only fitted artifacts."""

import json
import platform
import shutil
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Any, Literal

import numpy as np
import polars as pl
from pydantic import BaseModel, ConfigDict, Field, model_validator
from sklearn.metrics import precision_recall_curve, roc_curve

from dermascan.calibration import (
    apply_temperature,
    binary_confidence,
    binary_risk_coverage,
    fit_temperature,
    risk_coverage,
    select_binary_rejection,
    select_rejection,
)
from dermascan.compat import UTC
from dermascan.data import identity_groups
from dermascan.evaluation_guard import (
    ExternalContext,
    OfficialContext,
    guard_inputs,
    synthetic_frame,
)
from dermascan.io import fingerprint, sha256, write_json
from dermascan.metrics import (
    binary_group_counts,
    binary_metrics,
    calibration_metrics,
    group_bootstrap,
    multiclass_metrics,
    select_threshold,
    subgroup_gap_intervals,
)
from dermascan.statistical_inputs import known_identity, positive_probability, probabilities_array


class EvaluationConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")
    model_version: str = Field(min_length=1)
    dataset_version: str = Field(min_length=1)
    endpoint: str = Field(min_length=1)
    classes: list[str] = Field(min_length=2)
    positive_labels: list[str] = Field(min_length=1)
    target_specificity: float = Field(default=0.9, gt=0, le=1)
    target_sensitivity: float = Field(default=0.9, gt=0, le=1)
    max_validation_risk: float = Field(default=0.1, ge=0, le=1)
    rejection_objective: Literal["multiclass", "binary"] = "multiclass"
    temperature_scaling: bool = True
    bootstrap_repeats: int = Field(default=1000, ge=20)
    seed: int = 42
    min_subgroup_size: int = Field(default=20, ge=2)
    min_subgroup_groups: int = Field(default=5, ge=2)
    synthetic: bool = False
    external_identity_policy: Literal["require_ids", "image_descriptive"] = "require_ids"
    pretraining_overlap: str = "Unknown; document with P3 before scientific interpretation"

    @model_validator(mode="after")
    def check_labels(self) -> "EvaluationConfig":
        if len(set(self.classes)) != len(self.classes):
            raise ValueError("Class names must be unique")
        if len(set(self.positive_labels)) != len(self.positive_labels) or not set(
            self.positive_labels
        ) < set(self.classes):
            raise ValueError("positive_labels must be a non-empty proper subset of classes")
        return self


class EvaluationExport(BaseModel):
    model_config = ConfigDict(extra="allow")
    schema_version: str = "1.0"
    model_version: str
    dataset_version: str
    endpoint: str
    synthetic: bool
    metrics: dict[str, Any]
    thresholds: dict[str, Any]
    calibration: dict[str, Any]
    rejection_rate: float
    confidence_intervals: dict[str, Any]
    subgroup_metrics: dict[str, Any]
    limitations: list[str]
    evaluation_date: str


def align(
    truth: pl.DataFrame, predictions: pl.DataFrame, classes: list[str]
) -> tuple[np.ndarray, np.ndarray]:
    """Strict 1:1 alignment prevents cherry-picked predictions and ID reordering bugs."""
    required = {"image_id", "standardized_label", "dataset"}
    if not required.issubset(truth.columns) or "image_id" not in predictions.columns:
        raise ValueError("Missing reference metadata or prediction image_id")
    for frame in [truth, predictions]:
        if frame["image_id"].null_count() or frame["image_id"].n_unique() != len(frame):
            raise ValueError("Image IDs must be unique and non-null")
    if truth.is_empty() or set(truth["image_id"]) != set(predictions["image_id"]):
        raise ValueError("Prediction IDs must exactly match all reference images")
    labels = truth["standardized_label"].to_list()
    if any(label not in classes for label in labels):
        raise ValueError(
            "Reference labels absent or unmapped; review exclusions and mapping with P3"
        )
    columns = [f"prob_{name}" for name in classes]
    if not set(columns).issubset(predictions.columns):
        raise ValueError(f"Expected probability columns {columns}")
    ordered = truth.select("image_id").join(
        predictions.select("image_id", *columns), on="image_id", how="left", maintain_order="left"
    )
    probabilities = ordered.select(columns).to_numpy().astype(float)
    probabilities = probabilities_array(probabilities)
    return np.array([classes.index(label) for label in labels]), probabilities


def _identity_keys(frame: pl.DataFrame) -> set[tuple[str, ...]]:
    keys: set[tuple[str, ...]] = set()
    for row in frame.to_dicts():
        for field in [
            "image_id",
            "patient_id",
            "lesion_id",
            "image_hash",
            "duplicate_group",
            "augmentation_parent_id",
            "group_id",
        ]:
            if row.get(field) is not None and str(row[field]).strip():
                namespace = (
                    str(row["dataset"]) if field in {"patient_id", "lesion_id"} else "global"
                )
                if field == "lesion_id" and row["dataset"] == "pad_ufes_20":
                    if not row.get("patient_id"):
                        continue
                    keys.add((field, namespace, str(row["patient_id"]), str(row[field])))
                    continue
                keys.add((field, namespace, str(row[field])))
    return keys


def _signature(truth: pl.DataFrame) -> str:
    columns = sorted(
        set(truth.columns)
        & {
            "image_id",
            "dataset",
            "standardized_label",
            "group_id",
            "image_hash",
            "split",
            "patient_id",
            "lesion_id",
        }
    )
    return fingerprint(truth.select(columns).sort("image_id").to_dicts())


def fit_artifact(
    validation: pl.DataFrame,
    predictions: pl.DataFrame,
    config: EvaluationConfig,
    *,
    context: OfficialContext | None = None,
) -> dict[str, Any]:
    if "split" not in validation.columns or set(validation["split"]) != {"validation"}:
        raise ValueError(
            "Calibration, operating thresholds and rejection require the validation split"
        )
    if not all(known_identity(row) for row in validation.to_dicts()):
        raise ValueError("Validation requires patient or lesion identities for leakage checks")
    if any(row.get("usage_status") == "quarantine" for row in validation.to_dicts()):
        raise ValueError("Quarantined observations cannot be used for calibration")
    binding = guard_inputs(validation, predictions, config.model_dump(), "calibration", context)
    y, probabilities = align(validation, predictions, config.classes)
    if len(set(y)) != len(config.classes):
        raise ValueError("Validation must contain every configured class")
    temperature = fit_temperature(y, probabilities) if config.temperature_scaling else 1.0
    calibrated = apply_temperature(probabilities, temperature)
    positive = [config.classes.index(label) for label in config.positive_labels]
    binary_y = np.isin(y, positive).astype(int)
    positive_scores = positive_probability(calibrated, positive)
    artifact: dict[str, Any] = {
        "schema_version": "1.0",
        "config": config.model_dump(),
        "validation_signature": _signature(validation),
        "validation_identity_keys": [list(key) for key in sorted(_identity_keys(validation))],
        "temperature": temperature,
        "specificity_operating_point": select_threshold(
            binary_y, positive_scores, config.target_specificity
        ),
        "sensitivity_operating_point": select_threshold(
            binary_y, positive_scores, config.target_sensitivity, "sensitivity"
        ),
        "rejection": select_rejection(y, calibrated, config.max_validation_risk),
        "validation_calibration_before": calibration_metrics(y, probabilities),
        "validation_calibration_after": calibration_metrics(y, calibrated),
        "prediction_fingerprint": fingerprint(predictions.sort("image_id").to_dicts()),
    }
    artifact["binary_rejection"] = select_binary_rejection(
        binary_y,
        positive_scores,
        artifact["specificity_operating_point"]["threshold"],
        config.max_validation_risk,
    )
    artifact["rejection_objective"] = config.rejection_objective
    if binding:
        artifact["release_binding"] = binding
    artifact["artifact_hash"] = fingerprint(artifact)
    return artifact


def _subgroup_metric(y: np.ndarray, scores: np.ndarray, threshold: float, indices: np.ndarray):
    def metric(local: np.ndarray) -> dict[str, Any]:
        return binary_metrics(y[indices[local]], scores[indices[local]], threshold)

    return metric


def evaluate(
    truth: pl.DataFrame,
    predictions: pl.DataFrame,
    artifact: dict[str, Any],
    *,
    context: OfficialContext | None = None,
) -> dict[str, Any]:
    config = EvaluationConfig.model_validate(artifact["config"])
    if any(row.get("usage_status") == "quarantine" for row in truth.to_dicts()):
        raise ValueError("Quarantined observations cannot be used for evaluation")
    if artifact.get("artifact_hash") != fingerprint(
        {k: v for k, v in artifact.items() if k != "artifact_hash"}
    ):
        raise ValueError("Validation artifact was modified")
    binding = guard_inputs(truth, predictions, config.model_dump(), "test_inputs", context)
    if binding and artifact.get("release_binding") != binding:
        raise ValueError(
            "Calibration artifact uses another release, model, weights or preprocessing"
        )
    if "split" not in truth.columns or not set(truth["split"]).issubset({"test", "external"}):
        raise ValueError("Final evaluation requires test or external reference observations")
    if _identity_keys(truth) & {tuple(key) for key in artifact["validation_identity_keys"]}:
        raise ValueError("Known identity overlap between validation and evaluation")
    has_ids = all(known_identity(row) for row in truth.to_dicts())
    descriptive = (
        not has_ids
        and set(truth["split"]) == {"external"}
        and config.external_identity_policy == "image_descriptive"
    )
    if not has_ids and not descriptive:
        raise ValueError(
            "Patient or lesion identities required for independent grouped uncertainty estimates"
        )
    y, original = align(truth, predictions, config.classes)
    if any(
        row.get("skin_tone") is not None and not row.get("skin_tone_source")
        for row in truth.to_dicts()
    ):
        raise ValueError("Skin tone requires a documented annotation source")
    probabilities = apply_temperature(original, artifact["temperature"])
    positive = [config.classes.index(label) for label in config.positive_labels]
    binary_y = np.isin(y, positive).astype(int)
    scores = positive_probability(probabilities, positive)
    threshold = artifact["specificity_operating_point"]["threshold"]
    groups = np.array(identity_groups(truth))

    def intervals(*args, **kwargs):
        if descriptive:
            return {"status": "not_estimable_without_reliable_patient_lesion_ids"}
        return group_bootstrap(*args, **kwargs)

    objective = artifact.get("rejection_objective", "multiclass")
    accepted = (
        binary_confidence(scores, threshold) >= artifact["binary_rejection"]["cutoff"]
        if objective == "binary"
        else probabilities.max(axis=1) >= artifact["rejection"]["cutoff"]
    )

    def selective(indices: np.ndarray) -> dict[str, Any]:
        selected = indices[accepted[indices]]
        binary = binary_metrics(binary_y[selected], scores[selected], threshold)
        return {
            "coverage": float(accepted[indices].mean()) if len(indices) else None,
            "accepted_n": len(selected),
            "multiclass_risk": float((probabilities[selected].argmax(axis=1) != y[selected]).mean())
            if len(selected)
            else None,
            "binary_risk": 1 - binary["accuracy"] if binary["accuracy"] is not None else None,
            "accepted_sensitivity": binary["sensitivity"],
            "accepted_specificity": binary["specificity"],
        }

    metrics = binary_metrics(binary_y, scores, threshold)
    ci = intervals(
        groups,
        lambda i: binary_metrics(binary_y[i], scores[i], threshold),
        config.bootstrap_repeats,
        config.seed,
    )

    def uncertainty_statistic(indices: np.ndarray) -> dict[str, Any]:
        selected = indices[accepted[indices]]
        selected_stats = selective(indices)
        return {
            "rejection_rate": float(1 - accepted[indices].mean()),
            "accepted_categorical_risk": float(
                (probabilities[selected].argmax(axis=1) != y[selected]).mean()
            )
            if len(selected)
            else None,
            "accepted_binary_risk": selected_stats["binary_risk"],
            "accepted_sensitivity": selected_stats["accepted_sensitivity"],
            "accepted_specificity": selected_stats["accepted_specificity"],
            "ece": calibration_metrics(y[indices], probabilities[indices])["ece"],
        }

    uncertainty_ci = intervals(
        groups,
        uncertainty_statistic,
        config.bootstrap_repeats,
        config.seed,
        (
            "rejection_rate",
            "accepted_categorical_risk",
            "accepted_binary_risk",
            "accepted_sensitivity",
            "accepted_specificity",
            "ece",
        ),
    )
    subgroups: dict[str, Any] = {}
    gaps: dict[str, dict[str, float | None]] = {}
    gap_intervals: dict[str, Any] = {}
    for field in ["dataset", "image_type", "skin_tone"]:
        values = np.array([str(row.get(field) or "unknown") for row in truth.to_dicts()])
        subgroups[field] = {}
        for value in sorted(set(values)):
            indices = np.flatnonzero(values == value)
            group_metrics = binary_metrics(binary_y[indices], scores[indices], threshold)
            subgroups[field][value] = {
                "metrics": group_metrics,
                "n": len(indices),
                "independent_groups": None if descriptive else len(set(groups[indices])),
                "status": "insufficient_sample"
                if len(indices) < config.min_subgroup_size
                or len(set(groups[indices])) < config.min_subgroup_groups
                else "descriptive_image_only"
                if descriptive
                else "descriptive",
                "rejection_rate": float(1 - accepted[indices].mean()),
                "selective": selective(indices),
                "binary_group_counts": None
                if descriptive
                else binary_group_counts(binary_y[indices], groups[indices]),
                "calibration": calibration_metrics(y[indices], probabilities[indices]),
                "confidence_intervals": intervals(
                    groups[indices],
                    _subgroup_metric(binary_y, scores, threshold, indices),
                    config.bootstrap_repeats,
                    config.seed,
                ),
            }
        gaps[field] = {}
        for key in ["sensitivity", "specificity", "auroc", "fnr", "fpr", "brier"]:
            defined = [
                row["metrics"][key]
                for value, row in subgroups[field].items()
                if row["status"] == "descriptive"
                and row["metrics"][key] is not None
                and value != "unknown"
            ]
            gaps[field][key] = max(defined) - min(defined) if len(defined) >= 2 else None
        eligible = [
            value
            for value, item in subgroups[field].items()
            if value != "unknown" and item["status"] == "descriptive"
        ]
        gap_intervals[field] = (
            subgroup_gap_intervals(
                binary_y,
                scores,
                groups,
                values,
                eligible,
                threshold,
                config.bootstrap_repeats,
                config.seed,
            )
            if len(eligible) >= 2 and not descriptive
            else {"status": "insufficient_annotated_groups"}
        )
    try:
        git_executable = shutil.which("git")
        if git_executable is None:
            raise OSError("Git is unavailable")
        git_sha = subprocess.check_output(
            [git_executable, "rev-parse", "HEAD"], text=True, stderr=subprocess.DEVNULL
        ).strip()
    except (OSError, subprocess.CalledProcessError):
        git_sha = "unavailable"
    curves: dict[str, Any] = {}
    if len(set(binary_y)) == 2:
        fpr, tpr, _ = roc_curve(binary_y, scores)
        precision, recall, _ = precision_recall_curve(binary_y, scores)
        curves = {
            "roc": {"fpr": fpr.tolist(), "tpr": tpr.tolist()},
            "precision_recall": {"precision": precision.tolist(), "recall": recall.tolist()},
            "interpretation": "Descriptive evaluation curves; no operating threshold is selected from these curves",
        }
    histogram, edges = np.histogram(scores, bins=10, range=(0, 1))
    result = {
        "schema_version": "1.0",
        "model_version": config.model_version,
        "dataset_version": config.dataset_version,
        "endpoint": config.endpoint,
        "synthetic": config.synthetic,
        "metrics": metrics,
        "curves": curves,
        "probability_histogram": {"edges": edges.tolist(), "counts": histogram.tolist()},
        "multiclass": multiclass_metrics(y, probabilities, config.classes),
        "thresholds": {
            "specificity": artifact["specificity_operating_point"],
            "sensitivity": artifact["sensitivity_operating_point"],
        },
        "metrics_at_target_sensitivity_threshold": binary_metrics(
            binary_y, scores, artifact["sensitivity_operating_point"]["threshold"]
        ),
        "calibration": {
            "temperature": artifact["temperature"],
            "before": calibration_metrics(y, original),
            "after": calibration_metrics(y, probabilities),
        },
        "rejection_rate": float(1 - accepted.mean()),
        "coverage": float(accepted.mean()),
        "accepted_metrics": binary_metrics(binary_y[accepted], scores[accepted], threshold),
        "accepted_categorical_risk": float(
            (probabilities[accepted].argmax(axis=1) != y[accepted]).mean()
        )
        if accepted.any()
        else None,
        "risk_coverage": risk_coverage(y, probabilities),
        "binary_risk_coverage": binary_risk_coverage(binary_y, scores, threshold),
        "selective": {
            **selective(np.arange(len(y))),
            "objective": objective,
            "confidence_definition": "binary assigned-decision probability at validation-fixed threshold"
            if objective == "binary"
            else "multiclass top probability",
            "limitation": "Empirical validation selection, no prospective guarantee; multiclass risk never guarantees binary reliability",
            "coverage_by_category": {
                name: float(accepted[y == index].mean()) if np.any(y == index) else None
                for index, name in enumerate(config.classes)
            },
        },
        "binary_group_counts": None if descriptive else binary_group_counts(binary_y, groups),
        "confidence_intervals": ci,
        "uncertainty_confidence_intervals": uncertainty_ci,
        "subgroup_metrics": subgroups,
        "absolute_subgroup_gaps": gaps,
        "subgroup_gap_confidence_intervals": gap_intervals,
        "errors": [
            {
                "image_id": identifier,
                "true_class": config.classes[true],
                "predicted_class": config.classes[int(probs.argmax())],
                "confidence": float(probs.max()),
                "accepted": bool(accept),
            }
            for identifier, true, probs, accept in zip(
                truth["image_id"], y, probabilities, accepted, strict=True
            )
            if probs.argmax() != true
        ],
        "binary_errors": [
            {
                "image_id": identifier,
                "reference": int(reference),
                "prediction": int(score >= threshold),
                "positive_probability": float(score),
                "accepted": bool(accept),
            }
            for identifier, reference, score, accept in zip(
                truth["image_id"], binary_y, scores, accepted, strict=True
            )
            if int(score >= threshold) != reference
        ],
        "provenance": {
            "reference_signature": _signature(truth),
            "external_cohort": context.cohort()[0]
            if isinstance(context, ExternalContext)
            else None,
            "validation_artifact_hash": artifact["artifact_hash"],
            "config": config.model_dump(),
            "git_sha": git_sha,
            "python": platform.python_version(),
            "independent_groups": None if descriptive else len(set(groups)),
            "statistical_unit": "image_descriptive_only"
            if descriptive
            else "documented_patient_groups"
            if all(row.get("patient_id") for row in truth.to_dicts())
            else "documented_lesion_groups"
            if all(row.get("lesion_id") and not row.get("patient_id") for row in truth.to_dicts())
            else "mixed_documented_identity_clusters",
            "source_code_sha256": {
                file.name: sha256(file) for file in sorted(Path(__file__).parent.glob("*.py"))
            },
        },
        "limitations": [
            "Academic prototype; not a diagnosis or validated medical device.",
            "Synthetic demo: not model performance."
            if config.synthetic
            else "Dataset performance is not prospective clinical performance.",
            "Validation specificity target is not guaranteed on test or external data.",
            "Multiclass selective risk is not binary selective risk. Both are reported; rejection objective must be agreed before test evaluation.",
            "Degenerate bootstrap intervals are not reliable uncertainty estimates; diagnostic percentiles are retained separately. Small cluster counts are flagged. No binomial independence is assumed.",
            "Percentile bootstrap conditions on fixed validation calibration and thresholds.",
            "Subgroup gaps are descriptive, confounded and not proof of discrimination.",
            "Unknown skin-tone annotations are never inferred from pixels.",
            "Pretraining overlap: " + config.pretraining_overlap,
            "External cohort lacks reliable identity annotations: image-level descriptive results only, no patient independence or grouped confidence intervals."
            if descriptive
            else "Grouped uncertainty uses documented identities, subject to their annotation quality.",
        ],
        "evaluation_date": datetime.now(UTC).isoformat(),
    }
    EvaluationExport.model_validate(result)
    return result


def compare(
    truth: pl.DataFrame,
    left: pl.DataFrame,
    right: pl.DataFrame,
    classes: list[str],
    positive_labels: list[str],
    repeats: int = 1000,
    seed: int = 42,
    *,
    contexts: tuple[OfficialContext, OfficialContext] | None = None,
    configs: tuple[dict[str, Any], dict[str, Any]] | None = None,
) -> dict[str, Any]:
    if any(row.get("usage_status") == "quarantine" for row in truth.to_dicts()):
        raise ValueError("Quarantined observations cannot be compared")
    if contexts is not None and configs is not None:
        for context, config, prediction in zip(contexts, configs, [left, right], strict=True):
            if config["classes"] != classes or set(config["positive_labels"]) != set(
                positive_labels
            ):
                raise ValueError("Comparison mapping is inconsistent")
            context.verify(truth, prediction, config, "test_inputs")
            if repeats != config["bootstrap_repeats"] or seed != config["seed"]:
                raise ValueError(
                    "Comparison bootstrap parameters differ from the approved protocol"
                )
    elif not synthetic_frame(truth):
        raise ValueError("Direct real comparison requires approved OfficialContext for both models")
    if not set(positive_labels) < set(classes) or not positive_labels:
        raise ValueError("Positive labels must be a non-empty proper subset")
    if not all(known_identity(row) for row in truth.to_dicts()):
        raise ValueError("Paired cluster comparison requires patient or lesion identities")
    y, a = align(truth, left, classes)
    _, b = align(truth, right, classes)
    positive = [classes.index(label) for label in positive_labels]
    binary_y = np.isin(y, positive).astype(int)
    pa, pb = positive_probability(a, positive), positive_probability(b, positive)
    groups = np.array(identity_groups(truth))

    def difference(indices: np.ndarray) -> dict[str, Any]:
        ma = binary_metrics(binary_y[indices], pa[indices], 0.5)
        mb = binary_metrics(binary_y[indices], pb[indices], 0.5)
        return {
            key: mb[key] - ma[key] if ma[key] is not None and mb[key] is not None else None
            for key in ["auroc", "auprc", "brier"]
        }

    return {
        "direction": "right minus left; raw probabilities; lower Brier is better",
        "reference_signature": _signature(truth),
        "n": len(y),
        "difference": difference(np.arange(len(y))),
        "confidence_intervals": group_bootstrap(
            groups, difference, repeats, seed, ("auroc", "auprc", "brier")
        ),
    }


def save_export(output: Path, result: dict[str, Any], inputs: list[Path] | None = None) -> None:
    output.mkdir(parents=True, exist_ok=True)
    if inputs:
        result["input_file_hashes"] = {path.name: sha256(path) for path in inputs}
    write_json(output / "metrics.json", result)
    write_json(output / "metrics.schema.json", EvaluationExport.model_json_schema())


def aggregate_export(result: dict[str, Any]) -> dict[str, Any]:
    """Explicit aggregate allowlist: new row-level outputs cannot leak by default."""
    allowed = {
        "schema_version",
        "model_version",
        "dataset_version",
        "endpoint",
        "synthetic",
        "metrics",
        "multiclass",
        "thresholds",
        "metrics_at_target_sensitivity_threshold",
        "calibration",
        "rejection_rate",
        "coverage",
        "accepted_metrics",
        "accepted_categorical_risk",
        "risk_coverage",
        "binary_risk_coverage",
        "selective",
        "binary_group_counts",
        "confidence_intervals",
        "subgroup_metrics",
        "absolute_subgroup_gaps",
        "subgroup_gap_confidence_intervals",
        "provenance",
        "limitations",
        "evaluation_date",
        "curves",
        "probability_histogram",
    }
    allowed.add("uncertainty_confidence_intervals")
    public = {key: value for key, value in result.items() if key in allowed}
    if public.get("provenance", {}).get("external_cohort"):
        provenance = dict(public["provenance"])
        cohort = provenance["external_cohort"]
        provenance["external_cohort"] = {
            key: cohort.get(key) for key in ["cohort_version", "independence_status"]
        }
        public["provenance"] = provenance
    return public


def read_artifact(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))
