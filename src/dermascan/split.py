"""Reproducible, frozen grouped splits with cross-dataset leakage checks."""

import json
import shutil
import tempfile
from collections import Counter
from pathlib import Path
from typing import Any

import numpy as np
import polars as pl
from sklearn.model_selection import GroupShuffleSplit

from dermascan.data import identity_groups
from dermascan.io import fingerprint, safe_path, sha256, write_json
from dermascan.schema import validate_metadata


def verify_split(output: Path, require_frozen: bool = False) -> dict[str, Any]:
    manifest = json.loads((output / "split_manifest.json").read_text(encoding="utf-8"))
    expected = {"train.parquet", "validation.parquet", "test.parquet", "external.parquet"}
    if set(manifest["files"]) != expected:
        raise ValueError(
            "Split manifest must contain exactly the four expected local Parquet files"
        )
    for name, digest in manifest["files"].items():
        if sha256(safe_path(output, name)) != digest:
            raise ValueError(f"Frozen split modified: {name}")
    frames = [pl.read_parquet(output / name) for name in sorted(expected)]
    for name, frame in zip(sorted(expected), frames, strict=True):
        part = name.removesuffix(".parquet")
        counts = manifest["counts"][part]
        if (
            (len(frame) and set(frame["split"]) != {part})
            or counts["images"] != len(frame)
            or counts["groups"] != frame["group_id"].n_unique()
            or counts["classes"] != dict(Counter(frame["original_label"]))
        ):
            raise ValueError("Split distributions or partition tags differ from the manifest")
    combined = pl.concat(frames, how="vertical")
    if combined["image_id"].n_unique() != len(combined):
        raise ValueError("Image ID overlap between split files")
    checked = combined.with_columns(pl.Series("known_group", identity_groups(combined)))
    if checked.group_by("known_group").agg(pl.col("split").n_unique())["split"].max() != 1:
        raise ValueError("Known identity leakage across split files")
    if require_frozen and not manifest.get("frozen"):
        raise ValueError(
            "Candidate split is not approved by the team; final evaluation is forbidden"
        )
    if manifest.get("synthetic") is True and set(combined["image_type"]) != {"synthetic"}:
        raise ValueError("Synthetic mode cannot cover non-synthetic image types")
    if manifest.get("frozen") and manifest.get("synthetic") is not True:
        from dermascan.freeze_protocol import verify_freeze_seal

        verify_freeze_seal(output, manifest)
    return manifest


def _holdout(
    labels: np.ndarray, groups: np.ndarray, fraction: float, seed: int
) -> tuple[np.ndarray, np.ndarray]:
    if len(set(groups)) < 2:
        raise ValueError("Insufficient independent groups for a split")
    best = None
    best_score = float("inf")
    classes = np.unique(labels)
    for left, right in GroupShuffleSplit(n_splits=128, test_size=fraction, random_state=seed).split(
        labels, labels, groups
    ):
        score = abs(len(right) / len(labels) - fraction)
        for value in classes:
            target = np.mean(labels == value)
            score += abs(np.mean(labels[right] == value) - target)
            score += abs(np.mean(labels[left] == value) - target)
            score += 10 * (not np.any(labels[left] == value) or not np.any(labels[right] == value))
        if score < best_score:
            best, best_score = (left, right), score
    if best is None:
        raise ValueError("No valid split")
    return best


