"""Image audit and transitive identity groups for leakage prevention."""

import html
import json
import sqlite3
import time
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import cv2
import imagehash
import numpy as np
import plotly.graph_objects as go
import polars as pl
from PIL import Image, ImageOps
from PIL import __version__ as pillow_version

from dermascan.io import safe_path, sha256, write_json
from dermascan.schema import validate_metadata


def quality(path: Path, image_digest: str | None = None) -> dict[str, Any]:
    with Image.open(path) as image:
        image.verify()
    with Image.open(path) as image:
        rgb = ImageOps.exif_transpose(image).convert("RGB")
        # Audit a bounded thumbnail; no clinical quality claim.
        rgb.thumbnail((1024, 1024))
        gray = cv2.cvtColor(np.asarray(rgb), cv2.COLOR_RGB2GRAY)
        border = np.concatenate((gray[0], gray[-1], gray[:, 0], gray[:, -1]))
        return {
            "image_width": image.width,
            "image_height": image.height,
            "format": image.format,
            "file_bytes": path.stat().st_size,
            "image_hash": image_digest or sha256(path),
            "perceptual_hash": str(imagehash.phash(rgb)),
            "difference_hash": str(imagehash.dhash(rgb)),
            "blur_variance": float(cv2.Laplacian(gray, cv2.CV_64F).var()),
            "brightness": float(gray.mean()),
            "contrast": float(gray.std()),
            "underexposed_fraction": float((gray < 10).mean()),
            "overexposed_fraction": float((gray > 245).mean()),
            "dark_border_fraction": float((border < 10).mean()),
        }


def near_duplicates(
    rows: list[dict[str, Any]],
    distance: int = 4,
    hash_column: str = "perceptual_hash",
    max_candidates: int = 250_000,
) -> list[dict[str, Any]]:
    """BK-tree candidates, bounded Hamming distance; never automatically merge."""
    if not 0 <= distance <= 16:
        raise ValueError("Perceptual hash distance must be in [0,16]")
    tree: dict[str, Any] | None = None
    candidates = []
    for row in rows:
        if not row.get(hash_column):
            continue
        value = int(row[hash_column], 16)
        pending = [tree] if tree else []
        while pending:
            node = pending.pop()
            delta = (value ^ node["value"]).bit_count()
            if delta <= distance:
                for other in node["rows"]:
                    candidates.append(
                        {
                            "left": other["image_id"],
                            "right": row["image_id"],
                            "distance": delta,
                            "method": hash_column,
                            "cross_dataset": other.get("dataset") != row.get("dataset"),
                            "status": "exact"
                            if other["image_hash"] == row["image_hash"]
                            else "review_required",
                        }
                    )
                    if len(candidates) > max_candidates:
                        raise ValueError(
                            "Too many similar-image candidates; review smaller batches or lower the distance"
                        )
            pending.extend(
                child
                for edge, child in node["children"].items()
                if delta - distance <= edge <= delta + distance
            )
        if tree is None:
            tree = {"value": value, "rows": [row], "children": {}}
            continue
        node = tree
        while True:
            delta = (value ^ node["value"]).bit_count()
            if delta == 0:
                node["rows"].append(row)
                break
            if delta not in node["children"]:
                node["children"][delta] = {"value": value, "rows": [row], "children": {}}
                break
            node = node["children"][delta]
    return candidates


