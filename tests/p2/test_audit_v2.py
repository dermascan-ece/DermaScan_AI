"""Second audit: adversarial statistics and official file-backed API regressions."""

import json

import numpy as np
import polars as pl
import pytest

from dermascan.calibration import (
    apply_temperature,
    binary_risk_coverage,
    fit_temperature,
    risk_coverage,
    select_binary_rejection,
    select_rejection,
)
from dermascan.data_package import build_package, verify_package_source
from dermascan.evaluation import compare, evaluate, fit_artifact
from dermascan.evaluation_guard import OfficialContext
from dermascan.freeze_protocol import freeze_candidate
from dermascan.io import fingerprint, sha256, write_json
from dermascan.metrics import (
    binary_group_counts,
    binary_metrics,
    calibration_metrics,
    exact_binomial_interval,
    group_bootstrap,
    multiclass_metrics,
    select_threshold,
)
from dermascan.model_pipeline import evaluate_model
from dermascan.prediction_provenance import export_binding


def test_perfect_multiclass_does_not_imply_binary_reliability(references, config):
    validation, test = references
    classes = ["negative", "negative2", "positive", "other"]
    config = config.model_copy(
        update={
            "classes": classes,
            "positive_labels": ["positive", "other"],
            "max_validation_risk": 0.0,
        }
    )
    # Validation contains every class; its operating point is 0.6.
    validation = validation.with_columns(
        pl.Series("standardized_label", [classes[i % 4] for i in range(len(validation))])
    )
    patterns = {
        "negative": [0.4, 0.4, 0.1, 0.1],
        "negative2": [0.3, 0.5, 0.1, 0.1],
        "positive": [0.4, 0, 0.5, 0.1],
        "other": [0.4, 0, 0.1, 0.5],
    }
    vp = np.array([patterns[x] for x in validation["standardized_label"]])
    test = test.with_columns(pl.Series("standardized_label", ["negative", "positive"] * 20))
    tp = np.array([[0.4, 0, 0.3, 0.3], [0.1, 0.1, 0.7, 0.1]] * 20)

    def pred(frame, p):
        return pl.DataFrame(
            {"image_id": frame["image_id"], **{f"prob_{c}": p[:, i] for i, c in enumerate(classes)}}
        )

    artifact = fit_artifact(validation, pred(validation, vp), config)
    assert artifact["rejection"]["cutoff"] == 0.4
    assert artifact["specificity_operating_point"]["threshold"] == 0.6
    result = evaluate(test, pred(test, tp), artifact)
    assert result["multiclass"]["accuracy"] == 1
    assert result["metrics"]["accuracy"] == 0.5 and result["metrics"]["specificity"] == 0
    assert result["coverage"] == 1 and result["accepted_categorical_risk"] == 0
    assert result["selective"]["binary_risk"] == 0.5
    assert result["selective"]["accepted_specificity"] == 0
    assert result["selective"]["accepted_sensitivity"] == 1
    assert result["selective"]["coverage_by_category"]["other"] is None
    assert risk_coverage(np.array([0, 2]), tp[:2])[-1]["risk"] == 0
    assert binary_risk_coverage(np.array([0, 1]), tp[:2, 2:].sum(axis=1), 0.6)[-1]["risk"] == 0.5


def test_binary_rejection_is_selected_on_binary_errors_not_argmax():
    y = np.array([0, 1])
    scores = np.array([0.6, 0.8])
    chosen = select_binary_rejection(y, scores, 0.6, 0)
    assert chosen["coverage"] == 0.5 and chosen["risk"] == 0
    assert chosen["decision_threshold"] == 0.6
    # Ties are indivisible and no accepted observations is not risk zero.
    rejected = select_binary_rejection(y, np.array([0.7, 0.7]), 0.6, 0)
    assert rejected["coverage"] == 0 and rejected["risk"] is None


def test_binary_objective_in_pipeline(references, predictions, config):
    val, test = references
    config = config.model_copy(update={"rejection_objective": "binary"})
    artifact = fit_artifact(val, predictions(val), config)
    result = evaluate(test, predictions(test), artifact)
    assert result["selective"]["objective"] == "binary"
    assert result["selective"]["binary_risk"] == 0
    assert result["subgroup_metrics"]["dataset"]["ham"]["selective"]["coverage"] == 1


