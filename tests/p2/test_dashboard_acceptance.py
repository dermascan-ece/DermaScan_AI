"""User-path regressions using isolated synthetic artifacts; no live votes."""

import json
import os
import shutil
import subprocess
from pathlib import Path

import polars as pl
import pytest
from PIL import Image
from streamlit.testing.v1 import AppTest

from dermascan.evaluation import evaluate, fit_artifact
from dermascan.io import sha256, write_json
from dermascan.review_store import ReviewStore
from dermascan.tracking import local_runs

ROOT = Path(__file__).resolve().parents[2]


def test_corrupt_mlflow_metadata_is_reported_without_hiding_good_runs(tmp_path):
    for name, metadata in [
        ("valid", "run_id: synthetic-valid\nstatus: 3\n"),
        ("broken", "[invalid"),
        ("wrong_shape", "[1,2]"),
    ]:
        run = tmp_path / name
        (run / "tags").mkdir(parents=True)
        (run / "meta.yaml").write_text(metadata, encoding="utf-8")
        (run / "tags/synthetic").write_text("true")
    errors = []
    assert [row["run_id"] for row in local_runs(tmp_path, True, errors)] == ["synthetic-valid"]
    assert len(errors) == 2


@pytest.fixture
def ui_result(references, predictions, config):
    val, test = references
    return evaluate(test, predictions(test), fit_artifact(val, predictions(val), config))


@pytest.mark.parametrize(
    "issue,page",
    [
        ("missing_ci", "Overview"),
        ("bad_calibration", "Calibration & Uncertainty"),
        ("false_string", "Overview"),
        ("nan", "Overview"),
        ("ragged_matrix", "Model Evaluation"),
        ("null_risk", "Calibration & Uncertainty"),
        ("missing_pr", "Model Evaluation"),
        ("bad_provenance", "Reports"),
    ],
)
def test_invalid_nested_export_is_an_error_not_an_exception(
    ui_result, tmp_path, monkeypatch, issue, page
):
    monkeypatch.chdir(tmp_path)
    if issue == "missing_ci":
        ui_result.pop("confidence_intervals")
    elif issue == "bad_calibration":
        ui_result["calibration"] = {}
    elif issue == "false_string":
        ui_result["synthetic"] = "false"
    elif issue == "nan":
        ui_result["coverage"] = float("nan")
    elif issue == "null_risk":
        ui_result["risk_coverage"] = None
    elif issue == "missing_pr":
        ui_result["curves"].pop("precision_recall")
    elif issue == "bad_provenance":
        ui_result["provenance"] = []
    else:
        ui_result["multiclass"]["confusion_matrix"] = [[1]]
    path = tmp_path / "metrics.json"
    path.write_text(json.dumps(ui_result), encoding="utf-8")
    app = AppTest.from_file(str(ROOT / "dashboard/app.py")).run(timeout=60)
    app.sidebar.selectbox[0].set_value("Démonstration synthétique").run(timeout=60)
    app.sidebar.radio[0].set_value(page).run(timeout=60)
    next(x for x in app.sidebar.text_input if x.label == "Export metrics.json local").set_value(
        str(path)
    ).run(timeout=60)
    assert not app.exception and any("Export invalide" in x.value for x in app.error)


