"""Validation-only temperature scaling and transparent rejection selection."""

from typing import Any

import numpy as np
from scipy.optimize import minimize_scalar
from scipy.special import softmax

from dermascan.statistical_inputs import binary_inputs, categorical_inputs, probabilities_array


def apply_temperature(probabilities: np.ndarray, temperature: float) -> np.ndarray:
    probabilities = probabilities_array(probabilities)
    if not np.isfinite(temperature) or temperature <= 0:
        raise ValueError("Temperature must be finite and positive")
    if temperature == 1.0:
        return probabilities.copy()
    return softmax(
        np.log(np.clip(probabilities, np.finfo(np.float64).eps, 1)) / temperature, axis=1
    )


def fit_temperature(y: np.ndarray, probabilities: np.ndarray) -> float:
    y, probabilities = categorical_inputs(y, probabilities)
    if not len(y):
        raise ValueError("Temperature fitting requires non-empty validation")

    def objective(log_temperature: float) -> float:
        scaled = apply_temperature(probabilities, float(np.exp(log_temperature)))
        return float(
            -np.log(np.clip(scaled[np.arange(len(y)), y], np.finfo(np.float64).eps, 1)).mean()
        )

    result = minimize_scalar(objective, bounds=(-3, 3), method="bounded")
    if not result.success:
        raise ValueError("Temperature optimization did not converge")
    return float(np.exp(result.x))


def risk_coverage(y: np.ndarray, probabilities: np.ndarray) -> list[dict[str, Any]]:
    """Categorical argmax error, ordered by top-class probability; never binary risk."""
    y, probabilities = categorical_inputs(y, probabilities)
    confidence = probabilities.max(axis=1)
    errors = probabilities.argmax(axis=1) != y
    return _curve(errors, confidence)


def _curve(errors: np.ndarray, confidence: np.ndarray) -> list[dict[str, Any]]:
    if not len(errors):
        return []
    # Include full tie blocks; a confidence cutoff must never split tied cases.
    order = np.argsort(-confidence, kind="stable")
    sorted_confidence = confidence[order]
    cumulative = np.cumsum(errors[order])
    ends = np.flatnonzero(np.r_[sorted_confidence[:-1] != sorted_confidence[1:], True])
    return [
        {
            "cutoff": float(sorted_confidence[i]),
            "accepted_n": int(i + 1),
            "coverage": float((i + 1) / len(errors)),
            "risk": float(cumulative[i] / (i + 1)),
        }
        for i in ends
    ]


def select_rejection(
    y: np.ndarray, probabilities: np.ndarray, max_risk: float = 0.1
) -> dict[str, Any]:
    if not 0 <= max_risk <= 1:
        raise ValueError("max_risk must be in [0,1]")
    y, probabilities = categorical_inputs(y, probabilities)
    if not len(y):
        raise ValueError("Rejection selection requires non-empty validation")
    return _select(risk_coverage(y, probabilities), max_risk, "multiclass_top_probability")


def binary_confidence(scores: np.ndarray, threshold: float) -> np.ndarray:
    """Probability assigned to the actual threshold decision, not its distance to 0.5.

    At non-0.5 thresholds a positive decision can legitimately have confidence <0.5.
    An all-negative threshold >1 uses 1-score. No confidence is a risk guarantee.
    """
    _, scores = binary_inputs(np.zeros(len(scores), dtype=int), scores, threshold)
    return np.where(scores >= threshold, scores, 1 - scores)


def binary_risk_coverage(
    y: np.ndarray, scores: np.ndarray, threshold: float
) -> list[dict[str, Any]]:
    y, scores = binary_inputs(y, scores, threshold)
    return _curve((scores >= threshold) != y, binary_confidence(scores, threshold))


def select_binary_rejection(
    y: np.ndarray, scores: np.ndarray, threshold: float, max_risk: float = 0.1
) -> dict[str, Any]:
    y, scores = binary_inputs(y, scores, threshold)
    if not len(y):
        raise ValueError("Rejection selection requires non-empty validation")
    return {
        **_select(
            binary_risk_coverage(y, scores, threshold), max_risk, "binary_decision_probability"
        ),
        "decision_threshold": threshold,
    }


def _select(curve: list[dict[str, Any]], max_risk: float, objective: str) -> dict[str, Any]:
    if not np.isfinite(max_risk) or not 0 <= max_risk <= 1:
        raise ValueError("max_risk must be in [0,1]")
    feasible = [point for point in curve if point["risk"] <= max_risk]
    best = (
        max(feasible, key=lambda point: point["coverage"])
        if feasible
        else {
            "cutoff": float(np.nextafter(1.0, 2.0)),
            "accepted_n": 0,
            "coverage": 0.0,
            "risk": None,
        }
    )
    return {
        **best,
        "objective": objective,
        "max_validation_empirical_risk": max_risk,
        "selected_on": "validation",
        "limitation": "Empirical selection; no prospective risk guarantee",
    }
