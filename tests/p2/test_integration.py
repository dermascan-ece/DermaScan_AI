import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from dermascan.cli import app
from dermascan.demo import demo
from dermascan.tracking import track


def test_synthetic_end_to_end_and_cli_exports(tmp_path):
    output = tmp_path / "synthetic"
    demo(output)
    assert (output / "splits/split_manifest.json").is_file()
    result = json.loads((output / "evaluation/metrics.json").read_text(encoding="utf-8"))
    assert result["synthetic"] is True
    assert result["metrics"]["n"] > 0
    runner = CliRunner()
    assert runner.invoke(app, ["data", "verify-split", str(output / "splits")]).exit_code == 0
    fitted = runner.invoke(
        app,
        [
            "fit",
            str(output / "splits/validation.parquet"),
            str(output / "validation_predictions.parquet"),
            str(output / "config.json"),
            str(output / "validation_artifact.json"),
        ],
    )
    assert fitted.exit_code == 0, fitted.exception
    evaluated = runner.invoke(
        app,
        [
            "evaluate",
            str(output / "splits/test.parquet"),
            str(output / "test_predictions.parquet"),
            str(output / "validation_artifact.json"),
            str(output / "cli-evaluation"),
        ],
    )
    assert evaluated.exit_code == 0, evaluated.exception
    assert (output / "cli-evaluation/evaluation.html").exists()
    for command in ["calibration", "fairness", "report"]:
        target = output / command if command == "report" else output / f"{command}.json"
        assert (
            runner.invoke(
                app, [command, str(output / "evaluation/metrics.json"), str(target)]
            ).exit_code
            == 0
        )


def test_tracking_local_only(tmp_path):
    pytest.importorskip("mlflow")
    result = {
        "model_version": "SYNTHETIC-TRACKING",
        "dataset_version": "synthetic-v1",
        "endpoint": "fixture",
        "synthetic": True,
        "metrics": {"accuracy": 0.5, "auroc": None},
        "errors": [{"image_id": "private-id"}],
        "provenance": {
            "reference_signature": "abc",
            "validation_artifact_hash": "def",
            "git_sha": "fixture",
            "python": "3.12",
            "config": {"seed": 42},
        },
    }
    identifier = track(result, tmp_path / "mlruns")
    assert len(identifier) > 10
    artifacts = list((tmp_path / "mlruns").rglob("evaluation.json"))
    assert len(artifacts) == 1
    assert "private-id" not in artifacts[0].read_text()


def test_dashboard_missing_data():
    pytest.importorskip("streamlit")
    from streamlit.testing.v1 import AppTest

    app_test = AppTest.from_file(str(Path("dashboard/app.py").resolve())).run(timeout=60)
    assert not app_test.exception


def test_dashboard_all_evaluation_views(references, predictions, config, tmp_path):
    pytest.importorskip("streamlit")
    from streamlit.testing.v1 import AppTest

    from dermascan.evaluation import evaluate, fit_artifact, save_export

    validation, test = references
    result = evaluate(
        test, predictions(test), fit_artifact(validation, predictions(validation), config)
    )
    save_export(tmp_path, result)
    app_test = AppTest.from_file(str(Path("dashboard/app.py").resolve())).run(timeout=60)
    app_test.sidebar.selectbox[0].set_value("Démonstration synthétique").run(timeout=60)
    app_test.sidebar.text_input[0].set_value(str(tmp_path / "metrics.json")).run(timeout=60)
    assert app_test.warning
    for view in [
        "Overview",
        "Model Leaderboard",
        "Dataset Explorer",
        "Data Quality",
        "Data Split",
        "Model Evaluation",
        "Fairness & Bias",
        "Calibration & Uncertainty",
        "External Validation",
        "Error Analysis",
        "Experiment Tracking",
        "Reports",
    ]:
        app_test.sidebar.radio[0].set_value(view).run(timeout=60)
        assert not app_test.exception
    app_test.sidebar.text_input[0].set_value("absent-evaluation.json").run(timeout=60)
    assert "Non évalué" in app_test.info[0].value
    assert not app_test.exception
