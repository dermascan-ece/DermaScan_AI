"""EXIF tag-presence inspection only: never export GPS values or modify raw files."""

from collections import Counter
from pathlib import Path
from typing import Any

import polars as pl
from PIL import ExifTags, Image

from dermascan.io import safe_path, write_json


def inspect_privacy(
    frame: pl.DataFrame, root: Path, output: Path
) -> tuple[pl.DataFrame, dict[str, Any]]:
    counts: Counter[str] = Counter()
    rows = []
    flagged = []
    for row in frame.to_dicts():
        names = []
        if row.get("audit_status") == "readable":
            with Image.open(safe_path(root, row["image_path"])) as image:
                names = [ExifTags.TAGS.get(key, str(key)) for key in image.getexif()]
        counts.update(names)
        gps = "GPSInfo" in names
        row["privacy_flags"] = "gps_exif_present" if gps else ""
        if gps:
            row["usage_status"] = "quarantine"
            row["privacy_review_status"] = "pending_metadata_redaction_review"
            flagged.append({"image_id": row["image_id"], "tag_names_only": ["GPSInfo"]})
        rows.append(row)
    summary = {
        "photographs_scanned": len(rows),
        "exif_tag_counts": dict(counts),
        "gps_tag_files": len(flagged),
        "flagged_files": flagged,
        "coordinates_read_or_exported": False,
        "originals_modified": False,
        "limitation": "Tag presence does not establish that coordinates are populated or valid.",
    }
    write_json(output, summary)
    return pl.DataFrame(rows, infer_schema_length=None), summary
