"""Bounded multisignal triage of existing pairs, without declaring independence."""

import io
import json
import os
import sqlite3
import time
import zipfile
from collections import Counter, OrderedDict
from pathlib import Path
from typing import Any

import cv2
import imagehash
import numpy as np
import polars as pl
from PIL import Image, ImageOps
from PIL import __version__ as pillow_version

from dermascan.io import fingerprint, safe_path, sha256, write_json

PROTOCOL: dict[str, Any] = {
    "version": "similarity-v1",
    "thumbnail": 128,
    "orb_max_side": 512,
    "orb_features": 384,
    "lowe_ratio": 0.75,
    "ransac_pixels": 3.0,
    "seed": 42,
    "rules_status": "predefined_uncalibrated_pending_two_human_reviewers",
    "independence_from_low_score": False,
}


def memory_bytes() -> dict[str, int | None]:
    """OS process working set, including native allocations; peak is process lifetime."""
    if os.name == "nt":
        import ctypes
        from ctypes import wintypes

        class Counters(ctypes.Structure):
            _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD)] + [
                (name, ctypes.c_size_t)
                for name in [
                    "PeakWorkingSetSize",
                    "WorkingSetSize",
                    "QuotaPeakPagedPoolUsage",
                    "QuotaPagedPoolUsage",
                    "QuotaPeakNonPagedPoolUsage",
                    "QuotaNonPagedPoolUsage",
                    "PagefileUsage",
                    "PeakPagefileUsage",
                ]
            ]

        value = Counters()
        value.cb = ctypes.sizeof(value)
        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel.GetCurrentProcess.restype = wintypes.HANDLE
        psapi = ctypes.WinDLL("psapi", use_last_error=True)
        psapi.GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD]
        if psapi.GetProcessMemoryInfo(kernel.GetCurrentProcess(), ctypes.byref(value), value.cb):
            return {
                "rss_bytes": value.WorkingSetSize,
                "process_lifetime_peak_rss_bytes": value.PeakWorkingSetSize,
            }
    return {"rss_bytes": None, "process_lifetime_peak_rss_bytes": None}


def ssim(left: np.ndarray, right: np.ndarray) -> float:
    """Gaussian-window SSIM, population moments, sigma 1.5 and 11x11 valid window."""
    if left.shape != right.shape or left.ndim != 2 or min(left.shape) < 11:
        raise ValueError("SSIM requires matching grayscale arrays of at least 11 pixels")
    x, y = left.astype(np.float64) / 255, right.astype(np.float64) / 255

    def blur(a):
        return cv2.GaussianBlur(a, (11, 11), 1.5)

    mx, my = blur(x), blur(y)
    vx, vy = np.maximum(blur(x * x) - mx * mx, 0), np.maximum(blur(y * y) - my * my, 0)
    covariance = blur(x * y) - mx * my
    value = ((2 * mx * my + 0.01**2) * (2 * covariance + 0.03**2)) / (
        (mx * mx + my * my + 0.01**2) * (vx + vy + 0.03**2)
    )
    return float(value[5:-5, 5:-5].mean())


def _features(path: Path) -> dict[str, Any]:
    with Image.open(path) as source:
        gray = np.asarray(ImageOps.exif_transpose(source).convert("L"))
    factor = min(1.0, PROTOCOL["orb_max_side"] / max(gray.shape))
    orb_image = cv2.resize(
        gray, (max(1, round(gray.shape[1] * factor)), max(1, round(gray.shape[0] * factor)))
    )
    points, descriptors = cv2.ORB.create(nfeatures=PROTOCOL["orb_features"]).detectAndCompute(
        orb_image, None
    )
    thumb = cv2.resize(
        gray, (PROTOCOL["thumbnail"], PROTOCOL["thumbnail"]), interpolation=cv2.INTER_AREA
    )
    return {
        "thumb": thumb,
        "points": np.array([point.pt for point in points], dtype=np.float32).reshape(-1, 2),
        "descriptors": descriptors if descriptors is not None else np.empty((0, 32), np.uint8),
        "dimensions": np.array(orb_image.shape, dtype=np.int32),
        "whash": np.array(str(imagehash.whash(Image.fromarray(thumb)))),
    }