def test_eight_independent_successes_are_not_a_certainty():
    y = np.ones(8, dtype=int)
    bootstrap = group_bootstrap(
        np.arange(8), lambda i: binary_metrics(y[i], np.ones(len(i)), 0.5), 30
    )
    interval = bootstrap["sensitivity"]
    assert interval["lower"] is None and interval["upper"] is None
    assert interval["bootstrap_percentiles_diagnostic_only"] == [1, 1]
    assert interval["degenerate"] and interval["small_group_count_warning"]
    exact = exact_binomial_interval(
        8,
        8,
        independence_justification="Synthetic independent Bernoulli observations by construction",
    )
    assert exact["lower"] == pytest.approx(0.6305833524) and exact["upper"] == 1
    assert binary_group_counts(y, np.arange(8))["positive_groups"] == 8
    # Eight images from ONE cluster do not become eight independent trials.
    clustered = group_bootstrap(
        np.array(["same"] * 8), lambda i: binary_metrics(y[i], np.ones(len(i)), 0.5), 30
    )
    assert clustered["sensitivity"]["status"] == "insufficient_valid_replicates"
    with pytest.raises(ValueError, match="justification"):
        exact_binomial_interval(8, 8, independence_justification="")


def test_empty_arrays_have_defined_protocol_behaviour():
    y, p = np.array([], dtype=int), np.empty((0, 3))
    assert risk_coverage(y, p) == []
    assert binary_risk_coverage(y, np.array([]), 0.5) == []
    assert multiclass_metrics(y, p, ["a", "b", "c"])["weighted_f1"] is None
    assert calibration_metrics(y, p)["ece"] is None
    assert binary_metrics(y, np.array([]), 0.5)["accuracy"] is None
    assert (
        exact_binomial_interval(0, 0, independence_justification="fixture")["status"]
        == "no_observations"
    )
    for operation in [
        lambda: fit_temperature(y, p),
        lambda: select_rejection(y, p),
        lambda: select_binary_rejection(y, np.array([]), 0.5),
        lambda: select_threshold(y, np.array([])),
        lambda: group_bootstrap(np.array([]), lambda i: {}, 30),
    ]:
        with pytest.raises(ValueError):
            operation()


@pytest.mark.parametrize(
    "bad", [np.array([[np.nan, 0]]), np.array([[1.1, -0.1]]), np.array([[0.2, 0.2]]), np.ones(2)]
)
def test_direct_numeric_apis_reject_invalid_probabilities(bad):
    for operation in [
        lambda: risk_coverage(np.array([0]), bad),
        lambda: multiclass_metrics(np.array([0]), bad, ["a", "b"]),
        lambda: calibration_metrics(np.array([0]), bad),
        lambda: apply_temperature(bad, 1),
        lambda: fit_temperature(np.array([0]), bad),
    ]:
        with pytest.raises(ValueError):
            operation()


@pytest.mark.parametrize("groups", [[None, "b"], [float("nan"), "b"], ["", "b"]])
def test_missing_groups_never_become_independent_subjects(groups):
    with pytest.raises(ValueError):
        group_bootstrap(np.array(groups, dtype=object), lambda i: {"accuracy": 1}, 30)


def test_missing_annotations_absent_classes_and_invalid_binary():
    for y in [np.array([np.nan]), np.array([-1]), np.array([0.5]), np.array([None], dtype=object)]:
        with pytest.raises(ValueError):
            risk_coverage(y, np.array([[0.5, 0.5]]))
    with pytest.raises(ValueError):
        binary_metrics(np.array([2]), np.array([0.8]), 0.5)
    with pytest.raises(ValueError):
        calibration_metrics(np.array([0]), np.array([[0.5, 0.5]]), bins=0)
    result = multiclass_metrics(np.array([0]), np.array([[0.8, 0.2]]), ["a", "absent"])
    assert result["per_class"]["absent"]["recall"] is None


