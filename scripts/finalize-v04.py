"""Rebuild local P2 0.4 artifacts from verified 0.3 inputs; never freeze or train.

Run from the repository root with its locked environment. No network request,
raw-image deletion, automatic human decision or legal acceptance is performed.
"""

import json
import shutil
from pathlib import Path

import polars as pl

from dermascan.data_package import build_package, verify_package
from dermascan.io import sha256, write_json
from dermascan.review_calibration import calibrate_review
from dermascan.review_store import ReviewStore, human_agreement_report, organize_queue
from dermascan.scientific_figures import figures
from dermascan.segmentation import audit_mask_assets
from dermascan.similarity import rank_pairs
from dermascan.split_study import compare_strategies


def main() -> None:
    old = Path("data/unified/v0.3.0")
    new = Path("data/unified/v0.4.0")
    reports = Path("reports/v0.4.0")
    previous = Path("reports/real/unified-v0.3.0")
    current = Path("reports/real/unified-v0.4.0")
    catalogue = old / "ham_conservative.parquet"
    pairs = previous / "conservative_review/candidate_review_pairs.json"
    proof = reports / "mask_provenance.json"
    provenance = json.loads(proof.read_text(encoding="utf-8"))
    if not provenance.get("research_use_rights_verified"):
        raise ValueError("Verified publisher mask provenance is required")
    rank_pairs(catalogue, pairs, Path("data/raw/ham10000"), reports / "similarity")
    organize_queue(reports / "similarity/ranked_pairs.json", reports / "review")
    queue_path = reports / "review/queue.json"
    queue = json.loads(queue_path.read_text(encoding="utf-8"))
    protocol = "similarity-v1:" + sha256(queue_path) + ":" + sha256(catalogue)
    store = ReviewStore(Path("data/reviews/v0.4.0.sqlite3"), protocol)
    consensus = store.consensus(queue)
    human_agreement_report(store, queue, reports / "review/human_agreement.json")
    calibrate_review(
        json.loads((reports / "review/human_calibration_sample.json").read_text()),
        consensus,
        reports / "review/calibration_status.json",
    )
    audit_mask_assets(
        old / "auxiliary_masks.parquet",
        old / "unified_catalogue.parquet",
        Path("."),
        reports / "masks",
        proof,
    )
    splits = Path("data/splits/v0.4.0")
    compare_strategies(catalogue, pairs, splits)
    selected = splits / "allhash_guard_unique"
    package = Path("data/packages/P3-v0.4.0")
    if package.exists():
        manifest = verify_package(package)
        if manifest["source_split_manifest_sha256"] != sha256(selected / "split_manifest.json"):
            raise ValueError("Existing immutable P3 package belongs to another split")
    else:
        build_package(selected, package)
    frame = pl.read_parquet(old / "unified_catalogue.parquet").with_columns(
        pl.lit("0.4.0").alias("dataset_version")
    )
    new.mkdir(parents=True, exist_ok=True)
    frame.write_parquet(new / "unified_catalogue.parquet")
    frame.sort("image_id").unique("image_hash", keep="first", maintain_order=True).write_parquet(
        new / "unique_photographs.parquet"
    )
    frame.filter(pl.col("usage_status") == "quarantine").write_parquet(new / "quarantine.parquet")
    frame.filter(pl.col("dataset") != "ham10000").with_columns(
        pl.lit("external_candidate_not_approved").alias("evaluation_status")
    ).write_parquet(new / "external_manifest.parquet")
    # Keep every mask attached to the representative photograph's candidate group.
    aliases = json.loads((splits / "exact_alias_map.json").read_text())
    assignments = {}
    for part in ["train", "validation", "test"]:
        for row in pl.read_parquet(selected / f"{part}.parquet").to_dicts():
            assignments[row["image_id"]] = (row["group_id"], part)
    masks = pl.read_parquet(old / "auxiliary_masks.parquet")
    parent_column = "parent_image_id" if "parent_image_id" in masks.columns else "image_id"
    # The source mask catalogue explicitly carries parent_image_id.
    if parent_column != "parent_image_id":
        raise ValueError("Mask parent ID must be explicit")
    rows = []
    for row in masks.to_dicts():
        parent = aliases[row[parent_column]]
        group, part = assignments[parent]
        rows.append(
            {
                **row,
                "representative_parent_id": parent,
                "group_id": group,
                "split": part,
                "license": provenance["license"],
                "source_usage_status_v03": row.get("usage_status"),
                "usage_status": "research_rights_verified_extension_pending",
                "photo_only_test_input": False,
            }
        )
    pl.DataFrame(rows).write_parquet(new / "mask_parent_groups.parquet")
    write_json(
        reports / "catalogue_summary.json",
        {
            "photographs": len(frame),
            "global_unique_sha256": frame["image_hash"].n_unique(),
            "datasets": sorted(frame["dataset"].unique().to_list()),
            "mask_assets": len(masks),
            "all_masks_bound_to_parent_group": True,
            "photo_only_test_masks_allowed": False,
            "quarantined_photographs": frame.filter(pl.col("usage_status") == "quarantine").height,
        },
    )
    # Reuse unchanged photo-quality observations, explicitly preserving their date/version.
    (current / "audit").mkdir(parents=True, exist_ok=True)
    for filename in ["audit.json", "duplicate_candidates.json"]:
        shutil.copyfile(previous / "audit" / filename, current / "audit" / filename)
    shutil.copyfile(new / "unified_catalogue.parquet", current / "audit/catalogue.parquet")
    summary = json.loads((previous / "data_summary.json").read_text(encoding="utf-8"))
    summary.update(
        {
            "version": "0.4.0",
            "photo_quality_evidence_reused_from": "0.3.0",
            "mask_research_rights_verified": True,
            "split_frozen": False,
        }
    )
    write_json(current / "data_summary.json", summary)
    write_json(Path("reports/shareable/data_summary.json"), summary)
    figures(reports, splits, reports / "figures")
    write_json(
        reports / "finalization_execution.json",
        {
            "version": "0.4.0",
            "synthetic": False,
            "source_catalogue_sha256": sha256(catalogue),
            "unified_catalogue_sha256": sha256(new / "unified_catalogue.parquet"),
            "split_manifest_sha256": sha256(selected / "split_manifest.json"),
            "p3_package_verified": True,
            "human_decisions_created": 0,
            "split_frozen": False,
            "trained_models": [],
            "official_model_metrics": None,
            "photo_quality_audit_reused_from": "0.3.0; SHA reverified separately",
        },
    )
    print("Finalisation locale 0.4.0 exécutée; aucun gel, entraînement ou résultat clinique.")


if __name__ == "__main__":
    main()
