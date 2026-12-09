import numpy as np
import pytest

from dermascan.calibration import (
    apply_temperature,
    fit_temperature,
    risk_coverage,
    select_rejection,
)
from dermascan.metrics import (
    binary_metrics,
    calibration_metrics,
    group_bootstrap,
    multiclass_metrics,
    select_threshold,
)


def test_binary_metrics_known_counts():
    y = np.array([0, 0, 1, 1])
    p = np.array([0.1, 0.8, 0.7, 0.9])
    result = binary_metrics(y, p, 0.5)
    assert (result["tn"], result["fp"], result["fn"], result["tp"]) == (1, 1, 0, 2)
    assert result["sensitivity"] == 1
    assert result["specificity"] == 0.5
    assert result["precision"] == pytest.approx(2 / 3)
    assert result["f1"] == 0.8
    assert result["auroc"] == 0.75
    assert result["brier"] == pytest.approx(0.1875)


def test_undefined_metrics_remain_null():
    result = binary_metrics(np.array([1, 1]), np.array([0.7, 0.8]), 0.5)
    assert result["specificity"] is None
    assert result["auroc"] is None
    assert result["mcc"] is None
    result = binary_metrics(np.array([], dtype=int), np.array([]), 0.5)
    assert result["accuracy"] is None
    assert result["f1"] is None
    assert result["brier"] is None


def test_threshold_target_and_ties():
    y = np.array([0, 0, 1, 1])
    p = np.array([0.2, 0.8, 0.7, 0.9])
    result = select_threshold(y, p, 0.9)
    assert result["threshold"] == 0.9
    assert result["validation_specificity"] == 1
    assert result["validation_sensitivity"] == 0.5
    result = select_threshold(y, np.ones(4), 1)
    assert result["threshold"] > 1
    assert result["validation_sensitivity"] == 0
    result = select_threshold(y, p, 1, "sensitivity")
    assert result["validation_sensitivity"] == 1
    with pytest.raises(ValueError):
        select_threshold(np.ones(3), np.ones(3))


def test_multiclass_auc_missing_class_and_confusion():
    y = np.array([0, 1, 0])
    p = np.array([[0.9, 0.05, 0.05], [0.1, 0.8, 0.1], [0.7, 0.2, 0.1]])
    result = multiclass_metrics(y, p, ["a", "b", "c"])
    assert result["accuracy"] == 1
    assert result["per_class"]["c"]["auroc"] is None
    assert result["per_class"]["a"]["f1"] == 1
    assert result["confusion_matrix"] == [[2, 0, 0], [0, 1, 0], [0, 0, 0]]


def test_calibration_values_and_probability_one():
    p = np.array([[1.0, 0], [0, 1.0]])
    result = calibration_metrics(np.array([0, 1]), p)
    assert result["ece"] == 0
    assert result["nll"] == 0
    assert result["multiclass_brier"] == 0
    assert result["reliability"][-1]["n"] == 2
    assert calibration_metrics(np.array([], int), np.empty((0, 2)))["ece"] is None


def test_temperature_reduces_overconfidence():
    y = np.array([0, 0, 0, 1])
    p = np.tile([0.99, 0.01], (4, 1))
    before = calibration_metrics(y, p)["nll"]
    temperature = fit_temperature(y, p)
    assert temperature > 1
    assert calibration_metrics(y, apply_temperature(p, temperature))["nll"] < before
    with pytest.raises(ValueError):
        apply_temperature(p, 0)


def test_rejection_tie_blocks_and_empty_acceptance():
    y = np.array([0, 1, 1])
    p = np.tile([0.9, 0.1], (3, 1))
    curve = risk_coverage(y, p)
    assert len(curve) == 1
    assert curve[0]["coverage"] == 1
    selected = select_rejection(y, p, 0)
    assert selected["coverage"] == 0
    assert selected["risk"] is None
    with pytest.raises(ValueError):
        select_rejection(y, p, 2)


def test_grouped_bootstrap_keeps_patient_images_together():
    groups = np.array(["a", "a", "b", "b", "c", "c"])

    def metric(indices):
        assert all(np.sum(indices == i) == np.sum(indices == i + 1) for i in [0, 2, 4])
        return {"value": float(indices.mean())}

    first = group_bootstrap(groups, metric, 30, keys=("value",))
    assert first == group_bootstrap(groups, metric, 30, keys=("value",))
    assert first["value"]["valid_replicates"] == 30
    assert first["value"]["lower"] <= first["value"]["upper"]
    with pytest.raises(ValueError):
        group_bootstrap(groups, metric, 1)
