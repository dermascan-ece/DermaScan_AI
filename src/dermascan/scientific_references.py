"""Hash-bound local pointers; changing an approval never falls back to an old split.

The registry is a local operator configuration, not an authentication mechanism.
No HTTP endpoint can change it, approve a protocol, or freeze medical data.
"""

import json
import threading
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

import polars as pl
from pydantic import BaseModel, ConfigDict, Field

from dermascan.data_package import verify_package_source
from dermascan.freeze_protocol import _validate_reviews, verify_freeze_seal
from dermascan.io import fingerprint, safe_path, sha256, write_json
from dermascan.split import verify_split

REGISTRY = "data/research/references.json"
ModelName = Literal["M0", "M1", "M2", "M3"]
_REQUEST_REFERENCES: ContextVar[dict | None] = ContextVar(
    "research_request_references", default=None
)


@contextmanager
def reference_request():
    """Reuse a verified snapshot within one HTTP request, never between requests."""
    token = _REQUEST_REFERENCES.set({})
    try:
        yield
    finally:
        _REQUEST_REFERENCES.reset(token)


class FileRef(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    path: str = Field(min_length=1)
    sha256: str = Field(pattern=r"^[0-9a-f]{64}$")

    def checked(self, root: Path) -> Path:
        path = safe_path(root, self.path)
        if not path.is_file() or sha256(path) != self.sha256:
            raise ValueError("Registered artifact missing or changed")
        return path


class SplitRef(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    manifest: FileRef
    seal: FileRef | None = None
    protocol: FileRef | None = None
    approvals: list[FileRef] = Field(default_factory=list)
    package: FileRef | None = None


class ReferenceRegistry(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    schema_version: Literal["research-references-1"] = "research-references-1"
    namespace: Literal["real", "synthetic"]
    catalogue_version: str = Field(min_length=1)
    catalogue: FileRef
    candidate: SplitRef | None = None
    approved: SplitRef | None = None
    artifacts: dict[str, FileRef] = Field(default_factory=dict)
    models: dict[ModelName, dict[str, FileRef]] = Field(default_factory=dict)


@dataclass(frozen=True)
class ReferenceSnapshot:
    token: str
    status: str
    registry: ReferenceRegistry | None = None
    catalogue: pl.DataFrame | None = None
    train: pl.DataFrame | None = None
    manifest: dict[str, Any] | None = None
    split: Path | None = None
    package: Path | None = None

    def public(self) -> dict[str, Any]:
        return {
            "token": self.token,
            "status": self.status,
            "catalogue_version": self.registry.catalogue_version if self.registry else None,
            "approved": self.status == "approved",
            "test_frozen": self.status == "approved",
            "training_allowed": self.status == "approved",
            "namespace": self.registry.namespace if self.registry else None,
            "identity_assurance": "local declarations, not authenticated signatures",
        }

    def require(self) -> "ReferenceSnapshot":
        if self.status not in {"candidate", "approved"}:
            raise ValueError("Scientific references unavailable or invalid; no historical fallback")
        return self


class ReferenceResolver:
    def __init__(self, root: Path, namespace: Literal["real", "synthetic"] = "real"):
        self.root, self.namespace = root.resolve(), namespace
        self.lock = threading.RLock()
        self.cached: ReferenceSnapshot | None = None

    def resolve(self, *, force: bool = False) -> ReferenceSnapshot:
        scope = _REQUEST_REFERENCES.get()
        key = (self.root, self.namespace)
        if not force and scope is not None and key in scope:
            return scope[key]
        snapshot = self._resolve(safe_path(self.root, REGISTRY))
        if scope is not None:
            scope[key] = snapshot
        return snapshot

    def validate_proposal(self, path: Path) -> ReferenceSnapshot:
        return self._resolve(path).require()

    def _resolve(self, path: Path) -> ReferenceSnapshot:
        # Serialize cache population. Hash contents, including partition contents,
        # on every lookup: restoring size/mtime cannot revive a stale authorization.
        with self.lock:
            if not path.is_file():
                self.cached = None
                return ReferenceSnapshot("missing", "unavailable")
            if path.stat().st_size > 1_000_000:
                self.cached = None
                return ReferenceSnapshot("oversized", "invalid")
            try:
                raw = path.read_bytes()
            except OSError:
                return ReferenceSnapshot("unreadable", "invalid")
            token = fingerprint(raw.hex())
            try:
                registry = ReferenceRegistry.model_validate_json(raw)
                if registry.namespace != self.namespace:
                    raise ValueError("Reference namespaces cannot be mixed")
                selected = registry.approved or registry.candidate
                if selected is None:
                    raise ValueError("No current split registered")
                if Path(selected.manifest.path).name != "split_manifest.json":
                    raise ValueError("Split pointer must identify its manifest")
                catalogue_path = registry.catalogue.checked(self.root)
                split = selected.manifest.checked(self.root).parent
                manifest = json.loads((split / "split_manifest.json").read_text(encoding="utf-8"))
                for name, digest in manifest["files"].items():
                    if sha256(safe_path(split, name)) != digest:
                        raise ValueError("Partition changed")
                package = None
                if registry.approved:
                    if (
                        not all([selected.seal, selected.protocol, selected.package])
                        or len(selected.approvals) != 3
                    ):
                        raise ValueError(
                            "Approved reference requires seal, protocol, three approvals and P3 package"
                        )
                    assert selected.seal and selected.protocol and selected.package
                    if selected.seal.checked(self.root) != split / "freeze_seal.json":
                        raise ValueError("Seal must belong to this split")
                    protocol = selected.protocol.checked(self.root)
                    approvals = [ref.checked(self.root) for ref in selected.approvals]
                    receipt_path = split / "freeze_receipt.json"
                    if sha256(receipt_path) != manifest["freeze_receipt_sha256"]:
                        raise ValueError("Receipt changed")
                    receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
                    if (
                        receipt["protocol_sha256"] != sha256(protocol)
                        or receipt["protocol"] != json.loads(protocol.read_text(encoding="utf-8"))
                        or receipt["reviews"] != _validate_reviews(protocol, approvals)
                    ):
                        raise ValueError("Approvals do not bind this frozen release")
                    package = selected.package.checked(self.root).parent
                    if Path(selected.package.path).name != "package_manifest.json":
                        raise ValueError("Package pointer must identify its manifest")
                    handoff = json.loads(
                        (package / "package_manifest.json").read_text(encoding="utf-8")
                    )
                    for name, digest in handoff["files"].items():
                        if sha256(safe_path(package, name)) != digest:
                            raise ValueError("Package changed")
                elif manifest.get("frozen"):
                    raise ValueError("A frozen split requires the approved reference chain")
                if self.cached and self.cached.token == token:
                    return self.cached
                manifest = verify_split(split, require_frozen=registry.approved is not None)
                if registry.approved:
                    verify_freeze_seal(split, manifest)
                if package:
                    verify_package_source(package, split)
                frame = pl.read_parquet(catalogue_path)
                train = pl.read_parquet(split / "train.parquet")
                if "image_type" not in frame.columns:
                    raise ValueError("Catalogue image types are required for namespace isolation")
                synthetic_rows = frame.filter(pl.col("image_type") == "synthetic").height
                if (self.namespace == "real" and synthetic_rows) or (
                    self.namespace == "synthetic" and synthetic_rows != len(frame)
                ):
                    raise ValueError("Generated and medical reference spaces cannot be mixed")
                # Catalogue labels/hashes cannot be substituted behind valid split IDs.
                all_parts = pl.concat(
                    [pl.read_parquet(split / name) for name in manifest["files"]], how="vertical"
                )
                cols = [
                    "image_id",
                    "image_hash",
                    "original_label",
                    "image_type",
                    "dataset",
                    "role",
                    "license",
                    "usage_status",
                    "patient_id",
                    "lesion_id",
                    "skin_tone",
                    "skin_tone_source",
                ]
                if frame["image_id"].n_unique() != len(frame):
                    raise ValueError("Catalogue identifiers are ambiguous")
                joined = all_parts.select(cols).join(
                    frame.select(cols), on="image_id", suffix="_catalogue", how="left"
                )
                if (
                    len(joined) != len(all_parts)
                    or joined.filter(
                        pl.col("image_hash_catalogue").is_null()
                        | (pl.col("image_hash") != pl.col("image_hash_catalogue"))
                        | ~pl.col("original_label").eq_missing(pl.col("original_label_catalogue"))
                        | pl.any_horizontal(
                            ~pl.col(name).eq_missing(pl.col(name + "_catalogue"))
                            for name in cols
                            if name not in {"image_id", "image_hash", "original_label"}
                        )
                    ).height
                ):
                    raise ValueError("Catalogue and split differ")
                if path.read_bytes() != raw:
                    raise ValueError("Registry changed during resolution; retry")
                self.cached = ReferenceSnapshot(
                    token,
                    "approved" if registry.approved else "candidate",
                    registry,
                    frame,
                    train,
                    manifest,
                    split,
                    package,
                )
                return self.cached
            except (
                OSError,
                ValueError,
                KeyError,
                TypeError,
                AttributeError,
                IndexError,
                pl.exceptions.PolarsError,
            ):
                self.cached = None
                return ReferenceSnapshot(token, "invalid")


def file_ref(root: Path, path: Path) -> FileRef:
    return FileRef(path=path.resolve().relative_to(root.resolve()).as_posix(), sha256=sha256(path))


def activate(root: Path, value: ReferenceRegistry) -> dict[str, Any]:
    """Validate in a staging registry before atomically activating; no approvals created."""
    from tempfile import TemporaryDirectory

    # Validate the proposed pointer against the real root using the same resolver,
    # without replacing the active registry before validation.
    with TemporaryDirectory(prefix="dermascan-reference-") as directory:
        staged = Path(directory) / "references.json"
        write_json(staged, value.model_dump())
        resolver = ReferenceResolver(root, value.namespace)
        # Resolver accepts only the fixed registry location during normal operation.
        # Validate a proposed value via a read-only override of that single file.
        snapshot = resolver.validate_proposal(staged)
    write_json(safe_path(root, REGISTRY), value.model_dump())
    return snapshot.public()