def audit(
    frame: pl.DataFrame,
    image_root: Path,
    output: Path,
    distance: int = 4,
    *,
    synthetic: bool = False,
) -> pl.DataFrame:
    started = time.perf_counter()
    validated = validate_metadata(frame)
    output.mkdir(parents=True, exist_ok=True)
    cache = sqlite3.connect(output / "quality_cache.sqlite3")
    cache.execute(
        "CREATE TABLE IF NOT EXISTS quality (key TEXT PRIMARY KEY, payload TEXT NOT NULL)"
    )
    protocol = f"quality-v2-pillow{pillow_version}-opencv{cv2.__version__}"
    cache_hits = 0
    rows = []
    errors = []
    for row in validated.to_dicts():
        # Never reuse stale image-derived fields from an earlier failed audit.
        for field in [
            "image_hash",
            "perceptual_hash",
            "difference_hash",
            "image_width",
            "image_height",
            "format",
            "file_bytes",
            "blur_variance",
            "brightness",
            "contrast",
            "underexposed_fraction",
            "overexposed_fraction",
            "dark_border_fraction",
            "quality_flags",
        ]:
            row.pop(field, None)
        try:
            path = safe_path(image_root, row["image_path"])
            if not path.is_file():
                raise FileNotFoundError("Image is missing")
            digest = sha256(path)
            key = protocol + ":" + digest
            cached = cache.execute("SELECT payload FROM quality WHERE key = ?", (key,)).fetchone()
            if cached:
                measurements = json.loads(cached[0])
                cache_hits += 1
            else:
                measurements = quality(path, digest)
                cache.execute(
                    "INSERT OR REPLACE INTO quality VALUES (?, ?)",
                    (key, json.dumps(measurements, allow_nan=False)),
                )
            row.update(measurements)
            row["audit_status"] = "readable"
            flags = []
            for key, flagged in {
                "blur_signal": row["blur_variance"] < 50,
                "dark_signal": row["brightness"] < 30,
                "bright_signal": row["brightness"] > 225,
                "border_signal": row["dark_border_fraction"] > 0.7,
            }.items():
                if flagged:
                    flags.append(key)
            row["quality_flags"] = ",".join(flags)
        except (OSError, ValueError, Image.DecompressionBombError) as error:
            row["audit_status"] = (
                "missing" if isinstance(error, FileNotFoundError) else "unreadable"
            )
            errors.append({"image_id": row["image_id"], "error": str(error)})
        rows.append(row)
        if len(rows) % 500 == 0:
            cache.commit()
            print(
                f"Audit: {len(rows)}/{len(validated)} images; {cache_hits} cache hits", flush=True
            )
    cache.commit()
    cache.close()
    output.mkdir(parents=True, exist_ok=True)
    result = pl.DataFrame(rows, infer_schema_length=None)
    result.write_parquet(output / "catalogue.parquet")
    hits = near_duplicates(rows, distance) + near_duplicates(rows, distance, "difference_hash")
    pairs: dict[tuple[str, str], dict[str, Any]] = {}
    for hit in hits:
        pair = tuple(sorted([hit["left"], hit["right"]]))
        item = pairs.setdefault(
            pair,
            {
                "left": pair[0],
                "right": pair[1],
                "status": hit["status"],
                "cross_dataset": hit["cross_dataset"],
                "distances": {},
            },
        )
        item["distances"][hit["method"]] = hit["distance"]
    candidates = list(pairs.values())
    for item in candidates:
        item["priority"] = (
            "both_hashes"
            if len(item["distances"]) == 2
            else "phash_only"
            if "perceptual_hash" in item["distances"]
            else "dhash_only"
        )
    hashes: dict[str, list[str]] = defaultdict(list)
    for row in rows:
        if row.get("image_hash"):
            hashes[row["image_hash"]].append(row["image_id"])
    labels_by_id = {row["image_id"]: row["original_label"] for row in rows}
    summary = {
        "schema_version": "1.0",
        "synthetic": synthetic,
        "total_images": len(rows),
        "readable_images": sum(r["audit_status"] == "readable" for r in rows),
        "status": dict(Counter(r["audit_status"] for r in rows)),
        "exact_duplicate_groups": [ids for ids in hashes.values() if len(ids) > 1],
        "near_duplicate_candidates": sum(
            item["status"] == "review_required" for item in candidates
        ),
        "similarity_hits_by_method": dict(Counter(hit["method"] for hit in hits)),
        "similarity_pairs_by_priority": dict(Counter(item["priority"] for item in candidates)),
        "errors": errors,
        "distributions": {
            key: dict(
                Counter(
                    "unknown" if r.get(key) is None or r.get(key) == "" else str(r[key])
                    for r in rows
                )
            )
            for key in [
                "original_label",
                "dataset",
                "image_type",
                "skin_tone",
                "source_age",
                "source_sex",
                "source_localization",
            ]
        },
        "missing_metadata": {
            key: sum(r.get(key) is None for r in rows)
            for key in ["patient_id", "lesion_id", "skin_tone", "standardized_label", "risk_label"]
        },
        "images_per_identity": {
            field: dict(Counter(f"{row['dataset']}:{row[field]}" for row in rows if row.get(field)))
            for field in ["patient_id", "lesion_id"]
        },
        "numeric_summary": {
            field: {
                "min": float(min(values)),
                "median": float(np.median(values)),
                "max": float(max(values)),
            }
            for field in ["image_width", "image_height", "brightness", "blur_variance"]
            if (values := [row[field] for row in rows if row.get(field) is not None])
        },
        "dimensions": dict(
            Counter(
                f"{row['image_width']}x{row['image_height']}"
                for row in rows
                if row.get("image_width")
            )
        ),
        "quality_flag_counts": dict(
            Counter(
                flag for row in rows for flag in row.get("quality_flags", "").split(",") if flag
            )
        ),
        "performance": {
            "wall_seconds": time.perf_counter() - started,
            "cache_hits": cache_hits,
            "quality_decodes": sum(row["audit_status"] == "readable" for row in rows) - cache_hits,
            "cache_protocol": protocol,
        },
        "annotation_conflicts": [
            ids
            for ids in hashes.values()
            if len({labels_by_id[identifier] for identifier in ids}) > 1
        ],
        "limitations": [
            "Readability is not clinical usability.",
            "Quality indicators are review signals; no automatic deletion.",
            "No inference of skin tone, ethnicity, hair or diagnostic artifacts.",
            "Absent annotations and missing images remain visible.",
        ],
    }
    write_json(output / "audit.json", summary)
    write_json(output / "duplicate_candidates.json", candidates)
    text = (
        "# Audit des données\n\n"
        + f"{len(rows)} images référencées, {summary['readable_images']} lisibles.\n\n"
    )
    text += "Les signaux de qualité nécessitent une revue humaine. Aucune image supprimée.\n\n"
    text += "```json\n" + json.dumps(summary, ensure_ascii=False, indent=2) + "\n```\n"
    (output / "audit.md").write_text(text, encoding="utf-8")
    (output / "audit.html").write_text(
        "<!doctype html><meta charset='utf-8'><title>Audit P2</title><pre>"
        + html.escape(text)
        + "</pre>",
        encoding="utf-8",
    )
    distribution = summary["distributions"]["original_label"]
    figure = go.Figure(go.Bar(x=list(distribution), y=list(distribution.values())))
    figure.update_layout(
        title="Distribution des annotations originales",
        xaxis_title="Catégorie source",
        yaxis_title="Images référencées",
    )
    figure.write_html(output / "label_distribution.html", include_plotlyjs=True)
    from dermascan.audit_report import render_audit

    render_audit(summary, output)
    return result


