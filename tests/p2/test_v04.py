import json

import numpy as np
import polars as pl
import pytest
from PIL import Image
from streamlit.testing.v1 import AppTest

from dermascan.data import identity_groups, quality
from dermascan.data_package import PhotoDataset, build_package, verify_package
from dermascan.io import sha256, write_json
from dermascan.p3_export import export_predictions
from dermascan.review_store import (
    ReviewStore,
    apply_consensus,
    human_agreement_report,
    organize_queue,
)
from dermascan.segmentation import audit_mask_assets, mask_morphology, segmentation_metrics
from dermascan.similarity import priority, rank_pairs, ssim
from dermascan.split import freeze_split
from dermascan.split_study import compare_strategies


@pytest.fixture
def assets(catalogue, tmp_path):
    root = tmp_path / "images"
    root.mkdir()
    rows = []
    for i, row in enumerate(catalogue.to_dicts()):
        path = root / f"{i}.png"
        Image.new("RGB", (32, 32), (i, i * 2, i * 3)).save(path)
        rows.append(
            {
                **row,
                "image_path": path.name,
                "image_hash": sha256(path),
                "license": "fixture research terms",
            }
        )
    return pl.DataFrame(rows), root


def test_ssim_analytic_uniform_cases_and_shape_validation():
    black = np.zeros((32, 32), np.uint8)
    white = np.full((32, 32), 255, np.uint8)
    assert ssim(black, black) == pytest.approx(1.0)
    assert ssim(black, white) == pytest.approx(0.01**2 / (1 + 0.01**2))
    rng = np.random.default_rng(42)
    a = rng.integers(0, 256, (32, 32), dtype=np.uint8)
    assert ssim(a, a) > ssim(a, 255 - a)
    with pytest.raises(ValueError):
        ssim(a, black[:5, :5])


def test_rank_cached_pairs_keeps_unknown_independence_and_checks_content(tmp_path):
    root = tmp_path / "images"
    root.mkdir()
    rng = np.random.default_rng(42)
    path = root / "a.png"
    Image.fromarray(rng.integers(0, 256, (256, 256, 3), dtype=np.uint8)).save(path)
    other = root / "b.png"
    Image.fromarray(rng.integers(0, 256, (256, 256, 3), dtype=np.uint8)).save(other)
    rows = [
        {
            "image_id": f"fixture:{i}",
            "dataset": "fixture",
            "image_path": p.name,
            "original_label": "source",
            "lesion_id": str(i),
            "patient_id": None,
            "usage_status": "reviewed",
            **quality(p),
        }
        for i, p in enumerate([path, path, other])
    ]
    source = tmp_path / "catalogue.parquet"
    pl.DataFrame(rows).write_parquet(source)
    pairs = tmp_path / "pairs.json"
    write_json(
        pairs,
        [{"left": "fixture:0", "right": "fixture:1"}, {"left": "fixture:0", "right": "fixture:2"}],
    )
    out = tmp_path / "ranking"
    first = rank_pairs(source, pairs, root, out, cross_dhash_only=False)
    ranked = json.loads((out / "ranked_pairs.json").read_text())
    assert first["ranked_pairs"] == 2 and ranked[0]["level"] == "A"
    assert all(r["independence"] == "unknown" for r in ranked)
    second = rank_pairs(source, pairs, root, out, cross_dhash_only=False)
    assert second["feature_cache_hits"] == 3
    assert json.loads((out / "ranked_pairs.json").read_text()) == ranked
    path.write_bytes(b"changed")
    with pytest.raises(ValueError, match="changed"):
        rank_pairs(source, pairs, root, out, cross_dhash_only=False)


