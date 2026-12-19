"""Opt-in assertions on actual 0.4 artifacts, with no network or model inference."""

import json
from pathlib import Path

import polars as pl
import pytest
from PIL import Image

from dermascan.data_package import verify_package
from dermascan.io import sha256
from dermascan.scientific_figures import figures
from dermascan.split import verify_split

pytestmark = [
    pytest.mark.real_data,
    pytest.mark.skipif(
        not Path("reports/v0.4.0/finalization_execution.json").exists(),
        reason="Local 0.4 finalization artifacts absent",
    ),
]


def load(name):
    return json.loads(Path(name).read_text(encoding="utf-8"))


def test_v04_global_uniqueness_and_unchanged_sources():
    frame = pl.read_parquet("data/unified/v0.4.0/unified_catalogue.parquet")
    assert len(frame) == 13592 and frame["image_hash"].n_unique() == 13571
    assert set(frame["dataset_version"]) == {"0.4.0"}
    cross = frame.group_by("image_hash").agg(pl.col("dataset").n_unique().alias("sources"))
    assert not cross.filter(pl.col("sources") > 1).height
    checked = load("reports/v0.4.0/reverification.json")
    assert checked["changed_files"] == [] and checked["exact_cross_dataset_groups"] == 0
    assert frame.filter(pl.col("usage_status") == "quarantine").height == 2298


def test_v04_ranked_queue_is_conservative_and_bound_to_inputs():
    queue = pl.read_parquet("reports/v0.4.0/review/queue.parquet")
    assert len(queue) == 7030 and set(queue["level"]) == {"C"}
    assert queue["review_bundle"].n_unique() == 52
    assert len(set(queue["left"]) | set(queue["right"])) == 1042
    benchmark = load("reports/v0.4.0/similarity_benchmark.json")
    assert benchmark["rankings_identical"]
    assert benchmark["source_code_sha256"] == sha256(Path("src/dermascan/similarity.py"))
    assert load("reports/v0.4.0/review/calibration_status.json")["calibration_fitted"] is False


def test_v04_unique_candidate_blind_package_and_private_reference():
    directory = Path("data/splits/v0.4.0/allhash_guard_unique")
    manifest = verify_split(directory)
    assert not manifest["frozen"]
    assert [manifest["counts"][p]["images"] for p in ["train", "validation", "test"]] == [
        7673,
        1161,
        1179,
    ]
    frames = [
        pl.read_parquet(directory / f"{part}.parquet") for part in ["train", "validation", "test"]
    ]
    assert pl.concat(frames)["image_hash"].n_unique() == 10013
    assignments = {r["image_id"]: r["split"] for f in frames for r in f.to_dicts()}
    aliases = load("data/splits/v0.4.0/exact_alias_map.json")
    pairs = load("reports/real/unified-v0.3.0/conservative_review/candidate_review_pairs.json")
    assert all(assignments[aliases[p["left"]]] == assignments[aliases[p["right"]]] for p in pairs)
    package = verify_package(Path("data/packages/P3-v0.4.0"))
    assert not package["training_allowed"] and not package["test_labels_in_package"]
    assert not package["calibration_and_tuning_group_overlap"]
    assert not package["calibration_missing_source_classes"]
    assert package["private_test_reference_sha256"] == sha256(directory / "test.parquet")


def test_v04_masks_provenance_morphology_and_parent_partition():
    proof = load("reports/v0.4.0/mask_provenance.json")
    assert proof["matched_local_masks"] == 10015 and not proof["mismatches"]
    assert proof["local_mask_catalogue_sha256"] == sha256(
        Path("data/unified/v0.3.0/auxiliary_masks.parquet")
    )
    assert proof["research_use_rights_verified"] and not proof["clinical_validation_claimed"]
    summary = load("reports/v0.4.0/masks/mask_audit_summary.json")
    assert summary["empty_masks"] == summary["dimension_mismatches"] == 0
    assert summary["all_foreground_masks"] == 2 and summary["multi_component_masks"] == 119
    parents = pl.read_parquet("data/unified/v0.4.0/mask_parent_groups.parquet")
    assert len(parents) == 10015 and not parents["photo_only_test_input"].any()
    assert parents["group_id"].null_count() == 0


def test_v04_scientific_figures_render_from_real_evidence(tmp_path):
    pytest.importorskip("matplotlib")
    names = figures(Path("reports/v0.4.0"), Path("data/splits/v0.4.0"), tmp_path)
    assert len(names) == 15
    for name in names:
        path = tmp_path / name
        assert path.stat().st_size > 1000
        if path.suffix == ".png":
            with Image.open(path) as figure:
                figure.verify()
        elif path.suffix == ".pdf":
            assert path.read_bytes().startswith(b"%PDF")
        elif path.suffix == ".svg":
            assert "<svg" in path.read_text(encoding="utf-8")