def _geometry(left: dict[str, Any], right: dict[str, Any]) -> dict[str, Any]:
    result = {
        "orb_ratio_matches": 0,
        "orb_inliers": 0,
        "orb_inlier_fraction": 0.0,
        "orb_spatial_coverage": 0.0,
    }
    if min(len(left["descriptors"]), len(right["descriptors"])) < 2:
        return result
    matches = cv2.BFMatcher(cv2.NORM_HAMMING).knnMatch(
        left["descriptors"], right["descriptors"], k=2
    )
    good = [
        pair[0]
        for pair in matches
        if len(pair) == 2 and pair[0].distance < PROTOCOL["lowe_ratio"] * pair[1].distance
    ]
    result["orb_ratio_matches"] = len(good)
    if len(good) < 8:
        return result
    a = np.array([left["points"][m.queryIdx] for m in good], dtype=np.float32)
    b = np.array([right["points"][m.trainIdx] for m in good], dtype=np.float32)
    cv2.setRNGSeed(PROTOCOL["seed"])
    _, mask = cv2.findHomography(
        a, b, cv2.RANSAC, PROTOCOL["ransac_pixels"], maxIters=1000, confidence=0.995
    )
    if mask is None:
        return result
    valid = mask.ravel().astype(bool)
    result["orb_inliers"] = int(valid.sum())
    result["orb_inlier_fraction"] = float(valid.mean())
    if valid.sum() >= 3:
        result["orb_spatial_coverage"] = min(
            float(cv2.contourArea(cv2.convexHull(points[valid])))
            / float(np.prod(side["dimensions"]))
            for points, side in [(a, left), (b, right)]
        )
    return result


def priority(row: dict[str, Any]) -> tuple[str, str]:
    if row["exact_sha256"]:
        return "A", "identical_file_bytes"
    if row["same_known_lesion"]:
        return "A", "same_publisher_lesion_identifier_not_necessarily_same_photo"
    if row["same_known_patient"]:
        return "A", "same_publisher_patient_identifier_not_necessarily_same_lesion"
    geometry = (
        row["orb_inliers"] >= 16
        and row["orb_inlier_fraction"] >= 0.6
        and row["orb_spatial_coverage"] >= 0.08
    )
    perceptual = (
        row["phash_distance"] <= 8 or row["whash_distance"] <= 8 or row["best_ssim"] >= 0.75
    )
    if geometry and (
        perceptual or row["orb_inliers"] >= 50 and row["orb_spatial_coverage"] >= 0.25
    ):
        return "B", "strong_geometric_and_perceptual_proposal_not_probability"
    if (
        row["whash_distance"] > 20
        and row["phash_distance"] > 18
        and row["best_ssim"] < 0.35
        and row["orb_ratio_matches"] < 6
    ):
        return "D", "lower_suspicion_but_independence_unknown"
    return "C", "ambiguous_requires_review_or_approved_conservative_rule"