def test_malformed_default_split_does_not_bypass_validation(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    path = tmp_path / "data/splits/broken/split_manifest.json"
    write_json(path, {"not_valid": 1})
    app = AppTest.from_file(str(ROOT / "dashboard/app.py")).run(timeout=60)
    app.sidebar.radio[0].set_value("Data Split").run(timeout=60)
    assert not app.exception and any("Découpage invalide" in x.value for x in app.error)


@pytest.fixture
def review_app(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    image = tmp_path / "synthetic.png"
    Image.new("RGB", (20, 20), "blue").save(image)
    frame = pl.DataFrame(
        [
            {
                "image_id": f"SYNTHETIC-{i}",
                "image_path": image.name,
                "image_hash": sha256(image),
                "license": "Generated synthetic fixture only",
                "usage_status": "reviewed",
                "dataset": "synthetic",
                "original_label": "not-medical",
                "patient_id": None,
                "lesion_id": None,
            }
            for i in range(52)
        ]
    )
    catalogue = tmp_path / "catalogue.parquet"
    frame.write_parquet(catalogue)
    pairs = [
        {
            "pair_id": f"fixture-{i}",
            "left": f"SYNTHETIC-{i}",
            "right": f"SYNTHETIC-{i + 1}",
            "level": "A" if i == 0 else "C",
            "review_bundle": "fixture",
            "queue_position": i + 1,
        }
        for i in range(51)
    ]
    queue, ledger = tmp_path / "queue.json", tmp_path / "ledger.sqlite3"
    write_json(queue, pairs)
    source = f"from pathlib import Path\nfrom dermascan.dashboard_review import review_panel\nreview_panel(Path({str(queue)!r}),Path({str(catalogue)!r}),Path({str(tmp_path)!r}),Path({str(ledger)!r}))\n"
    return AppTest.from_string(source).run(timeout=60), ledger, queue, catalogue, image


def test_review_pagination_empty_filter_and_fresh_persistence(review_app):
    app, ledger, queue, catalogue, _ = review_app
    app.number_input[0].set_value(2).run(timeout=60)
    next(x for x in app.multiselect if x.label == "Niveaux de priorité").set_value(["A"]).run(
        timeout=60
    )
    assert not app.exception and app.number_input[0].value == 1
    next(x for x in app.button if x.label == "Enregistrer la revue déclarée").click().run(
        timeout=60
    )
    assert app.error  # Blank names/reasons never silently create a review.
    app.text_input(key="reviewer_name").set_value("SYNTHETIC RECETTE A")
    app.text_area(key="review_reason").set_value("Synthetic UI test, never a real human opinion")
    next(x for x in app.button if x.label == "Enregistrer la revue déclarée").click().run(
        timeout=60
    )
    protocol = "similarity-v1:" + sha256(queue) + ":" + sha256(catalogue)
    assert len(ReviewStore(ledger, protocol).records()) == 1
    assert not app.exception and app.success
    next(x for x in app.multiselect if x.label == "Niveaux de priorité").set_value([]).run(
        timeout=60
    )
    assert not app.exception and len(app.get("download_button")) == 1
    app.run(timeout=60)
    assert len(ReviewStore(ledger, protocol).records()) == 1  # Reload is not a second vote.
    app.text_input(key="reviewer_name").set_value("SYNTHETIC RECETTE A").run(timeout=60)
    next(x for x in app.multiselect if x.label == "Niveaux de priorité").set_value(["A"]).run(
        timeout=60
    )
    next(
        x for x in app.checkbox if x.label == "Paires que je n’ai pas encore examinées"
    ).check().run(timeout=60)
    assert not app.exception and any("Aucune paire" in x.value for x in app.info)
    assert len(app.get("download_button")) == 1
    assert len(ReviewStore(ledger, protocol).records()) == 1


def test_missing_or_changed_review_image_keeps_controls_available(review_app):
    app, _, _, _, image = review_app
    Image.new("RGB", (20, 20), "white").save(image)
    app.run(timeout=60)
    assert not app.exception and any("Image indisponible ou modifiée" in x.value for x in app.error)
    assert len(app.get("download_button")) == 1 and app.text_input(key="reviewer_name")
    image.unlink()
    app.run(timeout=60)
    assert not app.exception and app.error


@pytest.mark.skipif(
    os.name != "nt" or not shutil.which("powershell.exe"), reason="Windows launcher"
)
@pytest.mark.parametrize(
    "name,script",
    [
        ("INSTALLER", "setup"),
        ("LANCER_DASHBOARD", "launch-dashboard"),
        ("VERIFIER_DONNEES", "verify-data"),
        ("EXECUTER_TESTS", "run-tests"),
    ],
)
def test_cmd_launcher_returns_the_actual_child_failure(tmp_path, name, script):
    target = tmp_path / (name + ".cmd")
    shutil.copyfile(ROOT / target.name, target)
    (tmp_path / "scripts").mkdir()
    (tmp_path / "scripts" / (script + ".ps1")).write_text("exit 7\n", encoding="ascii")
    result = subprocess.run(
        [os.environ["COMSPEC"], "/c", str(target)],
        capture_output=True,
        env={**os.environ, "DERMASCAN_NONINTERACTIVE": "1"},
        timeout=30,
    )
    assert result.returncode == 7, result.stdout + result.stderr
