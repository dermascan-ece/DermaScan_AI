"""Bounded archive inspection and logical quarantine before dataset attribution."""

import csv
import io
import json
import re
import shutil
import stat
import unicodedata
import zipfile
from collections import Counter
from pathlib import Path, PurePosixPath
from typing import Any

from dermascan.io import safe_path, sha256, write_json

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff", ".webp"}


def archive_members(
    archive: Path, max_bytes: int = 40_000_000_000, max_files: int = 250_000
) -> list[zipfile.ZipInfo]:
    """Validate all names before any write, including Windows collision rules."""
    with zipfile.ZipFile(archive) as source:
        members = source.infolist()
    if len(members) > max_files or sum(item.file_size for item in members) > max_bytes:
        raise ValueError("Archive exceeds the expanded size or file-count limit")
    seen = set()
    for item in members:
        normalized = item.filename.replace("\\", "/")
        parts = PurePosixPath(normalized).parts
        if (
            not parts
            or normalized.startswith("/")
            or ".." in parts
            or any(":" in part for part in parts)
        ):
            raise ValueError(f"Unsafe archive member: {item.filename}")
        for part in parts:
            if part.endswith((".", " ")) or re.fullmatch(
                r"(?i)(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(?:\..*)?", part
            ):
                raise ValueError("Archive member is unsafe or ambiguous on Windows")
        key = unicodedata.normalize("NFC", normalized.rstrip("/")).casefold()
        if key in seen:
            raise ValueError("Archive contains duplicate or case-colliding paths")
        seen.add(key)
        mode = item.external_attr >> 16
        if stat.S_ISLNK(mode) or (stat.S_IFMT(mode) not in {0, stat.S_IFREG, stat.S_IFDIR}):
            raise ValueError("Archive contains a link or special file")
        if item.flag_bits & 1:
            raise ValueError("Encrypted archives require an authorized local extraction")
    # A member must never be both a regular file and an ancestor directory.
    files = {
        unicodedata.normalize("NFC", i.filename.replace("\\", "/")).casefold()
        for i in members
        if not i.is_dir()
    }
    for name in files:
        if any(
            str(parent) in files for parent in PurePosixPath(name).parents if str(parent) != "."
        ):
            raise ValueError("Archive has a file/directory path conflict")
    return members


def safe_extract(archive: Path, destination: Path, max_bytes: int = 40_000_000_000) -> None:
    members = archive_members(archive, max_bytes)
    destination.mkdir(parents=True, exist_ok=True)
    if shutil.disk_usage(destination).free < sum(i.file_size for i in members) + 500_000_000:
        raise ValueError("Insufficient space for archive extraction")
    manifest_path = destination / ".extraction_manifest.json"
    digest = sha256(archive)
    if manifest_path.exists():
        previous = json.loads(manifest_path.read_text(encoding="utf-8"))
        if previous["archive_sha256"] != digest:
            raise ValueError("Extraction destination belongs to another archive")
        if all(
            (path := safe_path(destination, item["path"])).is_file()
            and sha256(path) == item["sha256"]
            for item in previous["files"]
        ):
            return
        raise ValueError("Previously extracted files changed; inspect before reuse")
    records: list[dict[str, Any]] = []
    with zipfile.ZipFile(archive) as source:
        for member in members:
            relative = member.filename.replace("\\", "/")
            target = safe_path(destination, relative)
            if member.is_dir():
                target.mkdir(parents=True, exist_ok=True)
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            if target.exists():
                raise ValueError(f"Refusing to overwrite an existing file: {relative}")
            partial = target.with_name(target.name + ".extracting")
            safe_path(destination, partial.relative_to(destination).as_posix())
            if partial.exists():
                raise ValueError(
                    "An incomplete extraction file already exists; inspect it before reuse"
                )
            try:
                with source.open(member) as reader, partial.open("wb") as writer:
                    shutil.copyfileobj(reader, writer, length=1024 * 1024)
                if partial.stat().st_size != member.file_size:
                    raise ValueError("Expanded file has an unexpected size")
                partial.replace(target)
            except Exception:
                partial.unlink(missing_ok=True)
                raise
            records.append({"path": relative, "bytes": member.file_size, "sha256": sha256(target)})
    write_json(manifest_path, {"archive_sha256": digest, "files": records, "crc_verified": True})


