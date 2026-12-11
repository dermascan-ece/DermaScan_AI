"""Strict entries, explicit row normalization and bounded aggregate roundoff."""

from typing import Any

import numpy as np

SCIENTIFIC_CONFIG_KEYS = (
    "target_specificity",
    "target_sensitivity",
    "max_validation_risk",
    "rejection_objective",
    "temperature_scaling",
    "bootstrap_repeats",
    "seed",
    "min_subgroup_size",
    "min_subgroup_groups",
    "external_identity_policy",
)


def scientific_parameters(config: dict[str, Any]) -> dict[str, Any]:
    return {
        **{key: config[key] for key in SCIENTIFIC_CONFIG_KEYS},
        "calibration_method": "temperature_scaling"
        if config["temperature_scaling"]
        else "identity",
        "bootstrap_method": "grouped_percentile",
        "bootstrap_confidence_level": 0.95,
        "subgroup_dimensions": ["skin_tone", "dataset", "image_type"],
    }


def verify_scientific_parameters(source: dict[str, Any], config: dict[str, Any]) -> None:
    if source.get("approved_statistical_parameters") != scientific_parameters(config):
        raise ValueError("Evaluation statistical parameters differ from the approved protocol")


def probabilities_array(probabilities: np.ndarray) -> np.ndarray:
    p = np.asarray(probabilities, dtype=float)
    if p.ndim != 2 or p.shape[1] < 2:
        raise ValueError("Probabilities require shape (observations, at least two classes)")
    if not np.isfinite(p).all() or np.any((p < 0) | (p > 1)):
        raise ValueError("Probabilities must be finite values in [0,1]")
    if not np.allclose(p.sum(axis=1), 1, atol=1e-6, rtol=0):
        raise ValueError("Class probabilities must sum to one")
    # Only an already valid row within the absolute sum tolerance is rescaled.
    # Entries outside [0,1], NaN/Inf and larger sum errors are always rejected.
    return p / p.sum(axis=1, keepdims=True)


def positive_probability(probabilities: np.ndarray, positive: list[int]) -> np.ndarray:
    p = probabilities_array(probabilities)
    if (
        not positive
        or len(set(positive)) != len(positive)
        or any(type(i) is not int or not 0 <= i < p.shape[1] for i in positive)
    ):
        raise ValueError("Positive class indices must be distinct and valid")
    # Only floating-point summation roundoff remains after strict validation and
    # normalization. Binary inputs themselves retain their strict [0,1] check.
    return np.minimum(p[:, positive].sum(axis=1), 1.0)


def categorical_inputs(y: np.ndarray, probabilities: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    p = probabilities_array(probabilities)
    labels = np.asarray(y)
    if labels.ndim != 1 or len(labels) != len(p):
        raise ValueError("Labels and probabilities must have matching observations")
    if not np.issubdtype(labels.dtype, np.number) or not np.isfinite(labels).all():
        raise ValueError("Labels must be finite annotated integer class indices")
    if np.any(labels != np.floor(labels)) or np.any((labels < 0) | (labels >= p.shape[1])):
        raise ValueError("Labels must be valid integer class indices")
    return labels.astype(int), p


def binary_inputs(
    y: np.ndarray, probability: np.ndarray, threshold: float
) -> tuple[np.ndarray, np.ndarray]:
    labels, p = np.asarray(y), np.asarray(probability, dtype=float)
    if labels.ndim != 1 or p.ndim != 1 or len(labels) != len(p):
        raise ValueError("Binary labels and probabilities must be matching vectors")
    if not np.isin(labels, [0, 1]).all():
        raise ValueError("Binary labels must be annotated 0 or 1")
    if not np.isfinite(p).all() or np.any((p < 0) | (p > 1)):
        raise ValueError("Probabilities must be finite values in [0,1]")
    # Just above one is the explicit all-negative ROC operating point.
    if not np.isfinite(threshold) or not 0 <= threshold <= np.nextafter(1.0, 2.0):
        raise ValueError("Invalid binary decision threshold")
    return labels.astype(int), p


def group_vector(groups: np.ndarray) -> np.ndarray:
    values = np.asarray(groups, dtype=object)
    if values.ndim != 1 or not len(values):
        raise ValueError("Bootstrap requires observations and known groups")
    for value in values:
        if (
            value is None
            or not str(value).strip()
            or str(value).strip().lower() in {"nan", "nat", "none"}
        ):
            raise ValueError("Bootstrap group IDs must be non-empty and non-missing")
    return np.asarray([str(value).strip() for value in values])


def known_identity(row: dict) -> bool:
    return any(
        value is not None
        and str(value).strip()
        and str(value).strip().lower() not in {"nan", "nat", "none"}
        for value in [row.get("patient_id"), row.get("lesion_id")]
    )