def rank_pairs(
    catalogue: Path,
    pairs_path: Path,
    image_root: Path,
    output: Path,
    *,
    cross_dhash_only: bool = True,
) -> dict[str, Any]:
    started = time.perf_counter()
    rows = {r["image_id"]: r for r in pl.read_parquet(catalogue).to_dicts()}
    pairs = json.loads(pairs_path.read_text(encoding="utf-8"))
    if cross_dhash_only:
        pairs = [
            p
            for p in pairs
            if p.get("cross_split")
            and p.get("priority") == "dhash_only"
            and p["status"] == "review_required"
        ]
    if len(pairs) > 250_000:
        raise ValueError("Rank a bounded existing candidate set, not all image pairs")
    ids = sorted({p[side] for p in pairs for side in ["left", "right"]})
    if not set(ids).issubset(rows):
        raise ValueError("Candidate IDs do not belong to this catalogue")
    output.mkdir(parents=True, exist_ok=True)
    protocol = {
        **PROTOCOL,
        "opencv": cv2.__version__,
        "imagehash": imagehash.__version__,
        "pillow": pillow_version,
        "numpy": np.__version__,
    }
    signature = fingerprint(protocol)
    connection = sqlite3.connect(output / "feature_cache.sqlite3")
    connection.execute(
        "CREATE TABLE IF NOT EXISTS features (key TEXT PRIMARY KEY, payload BLOB NOT NULL)"
    )
    keys = {}
    cache_hits = 0
    old_threads = cv2.getNumThreads()
    cv2.setNumThreads(1)
    preparation = time.perf_counter()
    try:
        for i, identifier in enumerate(ids):
            row = rows[identifier]
            path = safe_path(image_root, row["image_path"])
            digest = sha256(path)
            if digest != row["image_hash"]:
                raise ValueError("Image bytes changed since audit")
            key = signature + ":" + digest
            keys[identifier] = key
            if connection.execute("SELECT 1 FROM features WHERE key=?", (key,)).fetchone():
                cache_hits += 1
            else:
                buffer = io.BytesIO()
                np.savez_compressed(buffer, **_features(path))
                connection.execute("INSERT INTO features VALUES (?,?)", (key, buffer.getvalue()))
            if (i + 1) % 500 == 0:
                connection.commit()
                print(
                    f"Similarity features {i + 1}/{len(ids)}; cache hits {cache_hits}", flush=True
                )
        connection.commit()
        preparation_seconds = time.perf_counter() - preparation
        memory = memory_bytes()
        cache: OrderedDict[str, dict[str, Any]] = OrderedDict()

        def feature(identifier):
            key = keys[identifier]
            if key not in cache:
                payload = connection.execute(
                    "SELECT payload FROM features WHERE key=?", (key,)
                ).fetchone()[0]
                if len(payload) > 2_000_000:
                    raise ValueError("Feature cache entry exceeds protocol bounds")
                with zipfile.ZipFile(io.BytesIO(payload)) as container:
                    if (
                        len(container.infolist()) != 5
                        or sum(item.file_size for item in container.infolist()) > 2_000_000
                    ):
                        raise ValueError("Expanded feature cache exceeds protocol bounds")
                with np.load(io.BytesIO(payload), allow_pickle=False) as archive:
                    cache[key] = {name: archive[name] for name in archive.files}
                if len(cache) > 256:
                    cache.popitem(last=False)
            cache.move_to_end(key)
            return cache[key]

        ranked = []
        comparison_start = time.perf_counter()
        for i, pair in enumerate(pairs):
            a, b = rows[pair["left"]], rows[pair["right"]]
            left, right = feature(pair["left"]), feature(pair["right"])
            transformations = {
                "identity": right["thumb"],
                "horizontal_flip": np.fliplr(right["thumb"]),
                "rotate_180": np.rot90(right["thumb"], 2),
                "rotate_90": np.rot90(right["thumb"]),
            }
            similarities = {
                name: ssim(left["thumb"], value) for name, value in transformations.items()
            }
            best = max(similarities, key=lambda name: similarities[name])
            same_source = a["dataset"] == b["dataset"]
            reliable_metadata = a.get("usage_status") == b.get("usage_status") == "reviewed"
            lesion_scope_valid = (
                a["dataset"] != "pad_ufes_20"
                or bool(a.get("patient_id"))
                and a.get("patient_id") == b.get("patient_id")
            )
            item = {
                **pair,
                "pair_id": fingerprint(sorted([pair["left"], pair["right"]])),
                "exact_sha256": a["image_hash"] == b["image_hash"],
                "left_image_sha256": a["image_hash"],
                "right_image_sha256": b["image_hash"],
                "same_known_lesion": same_source
                and reliable_metadata
                and lesion_scope_valid
                and bool(a.get("lesion_id"))
                and a.get("lesion_id") == b.get("lesion_id"),
                "same_known_patient": same_source
                and reliable_metadata
                and bool(a.get("patient_id"))
                and a.get("patient_id") == b.get("patient_id"),
                "dhash_distance": (
                    int(a["difference_hash"], 16) ^ int(b["difference_hash"], 16)
                ).bit_count(),
                "phash_distance": (
                    int(a["perceptual_hash"], 16) ^ int(b["perceptual_hash"], 16)
                ).bit_count(),
                "whash_distance": (
                    int(str(left["whash"]), 16) ^ int(str(right["whash"]), 16)
                ).bit_count(),
                "ssim_identity": similarities["identity"],
                "best_ssim": similarities[best],
                "best_transform_hypothesis": best,
                "source_labels_differ": a["original_label"] != b["original_label"],
                "dimensions_equal": (a.get("image_width"), a.get("image_height"))
                == (b.get("image_width"), b.get("image_height")),
                **_geometry(left, right),
                "validation_status": "unreviewed",
                "independence": "unknown",
            }
            item["level"], item["reason"] = priority(item)
            ranked.append(item)
            if (i + 1) % 500 == 0:
                print(f"Candidate comparisons {i + 1}/{len(pairs)}", flush=True)
        comparison_seconds = time.perf_counter() - comparison_start
        peak_memory = memory_bytes()
    finally:
        cv2.setNumThreads(old_threads)
        connection.close()
    write_json(output / "ranked_pairs.json", ranked)
    pl.DataFrame(ranked).write_parquet(output / "ranked_pairs.parquet")
    result = {
        "protocol": protocol,
        "protocol_fingerprint": signature,
        "catalogue_sha256": sha256(catalogue),
        "candidate_source_sha256": sha256(pairs_path),
        "ranked_pairs": len(ranked),
        "unique_images": len(ids),
        "levels": dict(Counter(p["level"] for p in ranked)),
        "feature_cache_hits": cache_hits,
        "preparation_seconds": preparation_seconds,
        "comparison_seconds": comparison_seconds,
        "total_seconds": time.perf_counter() - started,
        "memory_before_comparisons": memory,
        "memory_after_comparisons": peak_memory,
        "human_calibration_status": "not_available_no_two_reviewer_labels",
        "low_priority_proves_independence": False,
        "automatic_confirmations": 0,
        "limitations": [
            "Rules are predefined triage hypotheses, not calibrated match probabilities.",
            "SSIM uses a resized square and selected transformations; ORB can fail on smooth lesions or match artefacts.",
            "Correlated image signals are not independent statistical evidence. D pairs remain unresolved.",
        ],
    }
    write_json(output / "prioritization_summary.json", result)
    return result