def test_direct_python_real_calls_require_official_context(references, predictions, config):
    validation, test = references
    real = config.model_copy(update={"synthetic": False})
    with pytest.raises(ValueError, match="OfficialContext"):
        fit_artifact(validation, predictions(validation), real)
    artifact = fit_artifact(validation, predictions(validation), config)
    truth = test.with_columns(pl.lit("clinical").alias("image_type"))
    with pytest.raises(ValueError, match="OfficialContext"):
        evaluate(truth, predictions(test), artifact)
    with pytest.raises(ValueError, match="OfficialContext"):
        compare(
            truth, predictions(test), predictions(test), config.classes, config.positive_labels, 30
        )


@pytest.fixture
def official_files(protocol_fixture, config, predictions, tmp_path):
    _, protocol, approvals, release = protocol_fixture
    freeze_candidate(protocol, *approvals, release, p3_approval=protocol.parent / "P3.json")
    package = tmp_path / "package"
    build_package(release, package)
    weights = tmp_path / "weights"
    weights.write_bytes(b"synthetic fixture only")
    info = {
        "model_version": config.model_version,
        "dataset_version": config.dataset_version,
        "weights_sha256": sha256(weights),
        "preprocessing": {"scope": "synthetic-only fixture"},
        "classes": config.classes,
        "package_manifest_sha256": sha256(package / "package_manifest.json"),
    }
    paths = []
    for partition, reference in [
        ("calibration", package / "calibration.parquet"),
        ("test_inputs", release / "test.parquet"),
    ]:
        path = tmp_path / f"{partition}-pred.parquet"
        predictions(pl.read_parquet(reference)).write_parquet(path)
        write_json(
            path.with_suffix(".provenance.json"),
            {
                **export_binding(package, partition, config.classes, info, weights),
                "prediction_sha256": sha256(path),
            },
        )
        paths.append(path)
    cfg = tmp_path / "config.json"
    write_json(cfg, config.model_dump())
    return release, package, paths, cfg, weights, info


@pytest.mark.parametrize(
    "case",
    [
        "missing_manifest",
        "changed_manifest",
        "train_changed",
        "validation_changed",
        "tuning_changed",
        "calibration_changed",
        "test_changed",
        "mapping_changed",
        "incomplete_predictions",
        "other_model_calibration",
        "other_weights_calibration",
        "other_preprocessing_calibration",
        "quarantined_calibration",
    ],
)
def test_official_negative_integrity_matrix(official_files, tmp_path, case):
    release, package, paths, config, weights, info = official_files
    if case == "missing_manifest":
        (release / "split_manifest.json").unlink()
    elif case == "changed_manifest":
        source = release / "split_manifest.json"
        source.write_text(source.read_text() + " ")
    elif case in {
        "train_changed",
        "validation_changed",
        "tuning_changed",
        "calibration_changed",
        "test_changed",
    }:
        part = {
            "train_changed": "train",
            "validation_changed": "validation",
            "tuning_changed": "validation_tuning",
            "calibration_changed": "calibration",
            "test_changed": "test_inputs",
        }[case]
        path = package / f"{part}.parquet"
        path.write_bytes(path.read_bytes() + b"tampered")
    elif case == "mapping_changed":
        path = package / "class_mapping.json"
        path.write_text("{}")
    elif case == "incomplete_predictions":
        pl.read_parquet(paths[1]).head(1).write_parquet(paths[1])
        sidecar = paths[1].with_suffix(".provenance.json")
        write_json(
            sidecar, {**json.loads(sidecar.read_text()), "prediction_sha256": sha256(paths[1])}
        )
    elif case == "quarantined_calibration":
        path = package / "calibration.parquet"
        pl.read_parquet(path).with_columns(
            pl.lit("quarantine").alias("usage_status")
        ).write_parquet(path)
        manifest = package / "package_manifest.json"
        content = json.loads(manifest.read_text())
        content["files"][path.name] = sha256(path)
        write_json(manifest, content)
    else:
        sidecar = paths[0].with_suffix(".provenance.json")
        record = json.loads(sidecar.read_text())
        key, value = {
            "other_model_calibration": ("model_version", "OTHER"),
            "other_weights_calibration": ("weights_sha256", "0" * 64),
            "other_preprocessing_calibration": ("preprocessing", {"scope": "different"}),
        }[case]
        record["model_info"][key] = value
        write_json(sidecar, record)
    output = tmp_path / "must-not-exist"
    with pytest.raises((ValueError, FileNotFoundError, KeyError)):
        evaluate_model(release, package, *paths, config, output)
    assert not output.exists()


