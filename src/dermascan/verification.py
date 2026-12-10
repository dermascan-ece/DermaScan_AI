"""Local verification with optional full streaming SHA scan; no raw mutation."""

import time
from pathlib import Path
from typing import Any

import polars as pl

from dermascan.data_package import verify_package
from dermascan.io import safe_path, sha256, write_json
from dermascan.split import verify_split


def verify_local(
    catalogue: Path,
    image_root: Path,
    split: Path,
    package: Path,
    output: Path,
    full: bool = False,
    archive: Path | None = None,
) -> dict[str, Any]:
    started = time.perf_counter()
    frame = pl.read_parquet(catalogue)
    manifest = verify_split(split)
    handoff = verify_package(package)
    if handoff["source_split_manifest_sha256"] != sha256(split / "split_manifest.json"):
        raise ValueError("Package and split differ")
    changed = []
    if full:
        for i, row in enumerate(frame.to_dicts()):
            path = safe_path(image_root, row["image_path"])
            if not path.is_file() or sha256(path) != row["image_hash"]:
                changed.append(row["image_id"])
            if (i + 1) % 2000 == 0:
                print(f"SHA verification {i + 1}/{len(frame)}", flush=True)
    result = {
        "photographs": len(frame),
        "global_unique_sha256": frame["image_hash"].n_unique(),
        "dataset_counts": dict(frame["dataset"].value_counts().iter_rows()),
        "catalogue_sha256": sha256(catalogue),
        "full_image_sha_scan": full,
        "changed_or_missing_images": changed,
        "split_frozen": manifest["frozen"],
        "package_verified": True,
        "seconds_before_archive_scan": time.perf_counter() - started,
    }
    if archive:
        result["archive_bytes"] = archive.stat().st_size
        result["archive_sha256"] = sha256(archive)
        result["archive_matches_original"] = (
            result["archive_sha256"]
            == "8add9dd8f2156aedf9b9de1d2b8afd2bdf224b20011df392c48bd6cba0c09f5d"
        )
    result["total_seconds"] = time.perf_counter() - started
    write_json(output, result)
    if changed or result.get("archive_matches_original") is False:
        raise ValueError("Source integrity mismatch; inspect private verification report")
    return result
