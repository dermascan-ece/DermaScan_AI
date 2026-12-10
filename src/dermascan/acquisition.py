"""Pinned official public dataset acquisition and explicit Drive import."""

import json
import shutil
from pathlib import Path
from typing import Any

import httpx

from dermascan.ingestion import download
from dermascan.io import sha256, write_json

HAM_API = (
    "https://dataverse.harvard.edu/api/datasets/:persistentId/?persistentId=doi:10.7910/DVN/DBW86T"
)
PAD_PAGE = "https://data.mendeley.com/datasets/zr7vgbcyr2/1"
DRIVE_ID = "11StOCvk6BhPYfvong24QIwl9wK9jsSF_"
DRIVE_SHA256 = "8add9dd8f2156aedf9b9de1d2b8afd2bdf224b20011df392c48bd6cba0c09f5d"
DRIVE_SIZE = 7250511955


def public_plan(dataset: str) -> dict[str, Any]:
    """Use publisher APIs, never mirrors; record source evidence verbatim locally."""
    with httpx.Client(timeout=60, follow_redirects=True) as client:
        if dataset == "ham10000":
            response = client.get(HAM_API)
            response.raise_for_status()
            source = response.json()
            version = source["data"]["latestVersion"]
            if version["versionNumber"] != 4 or version.get("versionMinorNumber", 0) != 0:
                raise ValueError(
                    "HAM release changed; review its terms and file selection before acquisition"
                )
            terms = version.get("termsOfUse", "")
            if "Attribution-NonCommercial 4.0" not in terms:
                raise ValueError("Expected HAM license was not confirmed")
            selected = {
                "HAM10000_images_part_1.zip",
                "HAM10000_images_part_2.zip",
                "HAM10000_metadata.tab",
            }
            files = []
            for entry in version["files"]:
                item = entry["dataFile"]
                if item["filename"] not in selected:
                    continue
                if entry.get("restricted"):
                    raise ValueError("A selected HAM file is restricted; stop for authorization")
                # The checksum is for the ORIGINAL file, not Dataverse's tabular conversion.
                files.append(
                    {
                        "name": item["filename"],
                        "url": f"https://dataverse.harvard.edu/api/access/datafile/{item['id']}?format=original",
                        "algorithm": item["checksum"]["type"].lower(),
                        "checksum": item["checksum"]["value"],
                        "size": None if item["filename"].endswith(".tab") else item["filesize"],
                    }
                )
            if len(files) != 3:
                raise ValueError("The HAM release is missing a required original file")
            return {
                "dataset": dataset,
                "version": "4.0",
                "license": "CC BY-NC 4.0",
                "source": HAM_API,
                "evidence": source,
                "files": files,
            }
        if dataset == "pad_ufes_20":
            response = client.get(PAD_PAGE)
            response.raise_for_status()
            page = response.text
            # Public server-rendered state supplies license and confidentiality status.
            state = json.JSONDecoder().raw_decode(page.split("window.INITIAL_STATE = ", 1)[1])[0]
            snapshot = state["dataset"]["snapshot"]
            if snapshot.get(
                "is_confidential"
            ) or "creativecommons.org/licenses/by/4.0" not in json.dumps(
                snapshot.get("licence", {})
            ):
                raise ValueError("PAD public access / CC BY 4.0 not confirmed")
            response = client.get(
                "https://data.mendeley.com/api/datasets-v2/datasets/zr7vgbcyr2/zip?version=1"
            )
            response.raise_for_status()
            archive = response.json()
            if archive.get("status") != "FINISH":
                raise ValueError("Publisher has not finished preparing the PAD archive")
            return {
                "dataset": dataset,
                "version": "1",
                "license": "CC BY 4.0",
                "source": PAD_PAGE,
                "evidence": {"snapshot": snapshot, "archive": archive},
                "files": [
                    {
                        "name": "PAD-UFES-20-v1.zip",
                        "url": archive["url"],
                        "algorithm": "sha256",
                        "checksum": archive["sha256_hash"],
                        "size": archive["size"],
                    }
                ],
            }
    raise ValueError("Automatic public acquisition is available only for ham10000 and pad_ufes_20")


def acquire_public(dataset: str, output: Path, dry_run: bool = False) -> dict[str, Any]:
    plan = public_plan(dataset)
    if dry_run:
        return {key: value for key, value in plan.items() if key != "evidence"}
    output.mkdir(parents=True, exist_ok=True)
    write_json(output / "source_plan.json", plan)
    required = sum(
        item.get("size") or 0 for item in plan["files"] if not (output / item["name"]).exists()
    )
    if shutil.disk_usage(output).free < required + 1_000_000_000:
        raise ValueError("Insufficient disk space for the selected acquisition")
    results = []
    for item in plan["files"]:
        path = download(
            item["url"],
            output / item["name"],
            item["checksum"],
            license_reviewed=True,
            checksum_algorithm=item["algorithm"],
            expected_size=item["size"],
            progress=True,
        )
        results.append(
            {
                "file": path.name,
                "sha256": sha256(path),
                "bytes": path.stat().st_size,
                "source_checksum": {"algorithm": item["algorithm"], "value": item["checksum"]},
            }
        )
    result = {
        "dataset": dataset,
        "version": plan["version"],
        "license": plan["license"],
        "source": plan["source"],
        "files": results,
        "status": "downloaded_and_verified",
    }
    write_json(output / "acquisition_manifest.json", result)
    return result


def import_drive(
    destination: Path,
    local_archive: Path | None = None,
    expected_sha256: str = DRIVE_SHA256,
    expected_size: int = DRIVE_SIZE,
) -> Path:
    """Use a locally downloaded file or gdown public access, with provider digest."""
    destination.parent.mkdir(parents=True, exist_ok=True)
    source = local_archive if local_archive is not None else destination
    if local_archive is None and (
        not destination.exists() or destination.stat().st_size < expected_size
    ):
        if shutil.disk_usage(destination.parent).free < expected_size + 1_000_000_000:
            raise ValueError("Insufficient disk space for Drive archive")
        import gdown

        result = gdown.download(
            id=DRIVE_ID, output=str(destination), resume=True, use_cookies=False
        )
        if result is None:
            raise ValueError(
                "No authorized public download is available; use the authenticated Drive client and --local-archive"
            )
    if source.stat().st_size != expected_size or sha256(source) != expected_sha256:
        raise ValueError("Drive archive size or SHA-256 differs from provider metadata")
    if local_archive is not None and source.resolve() != destination.resolve():
        if destination.exists():
            raise ValueError("Destination already exists; preserve both originals")
        shutil.copyfile(source, destination)
    write_json(
        destination.with_suffix(".provenance.json"),
        {
            "provider": "Google Drive",
            "file_id": DRIVE_ID,
            "sha256": expected_sha256,
            "bytes": expected_size,
            "status": "verified_logical_quarantine",
            "restrictions": "Unknown provenance and license: inspection only until per-subset review",
        },
    )
    return destination
