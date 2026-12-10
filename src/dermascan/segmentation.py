"""Mask morphology and segmentation metrics; no use of true masks in photo-only tests."""

import json
from pathlib import Path
from typing import Any

import cv2
import numpy as np
import polars as pl
from PIL import Image

from dermascan.io import sha256, write_json


def segmentation_metrics(truth: np.ndarray, prediction: np.ndarray) -> dict[str, Any]:
    if truth.shape != prediction.shape or truth.ndim != 2 or truth.size == 0:
        raise ValueError("Segmentation arrays must have matching non-empty 2-D shapes")
    if not np.isfinite(truth).all() or not np.isfinite(prediction).all():
        raise ValueError("Segmentation masks must contain finite values")
    if not set(np.unique(truth)).issubset({0, 1, 255}) or not set(np.unique(prediction)).issubset(
        {0, 1, 255}
    ):
        raise ValueError("Provide binary masks, with an explicit prediction threshold upstream")
    y, p = truth > 0, prediction > 0
    tp = int((y & p).sum())
    fp = int((~y & p).sum())
    fn = int((y & ~p).sum())
    tn = int((~y & ~p).sum())

    def divide(a, b):
        return float(a / b) if b else None

    both_empty = not y.any() and not p.any()
    return {
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "tn": tn,
        "dice": divide(2 * tp, 2 * tp + fp + fn),
        "iou": divide(tp, tp + fp + fn),
        "precision": divide(tp, tp + fp),
        "recall": divide(tp, tp + fn),
        "pixel_accuracy": divide(tp + tn, y.size),
        "reference_foreground_pixels": int(y.sum()),
        "predicted_foreground_pixels": int(p.sum()),
        "both_empty": both_empty,
        "empty_convention": "Dice/IoU null when both masks are empty; report empty counts separately",
    }


def mask_morphology(mask: np.ndarray) -> dict[str, Any]:
    if mask.ndim != 2 or not mask.size or not set(np.unique(mask)).issubset({0, 1, 255}):
        raise ValueError("Morphology requires a non-empty binary single-channel mask")
    binary = (mask > 0).astype(np.uint8)
    n, _, stats, centroids = cv2.connectedComponentsWithStats(binary, connectivity=8)
    foreground = int(binary.sum())
    ys, xs = np.where(binary)
    components = n - 1
    return {
        "width": int(binary.shape[1]),
        "height": int(binary.shape[0]),
        "foreground_pixels": foreground,
        "foreground_fraction": float(binary.mean()),
        "empty": foreground == 0,
        "all_foreground": foreground == binary.size,
        "centroid_xy": [float(xs.mean()), float(ys.mean())] if foreground else None,
        "bounding_box_xyxy": [int(xs.min()), int(ys.min()), int(xs.max() + 1), int(ys.max() + 1)]
        if foreground
        else None,
        "connected_components": components,
        "largest_component_fraction": float(stats[1:, cv2.CC_STAT_AREA].max() / foreground)
        if foreground
        else None,
        "touches_image_border": bool(
            binary[0].any() or binary[-1].any() or binary[:, 0].any() or binary[:, -1].any()
        ),
        "anomaly_signals": [
            name
            for name, flag in [
                ("empty", not foreground),
                ("all_foreground", foreground == binary.size),
                ("multiple_components", components > 1),
            ]
            if flag
        ],
    }


def audit_mask_assets(
    mask_catalogue: Path,
    photographs: Path,
    root: Path,
    output: Path,
    provenance_file: Path | None = None,
) -> dict[str, Any]:
    masks = pl.read_parquet(mask_catalogue)
    verified = False
    if provenance_file:
        provenance = json.loads(provenance_file.read_text())
        verified = provenance.get("research_use_rights_verified") is True and provenance.get(
            "local_mask_catalogue_sha256"
        ) == sha256(mask_catalogue)
        if not verified:
            raise ValueError("Mask rights evidence does not match this catalogue")
    photos = {r["image_id"]: r for r in pl.read_parquet(photographs).to_dicts()}
    rows = []
    for i, record in enumerate(masks.to_dicts()):
        path = Path(record["storage_path"])
        if sha256(path) != record["sha256"]:
            raise ValueError("Mask content changed since verified acquisition")
        parent = photos.get(record["parent_image_id"])
        if parent is None:
            raise ValueError("Mask does not have a known parent photograph")
        with Image.open(path) as image:
            mask = np.asarray(image)
        morphology = mask_morphology(mask)
        row = {
            "mask_id": record["member"],
            "parent_image_id": record["parent_image_id"],
            "sha256": record["sha256"],
            "parent_lesion_id": parent.get("lesion_id"),
            "parent_group_required": True,
            "research_license": "CC BY-NC 4.0" if verified else None,
            "clinical_ground_truth_verified": False,
            **morphology,
            "dimensions_match_photo": (morphology["width"], morphology["height"])
            == (parent["image_width"], parent["image_height"]),
        }
        rows.append(row)
        if (i + 1) % 2000 == 0:
            print(f"Mask morphology {i + 1}/{len(masks)}", flush=True)
    output.mkdir(parents=True, exist_ok=True)
    frame = pl.DataFrame(rows)
    frame.write_parquet(output / "mask_morphology.parquet")
    result = {
        "masks": len(rows),
        "all_parents_matched": True,
        "dimension_mismatches": sum(not r["dimensions_match_photo"] for r in rows),
        "empty_masks": sum(r["empty"] for r in rows),
        "all_foreground_masks": sum(r["all_foreground"] for r in rows),
        "multi_component_masks": sum(r["connected_components"] > 1 for r in rows),
        "foreground_fraction_quantiles": {
            str(q): float(np.quantile([r["foreground_fraction"] for r in rows], q))
            for q in [0, 0.1, 0.5, 0.9, 1]
        },
        "no_automatic_exclusions": True,
        "photo_only_test_uses_masks": False,
        "use_status": "research_rights_verified; segmentation_extension_pending_team_protocol"
        if verified
        else "inspection_only; rights_unverified",
        "limitations": [
            "Curated by one dermatologist according to publisher; generation workflow is not fully established here.",
            "No Dice/IoU on real data without independent model segmentation predictions.",
        ],
    }
    write_json(output / "mask_audit_summary.json", result)
    return result