def test_priority_levels_do_not_invent_probabilities():
    row = {
        "exact_sha256": False,
        "same_known_lesion": False,
        "same_known_patient": False,
        "orb_inliers": 0,
        "orb_inlier_fraction": 0.0,
        "orb_spatial_coverage": 0.0,
        "phash_distance": 40,
        "whash_distance": 30,
        "best_ssim": 0.2,
        "orb_ratio_matches": 0,
    }
    assert priority(row)[0] == "D"
    assert "unknown" in priority(row)[1]
    assert priority({**row, "exact_sha256": True})[0] == "A"
    assert priority({**row, "same_known_patient": True})[0] == "A"
    assert (
        priority(
            {
                **row,
                "orb_inliers": 30,
                "orb_inlier_fraction": 0.8,
                "orb_spatial_coverage": 0.2,
                "phash_distance": 4,
            }
        )[0]
        == "B"
    )
    assert priority({**row, "phash_distance": 10})[0] == "C"


def test_review_latest_votes_cross_reviewer_agreement_and_history(tmp_path):
    store = ReviewStore(tmp_path / "review.sqlite3", "fixture-protocol")
    pair = {"left": "a", "right": "b"}
    date = "2026-12-10T12:00:00+01:00"
    store.append(pair, "Alex", "confirmed_duplicate", "fixture reason", 0.8, date)
    store.append(pair, "ALEX", "same_lesion", "fixture correction", 0.7, date)
    assert store.consensus([pair])[0]["reviewer_count"] == 1
    store.append(pair, "Bob", "same_lesion", "fixture second review", 0.7, date)
    assert store.consensus([pair])[0]["eligible_binary_label"] == 1
    store.append(pair, "Bob", "independent", "fixture conflict", 0.5, date)
    assert store.consensus([pair])[0]["status"] == "conflict"
    assert len(store.export(tmp_path / "export.json", [pair])["records"]) == 4
    assert ReviewStore(store.path, "new-protocol").records() == []
    assert not human_agreement_report(store, [pair], tmp_path / "agreement.json")[
        "calibration_available"
    ]


@pytest.mark.parametrize(
    "reviewer,decision,reason,confidence,date",
    [
        ("", "uncertain", "reason", 0.5, "2026-12-10T12:00:00+01:00"),
        ("A", "invented", "reason", 0.5, "2026-12-10T12:00:00+01:00"),
        ("A", "uncertain", "", 0.5, "2026-12-10T12:00:00+01:00"),
        ("A", "uncertain", "reason", 1.5, "2026-12-10T12:00:00+01:00"),
        ("A", "uncertain", "reason", 0.5, "2026-12-10T12:00:00"),
    ],
)
def test_review_rejects_missing_provenance(tmp_path, reviewer, decision, reason, confidence, date):
    with pytest.raises(ValueError):
        ReviewStore(tmp_path / "review.db", "fixture").append(
            {"left": "a", "right": "b"}, reviewer, decision, reason, confidence, date
        )


def test_consensus_transitive_relations_quarantine_and_contradiction(catalogue):
    consensus = [
        {"left": a, "right": b, "decision": "same_patient", "status": "agreed"}
        for a, b in [("ham:0", "ham:10"), ("ham:10", "ham:20")]
    ]
    frame = apply_consensus(catalogue, consensus)
    groups = dict(zip(frame["image_id"], identity_groups(frame), strict=True))
    assert groups["ham:0"] == groups["ham:20"]
    quarantined = apply_consensus(
        catalogue,
        [{"left": "ham:0", "right": "ham:10", "decision": "quarantine", "status": "agreed"}],
    )
    assert quarantined.filter(pl.col("usage_status") == "quarantine").height == 2
    with pytest.raises(ValueError, match="contradicts"):
        apply_consensus(
            catalogue,
            [{"left": "ham:0", "right": "ham:1", "decision": "independent", "status": "agreed"}],
        )


def test_segmentation_overlap_and_empty_conventions():
    y = np.array([[1, 1], [0, 0]], np.uint8)
    p = np.array([[1, 0], [1, 0]], np.uint8)
    result = segmentation_metrics(y, p)
    assert result["dice"] == 0.5 and result["iou"] == pytest.approx(1 / 3)
    assert result["precision"] == result["recall"] == 0.5
    empty = segmentation_metrics(np.zeros((2, 2)), np.zeros((2, 2)))
    assert empty["both_empty"] and empty["dice"] is None and empty["iou"] is None
    assert segmentation_metrics(y, np.zeros((2, 2)))["dice"] == 0
    with pytest.raises(ValueError):
        segmentation_metrics(y, np.full((2, 2), 0.5))
    with pytest.raises(ValueError):
        segmentation_metrics(y, np.full((2, 2), np.nan))


