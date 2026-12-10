"""Scientific guard regressions from the independent audit; fixtures only."""

import json

import numpy as np
import polars as pl
import pytest
from PIL import Image
from typer.testing import CliRunner

from dermascan.cli import app
from dermascan.data_package import build_package, verify_package, verify_package_source
from dermascan.evaluation import evaluate, fit_artifact
from dermascan.freeze_protocol import freeze_candidate
from dermascan.io import sha256, write_json
from dermascan.p3_export import export_predictions
from dermascan.prediction_provenance import export_binding, verify_prediction_provenance


@pytest.mark.parametrize("command", ["fit", "evaluate", "compare"])
def test_official_cli_refuses_unregistered_moved_references(
    command, catalogue, predictions, config, tmp_path
):
    reference = tmp_path / "moved.parquet"
    catalogue.write_parquet(reference)
    probabilities = tmp_path / "pred.parquet"
    predictions(catalogue).write_parquet(probabilities)
    settings = tmp_path / "config.json"
    write_json(settings, {**config.model_dump(), "synthetic": False})
    artifact = tmp_path / "artifact.json"
    write_json(artifact, {"config": {"synthetic": False}})
    output = tmp_path / "forbidden"
    args = {
        "fit": [reference, probabilities, settings, output],
        "evaluate": [reference, probabilities, artifact, output],
        "compare": [reference, probabilities, probabilities, settings, output],
    }[command]
    result = CliRunner().invoke(app, [command, *map(str, args)])
    assert result.exit_code != 0 and not output.exists()
    assert "evaluate-model" in result.output or "Official compare requires" in result.output


def test_external_without_identity_is_explicitly_descriptive(references, predictions, config):
    validation, truth = references
    external = truth.with_columns(
        pl.lit("external").alias("split"),
        pl.lit(None, dtype=pl.String).alias("patient_id"),
        pl.lit(None, dtype=pl.String).alias("lesion_id"),
    )
    artifact = fit_artifact(validation, predictions(validation), config)
    with pytest.raises(ValueError, match="identities required"):
        evaluate(external, predictions(external), artifact)
    descriptive = config.model_copy(update={"external_identity_policy": "image_descriptive"})
    artifact = fit_artifact(validation, predictions(validation), descriptive)
    report = evaluate(external, predictions(external), artifact)
    assert report["provenance"]["independent_groups"] is None
    assert report["provenance"]["statistical_unit"] == "image_descriptive_only"
    assert report["confidence_intervals"]["status"].startswith("not_estimable")
    assert report["metrics"]["n"] == len(truth)
    with pytest.raises(ValueError, match="identities required"):
        evaluate(
            external.with_columns(pl.lit("test").alias("split")), predictions(external), artifact
        )


def test_image_integrity_is_checked_before_predictor(tmp_path):
    path = tmp_path / "image.png"
    Image.new("RGB", (8, 8), "black").save(path)
    reference = pl.DataFrame(
        {"image_id": ["fixture"], "image_path": [path.name], "image_hash": [sha256(path)]}
    )
    Image.new("RGB", (8, 8), "white").save(path)
    calls = []
    with pytest.raises(ValueError, match="SHA-256"):
        export_predictions(
            reference,
            tmp_path,
            lambda images: calls.append(images) or np.ones((1, 2)) / 2,
            ["a", "b"],
            tmp_path / "output.parquet",
        )
    assert not calls and not (tmp_path / "output.parquet").exists()


def test_approved_cli_flow_and_moved_compare_reference(
    protocol_fixture, config, predictions, tmp_path
):
    candidate, protocol, approvals, release = protocol_fixture
    runner = CliRunner()

    def invoke(args):
        result = runner.invoke(app, list(map(str, args)))
        assert result.exit_code == 0, result.output + str(result.exception)

    invoke(
        [
            "data",
            "prepare-freeze",
            candidate,
            tmp_path / "pairs.json",
            tmp_path / "decisions.json",
            tmp_path / "second-review-bundle",
        ]
    )
    invoke(["data", "freeze-test", protocol, *approvals, protocol.parent / "P3.json", release])
    package = tmp_path / "package"
    invoke(["data", "p3-package", release, package])
    calibration = pl.read_parquet(package / "calibration.parquet")
    test = pl.read_parquet(release / "test.parquet")
    calibration_path = tmp_path / "calibration-pred.parquet"
    left = tmp_path / "left.parquet"
    right = tmp_path / "right.parquet"
    predictions(calibration).write_parquet(calibration_path)
    predictions(test).write_parquet(left)
    predictions(test, perfect=False).write_parquet(right)
    weights = tmp_path / "fixture-weights"
    weights.write_bytes(b"synthetic-only fixture")
    base_info = {
        "model_version": config.model_version,
        "dataset_version": config.dataset_version,
        "weights_sha256": sha256(weights),
        "preprocessing": {"scope": "synthetic-only fixture"},
        "classes": config.classes,
        "package_manifest_sha256": sha256(package / "package_manifest.json"),
    }
    for path, partition, version in [
        (calibration_path, "calibration", config.model_version),
        (left, "test_inputs", config.model_version),
        (right, "test_inputs", "SYNTHETIC-RIGHT"),
    ]:
        info = {**base_info, "model_version": version}
        write_json(
            path.with_suffix(".provenance.json"),
            {
                **export_binding(package, partition, config.classes, info, weights),
                "prediction_sha256": sha256(path),
            },
        )
    config_path = tmp_path / "config.json"
    write_json(config_path, config.model_dump())
    invoke(
        [
            "evaluate-model",
            release,
            package,
            calibration_path,
            left,
            config_path,
            tmp_path / "technical-evaluation",
        ]
    )
    invoke(
        [
            "data",
            "verify-local",
            candidate / "train.parquet",
            tmp_path,
            release,
            package,
            tmp_path / "verification.json",
        ]
    )
    # Exercise the official comparison gates on synthetic records only; no real cohort.
    write_json(config_path, {**config.model_dump(), "synthetic": False})
    common = [
        left,
        right,
        config_path,
        tmp_path / "fixture-comparison.json",
        "--release",
        release,
        "--package",
        package,
        "--left-model",
        config.model_version,
        "--right-model",
        "SYNTHETIC-RIGHT",
    ]
    moved = tmp_path / "moved-test.parquet"
    moved.write_bytes((release / "test.parquet").read_bytes())
    result = runner.invoke(app, list(map(str, ["compare", moved, *common])))
    assert result.exit_code != 0 and all(
        word in result.output for word in ["reference", "registered", "frozen"]
    ), result.output
    invoke(["compare", release / "test.parquet", *common])


