"""Image audit and transitive identity groups for leakage prevention."""

import html
import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import cv2
import imagehash
import numpy as np
import plotly.graph_objects as go
import polars as pl
from PIL import Image, ImageOps

from dermascan.io import safe_path, sha256, write_json
from dermascan.schema import validate_metadata


def quality(path: Path) -> dict[str, Any]:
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
            "image_hash": sha256(path),
            "perceptual_hash": str(imagehash.phash(rgb)),
            "blur_variance": float(cv2.Laplacian(gray, cv2.CV_64F).var()),
            "brightness": float(gray.mean()),
            "contrast": float(gray.std()),
            "underexposed_fraction": float((gray < 10).mean()),
            "overexposed_fraction": float((gray > 245).mean()),
            "dark_border_fraction": float((border < 10).mean()),
        }


def near_duplicates(rows: list[dict[str, Any]], distance: int = 4) -> list[dict[str, Any]]:
    """BK-tree candidates, bounded Hamming distance; never automatically merge."""
    if not 0 <= distance <= 16:
        raise ValueError("Perceptual hash distance must be in [0,16]")
    tree: dict[str, Any] | None = None
    candidates = []
    for row in rows:
        if not row.get("perceptual_hash"):
            continue
        value = int(row["perceptual_hash"], 16)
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
                            "status": "exact"
                            if other["image_hash"] == row["image_hash"]
                            else "review_required",
                        }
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


def audit(frame: pl.DataFrame, image_root: Path, output: Path, distance: int = 4) -> pl.DataFrame:
    validated = validate_metadata(frame)
    rows = []
    errors = []
    for row in validated.to_dicts():
        try:
            path = safe_path(image_root, row["image_path"])
            if not path.is_file():
                raise FileNotFoundError("Image is missing")
            row.update(quality(path))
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
    output.mkdir(parents=True, exist_ok=True)
    result = pl.DataFrame(rows, infer_schema_length=None)
    result.write_parquet(output / "catalogue.parquet")
    candidates = near_duplicates(rows, distance)
    hashes: dict[str, list[str]] = defaultdict(list)
    for row in rows:
        if row.get("image_hash"):
            hashes[row["image_hash"]].append(row["image_id"])
    labels_by_id = {row["image_id"]: row["original_label"] for row in rows}
    summary = {
        "schema_version": "1.0",
        "total_images": len(rows),
        "readable_images": sum(r["audit_status"] == "readable" for r in rows),
        "status": dict(Counter(r["audit_status"] for r in rows)),
        "exact_duplicate_groups": [ids for ids in hashes.values() if len(ids) > 1],
        "near_duplicate_candidates": len(candidates),
        "errors": errors,
        "distributions": {
            key: dict(Counter(str(r.get(key) or "unknown") for r in rows))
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

    seen: dict[tuple[str, ...], int] = {}
    for index, row in enumerate(rows):
        for field in ["patient_id", "lesion_id", "image_hash", "duplicate_group"]:
            value = row.get(field)
            if value is None or str(value).strip() == "":
                continue
            # Hashes and human-reviewed duplicate groups cross dataset boundaries.
            key = (
                (field, str(value))
                if field in {"image_hash", "duplicate_group"}
                else (field, row["dataset"], str(value))
            )
            if key in seen:
                parent[find(index)] = find(seen[key])
            else:
                seen[key] = index
    components: dict[int, list[str]] = defaultdict(list)
    for index, row in enumerate(rows):
        components[find(index)].append(row["image_id"])
    return [min(components[find(i)]) for i in range(len(rows))]