def identity_groups(frame: pl.DataFrame) -> list[str]:
    """Union all known patient, lesion, exact and reviewed duplicate relations."""
    rows = frame.to_dicts()
    parent = list(range(len(rows)))

    def find(index: int) -> int:
        while parent[index] != index:
            parent[index] = parent[parent[index]]
            index = parent[index]
        return index

    seen: dict[tuple[str, ...], int] = {
        ("augmentation_parent_id", str(row["image_id"])): index for index, row in enumerate(rows)
    }
    for index, row in enumerate(rows):
        for field in [
            "patient_id",
            "lesion_id",
            "image_hash",
            "duplicate_group",
            "augmentation_parent_id",
            "split_constraint_group",
            "confirmed_relation_group",
        ]:
            value = row.get(field)
            if value is None or str(value).strip() == "":
                continue
            # Hashes and human-reviewed duplicate groups cross dataset boundaries.
            key: tuple[str, ...] = (
                (field, str(value))
                if field
                in {
                    "image_hash",
                    "duplicate_group",
                    "augmentation_parent_id",
                    "split_constraint_group",
                    "confirmed_relation_group",
                }
                else (field, row["dataset"], str(value))
            )
            if field == "lesion_id" and row["dataset"] == "pad_ufes_20":
                # The unverified PAD mirror repeats lesion numbers across patients.
                # Scope these provisional relations without asserting publisher semantics.
                if not row.get("patient_id"):
                    continue
                key = (field, row["dataset"], str(row["patient_id"]), str(value))
            if key in seen:
                parent[find(index)] = find(seen[key])
            else:
                seen[key] = index
    components: dict[int, list[str]] = defaultdict(list)
    for index, row in enumerate(rows):
        components[find(index)].append(row["image_id"])
    return [min(components[find(i)]) for i in range(len(rows))]