def inventory(source_path: Path, output: Path, verify_crc: bool = False) -> dict[str, Any]:
    """Inventory only: filenames are hypotheses, never evidence of usage rights."""
    if not source_path.exists():
        raise FileNotFoundError(f"Inventory source is not available: {source_path}")
    if source_path.is_dir() and source_path.resolve() == output.resolve():
        raise ValueError("Inventory output must differ from the original source directory")
    records: list[dict[str, Any]] = []
    documents = []
    archive = zipfile.ZipFile(source_path) if source_path.is_file() else None
    try:
        if archive:
            members = archive_members(source_path)
            entries = [(item.filename, item.file_size) for item in members if not item.is_dir()]

            def read(name: str, limit: int) -> bytes:
                with archive.open(name) as stream:
                    return stream.read(limit)

            if verify_crc:
                bad = archive.testzip()
                if bad:
                    raise ValueError(f"Archive CRC mismatch: {bad}")
        else:
            entries = [
                (path.relative_to(source_path).as_posix(), path.stat().st_size)
                for path in sorted(source_path.rglob("*"))
                if path.is_file() and not path.resolve().is_relative_to(output.resolve())
            ]

            def read(name: str, limit: int) -> bytes:
                with safe_path(source_path, name).open("rb") as stream:
                    return stream.read(limit)

        for name, size in entries:
            suffix = Path(name).suffix.lower()
            records.append(
                {
                    "path": name,
                    "bytes": size,
                    "extension": suffix,
                    "image": suffix in IMAGE_EXTENSIONS,
                }
            )
            if size > 20_000_000 or suffix not in {
                ".csv",
                ".tsv",
                ".tab",
                ".json",
                ".txt",
                ".md",
                ".pdf",
                ".xlsx",
            }:
                continue
            raw = read(name, 20_000_001)
            description: dict[str, Any] = {"path": name, "bytes": size}
            try:
                if suffix == ".pdf":
                    from pypdf import PdfReader
                    from pypdf.errors import PdfReadError

                    try:
                        reader = PdfReader(io.BytesIO(raw))
                    except PdfReadError as error:
                        raise ValueError(f"PDF parse failed: {error}") from error
                    text = "\n".join(page.extract_text() or "" for page in reader.pages)
                    description.update(pages=len(reader.pages), extracted_text=text)
                elif suffix == ".xlsx":
                    from openpyxl import load_workbook

                    book = load_workbook(io.BytesIO(raw), read_only=True, data_only=True)
                    description["sheets"] = [
                        {
                            "name": sheet.title,
                            "rows": sheet.max_row,
                            "columns": [
                                str(value) for value in next(sheet.iter_rows(values_only=True), ())
                            ],
                        }
                        for sheet in book
                    ]
                    book.close()
                else:
                    text = raw.decode("utf-8-sig", errors="replace")
                    if suffix in {".csv", ".tsv", ".tab"}:
                        delimiter = "\t" if suffix in {".tsv", ".tab"} else ","
                        rows = csv.reader(io.StringIO(text), delimiter=delimiter)
                        description.update(columns=next(rows, []), data_rows=sum(1 for _ in rows))
                    elif suffix == ".json":
                        value = json.loads(text)
                        description["structure"] = {
                            "type": type(value).__name__,
                            "length": len(value) if isinstance(value, (dict, list)) else None,
                        }
                    else:
                        description["extracted_text"] = text
                documents.append(description)
            except (ValueError, OSError, ImportError, zipfile.BadZipFile, csv.Error) as error:
                documents.append({"path": name, "inspection_error": str(error)})
    finally:
        if archive:
            archive.close()
    summary = {
        "schema_version": "1.1",
        "source": str(source_path),
        "file_count": len(records),
        "image_count": sum(item["image"] for item in records),
        "expanded_bytes": sum(item["bytes"] for item in records),
        "extensions": dict(Counter(item["extension"] for item in records)),
        "documents": documents,
        "top_directories": dict(Counter(item["path"].split("/")[0] for item in records)),
        "status": "logical_quarantine_pending_provenance_and_license_review",
        "crc_verified": verify_crc and source_path.is_file(),
        "limitations": [
            "Image names and directory labels do not establish original dataset, patient identity, diagnosis, or license.",
            "PDF text extraction is not visual verification of tables or scanned pages.",
        ],
    }
    output.mkdir(parents=True, exist_ok=True)
    write_json(output / "inventory.json", summary)
    write_json(output / "files.json", records)
    (output / "inventory.md").write_text(
        "# Inventaire en quarantaine logique\n\n"
        + f"{summary['file_count']} fichiers; {summary['image_count']} images; {summary['expanded_bytes']} octets décompressés.\n\nLes usages d’entraînement/évaluation restent bloqués tant que provenance et licences ne sont pas validées.\n\n```json\n"
        + json.dumps(summary, indent=2, ensure_ascii=False)
        + "\n```\n",
        encoding="utf-8",
    )
    return summary
