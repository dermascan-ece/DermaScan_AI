"""Resumable, bounded local ZIP import; originals and verified reused files stay intact."""

import hashlib
import json
import shutil
import time
import zipfile
from pathlib import Path
from typing import Any

from dermascan.inventory import archive_members
from dermascan.io import safe_path, sha256, write_json


def import_local(
    archive: Path,
    output: Path,
    expected_sha256: str | None = None,
    reuse: dict[str, Path] | None = None,
) -> dict[str, Any]:
    """CRC-check every ZIP stream, journal each completed file and reverify on resume.

    Reuse is explicit, by basename and byte-identical SHA-256, with no links/copies.
    The manifest records storage paths, including reused files outside output.
    """
    started = time.perf_counter()
    archive = archive.resolve(strict=True)
    if not archive.is_file():
        raise ValueError("Archive must be a local regular file")
    if archive.is_relative_to(output.resolve()):
        raise ValueError("Original archive must remain outside the extraction directory")
    before = archive.stat()
    digest = sha256(archive)
    if expected_sha256 and digest != expected_sha256:
        raise ValueError("Local archive SHA-256 does not match the expected value")
    members = [item for item in archive_members(archive) if not item.is_dir()]
    if any(
        item.filename.replace("\\", "/").split("/")[0].casefold() == ".p2-import"
        for item in members
    ):
        raise ValueError("Archive collides with reserved importer state directory")
    output.mkdir(parents=True, exist_ok=True)
    state = safe_path(output, ".p2-import")
    state.mkdir(exist_ok=True)
    header = state / "source.json"
    request = {"archive_sha256": digest, "archive_bytes": before.st_size}
    if header.exists() and json.loads(header.read_text()) != request:
        raise ValueError("Import directory belongs to another archive")
    if not header.exists():
        # Refuse unrelated existing contents; the state directory is ours.
        if any(path.name != ".p2-import" for path in output.iterdir()):
            raise ValueError("Use a new import directory")
        write_json(header, request)
    journal = state / "completed.jsonl"
    completed = {}
    if journal.exists():
        lines = journal.read_text(encoding="utf-8").splitlines(keepends=True)
        valid_lines: list[str] = []
        for index, line in enumerate(lines):
            try:
                record = json.loads(line)
            except json.JSONDecodeError:
                if index == len(lines) - 1 and not line.endswith("\n"):
                    # A process can die during append. Drop only the incomplete
                    # final record; its file is reverified against the ZIP below.
                    journal.write_text("".join(valid_lines), encoding="utf-8")
                    break
                raise ValueError("Corrupt journal record; inspect before resume") from None
            completed[record["member"]] = record
            valid_lines.append(line)
    remaining = sum(item.file_size for item in members if item.filename not in completed)
    if shutil.disk_usage(output).free < remaining + 500_000_000:
        raise ValueError("Insufficient space for safe local extraction")
    records = []
    reused = 0
    resumed = 0
    with zipfile.ZipFile(archive) as source, journal.open("a", encoding="utf-8") as log:
        for index, member in enumerate(members):
            relative = member.filename.replace("\\", "/")
            target = safe_path(output, relative)
            previous = completed.get(member.filename)
            if previous:
                storage = Path(previous["storage_path"])
                if previous.get("reused"):
                    allowed = (reuse or {}).get(Path(relative).name)
                    if allowed is None or storage.resolve() != allowed.resolve():
                        raise ValueError("Resume requires the same explicit reuse sources")
                elif storage.resolve() != target:
                    raise ValueError("Journal storage path does not match archive member")
                if not storage.is_file() or sha256(storage) != previous["sha256"]:
                    raise ValueError("Previously imported or reused file changed")
                records.append(previous)
                reused += int(previous.get("reused", False))
                resumed += 1
                if (index + 1) % 500 == 0:
                    print(f"Import resume: {index + 1}/{len(members)} files reverified", flush=True)
                continue
            candidate = (reuse or {}).get(Path(relative).name)
            is_reused = False
            file_digest = None
            if candidate and candidate.is_file() and candidate.stat().st_size == member.file_size:
                stream_digest = hashlib.sha256()
                with source.open(member) as reader:
                    for chunk in iter(lambda: reader.read(1024 * 1024), b""):
                        stream_digest.update(chunk)
                file_digest = stream_digest.hexdigest()
                is_reused = sha256(candidate) == file_digest
            if is_reused:
                if candidate is None:
                    raise ValueError("Missing explicit reuse source")
                storage = candidate
                reused += 1
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                if target.exists():
                    # A crash can happen between the atomic rename and journal append.
                    stream_digest = hashlib.sha256()
                    with source.open(member) as reader:
                        for chunk in iter(lambda: reader.read(1024 * 1024), b""):
                            stream_digest.update(chunk)
                    file_digest = stream_digest.hexdigest()
                    if sha256(target) != file_digest:
                        raise ValueError(
                            "Unjournaled destination differs from archive; no overwrite"
                        )
                else:
                    partial = safe_path(output, f".p2-import/member-{index}.partial")
                    stream_digest = hashlib.sha256()
                    with source.open(member) as reader, partial.open("wb") as writer:
                        for chunk in iter(lambda: reader.read(1024 * 1024), b""):
                            writer.write(chunk)
                            stream_digest.update(chunk)
                    if partial.stat().st_size != member.file_size:
                        raise ValueError("Extracted size mismatch")
                    file_digest = stream_digest.hexdigest()
                    partial.replace(target)
                storage = target
            record = {
                "member": member.filename,
                "bytes": member.file_size,
                "sha256": file_digest,
                "crc32": f"{member.CRC:08x}",
                "storage_path": str(storage.resolve()),
                "reused": is_reused,
            }
            log.write(json.dumps(record) + "\n")
            log.flush()
            records.append(record)
            if (index + 1) % 500 == 0:
                print(
                    f"Import: {index + 1}/{len(members)} files; {reused} reused without copying",
                    flush=True,
                )
    after = archive.stat()
    if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
        raise ValueError("Original archive changed during import")
    result = {
        **request,
        "original_archive": str(archive),
        "original_unchanged": True,
        "files": records,
        "file_count": len(records),
        "reused_files": reused,
        "resumed_files": resumed,
        "crc_verified": True,
        "wall_seconds": time.perf_counter() - started,
        "status": "imported_for_inspection",
        "usage_status": "quarantine",
    }
    write_json(state / "manifest.json", result)
    return result