def test_direct_context_rechecks_files_and_artifact_binding(official_files):
    release, package, paths, cfg, _, _ = official_files
    from dermascan.evaluation import EvaluationConfig

    config = EvaluationConfig.model_validate_json(cfg.read_text())
    val = pl.read_parquet(package / "calibration.parquet")
    test = pl.read_parquet(release / "test.parquet")
    artifact = fit_artifact(
        val, pl.read_parquet(paths[0]), config, context=OfficialContext(release, package, paths[0])
    )
    context = OfficialContext(release, package, paths[1])
    assert evaluate(test, pl.read_parquet(paths[1]), artifact, context=context)["metrics"][
        "n"
    ] == len(test)
    with pytest.raises(ValueError, match="registered"):
        evaluate(test.head(1), pl.read_parquet(paths[1]).head(1), artifact, context=context)
    artifact["release_binding"]["model_info"]["weights_sha256"] = "0" * 64
    artifact["artifact_hash"] = fingerprint(
        {k: v for k, v in artifact.items() if k != "artifact_hash"}
    )
    with pytest.raises(ValueError, match="another release"):
        evaluate(test, pl.read_parquet(paths[1]), artifact, context=context)
    assert verify_package_source(package, release)["training_allowed"]


@pytest.mark.parametrize(
    "config", [{"external_identity_policy": "image_descriptive"}], indirect=True
)
def test_real_external_context_without_invented_patients(
    official_files, references, predictions, config, tmp_path
):
    from datetime import datetime

    from dermascan.compat import UTC
    from dermascan.evaluation_guard import ExternalContext

    release, package, paths, _, weights, info = official_files
    # Deliberately disjoint IDs/hashes/identities from calibration; no real images.
    ext = references[1].with_columns(
        (pl.lit("external-") + pl.col("image_id")).alias("image_id"),
        pl.lit(None, dtype=pl.String).alias("patient_id"),
        pl.lit(None, dtype=pl.String).alias("lesion_id"),
        pl.lit("external").alias("split"),
        pl.lit(None, dtype=pl.String).alias("image_hash"),
    )
    path = tmp_path / "external.parquet"
    ext.write_parquet(path)
    manifest = tmp_path / "cohort.json"
    write_json(
        manifest,
        {
            "cohort_version": "SYNTHETIC-only",
            "reference_file": path.name,
            "reference_sha256": sha256(path),
            "source_url": "https://example.invalid/synthetic",
            "license_review": "synthetic fixture only",
            "overlap_assessment": "Disjoint synthetic inputs",
            "pretraining_assessment": "No pretrained model",
            "independence_status": "unknown",
        },
    )
    approvals = []
    for role in ["P2-A", "P2-B"]:
        approval = tmp_path / (role + "-external.json")
        write_json(
            approval,
            {
                "role": role,
                "reviewer": "SYNTHETIC fixture " + role,
                "protocol_sha256": sha256(manifest),
                "approved": True,
                "reviewed_at": datetime.now(UTC).isoformat(),
                "notes": "Fixture only, not a human review",
            },
        )
        approvals.append(approval)
    prediction = tmp_path / "external-pred.parquet"
    predictions(ext).write_parquet(prediction)
    context = ExternalContext(release, package, prediction, manifest, tuple(approvals))
    write_json(
        prediction.with_suffix(".provenance.json"),
        {**context.export_binding(info, weights), "prediction_sha256": sha256(prediction)},
    )
    cfg = config.model_copy(update={"external_identity_policy": "image_descriptive"})
    val = pl.read_parquet(package / "calibration.parquet")
    artifact = fit_artifact(
        val, pl.read_parquet(paths[0]), cfg, context=OfficialContext(release, package, paths[0])
    )
    result = evaluate(ext, predictions(ext), artifact, context=context)
    assert result["provenance"]["statistical_unit"] == "image_descriptive_only"
    assert result["provenance"]["independent_groups"] is None
    assert result["confidence_intervals"]["status"].startswith("not_estimable")
    assert result["provenance"]["external_cohort"]["independence_status"] == "unknown"
    altered = {**artifact, "config": {**artifact["config"], "target_specificity": 0.8}}
    altered["artifact_hash"] = fingerprint(
        {k: v for k, v in altered.items() if k != "artifact_hash"}
    )
    with pytest.raises(ValueError, match="statistical parameters"):
        evaluate(ext, predictions(ext), altered, context=context)
    with pytest.raises(ValueError, match="never fit"):
        fit_artifact(val, pl.read_parquet(paths[0]), cfg, context=context)
    content = json.loads(approvals[0].read_text())
    content["approved"] = False
    write_json(approvals[0], content)
    with pytest.raises(ValueError, match="approvals"):
        evaluate(ext, predictions(ext), artifact, context=context)


