import json
from datetime import datetime
from pathlib import Path

import networkx as nx
import numpy as np
import polars as pl
import pytest
from sklearn.metrics import balanced_accuracy_score, f1_score, log_loss
from typer.testing import CliRunner

from dermascan.cli import app
from dermascan.compat import UTC
from dermascan.data_package import build_package, verify_package
from dermascan.evaluation import _identity_keys
from dermascan.freeze_protocol import CRITERIA, freeze_candidate
from dermascan.graph_analysis import analyze_graph, evidence_graph
from dermascan.ingestion import prepare
from dermascan.io import sha256, write_json
from dermascan.metrics import binary_metrics, calibration_metrics
from dermascan.model_pipeline import evaluate_model
from dermascan.review_store import ReviewStore, merge_review_exports
from dermascan.split import approve_split, freeze_split, verify_split
from dermascan.split_closure import compare_closure
from dermascan.verification import verify_local


def test_real_freeze_requires_protocol_then_seal_detects_manifest_tampering(protocol_fixture):
    candidate, protocol, approvals, output = protocol_fixture
    frame = pl.read_parquet(candidate / "train.parquet")
    with pytest.raises(ValueError, match="candidate then"):
        freeze_split(frame, output)
    with pytest.raises(ValueError, match="freeze-test"):
        approve_split(candidate, approvals[0])
    manifest = freeze_candidate(
        protocol, *approvals, output, p3_approval=protocol.parent / "P3.json"
    )
    assert manifest["frozen"] and not verify_split(candidate)["frozen"]
    assert verify_split(output, True)["approved_mapping"]["positive_labels"] == ["positive"]
    with pytest.raises(ValueError, match="immutable"):
        freeze_candidate(protocol, *approvals, output, p3_approval=protocol.parent / "P3.json")
    manifest["approved_mapping"]["endpoint"] = "tampered"
    write_json(output / "split_manifest.json", manifest)
    with pytest.raises(ValueError, match="seal changed"):
        verify_split(output, True)


@pytest.mark.parametrize(
    "failure", ["same_name", "criterion", "protocol_hash", "mapping", "changed_evidence"]
)
def test_freeze_rejects_missing_or_stale_scientific_evidence(protocol_fixture, failure):
    candidate, protocol, approvals, output = protocol_fixture
    first = json.loads(approvals[0].read_text())
    second = json.loads(approvals[1].read_text())
    if failure == "same_name":
        second["reviewer"] = first["reviewer"].swapcase()
    elif failure == "criterion":
        second[CRITERIA[0]] = False
    elif failure == "protocol_hash":
        second["protocol_sha256"] = "0" * 64
    elif failure == "mapping":
        payload = json.loads(protocol.read_text())
        payload["mapping"]["labels"] = {}
        write_json(protocol, payload)
        first["protocol_sha256"] = second["protocol_sha256"] = sha256(protocol)
    else:
        payload = json.loads(protocol.read_text())
        write_json(Path(payload["decisions"]), {"changed": True})
    write_json(approvals[0], first)
    write_json(approvals[1], second)
    with pytest.raises(ValueError):
        freeze_candidate(protocol, *approvals, output, p3_approval=protocol.parent / "P3.json")
    assert not output.exists() and not verify_split(candidate)["frozen"]


def test_graph_distinguishes_identity_from_structural_visual_bridge(catalogue, tmp_path):
    frame = catalogue.head(6)
    pairs = [
        {"left": "ham:1", "right": "ham:2", "distances": {"difference_hash": 4}},
        {"left": "ham:3", "right": "ham:4", "distances": {"perceptual_hash": 2}},
    ]
    graph = evidence_graph(frame, pairs)
    assert nx.is_connected(graph) and graph["ham:0"]["ham:1"]["kinds"] == ["patient_id"]
    assert graph["ham:1"]["ham:2"]["kinds"] == ["visual_hypothesis"]
    source = tmp_path / "catalogue.parquet"
    frame.write_parquet(source)
    path = tmp_path / "pairs.json"
    write_json(path, pairs)
    result = analyze_graph(source, path, tmp_path / "report")
    assert result["largest_component"]["reliable_identity_components"] == 3
    assert (
        result["largest_component"]["quotient_bridges"] == 2
        and result["automatic_edge_removals"] == 0
    )
    assert (tmp_path / "report/similarity_graph.html").is_file()
    with pytest.raises(ValueError, match="unknown"):
        evidence_graph(frame, [{"left": "ham:1", "right": "absent"}])


def test_comparison_B_requires_real_decisions_and_C_records_selection(catalogue, tmp_path):
    candidate = tmp_path / "candidate"
    freeze_split(catalogue, candidate, candidate=True)
    pair = {
        "left": "ham:0",
        "right": "ham:1",
        "distances": {"difference_hash": 4},
        "status": "review_required",
        "priority": "dhash_only",
    }
    pairs = tmp_path / "pairs.json"
    write_json(pairs, [pair])
    result = compare_closure(candidate, pairs, pairs, [], tmp_path / "study")
    assert not result["studies"]["B_after_actual_review"]["generated"]
    assert not result["model_performance_used"]
    decision = {**pair, "status": "agreed", "decision": "same_patient"}
    reviewed = compare_closure(candidate, pairs, pairs, [decision], tmp_path / "reviewed")
    assert reviewed["studies"]["B_after_actual_review"]["actual_agreed_pairs"] == 1


