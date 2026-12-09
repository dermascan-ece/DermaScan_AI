"""Explicit dataset ingestion, licensed downloads and safe archive extraction."""

import json
import re
import zipfile
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import httpx
import polars as pl
import yaml

from dermascan.io import safe_path, sha256, write_json
from dermascan.schema import validate_metadata


def registry(path: Path = Path("configs/datasets.yaml")) -> dict[str, Any]:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def download(
    url: str,
    destination: Path,
    expected_sha256: str,
    *,
    license_reviewed: bool,
    max_bytes: int = 5_000_000_000,
) -> Path:
    """Resume only against an unchanged ETag; always verify the full final digest."""
    if not license_reviewed:
        raise ValueError("Review the specific file license and access agreement first")
    if urlparse(url).scheme != "https" or urlparse(url).username:
        raise ValueError("An HTTPS source without embedded credentials is required")
    if not re.fullmatch(r"[a-fA-F0-9]{64}", expected_sha256):
        raise ValueError("A source SHA-256 is required; do not invent a checksum")
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists():
        if sha256(destination) == expected_sha256.lower():
            return destination
        raise ValueError("Existing destination has a different checksum")
    partial = destination.with_suffix(destination.suffix + ".part")
    state = destination.with_suffix(destination.suffix + ".resume.json")
    offset = partial.stat().st_size if partial.exists() and state.exists() else 0
    previous = json.loads(state.read_text()) if offset else {}
    if previous.get("url") != url or not previous.get("etag"):
        offset = 0
    headers = {"Range": f"bytes={offset}-", "If-Range": previous["etag"]} if offset else {}
    with httpx.Client(timeout=60, follow_redirects=True) as client:
        with client.stream("GET", url, headers=headers) as response:
            response.raise_for_status()
            resumed = offset > 0 and response.status_code == 206
            if resumed and (
                response.headers.get("etag") != previous["etag"]
                or not response.headers.get("content-range", "").startswith(f"bytes {offset}-")
            ):
                raise ValueError("Server returned an inconsistent download range")
            total = offset if resumed else 0
            write_json(state, {"url": url, "etag": response.headers.get("etag")})
            with partial.open("ab" if resumed else "wb") as stream:
                for block in response.iter_bytes():
                    total += len(block)
                    if total > max_bytes:
                        raise ValueError("Download exceeds the configured byte limit")
                    stream.write(block)
    if sha256(partial) != expected_sha256.lower():
        raise ValueError("Checksum mismatch; partial file retained for inspection")
    partial.replace(destination)
    state.unlink(missing_ok=True)
    write_json(
        destination.with_suffix(destination.suffix + ".provenance.json"),
        {
            "source": url,
            "sha256": expected_sha256.lower(),
            "acquired_at": datetime.now(UTC).isoformat(),
            "license_reviewed": True,
        },
    )
    return destination


def extract_zip(archive: Path, destination: Path, max_bytes: int = 10_000_000_000) -> None:
    with zipfile.ZipFile(archive) as source:
        members = source.infolist()
        if sum(item.file_size for item in members) > max_bytes:
            raise ValueError("Archive exceeds the expanded size limit")
        for item in members:
            safe_path(destination, item.filename.replace("\\", "/"))
            if (item.external_attr >> 16) & 0o170000 == 0o120000:
                raise ValueError("Archive contains a symbolic link")
        source.extractall(destination)


def prepare(
    dataset: str, metadata: Path, image_root: Path, mapping: Path | None = None
) -> pl.DataFrame:
    """Keep every source field; risk mappings require an explicitly reviewed file."""
    aliases = {
        "ham10000": ("image_id", "dx", "dermoscopy", "internal"),
        "pad_ufes_20": ("img_id", "diagnostic", "clinical_smartphone", "external"),
        "ddi": ("DDI_file", "disease", "clinical", "external"),
        "isic": ("isic_id", "diagnosis", "unknown", "external"),
        "scin": ("image_id", "original_label", "clinical", "external"),
    }
    if dataset not in aliases:
        raise ValueError(f"Unsupported adapter: {dataset}")
    frame = pl.read_csv(metadata, infer_schema=False, null_values=["", "NA", "NaN", "unknown"])
    id_column, label_column, image_type, role = aliases[dataset]
    if not {id_column, label_column}.issubset(frame.columns):
        raise ValueError(f"Adapter needs columns {id_column} and {label_column}")
    rules = yaml.safe_load(mapping.read_text(encoding="utf-8")) if mapping else {}
    if rules and not (rules.get("reviewed_by") and rules.get("endpoint")):
        raise ValueError("Mapping must document reviewed_by and endpoint")
    # Duplicate basenames are ambiguous: never choose silently.
    images: dict[str, str] = {}
    for path in sorted(image_root.rglob("*")):
        if path.is_file() and path.suffix.lower() in {".jpg", ".jpeg", ".png"}:
            for key in {path.name, path.stem}:
                if key in images and images[key] != path.relative_to(image_root).as_posix():
                    raise ValueError(f"Ambiguous image basename: {key}")
                images[key] = path.relative_to(image_root).as_posix()
    rows = []
    for source in frame.to_dicts():
        identifier = source[id_column]
        if not identifier:
            raise ValueError("Missing source image ID")
        label = source[label_column]
        rule = rules.get("labels", {}).get(label, {})
        tone = source.get("fitspatrick") if dataset == "pad_ufes_20" else source.get("skin_tone")
        # DDI's released column is skin_tone; HAM has no tone annotation.
        rows.append(
            {
                **{f"source_{k}": v for k, v in source.items()},
                "image_id": f"{dataset}:{identifier}",
                "dataset": dataset,
                "image_path": images.get(identifier, identifier),
                "original_label": label,
                "standardized_label": rule.get("standardized_label"),
                "risk_label": rule.get("risk_label"),
                "mapping_endpoint": rules.get("endpoint"),
                "patient_id": source.get("patient_id"),
                "lesion_id": source.get("lesion_id"),
                "image_type": image_type,
                "role": role,
                "skin_tone": tone,
                "skin_tone_source": f"{dataset}:provided_annotation" if tone else None,
            }
        )
    return validate_metadata(pl.DataFrame(rows, infer_schema_length=None))