def test_mask_morphology_known_geometry_and_rights_proof(assets, tmp_path):
    frame, root = assets
    mask = np.zeros((32, 32), np.uint8)
    mask[2:6, 3:9] = 255
    result = mask_morphology(mask)
    assert result["foreground_pixels"] == 24 and result["bounding_box_xyxy"] == [3, 2, 9, 6]
    assert result["centroid_xy"] == [5.5, 3.5] and result["connected_components"] == 1
    assert not result["touches_image_border"]
    assert mask_morphology(np.zeros((2, 2), np.uint8))["empty"]
    assert mask_morphology(np.ones((2, 2), np.uint8))["all_foreground"]
    path = root / "mask.png"
    Image.fromarray(mask).save(path)
    masks = tmp_path / "masks.parquet"
    pl.DataFrame(
        [
            {
                "member": "mask.png",
                "parent_image_id": "ham:0",
                "storage_path": str(path),
                "sha256": sha256(path),
            }
        ]
    ).write_parquet(masks)
    photos = tmp_path / "photos.parquet"
    frame.with_columns(
        pl.lit(32).alias("image_width"), pl.lit(32).alias("image_height")
    ).write_parquet(photos)
    summary = audit_mask_assets(masks, photos, root, tmp_path / "mask-audit")
    assert summary["dimension_mismatches"] == 0 and "unverified" in summary["use_status"]
    proof = tmp_path / "proof.json"
    write_json(
        proof, {"research_use_rights_verified": True, "local_mask_catalogue_sha256": sha256(masks)}
    )
    assert (
        "research_rights_verified"
        in audit_mask_assets(masks, photos, root, tmp_path / "verified", proof)["use_status"]
    )
    Image.new("L", (32, 32), 0).save(path)
    with pytest.raises(ValueError, match="changed"):
        audit_mask_assets(masks, photos, root, tmp_path / "changed")


def test_strategy_comparison_removes_aliases_and_guards_all_known_edges(catalogue, tmp_path):
    frame = catalogue.with_columns(
        pl.when(pl.col("image_id") == "ham:2")
        .then(pl.lit("0" * 64))
        .otherwise(pl.col("image_hash"))
        .alias("image_hash")
    )
    source = tmp_path / "source.parquet"
    frame.write_parquet(source)
    pairs = tmp_path / "pairs.json"
    write_json(
        pairs,
        [
            {
                "left": "ham:0",
                "right": "ham:10",
                "status": "review_required",
                "priority": "dhash_only",
                "distances": {"difference_hash": 2},
            }
        ],
    )
    result = compare_strategies(source, pairs, tmp_path / "candidates")
    chosen = result["studies"]["allhash_guard_unique"]
    assert chosen["images"] == 79 and chosen["removed_exact_alias_rows"] == 1
    assert chosen["unconfirmed_cross_partition_pairs"] == 0 and not chosen["frozen"]
    assert result["human_protocol_approval"] is False


def test_blind_package_loader_export_and_train_only_weights(assets, tmp_path):
    frame, root = assets
    split = tmp_path / "split"
    freeze_split(frame, split, candidate=True)
    package = tmp_path / "package"
    manifest = build_package(split, package)
    assert not manifest["training_allowed"] and not manifest["test_labels_in_package"]
    assert not manifest["calibration_and_tuning_group_overlap"]
    assert "original_label" not in pl.read_parquet(package / "test_inputs.parquet").columns
    with pytest.raises(ValueError, match="not approved"):
        PhotoDataset(package, "train", root)
    data = PhotoDataset(package, "test_inputs", root, inspection_only=True)
    assert "label" not in data[0] and data[0]["image"].shape == (32, 32, 3)
    train = pl.read_parquet(package / "train.parquet")
    weights = json.loads((package / "train_class_weights.json").read_text())
    assert sum(weights["class_counts"].values()) == len(train)
    predictions = export_predictions(
        pl.read_parquet(package / "test_inputs.parquet"),
        root,
        lambda images: np.tile([0.5, 0.5], (len(images), 1)),
        ["negative", "positive"],
        tmp_path / "blind-predictions.parquet",
    )
    assert len(predictions) == len(data)
    (package / "class_mapping.json").write_text("{}")
    with pytest.raises(ValueError, match="changed"):
        verify_package(package)


