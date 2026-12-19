"""Local unified metadata, overlap evidence, and reversible cleaning ledgers."""

from pathlib import Path
from typing import Any, cast

import polars as pl

from dermascan.io import read_table, write_json
from dermascan.schema import validate_metadata


def unify(inputs: list[Path], output: Path) -> dict[str, Any]:
    if not inputs:
        raise ValueError("Provide at least one audited catalogue")
    frames = [validate_metadata(read_table(path)) for path in inputs]
    frame = validate_metadata(pl.concat(frames, how="diagonal_relaxed"))
    output.mkdir(parents=True, exist_ok=True)
    frame.write_parquet(output / "unified_catalogue.parquet")
    groups = []
    if "image_hash" in frame.columns:
        for digest, subset in frame.filter(pl.col("image_hash").is_not_null()).group_by(
            "image_hash"
        ):
            if len(subset) > 1:
                groups.append(
                    {
                        "sha256": digest[0],
                        "image_ids": subset["image_id"].to_list(),
                        "datasets": sorted(set(subset["dataset"])),
                        "cross_dataset": subset["dataset"].n_unique() > 1,
                    }
                )
    summary = {
        "schema_version": "1.1",
        "name": "DermaScanAI Unified Dataset",
        "images": len(frame),
        "datasets": dict(frame["dataset"].value_counts().iter_rows()),
        "quarantined_images": frame.filter(pl.col("usage_status") == "quarantine").height,
        "exact_duplicate_groups": groups,
        "inputs": [str(path) for path in inputs],
        "limitations": [
            "A unified catalogue is an index, not permission to mix external images into training.",
            "Perceptual similarity and unverifiable original IDs require manual review.",
        ],
    }
    write_json(output / "unified_manifest.json", summary)
    return summary


def apply_decisions(
    catalogue: pl.DataFrame, decisions: pl.DataFrame, output: Path
) -> dict[str, Any]:
    required = {"image_id", "decision", "reason", "reviewer", "date"}
    if not required.issubset(decisions.columns):
        raise ValueError(f"Cleaning decisions require {sorted(required)}")
    if decisions["image_id"].n_unique() != len(decisions):
        raise ValueError("An image may have only one cleaning decision in this ledger version")
    if not set(decisions["image_id"]).issubset(set(catalogue["image_id"])):
        raise ValueError("Cleaning ledger refers to unknown images")
    for row in decisions.to_dicts():
        if row["decision"] not in {"keep", "exclude", "confirm_duplicate"} or not all(
            isinstance(row[key], str) and row[key].strip() for key in ["reason", "reviewer", "date"]
        ):
            raise ValueError("Every decision requires keep/exclude, reason, reviewer, and date")
        if row["decision"] == "confirm_duplicate" and not row.get("duplicate_group"):
            raise ValueError("A confirmed duplicate decision requires duplicate_group")
    if "duplicate_group" in decisions.columns:
        confirmed = decisions.filter(pl.col("decision") == "confirm_duplicate")
        if (
            len(confirmed)
            and cast(int, confirmed.group_by("duplicate_group").len()["len"].min()) < 2
        ):
            raise ValueError("A confirmed duplicate group must document at least two images")
        if (
            "duplicate_group" in catalogue.columns
            and catalogue["duplicate_group"].drop_nulls().len()
        ):
            raise ValueError(
                "Merge existing duplicate relationships explicitly before replacing a ledger"
            )
        if "duplicate_group" in catalogue.columns:
            catalogue = catalogue.drop("duplicate_group")
    annotated = catalogue.join(decisions, on="image_id", how="left", maintain_order="left")
    output.mkdir(parents=True, exist_ok=True)
    excluded = annotated.filter(pl.col("decision") == "exclude")
    retained = annotated.filter(
        pl.col("decision").is_null() | pl.col("decision").is_in(["keep", "confirm_duplicate"])
    )
    retained.write_parquet(output / "retained.parquet")
    excluded.write_parquet(output / "excluded.parquet")
    decisions.write_parquet(output / "decision_ledger.parquet")
    summary = {
        "input_images": len(catalogue),
        "retained_images": len(retained),
        "excluded_images": len(excluded),
        "raw_images_deleted": 0,
    }
    write_json(output / "cleaning_manifest.json", summary)
    return summary
