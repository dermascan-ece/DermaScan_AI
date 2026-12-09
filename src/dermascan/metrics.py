"""Scientific metrics with explicit undefined values and fixed thresholds."""

from collections.abc import Callable
from typing import Any

import numpy as np
from sklearn.metrics import average_precision_score, roc_auc_score, roc_curve


def ratio(numerator: float, denominator: float) -> float | None:
    return float(numerator / denominator) if denominator else None


def binary_metrics(y: np.ndarray, probability: np.ndarray, threshold: float) -> dict[str, Any]:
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
        "nll": float(-np.log(np.clip(probabilities[np.arange(len(y)), y], 1e-15, 1)).mean()),
        "multiclass_brier": float(
            np.sum((probabilities - np.eye(probabilities.shape[1])[y]) ** 2, axis=1).mean()
        ),
        "ece_definition": "Top-label confidence, equal-width bins; not classwise ECE",
        "reliability": reliability,
    }


def multiclass_metrics(
    y: np.ndarray, probabilities: np.ndarray, classes: list[str]
) -> dict[str, Any]:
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
        "accuracy": float((y == predicted).mean()),
        "balanced_accuracy": float(np.mean(recalls)) if recalls else None,
        "macro_f1": float(np.mean(f1s)) if f1s else None,
        "macro_f1_defined_classes": len(f1s),
        "weighted_f1": sum(
            x["f1"] * x["support"] for x in per_class.values() if x["f1"] is not None
        )
        / len(y),
        "per_class": per_class,
        "confusion_matrix": matrix.tolist(),
        "class_order": classes,
    }


def group_bootstrap(
    groups: np.ndarray,
    metric: Callable[[np.ndarray], dict[str, Any]],
    repeats: int = 1000,
    seed: int = 42,
    keys: tuple[str, ...] = ("auroc", "auprc", "sensitivity", "specificity", "brier"),
) -> dict[str, Any]:
    if repeats < 20:
        raise ValueError(
            "Use at least 20 bootstrap repeats (1000 or more recommended for reporting)"
        )
    unique = np.unique(groups)
    positions = [np.flatnonzero(groups == group) for group in unique]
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
    return {
        key: {
            "lower": float(np.quantile(samples, 0.025))
            if len(samples) >= 20 and len(unique) >= 2
            else None,
            "upper": float(np.quantile(samples, 0.975))
            if len(samples) >= 20 and len(unique) >= 2
            else None,
            "valid_replicates": len(samples),
            "requested_replicates": repeats,
            "independent_groups": len(unique),
            "method": "grouped percentile bootstrap 95%",
        }
        for key, samples in values.items()
    }
