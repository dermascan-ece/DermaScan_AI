"""Shared validation for direct numerical APIs; no silent normalization or dropping."""

import numpy as np


def probabilities_array(probabilities: np.ndarray) -> np.ndarray:
    p = np.asarray(probabilities, dtype=float)
    if p.ndim != 2 or p.shape[1] < 2:
        raise ValueError("Probabilities require shape (observations, at least two classes)")
    if not np.isfinite(p).all() or np.any((p < 0) | (p > 1)):
        raise ValueError("Probabilities must be finite values in [0,1]")
    if not np.allclose(p.sum(axis=1), 1, atol=1e-6, rtol=0):
        raise ValueError("Class probabilities must sum to one")
    return p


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
