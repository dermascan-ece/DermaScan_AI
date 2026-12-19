"""Evidence paths added after the initial P2 implementation."""

import json
from pathlib import Path

import polars as pl
import pytest

from dermascan.benchmark import benchmark_audit_cache
from dermascan.catalogue import apply_decisions
from dermascan.data import audit, identity_groups
from dermascan.io import write_json
from dermascan.review import review_candidates
from dermascan.split import freeze_split
from dermascan.tracking import local_runs, track_audit


def test_cache_benchmark_preserves_values_and_refuses_reuse(catalogue, image, tmp_path):
    frame = catalogue.head(1).with_columns(pl.lit(image.name).alias("image_path"))
    path = tmp_path / "metadata.parquet"
    frame.write_parquet(path)
    result = benchmark_audit_cache(path, image.parent, tmp_path / "benchmark", rows=1)
    assert result["catalogues_identical"] is True
    assert result["runs"]["empty_application_cache"]["quality_decodes"] == 1
    assert result["runs"]["populated_application_cache"]["cache_hits"] == 1
    with pytest.raises(ValueError, match="new benchmark"):
        benchmark_audit_cache(path, image.parent, tmp_path / "benchmark")
    with pytest.raises(ValueError, match="positive"):
        benchmark_audit_cache(path, image.parent, tmp_path / "invalid", rows=0)


def test_confirmed_duplicate_ledger_connects_identity_without_deleting(catalogue, tmp_path):
    decisions = pl.DataFrame(
        {
            "image_id": ["ham:0", "ham:5"],
            "decision": ["confirm_duplicate"] * 2,
            "duplicate_group": ["reviewed-pair"] * 2,
            "reason": ["fixture review"] * 2,
            "reviewer": ["fixture reviewer"] * 2,
            "date": ["2026-12-10"] * 2,
        }
    )
    result = apply_decisions(catalogue, decisions, tmp_path / "clean")
    retained = pl.read_parquet(tmp_path / "clean/retained.parquet")
    assert result["retained_images"] == len(catalogue)
    assert result["raw_images_deleted"] == 0
    groups = dict(zip(retained["image_id"], identity_groups(retained), strict=True))
    assert groups["ham:0"] == groups["ham:5"]
    with pytest.raises(ValueError, match="at least two"):
        apply_decisions(catalogue, decisions.head(1), tmp_path / "invalid")
    with pytest.raises(ValueError, match="existing duplicate"):
        apply_decisions(retained, decisions, tmp_path / "ambiguous")


def test_candidate_review_counts_cross_partition_and_rejects_unknown(catalogue, tmp_path):
    split = tmp_path / "split"
    freeze_split(catalogue, split, candidate=True)
    left = pl.read_parquet(split / "train.parquet")["image_id"][0]
    right = pl.read_parquet(split / "test.parquet")["image_id"][0]
    pairs = tmp_path / "pairs.json"
    write_json(
        pairs,
        [{"left": left, "right": right, "status": "review_required", "priority": "both_hashes"}],
    )
    result = review_candidates(pairs, split, tmp_path / "review")
    assert result["unconfirmed_cross_split_pairs"] == 1
    assert result["cross_split_by_priority"] == {"both_hashes": 1}
    assert result["team_decision_required"] is True
    write_json(pairs, [{"left": "unknown", "right": right}])
    with pytest.raises(ValueError, match="absent"):
        review_candidates(pairs, split, tmp_path / "invalid")


def test_real_audit_tracking_is_separate_and_aggregate(catalogue, image, tmp_path):
    pytest.importorskip("mlflow")
    root = tmp_path / "audit"
    audit(
        catalogue.head(1).with_columns(pl.lit(image.name).alias("image_path")), image.parent, root
    )
    summary = json.loads((root / "audit.json").read_text())
    split = {"frozen": False, "request": {"catalogue": "fixture", "seed": 42}}
    directory = tmp_path / "mlruns"
    run = track_audit(summary, split, directory, "FIXTURE-AUDIT")
    assert local_runs(directory, synthetic=True) == []
    records = local_runs(directory, synthetic=False)
    assert records[0]["run_id"] == run
    assert records[0]["run_type"] == "data_audit"
    artifact = next(directory.rglob("audit_aggregates.json"))
    assert "ham:0" not in artifact.read_text()
    assert local_runs(tmp_path / "absent", synthetic=False) == []


def test_dashboard_real_data_views_without_model(catalogue, image, tmp_path):
    pytest.importorskip("streamlit")
    from streamlit.testing.v1 import AppTest

    audit_root = tmp_path / "real-audit"
    audit(
        catalogue.head(1).with_columns(pl.lit(image.name).alias("image_path")),
        image.parent,
        audit_root,
    )
    app = AppTest.from_file(str(Path("dashboard/app.py").resolve())).run(timeout=60)
    app.sidebar.text_input[1].set_value(str(tmp_path)).run(timeout=60)
    for view in [
        "Overview",
        "Dataset Explorer",
        "Data Quality",
        "Data Split",
        "Experiment Tracking",
        "Reports",
    ]:
        app.sidebar.radio[0].set_value(view).run(timeout=60)
        assert not app.exception
    app.sidebar.radio[0].set_value("Overview").run(timeout=60)
    assert app.metric[0].value == "1"
    app.sidebar.selectbox[0].set_value("Démonstration synthétique").run(timeout=60)
    assert app.metric[0].value == "Indisponible"
