"""Opt-in release evidence checks; never fetch or publish medical images."""

import json
from pathlib import Path

import polars as pl
import pytest

from dermascan.io import sha256
from dermascan.split import verify_split

pytestmark = [
    pytest.mark.real_data,
    pytest.mark.skipif(
        not Path("reports/real/unified-v0.3.0/pipeline_manifest.json").exists(),
        reason="Local archive release is not present",
    ),
]


def test_observed_archive_assets_are_not_all_counted_as_photographs():
    inventory = json.loads(Path("data/unified/v0.3.0/inventory_summary.json").read_text())
    assert inventory["dataset_count"] == 3
    assert inventory["photographs"] == 13592
    assert inventory["counts"]["segmentation_masks"] == 10015
    assert inventory["counts"]["appledouble"] == 1514
    assert inventory["pdf_files"] == 0
    assert sum(inventory["counts"].values()) == inventory["archive_file_count"] == 25125


def test_actual_unified_hash_counts_and_quarantine():
    frame = pl.read_parquet("data/unified/v0.3.0/unified_catalogue.parquet")
    assert frame.height == 13592
    assert frame["image_hash"].n_unique() == 13571
    assert set(frame["audit_status"]) == {"readable"}
    pad = frame.filter(pl.col("dataset") == "pad_ufes_20")
    assert pad.height == 2298 and set(pad["usage_status"]) == {"quarantine"}
    assert frame.filter(pl.col("dataset") == "ham10000")["skin_tone"].null_count() == 10015
    assert frame.filter(pl.col("dataset") == "isic2016")["patient_id"].null_count() == 1279


def test_conservative_candidate_has_no_cross_partition_phash_and_is_not_frozen():
    manifest = verify_split(Path("data/splits/ham-v0.3.0-conservative-candidate"))
    assert manifest["frozen"] is False
    report = json.loads(
        Path(
            "reports/real/unified-v0.3.0/conservative_review/candidate_review_summary.json"
        ).read_text()
    )
    assert report["cross_split_by_priority"] == {"dhash_only": 7030}
    assert report["confirmed_exact_cross_split_pairs"] == 0
    assert report["team_decision_required"] is True


def test_original_archive_and_manifest_catalogue_digests():
    manifest = json.loads(Path("reports/real/unified-v0.3.0/pipeline_manifest.json").read_text())
    assert (
        manifest["archive_sha256"]
        == "8add9dd8f2156aedf9b9de1d2b8afd2bdf224b20011df392c48bd6cba0c09f5d"
    )
    assert manifest["reused_files"] == 10015
    assert manifest["image_catalogue_sha256"] == sha256(
        Path("data/unified/v0.3.0/unified_catalogue.parquet")
    )
    assert manifest["official_model_metrics"] is None
    assert manifest["trained_models"] == []