def freeze_split(
    frame: pl.DataFrame,
    output: Path,
    seed: int = 42,
    validation_fraction: float = 0.15,
    test_fraction: float = 0.15,
    candidate: bool = False,
    *,
    synthetic: bool = False,
) -> dict[str, Any]:
    if not (
        0 < validation_fraction < 1
        and 0 < test_fraction < 1
        and validation_fraction + test_fraction < 1
    ):
        raise ValueError("Validation and test fractions must be positive and sum to less than one")
    frame = validate_metadata(frame).sort("image_id")
    if synthetic and set(frame["image_type"]) != {"synthetic"}:
        raise ValueError("Explicit synthetic mode requires synthetic image types")
    if not candidate and not synthetic:
        raise ValueError("Real data require a candidate then the explicit freeze-test protocol")
    rows = frame.to_dicts()
    for row in rows:
        if row.get("usage_status") == "quarantine":
            raise ValueError("Quarantined data cannot enter a training or evaluation split")
        if row.get("audit_status") != "readable" or not row.get("image_hash"):
            raise ValueError(
                "Split requires a readable, SHA-256-audited catalogue; review exclusions explicitly"
            )
        if row["role"] == "internal" and not (row.get("patient_id") or row.get("lesion_id")):
            raise ValueError(
                "Internal rows require patient_id or lesion_id; image-wise fallback is forbidden"
            )
    groups = identity_groups(frame)
    frame = frame.with_columns(pl.Series("group_id", groups))
    roles: dict[str, set[str]] = {}
    for group, row in zip(groups, rows, strict=True):
        roles.setdefault(group, set()).add(row["role"])
    if any(len(values) > 1 for values in roles.values()):
        raise ValueError(
            "Known overlap between internal and external datasets; resolve before splitting"
        )
    request = {
        "catalogue": fingerprint(frame.to_dicts()),
        "seed": seed,
        "validation_fraction": validation_fraction,
        "test_fraction": test_fraction,
        "candidate": candidate,
    }
    if output.exists():
        manifest = verify_split(output)
        if manifest["request"] != request:
            raise ValueError(
                "Frozen split already exists with different inputs; use a new version directory"
            )
        return manifest
    internal = frame.filter(pl.col("role") == "internal")
    if internal.is_empty():
        raise ValueError("No internal observations")
    labels = internal["original_label"].to_numpy()
    group_array = internal["group_id"].to_numpy()
    if len(set(group_array)) < 3:
        raise ValueError("At least three independent groups are required")
    development, test = _holdout(labels, group_array, test_fraction, seed)
    train_local, val_local = _holdout(
        labels[development],
        group_array[development],
        validation_fraction / (1 - test_fraction),
        seed + 1,
    )
    assignments = np.full(len(internal), "test", dtype=object)
    assignments[development[train_local]] = "train"
    assignments[development[val_local]] = "validation"
    internal = internal.with_columns(pl.Series("split", assignments.tolist()))
    external = frame.filter(pl.col("role") == "external").with_columns(
        pl.lit("external").alias("split")
    )
    combined = pl.concat([internal, external], how="vertical")
    if combined.group_by("group_id").agg(pl.col("split").n_unique())["split"].max() != 1:
        raise AssertionError("Group leakage")
    output.parent.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix="split-", dir=output.parent))
    try:
        files = {}
        counts: dict[str, Any] = {}
        warnings = []
        for name in ["train", "validation", "test", "external"]:
            subset = combined.filter(pl.col("split") == name)
            subset.write_parquet(staging / f"{name}.parquet")
            files[f"{name}.parquet"] = sha256(staging / f"{name}.parquet")
            counts[name] = {
                "images": len(subset),
                "groups": subset["group_id"].n_unique(),
                "classes": dict(subset["original_label"].value_counts().iter_rows()),
            }
            if name != "external" and len(counts[name]["classes"]) < len(set(labels)):
                warnings.append(
                    f"{name}: at least one class is absent; review rare groups before training"
                )
        manifest = {
            "synthetic": synthetic,
            "schema_version": "1.0",
            "request": request,
            "files": files,
            "counts": counts,
            "warnings": warnings,
            "frozen": not candidate,
            "status": "candidate_pending_team_review" if candidate else "frozen",
            "limitations": [
                "No known overlap is not proof of unknown patient independence.",
                "Proportions are approximate under grouping constraints.",
            ],
        }
        write_json(staging / "split_manifest.json", manifest)
        (staging / "split_report.md").write_text(
            (
                "# Découpage candidat - revue d’équipe en attente\n\n"
                if candidate
                else "# Découpage figé\n\n"
            )
            + "Ne pas ajuster modèle, calibration ou seuils sur test.\n\n```json\n"
            + json.dumps(manifest, indent=2, ensure_ascii=False)
            + "\n```",
            encoding="utf-8",
        )
        staging.rename(output)
    except Exception:
        shutil.rmtree(staging)
        raise
    return manifest


def approve_split(output: Path, review_file: Path) -> dict[str, Any]:
    manifest = verify_split(output)
    frame = pl.read_parquet(output / "train.parquet")
    if manifest.get("synthetic") is not True or set(frame["image_type"]) != {"synthetic"}:
        raise ValueError(
            "Real data require freeze-test with a hash-bound protocol and two approvals"
        )
    review = json.loads(review_file.read_text(encoding="utf-8"))
    reviewers = review.get("reviewers", [])
    criteria = [
        "grouping_reviewed",
        "duplicates_reviewed",
        "licenses_reviewed",
        "external_independence_reviewed",
    ]
    if len({str(name).strip().casefold() for name in reviewers}) < 2 or not all(
        isinstance(name, str) and name.strip() for name in reviewers
    ):
        raise ValueError("Two distinct named team reviewers are required")
    if not all(review.get(key) is True for key in criteria) or not review.get("notes"):
        raise ValueError(
            "Review must explicitly document every scientific criterion and decision notes"
        )
    if manifest.get("frozen"):
        raise ValueError("Split is already frozen; do not alter its approval record")
    manifest.update(
        frozen=True,
        status="frozen_after_team_review",
        approval=review,
        approval_sha256=sha256(review_file),
    )
    write_json(output / "split_manifest.json", manifest)
    return manifest
