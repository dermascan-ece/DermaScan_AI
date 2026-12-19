import hashlib

import httpx
import pytest

from dermascan.ingestion import download
from dermascan.io import write_json


def mock_client(monkeypatch, handler):
    client_class = httpx.Client
    monkeypatch.setattr(
        "dermascan.ingestion.httpx.Client",
        lambda **kwargs: client_class(transport=httpx.MockTransport(handler), **kwargs),
    )


def test_download_verified_idempotent_and_existing_conflict(monkeypatch, tmp_path):
    content = b"authorized synthetic file"
    digest = hashlib.sha256(content).hexdigest()
    calls = []

    def handler(request):
        calls.append(request)
        return httpx.Response(200, content=content, headers={"etag": '"v1"'})

    mock_client(monkeypatch, handler)
    path = tmp_path / "download.bin"
    assert download("https://example.com/data", path, digest, license_reviewed=True) == path
    assert path.read_bytes() == content
    download("https://example.com/data", path, digest, license_reviewed=True)
    assert len(calls) == 1
    with pytest.raises(ValueError, match="Existing"):
        download("https://example.com/data", path, "0" * 64, license_reviewed=True)


def test_resume_if_range_and_integrity(monkeypatch, tmp_path):
    content = b"authorized synthetic resumable content"
    path = tmp_path / "download.bin"
    path.with_suffix(".bin.part").write_bytes(content[:10])
    write_json(
        path.with_suffix(".bin.resume.json"), {"url": "https://example.com/data", "etag": '"v1"'}
    )

    def handler(request):
        assert request.headers["Range"] == "bytes=10-"
        assert request.headers["If-Range"] == '"v1"'
        return httpx.Response(
            206,
            content=content[10:],
            headers={
                "etag": '"v1"',
                "content-range": f"bytes 10-{len(content) - 1}/{len(content)}",
            },
        )

    mock_client(monkeypatch, handler)
    download(
        "https://example.com/data", path, hashlib.sha256(content).hexdigest(), license_reviewed=True
    )
    assert path.read_bytes() == content


@pytest.mark.parametrize(
    "issue", ["checksum", "size", "bad_range", "etag_changed", "server_restart"]
)
def test_download_rejects_integrity_failures(monkeypatch, tmp_path, issue):
    content = b"test data"
    path = tmp_path / "download.bin"
    if issue in {"bad_range", "etag_changed", "server_restart"}:
        path.with_suffix(".bin.part").write_bytes(b"old")
        write_json(
            path.with_suffix(".bin.resume.json"),
            {"url": "https://example.com/data", "etag": '"v1"'},
        )

    def handler(request):
        if issue == "bad_range":
            return httpx.Response(
                206, content=content, headers={"etag": '"v1"', "content-range": "bytes 0-9/10"}
            )
        if issue == "etag_changed":
            return httpx.Response(
                206, content=content, headers={"etag": '"v2"', "content-range": "bytes 3-9/10"}
            )
        return httpx.Response(200, content=content, headers={"etag": '"v2"'})

    mock_client(monkeypatch, handler)
    digest = "0" * 64 if issue == "checksum" else hashlib.sha256(content).hexdigest()
    if issue == "server_restart":
        download("https://example.com/data", path, digest, license_reviewed=True)
        assert path.read_bytes() == content
    else:
        with pytest.raises(ValueError):
            download(
                "https://example.com/data",
                path,
                digest,
                license_reviewed=True,
                max_bytes=1 if issue == "size" else 100,
            )
