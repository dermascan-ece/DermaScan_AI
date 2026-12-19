"""A/B/C comparison using only split quality, with no manufactured reviewed B."""

import json
from collections import Counter
from pathlib import Path
from typing import Any

import polars as pl

from dermascan.data import identity_groups
from dermascan.io import fingerprint, sha256, write_json
from dermascan.pair_review import conservative_constraints
from dermascan.review_store import RELATED, apply_consensus
from dermascan.split import freeze_split, verify_split


def quality(directory: Path, source: pl.DataFrame) -> dict[str, Any]:
    manifest = verify_split(directory)
    frames = {
        p: pl.read_parquet(directory / f"{p}.parquet") for p in ["train", "validation", "test"]
    }
    frame = pl.concat(list(frames.values()))
    original = Counter(source["original_label"])
    test = frames["test"]
    return {
        "counts": manifest["counts"],
        "included_images": len(frame),
        "excluded_images": len(source) - len(frame),
        "excluded_fraction": 1 - len(frame) / len(source),
        "largest_group": max(Counter(identity_groups(frame)).values()),
        "publisher_lesion_ids": frame["lesion_id"].n_unique(),
        "test_lesion_ids": test["lesion_id"].n_unique(),
        "test_class_total_variation": 0.5
        * sum(
            abs(test["original_label"].to_list().count(k) / len(test) - v / len(source))
            for k, v in original.items()
        )
        if len(test)
        else None,
        "test_rare_class_counts": {
            k: len(test.filter(pl.col("original_label") == k))
            for k, v in original.items()
            if v < 500
        },
        "manifest_sha256": sha256(directory / "split_manifest.json"),
        "frozen": False,
        "patient_independence_verified": False,
        "model_metrics_used": False,
    }


def compare_closure(
    candidate: Path,
    pairs_path: Path,
    ranked_path: Path,
    consensus: list[dict[str, Any]],
    output: Path,
) -> dict[str, Any]:
    source_manifest = verify_split(candidate)
    source = pl.concat(
        [pl.read_parquet(candidate / f"{p}.parquet") for p in ["train", "validation", "test"]]
    )
    pairs = json.loads(pairs_path.read_text(encoding="utf-8"))
    ranked = json.loads(ranked_path.read_text(encoding="utf-8"))
    output.mkdir(parents=True, exist_ok=True)
    studies = {"A_conservative_existing": quality(candidate, source)}
    eligible = [
        c
        for c in consensus
        if c["status"] == "agreed" and c.get("decision") in RELATED | {"independent", "quarantine"}
    ]
    if not eligible:
        studies["B_after_actual_review"] = {
            "status": "blocked_no_actual_agreed_decisions",
            "generated": False,
        }
    else:
        clean = source.drop(
            [c for c in ["split_constraint_group", "group_id", "split"] if c in source.columns]
        )
        clean = apply_consensus(clean, consensus).filter(pl.col("usage_status") == "reviewed")
        independent = {
            frozenset([c["left"], c["right"]]) for c in eligible if c["decision"] == "independent"
        }
        active = [p for p in pairs if frozenset([p["left"], p["right"]]) not in independent]
        constrained = conservative_constraints(
            clean, active, methods=("perceptual_hash", "difference_hash")
        )
        destination = output / "B_after_actual_review"
        freeze_split(constrained, destination, candidate=True)
        studies["B_after_actual_review"] = {
            **quality(destination, source),
            "generated": True,
            "actual_agreed_pairs": len(eligible),
        }
    unresolved = {frozenset([p["left"], p["right"]]) for p in ranked}
    unresolved -= {
        frozenset([c["left"], c["right"]]) for c in eligible if c["decision"] != "quarantine"
    }
    ids = set().union(*unresolved) if unresolved else set()
    groups = set(source.filter(pl.col("image_id").is_in(ids))["group_id"])
    excluded = source.filter(
        pl.col("split").is_in(["validation", "test"]) & pl.col("group_id").is_in(groups)
    )
    c = source.filter(~pl.col("image_id").is_in(excluded["image_id"]))
    destination = output / "C_exclude_unresolved_from_evaluation"
    if destination.exists() and verify_split(destination)["request"]["catalogue"] != fingerprint(
        c.to_dicts()
    ):
        raise ValueError("Split study inputs changed; use a new documented version directory")
    if not destination.exists():
        destination.mkdir()
        files = {}
        counts = {}
        for part in ["train", "validation", "test", "external"]:
            subset = c.filter(pl.col("split") == part)
            subset.write_parquet(destination / f"{part}.parquet")
            files[part + ".parquet"] = sha256(destination / f"{part}.parquet")
            counts[part] = {
                "images": len(subset),
                "groups": subset["group_id"].n_unique(),
                "classes": dict(Counter(subset["original_label"])),
            }
        write_json(
            destination / "split_manifest.json",
            {
                **source_manifest,
                "files": files,
                "counts": counts,
                "request": {
                    **source_manifest["request"],
                    "catalogue": fingerprint(c.to_dicts()),
                    "exclusion_policy": "all_evaluation_groups_incident_to_unresolved_v04_review_edges",
                },
                "frozen": False,
                "status": "candidate_exclusion_sensitivity_analysis",
            },
        )
    excluded.write_parquet(destination / "excluded_private.parquet")
    studies["C_exclude_unresolved_from_evaluation"] = {
        **quality(destination, source),
        "policy": "Exclude whole candidate groups from validation/test if incident to an unresolved pair of the pre-existing 7030-case queue; leave train unchanged.",
        "excluded_by_class": dict(Counter(excluded["original_label"])),
        "selection_bias_warning": "The test omits visually ambiguous cases and may be easier; cannot claim representative clinical performance.",
    }
    result = {
        "version": "0.5.0",
        "studies": studies,
        "recommended_candidate": "A_conservative_existing",
        "reason": "A retains the audited population and all known suspect links; B awaits real review, C changes evaluation selection and reduces effective sample sizes.",
        "team_approval_required": True,
        "model_performance_used": False,
        "independent_patient_or_lesion_count": "Not identifiable from source lesion IDs alone; patient IDs absent.",
        "known_cross_partition_pairs": 0,
    }
    write_json(output / "split_comparison.json", result)
    return result
