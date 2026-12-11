"""Final targeted audit: signed statistics, complete pair inventory and roundoff."""

import json
from pathlib import Path

import numpy as np
import polars as pl
import pytest

from dermascan.calibration import apply_temperature
from dermascan.evaluation import align, compare, evaluate, fit_artifact
from dermascan.freeze_protocol import freeze_candidate, prepare_freeze
from dermascan.io import sha256, write_json
from dermascan.metrics import binary_metrics
from dermascan.statistical_inputs import positive_probability, probabilities_array


def test_reported_three_class_roundoff_is_valid_through_full_pipeline(references, config):
    p = np.array([[0.0, 0.5000002, 0.5000002]])
    expected = np.array([[0.0, 0.5, 0.5]])
    np.testing.assert_array_equal(probabilities_array(p), expected)
    np.testing.assert_array_equal(apply_temperature(p, 1.0), expected)
    assert binary_metrics(np.array([1]), positive_probability(p, [1, 2]), 0.5)["accuracy"] == 1
    classes = ["negative", "positive", "other"]
    cfg = config.model_copy(update={"classes": classes, "positive_labels": classes[1:]})
    val, test = [
        frame.with_columns(
            pl.Series("standardized_label", [classes[i % 3] for i in range(len(frame))])
        )
        for frame in references
    ]

    def predictions(frame):
        rows = np.array(
            [
                [0.8, 0.1, 0.1] if label == "negative" else p[0]
                for label in frame["standardized_label"]
            ]
        )
        return pl.DataFrame(
            {
                "image_id": frame["image_id"],
                **{f"prob_{c}": rows[:, i] for i, c in enumerate(classes)},
            }
        )

    _, aligned = align(val, predictions(val), classes)
    assert np.all(aligned.sum(axis=1) <= 1)
    artifact = fit_artifact(val, predictions(val), cfg)
    assert evaluate(test, predictions(test), artifact)["metrics"]["n"] == len(test)
    assert compare(test, predictions(test), predictions(test), classes, classes[1:], 30)


@pytest.mark.parametrize(
    "row",
    [
        [0.0, 0.500002, 0.500002],
        [-1e-12, 0.5, 0.500000000001],
        [0.0, 1.000000000001, 0.0],
        [float("nan"), 0.5, 0.5],
    ],
)
def test_true_invalid_probabilities_are_never_repaired(row):
    with pytest.raises(ValueError):
        positive_probability(np.array([row]), [1, 2])


@pytest.mark.parametrize("problem", ["missing", "bootstrap_method", "confidence_level"])
def test_freeze_requires_explicit_supported_scientific_plan(protocol_fixture, problem):
    _, protocol, approvals, output = protocol_fixture
    content = json.loads(protocol.read_text())
    if problem == "missing":
        content.pop("statistical_parameters")
    elif problem == "bootstrap_method":
        content["statistical_parameters"]["bootstrap_method"] = "image_bootstrap"
    else:
        content["statistical_parameters"]["bootstrap_confidence_level"] = 0.9
    write_json(protocol, content)
    for path in [*approvals, protocol.parent / "P3.json"]:
        write_json(path, {**json.loads(path.read_text()), "protocol_sha256": sha256(protocol)})
    with pytest.raises(ValueError, match="statistical"):
        freeze_candidate(protocol, *approvals, output, p3_approval=protocol.parent / "P3.json")
    assert not output.exists()


@pytest.mark.parametrize(
    "problem",
    [
        "truncated",
        "wrong_count",
        "changed_source",
        "missing_inventory",
        "self_reference",
        "duplicate_pair",
    ],
)
def test_prepare_refuses_incomplete_or_unproven_pair_lists(protocol_fixture, tmp_path, problem):
    candidate, protocol, _, _ = protocol_fixture
    content = json.loads(protocol.read_text())
    pairs = Path(content["pairs"])
    upstream = tmp_path / "complete-synthetic-pairs.json"
    rows = [{"left": "ham:1", "right": "ham:2"}]
    write_json(upstream, rows)
    write_json(
        pairs, [] if problem == "truncated" else rows * (2 if problem == "duplicate_pair" else 1)
    )
    inventory = pairs.with_suffix(".sources.json")
    value = json.loads(inventory.read_text())
    value["sources"][0].update(sha256=sha256(upstream), pair_count=1)
    if problem == "wrong_count":
        value["sources"][0]["pair_count"] = 2
    elif problem == "changed_source":
        value["sources"][0]["sha256"] = "0" * 64
    elif problem == "self_reference":
        value["sources"][0]["path"] = pairs.name
    write_json(inventory, value)
    if problem == "missing_inventory":
        inventory.unlink()
    with pytest.raises(ValueError):
        prepare_freeze(candidate, pairs, Path(content["decisions"]), tmp_path / "new-bundle")
    assert not (tmp_path / "new-bundle").exists()


def test_source_inventory_is_rechecked_after_signing(protocol_fixture):
    _, protocol, approvals, output = protocol_fixture
    content = json.loads(protocol.read_text())
    inventory = Path(content["pair_provenance"]["inventory_path"])
    value = json.loads(inventory.read_text())
    value["coverage_statement"] += " changed after signing"
    write_json(inventory, value)
    with pytest.raises(ValueError, match="provenance changed"):
        freeze_candidate(protocol, *approvals, output, p3_approval=protocol.parent / "P3.json")
    assert not output.exists()
