"""Opt-in integration checks on locally acquired licensed data; never downloaded by CI."""

import json
from pathlib import Path

import polars as pl
import pytest

from dermascan.io import sha256
from dermascan.split import verify_split

pytestmark = [
    pytest.mark.real_data,
    pytest.mark.skipif(
        not Path("data/acquired/ham10000/acquisition_manifest.json").exists(),
        reason="Licensed HAM10000 acquisition is not present",
    ),
]


def test_original_downloads_match_acquisition_digests():
    root = Path("data/acquired/ham10000")
    manifest = json.loads((root / "acquisition_manifest.json").read_text())
    assert manifest["license"] == "CC BY-NC 4.0"
    for item in manifest["files"]:
        path = root / item["file"]
        assert path.stat().st_size == item["bytes"]
        assert sha256(path) == item["sha256"]


def test_measured_real_catalogue_is_complete_without_inferred_phototype():
    catalogue = pl.read_parquet("reports/real/ham10000-v4/audit/catalogue.parquet")
    source = pl.read_csv("data/acquired/ham10000/HAM10000_metadata.tab")
    assert len(catalogue) == len(source) == 10015
    assert catalogue["skin_tone"].null_count() == len(catalogue)
    assert catalogue["patient_id"].null_count() == len(catalogue)
    assert catalogue["lesion_id"].n_unique() == source["lesion_id"].n_unique()
    assert set(catalogue["audit_status"]) == {"readable"}
    assert catalogue["image_hash"].null_count() == 0


def test_real_candidate_has_no_known_cross_partition_identity_overlap():
    manifest = verify_split(Path("data/splits/ham10000-v4-candidate"))
    assert sum(item["images"] for item in manifest["counts"].values()) == 10015
    assert manifest["counts"]["external"]["images"] == 0
    assert manifest.get("frozen") is False or manifest.get("approval")


def test_isic66_is_not_claimed_as_independent_external_data():
    path = Path("reports/real/overlap_isic66_ham.json")
    if not path.exists():
        pytest.skip("ISIC publisher metadata not acquired")
    evidence = json.loads(path.read_text())
    assert (
        evidence["shared_source_image_ids"]
        == evidence["ham_metadata_rows"]
        == evidence["isic_collection_66_rows"]
    )
    assert evidence["external_evaluation_allowed"] is False
