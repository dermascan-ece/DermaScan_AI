"""Local 0.5 closure invariants; no human or clinical validation claimed."""

import json
from pathlib import Path

import polars as pl
import pytest

from dermascan.data_package import verify_package
from dermascan.io import sha256
from dermascan.split import verify_split

pytestmark = [
    pytest.mark.real_data,
    pytest.mark.skipif(
        not Path("reports/v0.5.0/execution.json").exists(), reason="Local 0.5 artifacts absent"
    ),
]


def load(name):
    return json.loads(Path(name).read_text(encoding="utf-8"))


def test_v05_graph_population_and_diagnostic_chaining(tmp_path):
    report = load("reports/v0.5.0/graph/graph_summary.json")
    giant = report["largest_component"]
    assert report["graph_nodes"] == 10013 and giant["nodes"] == 2297
    assert giant["edges"] == 18663 and giant["reliable_identity_components"] == 1118
    assert giant["quotient_bridges"] == 184 and giant["quotient_articulations"] == 168
    assert giant["largest_component_images_if_all_visual_bridge_bundles_were_removed"] == 1964
    assert giant["source_label_conflicts_within_confirmed_identity_groups"] == 0
    assert report["automatic_edge_removals"] == report["human_confirmations"] == 0
    summary = load("reports/v0.5.0/integrity.json")
    assert summary["full_image_sha_scan"] and summary["changed_or_missing_images"] == []
    assert summary["archive_matches_original"] and summary["global_unique_sha256"] == 13571
    from PIL import Image

    from dermascan.scientific_figures import closure_figures

    files = closure_figures(
        Path("reports/v0.5.0"), Path("data/splits/v0.5.0/split_comparison.json"), tmp_path
    )
    assert len(files) == 6
    with Image.open(tmp_path / "graph_chaining.png") as figure:
        figure.verify()


def test_v05_no_fabricated_B_or_freeze_and_blind_package():
    summary = load("data/splits/v0.5.0/split_comparison.json")
    assert not summary["studies"]["B_after_actual_review"]["generated"]
    candidate = verify_split(Path("data/splits/v0.5.0/C_exclude_unresolved_from_evaluation"))
    assert not candidate["frozen"]
    assert [candidate["counts"][p]["images"] for p in ["train", "validation", "test"]] == [
        7673,
        1149,
        1172,
    ]
    package = verify_package(Path("data/packages/P3-v0.5.0-final"))
    assert not package["training_allowed"] and package["version"] == "0.5.0"
    assert (
        "original_label"
        not in pl.read_parquet("data/packages/P3-v0.5.0-final/test_inputs.parquet").columns
    )
    assert "licenses.json" in package["files"]
    assert package["package_schema"] == "p3-1.1"
    cross = load("reports/v0.5.0/cross_dataset_review/summary.json")
    assert (
        cross["pairs"] == 3883
        and cross["automatically_resolved"] == 0
        and cross["exact_SHA_cross_pairs"] == 0
    )
    assert (
        sha256(Path("data/unified/v0.5.0/unified_catalogue.parquet"))
        == load("reports/v0.5.0/integrity.json")["catalogue_sha256"]
    )
    assert load("reports/v0.5.0/merged_review_export.private.json")["records"] == []
    assert (
        load("reports/synthetic-smoke-v0.5.0/smoke_execution.json")["real_medical_images_read"] == 0
    )
