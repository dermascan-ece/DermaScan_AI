"""Scientific metrics with explicit undefined values and fixed thresholds."""

from collections.abc import Callable
from typing import Any

import numpy as np
from scipy.stats import binomtest
from sklearn.metrics import average_precision_score, roc_auc_score, roc_curve

from dermascan.statistical_inputs import binary_inputs, categorical_inputs, group_vector


def ratio(numerator: float, denominator: float) -> float | None:
    return float(numerator / denominator) if denominator else None


def binary_metrics(y: np.ndarray, probability: np.ndarray, threshold: float) -> dict[str, Any]:
    y, probability = binary_inputs(y, probability, threshold)
    predicted = probability >= threshold
    tp = int(np.sum((y == 1) & predicted))
    tn = int(np.sum((y == 0) & ~predicted))
    fp = int(np.sum((y == 0) & predicted))
    fn = int(np.sum((y == 1) & ~predicted))
    sensitivity, specificity = ratio(tp, tp + fn), ratio(tn, tn + fp)
    both = len(np.unique(y)) == 2
    return {
        "n": len(y),
        "positive_n": tp + fn,
        "negative_n": tn + fp,
        "tp": tp,
        "tn": tn,
        "fp": fp,
        "fn": fn,
        "accuracy": ratio(tp + tn, len(y)),
        "balanced_accuracy": (sensitivity + specificity) / 2
        if sensitivity is not None and specificity is not None
        else None,
        "sensitivity": sensitivity,
        "recall": sensitivity,
        "specificity": specificity,
        "precision": ratio(tp, tp + fp),
        "ppv": ratio(tp, tp + fp),
        "npv": ratio(tn, tn + fn),
        "f1": ratio(2 * tp, 2 * tp + fp + fn),
        "fnr": ratio(fn, tp + fn),
        "fpr": ratio(fp, tn + fp),
        "mcc": ratio(
            tp * tn - fp * fn, float(np.sqrt(float((tp + fp) * (tp + fn) * (tn + fp) * (tn + fn))))
        ),
        "auroc": float(roc_auc_score(y, probability)) if both else None,
        "auprc": float(average_precision_score(y, probability)) if both else None,
        "brier": float(np.mean((probability - y) ** 2)) if len(y) else None,
        "confusion_matrix": [[tn, fp], [fn, tp]],
        "undefined_reason": None if both else "No observations or only one reference class",
    }


def select_threshold(
    y: np.ndarray, probability: np.ndarray, target: float = 0.9, mode: str = "specificity"
) -> dict[str, Any]:
    y, probability = binary_inputs(y, probability, 0.5)
    if not 0 < target <= 1 or len(np.unique(y)) != 2:
        raise ValueError(
            "Threshold selection requires target in (0,1] and both classes in validation"
        )
    fpr, tpr, thresholds = roc_curve(y, probability, drop_intermediate=False)
    # Finite value just above one implements the all-negative operating point.
    thresholds = np.where(np.isinf(thresholds), np.nextafter(1.0, 2.0), thresholds)
    if mode == "specificity":
        candidates = np.flatnonzero(1 - fpr >= target - 1e-12)
        chosen = max(candidates, key=lambda i: (tpr[i], 1 - fpr[i], thresholds[i]))
    elif mode == "sensitivity":
        candidates = np.flatnonzero(tpr >= target - 1e-12)
        chosen = max(candidates, key=lambda i: (1 - fpr[i], tpr[i], thresholds[i]))
    else:
        raise ValueError("Mode must be specificity or sensitivity")
    return {
        "threshold": float(thresholds[chosen]),
        "target": target,
        "mode": mode,
        "validation_sensitivity": float(tpr[chosen]),
        "validation_specificity": float(1 - fpr[chosen]),
        "selected_on": "validation",
    }


