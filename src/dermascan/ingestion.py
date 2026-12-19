"""Explicit dataset ingestion, licensed downloads and safe archive extraction."""

import hashlib
import json
import re
import time
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import httpx
import polars as pl
import yaml

from dermascan.compat import UTC
from dermascan.io import sha256, write_json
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
    checksum_algorithm: str = "sha256",
    expected_size: int | None = None,
    progress: bool = False,
) -> Path:
    """Resume only against an unchanged ETag; always verify the full final digest."""
    if not license_reviewed:
        raise ValueError("Review the specific file license and access agreement first")
    if urlparse(url).scheme != "https" or urlparse(url).username:
        raise ValueError("An HTTPS source without embedded credentials is required")
    if checksum_algorithm not in {"sha256", "md5"}:
        raise ValueError("Supported source checksums are SHA-256 and MD5")
    length = 64 if checksum_algorithm == "sha256" else 32
    if not re.fullmatch(rf"[a-fA-F0-9]{{{length}}}", expected_sha256):
        raise ValueError(
            "A source SHA-256 or MD5 of the declared type is required; do not invent a checksum"
        )

    def verified(path: Path) -> bool:
        digest = hashlib.new(checksum_algorithm)
        with path.open("rb") as stream:
            for block in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(block)
        return digest.hexdigest() == expected_sha256.lower() and (
            expected_size is None or path.stat().st_size == expected_size
        )

    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists():
        if verified(destination):
            return destination
        raise ValueError("Existing destination has a different checksum")
    partial = destination.with_suffix(destination.suffix + ".part")
    state = destination.with_suffix(destination.suffix + ".resume.json")
    # A previous process may have finished the transfer but stopped before rename.
    if (
        partial.exists()
        and expected_size is not None
        and partial.stat().st_size == expected_size
        and verified(partial)
    ):
        partial.replace(destination)
        state.unlink(missing_ok=True)
        write_json(
            destination.with_suffix(destination.suffix + ".provenance.json"),
            {
                "source": url,
                "sha256": sha256(destination),
                "source_checksum": {
                    "algorithm": checksum_algorithm,
                    "value": expected_sha256.lower(),
                },
                "bytes": destination.stat().st_size,
                "acquired_at": datetime.now(UTC).isoformat(),
                "license_reviewed": True,
            },
        )
        return destination
    offset = partial.stat().st_size if partial.exists() and state.exists() else 0
    previous = json.loads(state.read_text()) if offset else {}
    if previous.get("url") != url or not previous.get("etag"):
        offset = 0
    headers = {"Range": f"bytes={offset}-", "If-Range": previous["etag"]} if offset else {}
    started = time.monotonic()
    last_progress = 0

    def require_https(request: httpx.Request) -> None:
        if request.url.scheme != "https":
            raise ValueError("Download redirects must preserve HTTPS")

    with httpx.Client(
        timeout=60, follow_redirects=True, event_hooks={"request": [require_https]}
    ) as client:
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
                for block in response.iter_bytes(chunk_size=1024 * 1024):
                    total += len(block)
                    if total > max_bytes:
                        raise ValueError("Download exceeds the configured byte limit")
                    stream.write(block)
                    if progress and total - last_progress >= 64 * 1024 * 1024:
                        print(
                            f"{destination.name}: {total / 1e6:.0f} MB / {(expected_size or 0) / 1e6:.0f} MB; {time.monotonic() - started:.1f}s",
                            flush=True,
                        )
                        last_progress = total
    if not verified(partial):
        raise ValueError("Checksum mismatch; partial file retained for inspection")
    partial.replace(destination)
    state.unlink(missing_ok=True)
    write_json(
        destination.with_suffix(destination.suffix + ".provenance.json"),
        {
            "source": url,
            "sha256": sha256(destination),
            "source_checksum": {"algorithm": checksum_algorithm, "value": expected_sha256.lower()},
            "bytes": destination.stat().st_size,
            "acquired_at": datetime.now(UTC).isoformat(),
            "license_reviewed": True,
        },
    )
    return destination


def extract_zip(archive: Path, destination: Path, max_bytes: int = 10_000_000_000) -> None:
    from dermascan.inventory import safe_extract

    safe_extract(archive, destination, max_bytes)


def prepare(
    dataset: str,
    metadata: Path,
    image_root: Path,
    mapping: Path | None = None,
    authorization: Path | None = None,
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
    ddi_authorized = False
    if dataset == "ddi" and authorization:
        consent = json.loads(authorization.read_text(encoding="utf-8"))
        if (
            consent.get("dataset") != "ddi"
            or consent.get("metadata_sha256") != sha256(metadata)
            or consent.get("agreement_accepted_by_user") is not True
            or not consent.get("individual_name", "").strip()
            or not consent.get("agreement_reference", "").strip()
        ):
            raise ValueError(
                "DDI needs a named individual authorization attestation bound to these metadata"
            )
        if datetime.fromisoformat(consent.get("accepted_at", "")).tzinfo is None:
            raise ValueError("Authorization date requires a timezone")
        ddi_authorized = True
    if metadata.suffix.lower() in {".parquet", ".json"}:
        from dermascan.io import read_table

        frame = read_table(metadata)
    else:
        # Dataverse's format=original may return CSV bytes under a .tab API name.
        with metadata.open(encoding="utf-8-sig") as stream:
            header = stream.readline()
        separator = "\t" if "\t" in header else ","
        frame = pl.read_csv(
            metadata,
            separator=separator,
            infer_schema=False,
            null_values=["", "NA", "NaN", "unknown"],
        )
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
                "source_metadata_json": json.dumps(source, sort_keys=True, ensure_ascii=False),
                "source_dataset_original": source.get("dataset"),
                "image_id": f"{dataset}:{identifier}",
                "dataset": dataset,
                "source_dataset": dataset,
                "license": {
                    "ham10000": "CC BY-NC 4.0",
                    "pad_ufes_20": "CC BY 4.0",
                    "ddi": "Stanford Research Use Agreement",
                }.get(dataset),
                "usage_status": "reviewed"
                if dataset in {"ham10000", "pad_ufes_20"} or ddi_authorized
                else "quarantine",
                "age": float(source["age"]) if source.get("age") is not None else None,
                "sex": source.get("sex") or source.get("gender"),
                "anatomical_site": source.get("localization") or source.get("region"),
                "image_path": images.get(identifier, identifier),
                "original_label": label,
                "standardized_label": rule.get("standardized_label"),
                "risk_label": rule.get("risk_label"),
                "mapping_endpoint": rules.get("endpoint"),
                "patient_id": str(source["patient_id"])
                if source.get("patient_id") is not None
                else None,
                "lesion_id": str(source["lesion_id"])
                if source.get("lesion_id") is not None
                else None,
                "image_type": image_type,
                "role": role,
                "skin_tone": str(tone) if tone is not None else None,
                "skin_tone_source": f"{dataset}:provided_annotation" if tone else None,
            }
        )
    return validate_metadata(pl.DataFrame(rows, infer_schema_length=None))
