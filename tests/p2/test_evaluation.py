import json

import polars as pl
import pytest
from typer.testing import CliRunner

from dermascan.cli import app
from dermascan.evaluation import (
    EvaluationConfig,
    align,
    compare,
    evaluate,
    fit_artifact,
    save_export,
)
from dermascan.reporting import report
from dermascan.robustness import variants


def test_perfect_evaluation_and_order_independence(references, predictions, config):
    validation, test = references
    artifact = fit_artifact(validation, predictions(validation), config)
    result = evaluate(test, predictions(test).reverse(), artifact)
    assert result["metrics"]["auroc"] == 1
    assert result["metrics"]["sensitivity"] == 1
    assert result["metrics"]["specificity"] == 1
    assert result["confidence_intervals"]["auroc"]["lower"] is None
    assert result["confidence_intervals"]["auroc"]["status"] == "degenerate_not_reliably_estimable"
    assert result["rejection_rate"] == 0
    assert result["subgroup_metrics"]["skin_tone"]["unknown"]["n"] == 40
    assert result["absolute_subgroup_gaps"]["skin_tone"]["sensitivity"] is None
    assert result["synthetic"] is True


def test_validation_only_and_tamper_protection(references, predictions, config):
    validation, test = references
    with pytest.raises(ValueError, match="validation split"):
        fit_artifact(test, predictions(test), config)
    artifact = fit_artifact(validation, predictions(validation), config)
    with pytest.raises(ValueError, match="test or external"):
        evaluate(validation, predictions(validation), artifact)
    artifact["temperature"] = 2
    with pytest.raises(ValueError, match="modified"):
        evaluate(test, predictions(test), artifact)


@pytest.mark.parametrize("field", ["patient_id", "lesion_id", "image_hash"])
def test_validation_test_identity_overlap(references, predictions, config, field):
    validation, test = references
    test = test.with_columns(pl.lit(validation[field][0]).alias(field))
    artifact = fit_artifact(validation, predictions(validation), config)
    with pytest.raises(ValueError, match="overlap"):
        evaluate(test, predictions(test), artifact)


@pytest.mark.parametrize("issue", ["missing_id", "duplicate", "nan", "range", "sum", "label"])
def test_prediction_contract_rejects_bad_inputs(references, predictions, config, issue):
    _, test = references
    pred = predictions(test)
    if issue == "missing_id":
        pred = pred.head(39)
    elif issue == "duplicate":
        pred = pl.concat([pred, pred.head(1)])
    elif issue == "nan":
        pred = pred.with_columns(pl.lit(float("nan")).alias("prob_positive"))
    elif issue == "range":
        pred = pred.with_columns(pl.lit(-1.0).alias("prob_positive"))
    elif issue == "sum":
        pred = pred.with_columns(pl.lit(0.5).alias("prob_positive"))
    elif issue == "label":
        test = test.with_columns(pl.lit(None).alias("standardized_label"))
    with pytest.raises(ValueError):
        align(test, pred, config.classes)


def test_fixed_validation_operating_point_can_miss_test_target(references, predictions, config):
    validation, test = references
    artifact = fit_artifact(validation, predictions(validation), config)
    bad = predictions(test).with_columns(
        pl.lit(0.9).alias("prob_positive"), pl.lit(0.1).alias("prob_negative")
    )
    result = evaluate(test, bad, artifact)
    assert result["metrics"]["specificity"] == 0
    assert result["thresholds"]["specificity"]["threshold"] == 0.85


def test_paired_model_comparison(references, predictions, config):
    _, test = references
    pred = predictions(test)
    result = compare(test, pred, pred.reverse(), config.classes, config.positive_labels, 30)
    assert result["difference"]["auroc"] == 0
    assert result["confidence_intervals"]["auroc"]["upper"] is None
    assert result["confidence_intervals"]["auroc"]["degenerate"]
    degraded = compare(
        test, pred, predictions(test, False), config.classes, config.positive_labels, 30
    )
    assert degraded["difference"]["auroc"] < 0
    assert degraded["difference"]["brier"] > 0


def test_no_accepted_cases_are_not_reported_as_perfect(references, predictions, config):
    validation, test = references
    artifact = fit_artifact(validation, predictions(validation), config)
    uncertain = predictions(test).with_columns(
        pl.lit(0.5).alias("prob_positive"), pl.lit(0.5).alias("prob_negative")
    )
    result = evaluate(test, uncertain, artifact)
    assert result["coverage"] == 0
    assert result["accepted_metrics"]["n"] == 0
    assert result["accepted_metrics"]["accuracy"] is None
    assert result["accepted_categorical_risk"] is None
    assert result["metrics"]["n"] == 40


def test_exports_are_strict_and_reports_mark_synthetic(references, predictions, config, tmp_path):
    validation, test = references
    result = evaluate(
        test, predictions(test), fit_artifact(validation, predictions(validation), config)
    )
    save_export(tmp_path, result)
    report(result, tmp_path)
    saved = json.loads((tmp_path / "metrics.json").read_text(encoding="utf-8"))
    assert saved["schema_version"] == "1.0"
    assert "NaN" not in (tmp_path / "metrics.json").read_text()
    assert "SYNTHÉTIQUE" in (tmp_path / "evaluation.html").read_text(encoding="utf-8")
    assert "errors" not in json.loads(
        (tmp_path / "performance_public.json").read_text(encoding="utf-8")
    )


def test_robustness_license_gate_and_deterministic_variants(image, tmp_path):
    with pytest.raises(ValueError, match="DDI"):
        variants(image, tmp_path / "ddi", "ddi", True)
    with pytest.raises(ValueError, match="Review"):
        variants(image, tmp_path / "unsafe", "ham10000")
    first = variants(image, tmp_path / "a", "synthetic", True)
    assert len(first) == 5
    assert variants(image, tmp_path / "b", "synthetic", True) == first


def test_cli_registry_and_subcommands():
    runner = CliRunner()
    assert runner.invoke(app, ["--help"]).exit_code == 0
    result = runner.invoke(app, ["data", "registry"])
    assert result.exit_code == 0
    assert "individual_registration" in result.output
    for command in [
        "evaluate",
        "fit",
        "compare",
        "calibration",
        "fairness",
        "robustness",
        "report",
        "pipeline",
        "demo",
    ]:
        assert runner.invoke(app, [command, "--help"]).exit_code == 0


def test_config_rejects_ambiguous_endpoint():
    with pytest.raises(ValueError):
        EvaluationConfig(
            model_version="M1",
            dataset_version="v1",
            endpoint="",
            classes=["a", "b"],
            positive_labels=["a"],
        )
    with pytest.raises(ValueError):
        EvaluationConfig(
            model_version="M1",
            dataset_version="v1",
            endpoint="test",
            classes=["a", "b"],
            positive_labels=["a", "b"],
        )