def calibration_metrics(y: np.ndarray, probabilities: np.ndarray, bins: int = 10) -> dict[str, Any]:
    y, probabilities = categorical_inputs(y, probabilities)
    if not isinstance(bins, int) or bins < 1:
        raise ValueError("Calibration bins must be a positive integer")
    if len(y) == 0:
        return {"ece": None, "nll": None, "multiclass_brier": None, "reliability": []}
    confidence = probabilities.max(axis=1)
    correct = probabilities.argmax(axis=1) == y
    reliability = []
    ece = 0.0
    index = np.minimum((confidence * bins).astype(int), bins - 1)
    for bin_id in range(bins):
        mask = index == bin_id
        n = int(mask.sum())
        accuracy = float(correct[mask].mean()) if n else None
        mean = float(confidence[mask].mean()) if n else None
        if accuracy is not None and mean is not None:
            ece += n / len(y) * abs(accuracy - mean)
        reliability.append(
            {
                "lower": bin_id / bins,
                "upper": (bin_id + 1) / bins,
                "n": n,
                "accuracy": accuracy,
                "confidence": mean,
            }
        )
    return {
        "ece": float(ece),
        "nll": float(
            -np.log(
                np.clip(probabilities[np.arange(len(y)), y], np.finfo(np.float64).eps, 1)
            ).mean()
        ),
        "multiclass_brier": float(
            np.sum((probabilities - np.eye(probabilities.shape[1])[y]) ** 2, axis=1).mean()
        ),
        "ece_definition": "Top-label confidence, equal-width bins; not classwise ECE",
        "reliability": reliability,
    }


def multiclass_metrics(
    y: np.ndarray, probabilities: np.ndarray, classes: list[str]
) -> dict[str, Any]:
    y, probabilities = categorical_inputs(y, probabilities)
    if len(classes) != probabilities.shape[1] or len(set(classes)) != len(classes):
        raise ValueError("Class names must uniquely match probability columns")
    predicted = probabilities.argmax(axis=1)
    matrix = np.zeros((len(classes), len(classes)), dtype=int)
    np.add.at(matrix, (y, predicted), 1)
    per_class = {}
    for index, name in enumerate(classes):
        reference = (y == index).astype(int)
        metrics = binary_metrics(reference, probabilities[:, index], 0.5)
        tp = int(matrix[index, index])
        fp = int(matrix[:, index].sum()) - tp
        fn = int(matrix[index, :].sum()) - tp
        metrics.update(
            {
                "precision": ratio(tp, tp + fp),
                "recall": ratio(tp, tp + fn),
                "f1": ratio(2 * tp, 2 * tp + fp + fn),
                "support": int(reference.sum()),
            }
        )
        # OVR threshold counts above are intentionally removed: categorical decisions use argmax.
        per_class[name] = {
            k: metrics[k] for k in ["precision", "recall", "f1", "support", "auroc", "auprc"]
        }
    f1s = [x["f1"] for x in per_class.values() if x["f1"] is not None]
    recalls = [x["recall"] for x in per_class.values() if x["recall"] is not None]
    return {
        "accuracy": float((y == predicted).mean()) if len(y) else None,
        "balanced_accuracy": float(np.mean(recalls)) if recalls else None,
        "macro_f1": float(np.mean(f1s)) if f1s else None,
        "macro_f1_defined_classes": len(f1s),
        "weighted_f1": sum(
            x["f1"] * x["support"] for x in per_class.values() if x["f1"] is not None
        )
        / len(y)
        if len(y)
        else None,
        "undefined_reason": "No annotated observations" if not len(y) else None,
        "per_class": per_class,
        "confusion_matrix": matrix.tolist(),
        "class_order": classes,
    }


def group_bootstrap(
    groups: np.ndarray,
    metric: Callable[[np.ndarray], dict[str, Any]],
    repeats: int = 1000,
    seed: int = 42,
    keys: tuple[str, ...] = (
        "auroc",
        "auprc",
        "sensitivity",
        "specificity",
        "brier",
        "f1",
        "accuracy",
        "fnr",
        "fpr",
    ),
) -> dict[str, Any]:
    if repeats < 20:
        raise ValueError(
            "Use at least 20 bootstrap repeats (1000 or more recommended for reporting)"
        )
    groups = group_vector(groups)
    unique, inverse = np.unique(groups, return_inverse=True)
    if not len(unique):
        raise ValueError("Bootstrap requires observations and known groups")
    if any(group is None or str(group).strip() == "" for group in groups):
        raise ValueError("Bootstrap group IDs must be non-empty")
    # One sort replaces a full scan for each group (O(n log n), not O(n*g)).
    order = np.argsort(inverse, kind="stable")
    positions = np.split(order, np.cumsum(np.bincount(inverse))[:-1])
    rng = np.random.default_rng(seed)
    values: dict[str, list[float]] = {key: [] for key in keys}
    for _ in range(repeats):
        indices = np.concatenate(
            [positions[i] for i in rng.integers(len(unique), size=len(unique))]
        )
        result = metric(indices)
        for key in keys:
            if result.get(key) is not None and np.isfinite(result[key]):
                values[key].append(float(result[key]))
    result = {}
    for key, samples in values.items():
        sufficient = len(samples) >= max(20, int(0.8 * repeats)) and len(unique) >= 2
        low = float(np.quantile(samples, 0.025)) if samples else None
        high = float(np.quantile(samples, 0.975)) if samples else None
        # A constant resampling distribution cannot reveal unseen errors. Keep the
        # diagnostic percentiles, but never present them as a reliable confidence bound.
        degenerate = low is not None and low == high
        result[key] = {
            "lower": low if sufficient and not degenerate else None,
            "upper": high if sufficient and not degenerate else None,
            "bootstrap_percentiles_diagnostic_only": [low, high],
            "degenerate": degenerate,
            "valid_replicates": len(samples),
            "requested_replicates": repeats,
            "independent_groups": len(unique),
            "method": "grouped percentile bootstrap 95%",
            "valid_fraction": len(samples) / repeats,
            "small_group_count_warning": len(unique) < 20,
            "status": "insufficient_valid_replicates"
            if not sufficient
            else "degenerate_not_reliably_estimable"
            if degenerate
            else "estimable_with_small_group_warning"
            if len(unique) < 20
            else "estimable",
            "limitation": "Conditional on fixed calibration and threshold; clusters must be independent. No automatic binomial substitution. Fewer than 20 clusters is a reporting warning, not a universal validity cutoff.",
        }
    return result


