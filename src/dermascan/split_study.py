"""Compare candidate split quality only, never model scores or test performance."""

import json
from collections import Counter
from pathlib import Path
from typing import Any

import numpy as np
import polars as pl

from dermascan.data import identity_groups
from dermascan.io import sha256, write_json
from dermascan.pair_review import conservative_constraints
from dermascan.split import freeze_split


def compare_strategies(catalogue: Path, pairs_path: Path, output: Path) -> dict[str, Any]:
    frame = pl.read_parquet(catalogue)
    pairs = json.loads(pairs_path.read_text(encoding="utf-8"))
    unique = frame.sort("image_id").unique(subset=["image_hash"], keep="first", maintain_order=True)
    representative = dict(unique.select("image_hash", "image_id").iter_rows())
    aliases = {row["image_id"]: representative[row["image_hash"]] for row in frame.to_dicts()}
    remapped = []
    for pair in pairs:
        left, right = aliases[pair["left"]], aliases[pair["right"]]
        if left != right:
            remapped.append({**pair, "left": left, "right": right})
    definitions = [
        ("phash_guard_all_ids", frame, pairs, ("perceptual_hash",)),
        ("allhash_guard_all_ids", frame, pairs, ("perceptual_hash", "difference_hash")),
        ("allhash_guard_unique", unique, remapped, ("perceptual_hash", "difference_hash")),
    ]
    studies = {}
    output.mkdir(parents=True, exist_ok=True)
    for name, reference, candidates, methods in definitions:
        constrained = conservative_constraints(reference, candidates, methods=methods)
        destination = output / name
        manifest = freeze_split(constrained, destination, candidate=True)
        assignments = {}
        for part in ["train", "validation", "test"]:
            assignments.update(
                dict.fromkeys(pl.read_parquet(destination / f"{part}.parquet")["image_id"], part)
            )
        unresolved = [
            p
            for p in candidates
            if p["status"] == "review_required"
            and assignments[p["left"]] != assignments[p["right"]]
        ]
        components = Counter(identity_groups(constrained))
        fractions = {
            part: manifest["counts"][part]["images"] / len(reference)
            for part in ["train", "validation", "test"]
        }
        total = Counter(reference["original_label"])
        drift = {}
        for part in ["train", "validation", "test"]:
            counts = manifest["counts"][part]["classes"]
            n = manifest["counts"][part]["images"]
            drift[part] = 0.5 * sum(
                abs(counts.get(label, 0) / n - count / len(reference))
                for label, count in total.items()
            )
        studies[name] = {
            "images": len(reference),
            "unique_hashes": reference["image_hash"].n_unique(),
            "counts": manifest["counts"],
            "fractions": fractions,
            "class_total_variation": drift,
            "components": len(components),
            "largest_component_images": max(components.values()),
            "group_size_quantiles": {
                str(q): float(np.quantile(list(components.values()), q)) for q in [0.5, 0.9, 1]
            },
            "unconfirmed_cross_partition_pairs": len(unresolved),
            "unconfirmed_cross_by_priority": dict(Counter(p["priority"] for p in unresolved)),
            "removed_exact_alias_rows": len(frame) - len(reference),
            "model_metrics_used": False,
            "manifest_sha256": sha256(destination / "split_manifest.json"),
            "frozen": False,
        }
    selected = "allhash_guard_unique"
    if studies[selected]["unconfirmed_cross_partition_pairs"]:
        raise ValueError("Conservative candidate still has known unresolved cross-partition edges")
    result = {
        "studies": studies,
        "proposed_candidate": selected,
        "selection_basis": "Preserve all unique byte files, avoid duplicate weighting and co-locate every known hash-similarity edge; no model metrics.",
        "limitations": [
            "Large provisional components can contain unrelated lesions and reduce effective split flexibility.",
            "Co-location does not confirm shared patient/lesion identity. Unknown patient overlap remains possible.",
            "External candidates and pretraining contamination require separate review.",
        ],
        "human_protocol_approval": False,
        "previous_candidates_preserved": True,
    }
    write_json(output / "split_comparison.json", result)
    write_json(output / "exact_alias_map.json", aliases)
    return result