@pytest.mark.parametrize("name", ["class_mapping.json", "train_class_weights.json"])
def test_rehashed_mapping_and_weights_are_checked_against_source(official_files, name):
    release, package, _, _, _, _ = official_files
    path = package / name
    content = json.loads(path.read_text())
    if name == "class_mapping.json":
        content["class_to_index"]["negative"] = 1
    else:
        content["class_weights"]["negative"] = 100
    write_json(path, content)
    manifest = package / "package_manifest.json"
    value = json.loads(manifest.read_text())
    value["files"][name] = sha256(path)
    write_json(manifest, value)
    with pytest.raises(ValueError, match="inconsistent"):
        verify_package_source(package, release)


@pytest.mark.parametrize(
    "field,value",
    [
        ("target_specificity", 0.8),
        ("target_sensitivity", 0.8),
        ("max_validation_risk", 0.2),
        ("rejection_objective", "binary"),
        ("temperature_scaling", True),
        ("bootstrap_repeats", 31),
        ("seed", 41),
        ("min_subgroup_size", 3),
        ("min_subgroup_groups", 3),
        ("external_identity_policy", "image_descriptive"),
    ],
)
def test_official_entry_points_refuse_unapproved_statistics(
    official_files, config, tmp_path, field, value
):
    release, package, paths, config_path, _, _ = official_files
    val = pl.read_parquet(package / "calibration.parquet")
    test = pl.read_parquet(release / "test.parquet")
    changed = config.model_copy(update={field: value})
    with pytest.raises(ValueError, match="statistical parameters"):
        fit_artifact(
            val,
            pl.read_parquet(paths[0]),
            changed,
            context=OfficialContext(release, package, paths[0]),
        )
    artifact = fit_artifact(
        val, pl.read_parquet(paths[0]), config, context=OfficialContext(release, package, paths[0])
    )
    artifact["config"] = changed.model_dump()
    artifact["artifact_hash"] = fingerprint(
        {k: v for k, v in artifact.items() if k != "artifact_hash"}
    )
    with pytest.raises(ValueError, match="statistical parameters"):
        evaluate(
            test,
            pl.read_parquet(paths[1]),
            artifact,
            context=OfficialContext(release, package, paths[1]),
        )
    write_json(config_path, changed.model_dump())
    with pytest.raises(ValueError, match="statistical parameters"):
        evaluate_model(release, package, *paths, config_path, tmp_path / "not-created")
    assert not (tmp_path / "not-created").exists()


def test_official_comparison_bootstrap_cannot_override_signed_config(official_files, config):
    release, package, paths, _, _, _ = official_files
    truth = pl.read_parquet(release / "test.parquet")
    pred = pl.read_parquet(paths[1])
    context = OfficialContext(release, package, paths[1])
    with pytest.raises(ValueError, match="Comparison bootstrap"):
        compare(
            truth,
            pred,
            pred,
            config.classes,
            config.positive_labels,
            31,
            config.seed,
            contexts=(context, context),
            configs=(config.model_dump(), config.model_dump()),
        )