def binary_group_counts(y: np.ndarray, groups: np.ndarray) -> dict[str, Any]:
    y, _ = binary_inputs(y, np.zeros(len(y)), 0.5)
    groups = group_vector(groups)
    if len(y) != len(groups):
        raise ValueError("Group IDs must match observations")
    return {
        "total_groups": len(set(groups)),
        "positive_groups": len(set(groups[y == 1])),
        "negative_groups": len(set(groups[y == 0])),
        "positive_n": int(y.sum()),
        "negative_n": int((y == 0).sum()),
        "group_class_counts_may_overlap": True,
    }


def exact_binomial_interval(
    successes: int, n: int, *, independence_justification: str
) -> dict[str, Any]:
    """Explicit independent Bernoulli estimand only; never invoked by cluster bootstrap."""
    if not independence_justification.strip():
        raise ValueError("A documented independence justification is required")
    if not isinstance(n, int) or not isinstance(successes, int) or not 0 <= successes <= n:
        raise ValueError("Expected integer successes in [0,n]")
    if not n:
        return {"lower": None, "upper": None, "n": 0, "status": "no_observations"}
    interval = binomtest(successes, n).proportion_ci(confidence_level=0.95, method="exact")
    return {
        "lower": float(interval.low),
        "upper": float(interval.high),
        "successes": successes,
        "n": n,
        "method": "Clopper-Pearson exact binomial 95%",
        "independence_justification": independence_justification,
        "small_sample_warning": n < 20,
        "status": "estimable_under_stated_independence",
    }


def subgroup_gap_intervals(
    y: np.ndarray,
    scores: np.ndarray,
    groups: np.ndarray,
    labels: np.ndarray,
    eligible: list[str],
    threshold: float,
    repeats: int,
    seed: int,
) -> dict[str, Any]:
    """Resample the same identity clusters across all groups; fixed eligible groups."""
    y, scores = binary_inputs(y, scores, threshold)
    groups = group_vector(groups)
    if len(groups) != len(y) or len(labels) != len(y):
        raise ValueError("Subgroup annotations and identities must match observations")
    keys = ("sensitivity", "specificity", "auroc", "fnr", "fpr", "f1", "brier")
    point = {
        label: binary_metrics(y[labels == label], scores[labels == label], threshold)
        for label in eligible
    }
    participants = {
        key: [label for label in eligible if point[label][key] is not None] for key in keys
    }

    def statistic(indices: np.ndarray) -> dict[str, Any]:
        sampled = {
            label: binary_metrics(
                y[indices[labels[indices] == label]],
                scores[indices[labels[indices] == label]],
                threshold,
            )
            for label in eligible
        }
        result = {}
        for key in keys:
            values = [sampled[label][key] for label in participants[key]]
            result[key] = (
                max(values) - min(values)
                if len(values) >= 2 and all(value is not None for value in values)
                else None
            )
        return result

    result = group_bootstrap(groups, statistic, repeats, seed, keys)
    for key in keys:
        result[key]["participating_groups"] = participants[key]
    return result