def test_ddi_authorization_and_numeric_metadata_are_preserved(tmp_path):
    metadata = tmp_path / "ddi.parquet"
    pl.DataFrame(
        {
            "DDI_file": ["a.png"],
            "disease": ["fixture-disease"],
            "skin_tone": [5],
            "patient_id": [12],
        }
    ).write_parquet(metadata)
    frame = prepare("ddi", metadata, tmp_path)
    assert frame["usage_status"].to_list() == ["quarantine"]
    assert frame["skin_tone"].to_list() == ["5"] and frame["patient_id"].to_list() == ["12"]
    consent = tmp_path / "authorization.json"
    write_json(
        consent,
        {
            "dataset": "ddi",
            "metadata_sha256": sha256(metadata),
            "agreement_accepted_by_user": True,
            "individual_name": "SYNTHETIC Fixture",
            "agreement_reference": "synthetic agreement, not Stanford approval",
            "accepted_at": datetime.now(UTC).isoformat(),
        },
    )
    assert prepare("ddi", metadata, tmp_path, authorization=consent)["usage_status"].to_list() == [
        "reviewed"
    ]
    metadata.write_bytes(b"changed")
    with pytest.raises(ValueError, match="authorization"):
        prepare("ddi", metadata, tmp_path, authorization=consent)


def test_merge_keeps_original_provenance_without_fabricating_votes(tmp_path):
    pair = {"left": "alias", "right": "b"}
    paths = []
    for i in range(2):
        store = ReviewStore(tmp_path / f"{i}.sqlite", f"fixture-{i}")
        store.append(
            pair, f"SYNTHETIC {i}", "uncertain", "fixture", 0.2, datetime.now(UTC).isoformat()
        )
        path = tmp_path / f"{i}.json"
        store.export(path, [pair])
        paths.append(path)
    result = merge_review_exports(paths, {"alias": "canonical"}, tmp_path / "merged.json")
    assert result["human_decisions_created"] == 0 and len(result["records"]) == 2
    assert (
        result["records"][0]["left"] == "canonical"
        and result["records"][0]["source_protocol_version"] == "fixture-0"
    )


def test_official_pipeline_is_bound_to_frozen_package_and_validated_predictions(
    protocol_fixture, config, predictions, tmp_path
):
    candidate, protocol, approvals, output = protocol_fixture
    freeze_candidate(protocol, *approvals, output, p3_approval=protocol.parent / "P3.json")
    package = tmp_path / "package"
    manifest = build_package(output, package)
    assert manifest["training_allowed"] and not (output / "calibration.parquet").exists()
    assert json.loads((package / "class_mapping.json").read_text())["clinical_endpoint_approved"]
    calibration = pl.read_parquet(package / "calibration.parquet")
    test = pl.read_parquet(output / "test.parquet")
    val = tmp_path / "val.parquet"
    final = tmp_path / "test.parquet"
    predictions(calibration).write_parquet(val)
    predictions(test).write_parquet(final)
    config_path = tmp_path / "config.json"
    write_json(config_path, config.model_dump())
    from dermascan.prediction_provenance import export_binding

    weights = tmp_path / "synthetic-model-weights.bin"
    weights.write_bytes(b"Synthetic fixture only; no real model weights")
    info = {
        "model_version": config.model_version,
        "dataset_version": config.dataset_version,
        "weights_sha256": sha256(weights),
        "preprocessing": {"scope": "synthetic fixture only"},
        "classes": config.classes,
        "package_manifest_sha256": sha256(package / "package_manifest.json"),
    }
    for predictions_path, partition in [(val, "calibration"), (final, "test_inputs")]:
        write_json(
            predictions_path.with_suffix(".provenance.json"),
            {
                **export_binding(package, partition, config.classes, info, weights),
                "prediction_sha256": sha256(predictions_path),
            },
        )
    result = evaluate_model(output, package, val, final, config_path, tmp_path / "evaluation")
    assert result["synthetic"] and result["calibration_source"] == "hash-bound package reserve"
    assert (tmp_path / "evaluation/evaluation.html").exists()
    with pytest.raises(ValueError, match="immutable"):
        evaluate_model(output, package, val, final, config_path, tmp_path / "evaluation")
    contract = verify_local(
        candidate / "train.parquet",
        Path("."),
        output,
        package,
        tmp_path / "check.json",
    )
    assert contract["package_verified"] and not contract["full_image_sha_scan"]
    (package / "accidental_test_labels.csv").write_text("private")
    with pytest.raises(ValueError, match="Unexpected"):
        verify_package(package)


def test_reference_metrics_and_pad_lesion_namespace(catalogue):
    rng = np.random.default_rng(2026)
    y = rng.integers(0, 2, 80)
    p = rng.uniform(0.01, 0.99, 80)
    result = binary_metrics(y, p, 0.4)
    assert result["balanced_accuracy"] == pytest.approx(balanced_accuracy_score(y, p >= 0.4))
    assert result["f1"] == pytest.approx(f1_score(y, p >= 0.4))
    assert calibration_metrics(y, np.column_stack([1 - p, p]))["nll"] == pytest.approx(
        log_loss(y, p)
    )
    rows = catalogue.head(2).with_columns(
        pl.lit("pad_ufes_20").alias("dataset"),
        pl.Series("patient_id", ["A", "B"]),
        pl.lit("1").alias("lesion_id"),
    )
    assert not (_identity_keys(rows.head(1)) & _identity_keys(rows.tail(1)))
    assert CliRunner().invoke(app, ["data", "freeze-test", "--help"]).exit_code == 0
