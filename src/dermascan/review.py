"""Prioritize unconfirmed similarity pairs before approving a real test split."""

import json
from collections import Counter
from pathlib import Path
from typing import Any

import polars as pl

from dermascan.io import sha256, write_json
from dermascan.split import verify_split


def review_candidates(candidates: Path, split_directory: Path, output: Path) -> dict[str, Any]:
    verify_split(split_directory)
    assignments = {}
    for name in ["train", "validation", "test", "external"]:
        frame = pl.read_parquet(split_directory / f"{name}.parquet")
        assignments.update({identifier: name for identifier in frame["image_id"]})
    pairs = json.loads(candidates.read_text(encoding="utf-8"))
    rows = []
    for pair in pairs:
        if pair["left"] not in assignments or pair["right"] not in assignments:
            raise ValueError("Candidate IDs are absent from this version of the split")
        rows.append(
            {
                **pair,
                "left_split": assignments[pair["left"]],
                "right_split": assignments[pair["right"]],
                "cross_split": assignments[pair["left"]] != assignments[pair["right"]],
            }
        )
    unresolved = [row for row in rows if row["status"] == "review_required"]
    summary = {
        "candidate_file_sha256": sha256(candidates),
        "split_manifest_sha256": sha256(split_directory / "split_manifest.json"),
        "unconfirmed_pairs": len(unresolved),
        "unconfirmed_cross_split_pairs": sum(row["cross_split"] for row in unresolved),
        "cross_split_by_priority": dict(
            Counter(row.get("priority", "single_hash") for row in unresolved if row["cross_split"])
        ),
        "confirmed_exact_cross_split_pairs": sum(
            row["cross_split"] for row in rows if row["status"] == "exact"
        ),
        "team_decision_required": bool(unresolved),
        "limitation": "Known grouping checks do not resolve perceptual candidates. Review high-priority pairs, document exclusions or confirmed groups, then generate a new candidate version before approval.",
    }
    output.mkdir(parents=True, exist_ok=True)
    write_json(output / "candidate_review_summary.json", summary)
    write_json(output / "candidate_review_pairs.json", rows)
    return summary