def test_queue_review_ui_saves_and_resumes_two_declared_reviewers(assets, tmp_path):
    frame, root = assets
    catalogue = tmp_path / "catalogue.parquet"
    frame.write_parquet(catalogue)
    ranked = tmp_path / "ranked.json"
    row = {
        "left": "ham:0",
        "right": "ham:10",
        "pair_id": "fixture",
        "level": "C",
        "orb_inliers": 0,
        "orb_inlier_fraction": 0.0,
        "orb_spatial_coverage": 0.0,
        "best_ssim": 0.5,
        "phash_distance": 20,
        "whash_distance": 10,
        "reason": "fixture",
        "independence": "unknown",
    }
    # Pair ID is the same canonical ID used by the ledger, not a row number.
    from dermascan.io import fingerprint

    row["pair_id"] = fingerprint(sorted([row["left"], row["right"]]))
    write_json(ranked, [row])
    summary = organize_queue(ranked, tmp_path / "review")
    assert summary["review_bundles"] == 1 and summary["human_sample_pairs"] == 1
    wrapper = tmp_path / "app.py"
    ledger = tmp_path / "ledger.sqlite"
    wrapper.write_text(
        "from pathlib import Path\nfrom dermascan.dashboard_review import review_panel\n"
        + f"review_panel(Path({str(tmp_path / 'review/queue.json')!r}),Path({str(catalogue)!r}),Path({str(root)!r}),Path({str(ledger)!r}))\n"
    )
    app = AppTest.from_file(str(wrapper)).run(timeout=60)
    assert not app.exception
    for name in ["Fixture A", "Fixture B"]:
        next(x for x in app.text_input if x.key == "reviewer_name").set_value(name)
        next(x for x in app.text_area if x.key == "review_reason").set_value(
            "Synthetic fixture review"
        )
        next(x for x in app.selectbox if x.key == "review_decision").set_value("same_lesion")
        next(x for x in app.button if x.label.startswith("Enregistrer la revue")).click().run(
            timeout=60
        )
        assert not app.exception
    protocol = "similarity-v1:" + sha256(tmp_path / "review/queue.json") + ":" + sha256(catalogue)
    store = ReviewStore(ledger, protocol)
    assert store.consensus([row])[0]["status"] == "agreed"
    assert len(store.records()) == 2


def test_human_triage_calibration_requires_reference_and_uses_grouped_holdout(tmp_path):
    from dermascan.review_calibration import calibrate_review

    blocked = calibrate_review([], [], tmp_path / "blocked.json")
    assert not blocked["calibration_fitted"] and blocked["clinical_model_metrics"] is None
    sample = []
    decisions = []
    for i in range(60):
        pair_id = str(i)
        sample.append(
            {
                "pair_id": pair_id,
                "left": f"a{i}",
                "right": f"b{i}",
                "queue_score": 0.9 if i % 2 else 0.1,
                "inclusion_probability": 0.2,
            }
        )
        decisions.append({"pair_id": pair_id, "status": "agreed", "eligible_binary_label": i % 2})
    result = calibrate_review(sample, decisions, tmp_path / "fitted.json")
    assert result["calibration_fitted"] and not result["shared_images_between_fit_and_holdout"]
    assert result["weighted_holdout_brier"] == pytest.approx(0.0)
    assert result["no_independence_inference"] and result["clinical_model_metrics"] is None
    for row in sample:
        row["left"] = "shared-image"
    assert (
        calibrate_review(sample, decisions, tmp_path / "dependent.json")["status"]
        == "blocked_insufficient_independent_review_components"
    )
