"""Optional human-reference calibration for triage only, never diagnostic risk."""

from collections import Counter
from pathlib import Path
from typing import Any

import numpy as np
from sklearn.isotonic import IsotonicRegression
from sklearn.model_selection import GroupShuffleSplit

from dermascan.io import fingerprint, write_json


def calibrate_review(
    sample: list[dict[str, Any]], consensus: list[dict[str, Any]], output: Path
) -> dict[str, Any]:
    labels = {
        r["pair_id"]: r["eligible_binary_label"]
        for r in consensus
        if r["status"] == "agreed" and r["eligible_binary_label"] is not None
    }
    rows = [row for row in sample if row["pair_id"] in labels]
    blocked = {
        "status": "blocked_missing_human_reference",
        "reviewed_sample_pairs": len(rows),
        "calibration_fitted": False,
        "clinical_model_metrics": None,
        "scope": "relation_review_triage_only",
        "no_independence_inference": True,
    }
    if (
        len(rows) < 50
        or min(Counter(labels[row["pair_id"]] for row in rows).values(), default=0) < 10
        or len({labels[row["pair_id"]] for row in rows}) != 2
    ):
        write_json(output, blocked)
        return blocked
    # Never place the same reviewed image in fitting and holdout sets.
    parent = {r[side]: r[side] for r in rows for side in ["left", "right"]}

    def find(value):
        while parent[value] != value:
            parent[value] = parent[parent[value]]
            value = parent[value]
        return value

    for r in rows:
        parent[find(r["left"])] = find(r["right"])
    groups = np.array([find(r["left"]) for r in rows])
    if len(set(groups)) < 6:
        result = {**blocked, "status": "blocked_insufficient_independent_review_components"}
        write_json(output, result)
        return result
    train, test = next(
        GroupShuffleSplit(n_splits=1, test_size=0.3, random_state=42).split(groups, groups=groups)
    )
    y = np.array([labels[row["pair_id"]] for row in rows])
    scores = np.array([row["queue_score"] for row in rows])
    probabilities = np.array([row.get("inclusion_probability", 0) for row in rows], dtype=float)
    if not np.all((probabilities > 0) & (probabilities <= 1)):
        raise ValueError(
            "Use the predeclared probability sample, with known positive inclusion probabilities"
        )
    if len(set(y[train])) < 2 or len(set(y[test])) < 2:
        result = {**blocked, "status": "blocked_single_class_after_grouped_holdout"}
        write_json(output, result)
        return result
    weights = 1 / probabilities
    model = IsotonicRegression(y_min=0, y_max=1, out_of_bounds="clip").fit(
        scores[train], y[train], sample_weight=weights[train]
    )
    predicted = model.predict(scores[test])
    selected = predicted >= 0.95
    precision = (
        float(np.average(y[test][selected], weights=weights[test][selected]))
        if selected.any()
        else None
    )
    result = {
        "status": "fitted_human_reference_triage_only",
        "calibration_fitted": True,
        "scope": "relation_review_triage_only",
        "sample_fingerprint": fingerprint(sample),
        "reviewed_sample_pairs": len(rows),
        "fit_pairs": len(train),
        "holdout_pairs": len(test),
        "shared_images_between_fit_and_holdout": False,
        "weighted_holdout_brier": float(
            np.average((predicted - y[test]) ** 2, weights=weights[test])
        ),
        "fixed_probability_cutoff": 0.95,
        "holdout_selected_pairs": int(selected.sum()),
        "weighted_holdout_precision_at_fixed_cutoff": precision,
        "knots_x": model.X_thresholds_.tolist(),
        "knots_y": model.y_thresholds_.tolist(),
        "clinical_model_metrics": None,
        "no_independence_inference": True,
        "human_protocol_approval_still_required": True,
        "limitations": [
            "Human consensus is declared, not a clinical gold standard; unknown shared patients remain possible.",
            "Point estimates on a small grouped holdout are descriptive; no clinical precision guarantee.",
            "Only the predeclared probability sample is eligible, avoiding convenience-selection bias.",
        ],
    }
    write_json(output, result)
    return result
