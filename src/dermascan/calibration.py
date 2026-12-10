"""Validation-only temperature scaling and transparent rejection selection."""

from typing import Any

import numpy as np
from scipy.optimize import minimize_scalar
from scipy.special import softmax


def apply_temperature(probabilities: np.ndarray, temperature: float) -> np.ndarray:
    if not np.isfinite(temperature) or temperature <= 0:
        raise ValueError("Temperature must be finite and positive")
    if temperature == 1.0:
        return probabilities.copy()
    return softmax(
        np.log(np.clip(probabilities, np.finfo(np.float64).eps, 1)) / temperature, axis=1
    )


def fit_temperature(y: np.ndarray, probabilities: np.ndarray) -> float:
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
    confidence = probabilities.max(axis=1)
    errors = probabilities.argmax(axis=1) != y
    # Include full tie blocks; a confidence cutoff must never split tied cases.
    order = np.argsort(-confidence, kind="stable")
    sorted_confidence = confidence[order]
    cumulative = np.cumsum(errors[order])
    ends = np.flatnonzero(np.r_[sorted_confidence[:-1] != sorted_confidence[1:], True])
    return [
        {
            "cutoff": float(sorted_confidence[i]),
            "accepted_n": int(i + 1),
            "coverage": float((i + 1) / len(y)),
            "risk": float(cumulative[i] / (i + 1)),
        }
        for i in ends
    ]


def select_rejection(
    y: np.ndarray, probabilities: np.ndarray, max_risk: float = 0.1
) -> dict[str, Any]:
    if not 0 <= max_risk <= 1:
        raise ValueError("max_risk must be in [0,1]")
    feasible = [point for point in risk_coverage(y, probabilities) if point["risk"] <= max_risk]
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
        "max_validation_empirical_risk": max_risk,
        "selected_on": "validation",
        "limitation": "Empirical selection; no prospective risk guarantee",
    }