def test_trained_smoke_chain_stays_synthetic_and_tracks_locally(tmp_path):
    output = tmp_path / "smoke"
    result = CliRunner().invoke(
        app, ["smoke-train", str(output), "--tracking", str(tmp_path / "mlruns")]
    )
    assert result.exit_code == 0, result.output + str(result.exception)
    evidence = json.loads((output / "smoke_execution.json").read_text())
    assert evidence["real_test_accessed"] is False and evidence["real_medical_images_read"] == 0
    assert evidence["model_version"] == "P2_SMOKE_TEST_BASELINE" and not evidence["official_M0"]
    metrics = json.loads((output / "evaluation/metrics.json").read_text())
    assert metrics["synthetic"] and (output / "evaluation/evaluation.html").exists()
    assert evidence["mlflow_run_id"]


def test_p3_approval_and_prediction_lineage_are_required(protocol_fixture, tmp_path):
    candidate, protocol, approvals, release = protocol_fixture
    with pytest.raises(ValueError, match="P3 approval"):
        freeze_candidate(protocol, *approvals, release)
    freeze_candidate(protocol, *approvals, release, p3_approval=protocol.parent / "P3.json")
    package = tmp_path / "package"
    build_package(release, package)
    weights = tmp_path / "weights.fixture"
    weights.write_bytes(b"synthetic model")
    info = {
        "model_version": "SYNTHETIC-FIXTURE",
        "dataset_version": "fixture-v1",
        "weights_sha256": sha256(weights),
        "preprocessing": {"scope": "synthetic-only"},
        "classes": ["negative", "positive"],
        "package_manifest_sha256": sha256(package / "package_manifest.json"),
    }
    with pytest.raises(ValueError, match="weights SHA"):
        export_binding(
            package, "test_inputs", info["classes"], {**info, "weights_sha256": "0" * 64}, weights
        )
    with pytest.raises(ValueError, match="class order"):
        export_binding(package, "test_inputs", list(reversed(info["classes"])), info, weights)
    prediction = tmp_path / "prediction.parquet"
    prediction.write_bytes(b"fixture probability bytes")
    with pytest.raises(ValueError, match="sidecar"):
        verify_prediction_provenance(
            prediction,
            package,
            "test_inputs",
            info["model_version"],
            info["dataset_version"],
            info["classes"],
        )
    binding = export_binding(package, "test_inputs", info["classes"], info, weights)
    write_json(
        prediction.with_suffix(".provenance.json"),
        {**binding, "prediction_sha256": sha256(prediction)},
    )
    assert (
        verify_prediction_provenance(
            prediction,
            package,
            "test_inputs",
            info["model_version"],
            info["dataset_version"],
            info["classes"],
        )
        == info
    )
    with pytest.raises(ValueError, match="model version"):
        verify_prediction_provenance(
            prediction,
            package,
            "test_inputs",
            "different",
            info["dataset_version"],
            info["classes"],
        )
    prediction.write_bytes(b"modified")
    with pytest.raises(ValueError, match="Predictions changed"):
        verify_prediction_provenance(
            prediction,
            package,
            "test_inputs",
            info["model_version"],
            info["dataset_version"],
            info["classes"],
        )
    # Even a locally rehashed reserve cannot become an approved source reference.
    calibration = pl.read_parquet(package / "calibration.parquet").with_columns(
        pl.lit("tampered").alias("source_note")
    )
    calibration.write_parquet(package / "calibration.parquet")
    manifest = json.loads((package / "package_manifest.json").read_text())
    manifest["files"]["calibration.parquet"] = sha256(package / "calibration.parquet")
    write_json(package / "package_manifest.json", manifest)
    verify_package(package)
    with pytest.raises(ValueError, match="not registered"):
        verify_package_source(package, release)
