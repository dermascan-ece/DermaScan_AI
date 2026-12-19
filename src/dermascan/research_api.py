"""Local-only P2 research adapter. No clinical routes, arbitrary file reads or freeze actions."""

import hashlib
import hmac
import io
import json
import logging
import os
import secrets
import threading
import time
from datetime import datetime
from pathlib import Path
from typing import Annotated, Any, Literal, cast

import numpy as np
import polars as pl
from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageOps
from pydantic import BaseModel, ConfigDict, Field
from starlette.concurrency import run_in_threadpool
from starlette.middleware.gzip import GZipMiddleware
from starlette.middleware.trustedhost import TrustedHostMiddleware

from dermascan.compat import UTC
from dermascan.dashboard_inputs import metrics_view
from dermascan.evaluation import aggregate_export
from dermascan.io import fingerprint, safe_path, sha256
from dermascan.review_store import ReviewConflict, ReviewStore
from dermascan.scientific_references import ReferenceResolver, reference_request
from dermascan.segmentation import mask_morphology
from dermascan.static_csp import static_policy

Mode = Literal["real", "synthetic"]
Population = Literal["historical", "structural", "cross"]
ResearchAudience = Literal["p2", "p3"]
BOUND_ARTIFACTS = {
    "reports/v0.4.0/review/queue.json": "review_historical",
    "reports/v0.5.0/graph/review/queue.json": "review_structural",
    "reports/v0.5.0/cross_dataset_review/queue.json": "review_cross",
    "data/unified/v0.3.0/ham_conservative.parquet": "mask_parent_catalogue",
    "data/unified/v0.4.0/unified_catalogue.parquet": "review_cross_catalogue",
    "data/unified/v0.5.0/ham_unique.parquet": "review_structural_catalogue",
    "data/unified/v0.3.0/auxiliary_masks.parquet": "mask_catalogue",
    "reports/v0.4.0/mask_provenance.json": "mask_provenance",
    "reports/v0.5.0/masks/mask_audit_summary.json": "mask_audit",
    "docs/p2/REPORT_V06.md": "reports",
    "RECETTE_COMPLETE_P2.md": "report_acceptance",
    "docs/p2/FREEZE_PROTOCOL.md": "report_protocol",
}

POPULATIONS = {
    "historical": (
        "reports/v0.4.0/review/queue.json",
        "data/unified/v0.3.0/ham_conservative.parquet",
        "data/reviews/v0.4.0.sqlite3",
    ),
    "structural": (
        "reports/v0.5.0/graph/review/queue.json",
        "data/unified/v0.5.0/ham_unique.parquet",
        "data/reviews/graph-v0.5.0.sqlite3",
    ),
    "cross": (
        "reports/v0.5.0/cross_dataset_review/queue.json",
        "data/unified/v0.4.0/unified_catalogue.parquet",
        "data/reviews/cross-v0.5.0.sqlite3",
    ),
}


class Vote(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    pair_id: str = Field(min_length=1, max_length=80)
    reviewer: str = Field(min_length=2, max_length=100)
    decision: Literal[
        "confirmed_duplicate",
        "same_lesion",
        "same_patient",
        "independent",
        "uncertain",
        "quarantine",
    ]
    reason: str = Field(min_length=5, max_length=2000)
    confidence: float = Field(ge=0, le=1, allow_inf_nan=False)
    revision: int = Field(ge=0)
    protocol_token: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")


class CatalogueRow(BaseModel):
    id: str
    dataset: str
    category: str | None
    width: int | None
    height: int | None
    brightness: float | None
    quality: str
    license: str


class CataloguePage(BaseModel):
    items: list[CatalogueRow]
    total: int
    page: int
    size: int
    scope: Literal["training_only_no_heldout_labels"]
    synthetic: bool


def descriptive_histogram(values: list[float | int | None], bins: int = 18) -> dict[str, Any]:
    """Return bounded descriptive bins without exposing catalogue rows."""
    clean = sorted(float(value) for value in values if value is not None and np.isfinite(value))
    missing = len(values) - len(clean)
    if not clean:
        return {"n": 0, "missing": missing, "median": None, "edges": [], "counts": []}
    low, high = clean[0], clean[-1]
    count = 1 if low == high else bins
    step = (high - low) / count if count > 1 else 0.0
    edges = [low + step * i for i in range(count + 1)] if count > 1 else [low, high]
    counts = [0] * count
    for value in clean:
        index = 0 if count == 1 else min(count - 1, int((value - low) / step))
        counts[index] += 1
    median = clean[len(clean) // 2]
    return {
        "n": len(clean),
        "missing": missing,
        "median": median,
        "edges": edges,
        "counts": counts,
    }


class ResearchData:
    def __init__(self, root: Path, state: Path):
        self.root, self.state = root.resolve(), state.resolve()
        state.mkdir(parents=True, exist_ok=True)
        key = state / "pseudonym.key"
        try:
            with key.open("xb") as stream:
                stream.write(secrets.token_bytes(32))
        except FileExistsError:
            pass
        self.key = key.read_bytes()
        if len(self.key) != 32:
            raise ValueError("Invalid local pseudonym key; do not generate unstable identifiers")
        self.cache: dict[str, tuple[Any, Any]] = {}
        self.lock = threading.RLock()
        self.references = ReferenceResolver(self.root)
        self.pseudonyms: dict[str, str] = {}

    def catalogue_frame(self) -> pl.DataFrame:
        snapshot = self.references.resolve().require()
        assert snapshot.catalogue is not None
        return snapshot.catalogue

    def pseudo(self, identifier: str) -> str:
        with self.lock:
            if identifier not in self.pseudonyms:
                if len(self.pseudonyms) >= 50000:
                    self.pseudonyms.clear()
                self.pseudonyms[identifier] = (
                    "P2-" + hmac.new(self.key, identifier.encode(), hashlib.sha256).hexdigest()[:16]
                )
            return self.pseudonyms[identifier]

    def read(self, relative: str) -> Any:
        path = safe_path(self.root, relative)
        if not path.is_file():
            return None
        if path.suffix != ".parquet" and path.stat().st_size > 30_000_000:
            raise ValueError("Report size limit")
        if relative in BOUND_ARTIFACTS:
            snapshot = self.references.resolve().require()
            ref = (
                snapshot.registry.artifacts.get(BOUND_ARTIFACTS[relative])
                if snapshot.registry
                else None
            )
            if ref is None or ref.checked(self.root) != path:
                raise ValueError("Historical artifact not registered for this reference")
        with self.lock:
            stamp = sha256(path)
            old = self.cache.get(relative)
            if old is not None and old[0] == stamp:
                return old[1]
            if path.suffix == ".parquet":
                value = pl.read_parquet(path)
            else:
                if path.stat().st_size > 30_000_000:
                    raise ValueError("Report size limit")
                value = json.loads(path.read_text(encoding="utf-8"))
            if sha256(path) != stamp:
                raise ValueError("Artifact changed during read; retry")
            if len(self.cache) >= 40:
                self.cache.clear()
            self.cache[relative] = (stamp, value)
            return value

    def summary(self, mode: Mode) -> dict:
        if mode == "synthetic":
            return {
                "synthetic": True,
                "dataset_count": 1,
                "photographs": 96,
                "readable_photographs": 96,
                "unique_readable_sha256": 96,
                "quarantined_photographs": 0,
                "datasets": {
                    "generated_shapes": {
                        "photographs": 96,
                        "unique_sha256": 96,
                        "license": ["Generated geometric fixture"],
                        "usage_status": {"reviewed": 96},
                        "source_labels": {"circle": 48, "square": 48},
                        "missing_metadata": {"patient_id": 96},
                        "annotated_skin_tone": {},
                    }
                },
            }
        from collections import Counter

        snapshot = self.references.resolve().require()
        frame = snapshot.catalogue
        assert frame is not None
        cached = self.cache.get("summary")
        if cached and cached[0] == snapshot.token:
            return cached[1]
        readable = frame.filter(pl.col("audit_status") == "readable")
        datasets = {}
        for dataset in sorted(frame["dataset"].unique()):
            subset = frame.filter(pl.col("dataset") == dataset)
            rows = subset.to_dicts()
            datasets[dataset] = {
                "photographs": len(subset),
                "unique_sha256": subset.filter(pl.col("audit_status") == "readable")["image_hash"]
                .drop_nulls()
                .n_unique(),
                "license": sorted({r["license"] for r in rows if r.get("license")}),
                "usage_status": dict(Counter(r["usage_status"] for r in rows)),
                "source_labels": dict(
                    Counter(str(r.get("original_label") or "unknown") for r in rows)
                ),
                "missing_metadata": {
                    key: sum(r.get(key) is None for r in rows)
                    for key in ["patient_id", "lesion_id", "skin_tone"]
                },
                "annotated_skin_tone": dict(
                    Counter(str(r["skin_tone"]) for r in rows if r.get("skin_tone") is not None)
                ),
            }
        result = {
            "synthetic": False,
            "dataset_count": len(datasets),
            "photographs": len(frame),
            "readable_photographs": len(readable),
            "unique_readable_sha256": readable["image_hash"].drop_nulls().n_unique(),
            "quarantined_photographs": frame.filter(pl.col("usage_status") == "quarantine").height,
            "datasets": datasets,
        }
        self.cache["summary"] = (snapshot.token, result)
        return result

    def rows(self, mode: Mode) -> list[dict]:
        if mode == "synthetic":
            return [
                {
                    "id": f"shape-{i}",
                    "dataset": "generated_shapes",
                    "category": "circle" if i % 2 else "square",
                    "width": 256,
                    "height": 256,
                    "brightness": 96 + i,
                    "quality": "generated",
                    "license": "Generated shapes",
                }
                for i in range(96)
            ]
        snapshot = self.references.resolve().require()
        frame, training = snapshot.catalogue, snapshot.train
        assert frame is not None and training is not None
        stamp = snapshot.token
        with self.lock:
            cached = self.cache.get("authorized_rows")
            if cached is not None and cached[0] == stamp:
                return cached[1]
            selected = frame.filter(
                pl.col("image_id").is_in(training["image_id"].implode())
                & (pl.col("usage_status") == "reviewed")
                & (pl.col("license").str.strip_chars().str.len_chars() > 0)
            )
            rows = [
                {
                    "id": self.pseudo(r["image_id"]),
                    "dataset": r["dataset"],
                    "category": r["original_label"],
                    "width": r["image_width"],
                    "height": r["image_height"],
                    "brightness": r["brightness"],
                    "quality": r["quality_flags"] or "no technical flag",
                    "license": r["license"],
                }
                for r in selected.to_dicts()
            ]
            self.cache["authorized_rows"] = (stamp, rows)
            return rows

    def graph(self, mode: Mode) -> dict:
        import networkx as nx

        from dermascan.graph_analysis import evidence_graph

        if mode == "synthetic":
            pairs = self.pairs(mode)
            identifiers = sorted({r[s] for r in pairs for s in ["left", "right"]})
            graph = nx.Graph((r["left"], r["right"]) for r in pairs)
            datasets = dict.fromkeys(identifiers, "generated_shapes")
        else:
            snapshot = self.references.resolve().require()
            source_files = [
                "reports/v0.4.0/review/queue.json",
                "reports/v0.5.0/cross_dataset_review/queue.json",
            ]
            stamp = (snapshot.token,) + tuple(
                sha256(self.root / p) if (self.root / p).exists() else "" for p in source_files
            )
            cached = self.cache.get("public_graph")
            if cached is not None and cached[0] == stamp:
                return cached[1]
            frame = snapshot.catalogue
            if frame is None:
                raise HTTPException(503, "Graph catalogue unavailable")
            frame = frame.filter(
                (pl.col("usage_status") == "reviewed")
                & (pl.col("license").str.strip_chars().str.len_chars() > 0)
            )
            allowed = set(frame["image_id"])
            pairs = self.pairs(mode, "historical") + self.pairs(mode, "cross")
            pairs = [p for p in pairs if {p["left"], p["right"]}.issubset(allowed)]
            graph = evidence_graph(frame, pairs)
            identifiers = sorted(graph.nodes)
            datasets = dict(frame.select("image_id", "dataset").iter_rows())
        indices = {value: i for i, value in enumerate(identifiers)}
        components = {
            node: i
            for i, nodes in enumerate(
                sorted(nx.connected_components(graph), key=lambda s: (-len(s), min(s)))
            )
            for node in nodes
        }
        articulations = set(nx.articulation_points(graph))
        bridges = [
            (a, b)
            for a, b in nx.bridges(graph)
            if graph[a][b].get("kinds", ["visual_hypothesis"]) == ["visual_hypothesis"]
        ]
        endpoints = {n for a, b in bridges for n in [a, b]}
        result = {
            "nodes": [
                {
                    "id": self.pseudo(n) if mode == "real" else n,
                    "dataset": datasets[n],
                    "component": components[n],
                    "articulation": n in articulations,
                    "bridge": n in endpoints,
                }
                for n in identifiers
            ],
            "edges": [[indices[a], indices[b]] for a, b in graph.edges],
            "bridge_edges": [[indices[a], indices[b]] for a, b in bridges],
            "component_count": len(set(components.values())),
            "articulation_count": len(articulations),
            "layout_semantics": "Graphical arrangement, not a clinical distance or embedding",
            "synthetic": mode == "synthetic",
            "scope": "rights-reviewed sources, quarantine excluded; graph connectivity never confirms clinical identity",
        }
        if mode == "real":
            self.cache["public_graph"] = (stamp, result)
        return result

    def pairs(self, mode: Mode, population: Population = "historical") -> list[dict]:
        if mode == "synthetic":
            return [
                {"left": f"shape-{i}", "right": f"shape-{i + 1}", "level": "A" if i < 4 else "C"}
                for i in range(95)
            ]
        queue_path = POPULATIONS[population][0]
        queue = self.read(queue_path) or []
        snapshot = self.references.resolve().require()
        frame = snapshot.catalogue
        if frame is None:
            return []
        if not queue:
            return []
        historical = self.read(POPULATIONS[population][1])
        if not isinstance(historical, pl.DataFrame):
            raise ValueError("Historical pair catalogue unavailable")
        endpoints = {pair[side] for pair in queue for side in ("left", "right")}
        compared = (
            frame.filter(pl.col("image_id").is_in(list(endpoints)))
            .select("image_id", "image_hash")
            .join(
                historical.select("image_id", "image_hash"),
                on="image_id",
                suffix="_historical",
                how="left",
            )
        )
        if compared.filter(
            ~pl.col("image_hash").eq_missing(pl.col("image_hash_historical"))
        ).height:
            raise ValueError("Historical pair photograph changed; review provenance required")
        stamp = (snapshot.token, self.cache.get(queue_path, (None,))[0])
        key = "pairs:" + population
        cached = self.cache.get(key)
        if cached and cached[0] == stamp:
            return cached[1]
        allowed = set(
            frame.filter(
                (pl.col("usage_status") == "reviewed")
                & (pl.col("license").str.strip_chars().str.len_chars() > 0)
            )["image_id"]
        )
        result = [r for r in queue if {r["left"], r["right"]}.issubset(allowed)]
        self.cache[key] = (stamp, result)
        return result

    def store(
        self, mode: Mode, population: Population = "historical", *, writable: bool = False
    ) -> ReviewStore:
        if mode == "synthetic":
            return ReviewStore(
                self.state
                / (
                    "synthetic-reviews.sqlite3"
                    if population == "historical"
                    else "synthetic-" + population + ".sqlite3"
                ),
                "NEXTGEN-GEOMETRIC-DEMO-v1:" + population,
                read_only=not writable,
            )
        queue_name, catalogue_name, ledger_name = POPULATIONS[population]
        self.read(queue_name)
        self.read(catalogue_name)
        queue, catalogue = self.root / queue_name, self.root / catalogue_name
        return ReviewStore(
            self.root / ledger_name,
            "similarity-v1:" + sha256(queue) + ":" + sha256(catalogue),
            read_only=not writable,
        )

    def review_snapshot(self, mode: Mode, population: Population = "historical") -> tuple:
        pairs = self.pairs(mode, population)
        store = self.store(mode, population)
        records, revision = store.snapshot()
        key = "consensus:" + mode + ":" + population
        stamp = (
            store.protocol,
            revision,
            fingerprint(records),
            self.references.resolve().token if mode == "real" else "synthetic",
        )
        with self.lock:
            cached = self.cache.get(key)
            if cached and cached[0] == stamp:
                consensus = cached[1]
            else:
                consensus = store.consensus(pairs, records)
                self.cache[key] = (stamp, consensus)
        return pairs, records, revision, consensus, store.protocol

    def image(
        self,
        identifier: str,
        mode: Mode,
        mask: bool,
        review: bool = False,
        population: Population = "historical",
    ) -> Image.Image:
        if mode == "synthetic":
            if identifier not in {f"shape-{i}" for i in range(96)}:
                raise HTTPException(404, "Image unavailable")
            image = Image.new("RGB", (256, 256), "black" if mask else "#122b38")
            draw = ImageDraw.Draw(image)
            if int(identifier.split("-")[1]) % 2:
                draw.ellipse((48, 36, 212, 220), fill="white" if mask else "#36d5ae")
            else:
                draw.rounded_rectangle(
                    (45, 50, 210, 218), radius=20, fill="white" if mask else "#58b1f3"
                )
            return image
        if mask:
            snapshot = self.references.resolve().require()
            parent_ref = (
                snapshot.registry.artifacts.get("mask_parent_catalogue")
                if snapshot.registry
                else None
            )
            if parent_ref is None:
                raise HTTPException(403, "Mask parent reference unavailable")
            parents = self.read(parent_ref.checked(self.root).relative_to(self.root).as_posix())
            current = snapshot.catalogue
            assert current is not None
            photo = next(
                (
                    (image_id, digest)
                    for image_id, digest in current.select("image_id", "image_hash").iter_rows()
                    if self.pseudo(image_id) == identifier
                ),
                None,
            )
            if photo is None:
                raise HTTPException(403, "Mask annotation is not bound to the current photograph")
            parent = parents.filter(pl.col("image_id") == photo[0])
            if len(parent) != 1 or parent["image_hash"][0] != photo[1]:
                raise HTTPException(403, "Mask annotation is not bound to the current photograph")
            provenance = self.read("reports/v0.4.0/mask_provenance.json") or {}
            catalogue = self.root / "data/unified/v0.3.0/auxiliary_masks.parquet"
            if (
                provenance.get("research_use_rights_verified") is not True
                or not catalogue.is_file()
                or sha256(catalogue) != provenance.get("local_mask_catalogue_sha256")
            ):
                raise HTTPException(403, "Mask provenance unavailable")
            eligible = {r["id"] for r in self.rows("real")}
            if identifier not in eligible:
                raise HTTPException(404, "Mask unavailable")
            masks = self.read("data/unified/v0.3.0/auxiliary_masks.parquet")
            row = next(
                (r for r in masks.to_dicts() if self.pseudo(r["parent_image_id"]) == identifier),
                None,
            )
            if row is None:
                raise HTTPException(404, "Mask unavailable")
            path = Path(row["storage_path"]).resolve()
            if not path.is_relative_to(self.root) or sha256(path) != row["sha256"]:
                raise HTTPException(409, "Mask integrity changed")
            with Image.open(path) as source:
                result = source.convert("L")
                result.info.clear()
                return result
        frame = self.catalogue_frame()
        if frame is None:
            raise HTTPException(404, "Image unavailable")
        # Only training photos or endpoints of registered, rights-reviewed P2 pairs.
        # No class labels or raw paths are sent with review images.
        eligible = {r["id"] for r in self.rows("real")}
        if review:
            eligible.update(
                self.pseudo(p[side])
                for p in self.pairs("real", population)
                for side in ["left", "right"]
            )
        if identifier not in eligible:
            raise HTTPException(404, "Image unavailable")
        row = next((r for r in frame.to_dicts() if self.pseudo(r["image_id"]) == identifier), None)
        if row is None:
            raise HTTPException(404, "Image unavailable")
        path = safe_path(self.root, row["image_path"])
        if sha256(path) != row["image_hash"]:
            raise HTTPException(409, "Image integrity changed")
        with Image.open(path) as source:
            image = ImageOps.exif_transpose(source).convert("RGB")
            image.thumbnail((1024, 1024))
            image.info.clear()
            return image


def create_app(
    root: Path | None = None, state: Path | None = None, static: Path | None = None
) -> FastAPI:
    base = Path(__file__).resolve().parents[2]
    root = root or Path(os.environ.get("DERMASCAN_DATA_HOME", str(base)))
    state = state or Path(
        os.environ.get("DERMASCAN_RESEARCH_STATE", str(base / ".runtime/research"))
    )
    configured_audience = os.environ.get("DERMASCAN_RESEARCH_AUDIENCE", "p2").strip().lower()
    if configured_audience not in {"p2", "p3"}:
        raise ValueError("DERMASCAN_RESEARCH_AUDIENCE must be exactly p2 or p3")
    audience = cast(ResearchAudience, configured_audience)
    data = ResearchData(root, state)
    if static is None:
        static = base / "apps/research-dashboard/out"
    content_policy = static_policy(static)
    app = FastAPI(
        title="DermaScanAI P2 Research API",
        version="0.7.0",
        docs_url=None,
        redoc_url=None,
        openapi_url="/api/openapi.json",
    )
    app.add_middleware(
        TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost", "testserver"]
    )
    app.add_middleware(GZipMiddleware, minimum_size=1024, compresslevel=5)
    app.state.data = data
    app.state.research_audience = audience

    @app.middleware("http")
    async def boundaries(request: Request, call_next):
        with reference_request():
            return await process_boundaries(request, call_next)

    async def process_boundaries(request: Request, call_next):
        started = time.perf_counter()
        # Host headers and declared reviewers are not authentication. Never serve
        # this private operator adapter to a remote peer, even if misbound.
        if request.client and request.client.host not in {"127.0.0.1", "::1", "testclient"}:
            return JSONResponse({"error": {"code": "local_only"}}, status_code=403)
        if audience == "p3" and (
            request.url.path.startswith(("/api/v1/reviews", "/api/v1/graph", "/api/v1/masks"))
            or request.query_params.get("purpose") == "review"
            or (
                request.url.path.startswith("/api/v1/images/")
                and (
                    request.query_params.get("mask", "false").lower()
                    in {"true", "1", "on", "yes", "y", "t"}
                    or request.query_params.get("contour", "false").lower()
                    in {"true", "1", "on", "yes", "y", "t"}
                )
            )
        ):
            return JSONResponse({"error": {"code": "p2_operator_only"}}, status_code=403)
        if request.method in {"POST", "PUT", "PATCH", "DELETE"}:
            origin = request.headers.get("origin")
            if request.headers.get("x-p2-research") != "1" or (
                origin and origin != str(request.base_url).rstrip("/")
            ):
                return JSONResponse(
                    {
                        "error": {
                            "code": "origin_denied",
                            "message": "Local same-origin request required",
                        }
                    },
                    status_code=403,
                )
            length = request.headers.get("content-length", "0")
            if not length.isdecimal() or int(length) > 16_384 or len(await request.body()) > 16_384:
                return JSONResponse(
                    {"error": {"code": "too_large", "message": "Request too large"}},
                    status_code=413,
                )
        try:
            if (
                request.url.path == "/api/v1/reviews/export"
                and request.query_params.get("mode") == "real"
            ):
                return JSONResponse({"error": {"code": "p2_operator_only"}}, status_code=403)
            if (
                request.url.path == "/api/v1/reviews"
                and request.method == "POST"
                and request.query_params.get("mode") == "real"
                and os.environ.get("DERMASCAN_ALLOW_REAL_REVIEWS") != "1"
            ):
                return JSONResponse({"error": {"code": "real_writes_disabled"}}, status_code=403)
            expected_reference = request.headers.get("x-p2-reference") or request.query_params.get(
                "reference"
            )
            sensitive = request.url.path.startswith(
                (
                    "/api/v1/catalogue",
                    "/api/v1/projection",
                    "/api/v1/images",
                    "/api/v1/evaluation",
                    "/api/v1/graph",
                    "/api/v1/reviews",
                    "/api/v1/masks",
                    "/api/v1/pipeline",
                    "/api/v1/overview",
                    "/api/v1/reports",
                )
            )
            token = None
            default_mode = (
                "synthetic"
                if (
                    request.url.path.startswith("/api/v1/images/")
                    or (request.url.path == "/api/v1/reviews" and request.method == "POST")
                    or request.url.path in {"/api/v1/reviews/history", "/api/v1/reviews/export"}
                )
                else "real"
            )
            real_only = request.url.path.startswith("/api/v1/reports")
            if sensitive and (
                real_only or request.query_params.get("mode", default_mode) == "real"
            ):
                initial = await run_in_threadpool(data.references.resolve)
                if request.url.path == "/api/v1/evaluation":
                    token = initial.token if initial.status in {"candidate", "approved"} else None
                else:
                    token = initial.require().token
                if expected_reference and expected_reference != token:
                    return JSONResponse(
                        {
                            "error": {
                                "code": "reference_changed",
                                "message": "Scientific reference changed; reload",
                            }
                        },
                        status_code=409,
                        headers={"Cache-Control": "no-store"},
                    )
            response = await call_next(request)
            current = (
                await run_in_threadpool(data.references.resolve, force=True) if token else None
            )
            if current and (
                current.token != token or current.status not in {"candidate", "approved"}
            ):
                response = JSONResponse(
                    {
                        "error": {
                            "code": "reference_changed",
                            "message": "Scientific reference changed; reload",
                        }
                    },
                    status_code=409,
                )
        except (OSError, ValueError, KeyError):
            response = JSONResponse(
                {
                    "error": {
                        "code": "artifact_error",
                        "message": "Local artifact unavailable or invalid; inspect the local audit",
                    }
                },
                status_code=503,
            )
        logging.getLogger("dermascan.research").info(
            json.dumps(
                {
                    "method": request.method,
                    "route": getattr(request.scope.get("route"), "path", "static"),
                    "status": response.status_code,
                    "elapsed_ms": round((time.perf_counter() - started) * 1000, 3),
                }
            )
        )
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Content-Security-Policy"] = content_policy
        response.headers["Server-Timing"] = f"app;dur={(time.perf_counter() - started) * 1000:.2f}"
        return response

    @app.exception_handler(HTTPException)
    async def http_error(_request, error):
        return JSONResponse(
            {"error": {"code": str(error.status_code), "message": error.detail}},
            status_code=error.status_code,
        )

    @app.exception_handler(RequestValidationError)
    async def validation_error(_request, _error):
        return JSONResponse(
            {"error": {"code": "validation", "message": "Invalid request parameters"}},
            status_code=422,
        )

    @app.exception_handler(Exception)
    async def internal_error(_request, _error):
        return JSONResponse(
            {
                "error": {
                    "code": "artifact_error",
                    "message": "Local artifact unavailable or invalid; inspect the local audit",
                }
            },
            status_code=503,
        )

    @app.get("/api/docs", include_in_schema=False)
    def contract_reference():
        # A self-contained OpenAPI reference; no CDN blocked by our strict CSP.
        return JSONResponse(app.openapi())

    @app.get("/api/v1/health")
    def health():
        return {
            "status": "ok",
            "scope": "P2-local-research",
            "clinical_api": False,
            "pid": os.getpid(),
        }

    @app.get("/api/v1/overview")
    def overview(mode: Mode = "real"):
        reference = data.references.resolve() if mode == "real" else None
        summary = data.summary(mode)
        pairs, records, revision, consensus, _ = data.review_snapshot(mode)
        agreed = sum(r["status"] == "agreed" for r in consensus)
        mask_info = (
            data.read("reports/v0.5.0/masks/mask_audit_summary.json")
            if mode == "real"
            else {"masks": 96}
        )
        return {
            **summary,
            "masks": mask_info,
            "review": {
                "pairs": len(pairs),
                "records": len(records),
                "revision": revision,
                "groups": len({p.get("review_bundle") for p in pairs if p.get("review_bundle")}),
                "agreed": agreed,
            },
            "model_status": (
                "registered_unverified"
                if reference and reference.registry and reference.registry.models
                else "not_evaluated"
            )
            if mode == "real"
            else "synthetic",
            "model_registration_count": len(reference.registry.models)
            if reference and reference.registry
            else 0,
            "test_frozen": data.references.resolve().status == "approved"
            if mode == "real"
            else False,
            "reference": data.references.resolve().public()
            if mode == "real"
            else {"token": "synthetic-geometric-v1", "status": "synthetic", "approved": False},
            "dvc": "suspended",
            "integrity": {
                "proof": "Previous complete SHA scan",
                "status": "verified_historical"
                if data.read("reports/verification/recette-v06-full-integrity.json")
                else "proof_unavailable",
                "live_rescan": False,
            },
            "limitations": [
                "Academic research, not a diagnosis",
                "Candidate split, human approvals pending",
                "PAD remains quarantined; DDI unavailable",
            ],
        }

    @app.get("/api/v1/catalogue", response_model=CataloguePage)
    def catalogue(
        mode: Mode = "real",
        page: Annotated[int, Query(ge=1)] = 1,
        size: Annotated[int, Query(ge=1, le=100)] = 30,
        search: Annotated[str, Query(max_length=100)] = "",
        dataset: Annotated[str, Query(max_length=50)] = "",
    ):
        rows = [
            r
            for r in data.rows(mode)
            if (not dataset or r["dataset"] == dataset)
            and search.casefold() in (r["id"] + " " + (r["category"] or "")).casefold()
        ]
        return {
            "items": rows[(page - 1) * size : page * size],
            "total": len(rows),
            "page": page,
            "size": size,
            "scope": "training_only_no_heldout_labels",
            "synthetic": mode == "synthetic",
        }

    @app.get("/api/v1/catalogue/statistics")
    def catalogue_statistics(
        mode: Mode = "real",
        dataset: Annotated[str, Query(max_length=50)] = "",
    ):
        rows = [r for r in data.rows(mode) if not dataset or r["dataset"] == dataset]
        return {
            "synthetic": mode == "synthetic",
            "scope": "training",
            "rows": len(rows),
            "measures": {
                "brightness": descriptive_histogram([r["brightness"] for r in rows]),
                "megapixels": descriptive_histogram(
                    [
                        (r["width"] * r["height"] / 1_000_000)
                        if r["width"] is not None and r["height"] is not None
                        else None
                        for r in rows
                    ]
                ),
            },
        }

    @app.get("/api/v1/graph")
    def graph(mode: Mode = "real"):
        # Already a strictly constructed public DTO; avoid FastAPI's recursive
        # jsonable_encoder traversal over tens of thousands of graph elements.
        return JSONResponse(data.graph(mode))

    @app.get("/api/v1/graph/components")
    def graph_components(mode: Mode = "real"):
        from collections import Counter

        value = data.graph(mode)
        counts = Counter(n.get("component", 0) for n in value["nodes"])
        critical = Counter(
            n.get("component", 0)
            for n in value["nodes"]
            if n.get("bridge") or n.get("articulation")
        )
        return {
            "synthetic": mode == "synthetic",
            "components": [
                {"id": c, "nodes": n, "critical_nodes": critical[c]}
                for c, n in sorted(counts.items(), key=lambda item: (-item[1], item[0]))
            ],
        }

    @app.get("/api/v1/graph/subgraph")
    def subgraph(
        mode: Mode = "real",
        component: Annotated[int, Query(ge=0, le=100000)] = 0,
        offset: Annotated[int, Query(ge=0)] = 0,
        limit: Annotated[int, Query(ge=1, le=50000)] = 1800,
    ):
        value = data.graph(mode)
        candidates = [i for i, n in enumerate(value["nodes"]) if n.get("component", 0) == component]
        selected = candidates[offset : offset + limit]
        indices = {original: i for i, original in enumerate(selected)}
        edges = [
            [indices[a], indices[b]] for a, b in value["edges"] if a in indices and b in indices
        ]
        return JSONResponse(
            {
                **value,
                "nodes": [value["nodes"][i] for i in selected],
                "edges": edges,
                "bridge_edges": [
                    [indices[a], indices[b]]
                    for a, b in value.get("bridge_edges", [])
                    if a in indices and b in indices
                ],
                "component_total_nodes": len(candidates),
                "offset": offset,
                "limit": limit,
                "has_more": offset + limit < len(candidates),
                "scope": "induced_subgraph_no_heldout_labels",
            }
        )

    @app.get("/api/v1/references")
    def references():
        return data.references.resolve().public()

    @app.get("/api/v1/projection")
    def projection(mode: Mode = "real"):
        from sklearn.decomposition import PCA
        from sklearn.preprocessing import StandardScaler

        if mode == "real":
            snapshot = data.references.resolve().require()
            frame, training = snapshot.catalogue, snapshot.train
            if frame is None or training is None:
                raise HTTPException(503, "Training quality features unavailable")
            columns = ["image_width", "image_height", "brightness", "contrast", "blur_variance"]
            frame = frame.filter(
                pl.col("image_id").is_in(training["image_id"].implode())
                & (pl.col("usage_status") == "reviewed")
                & (pl.col("license").str.strip_chars().str.len_chars() > 0)
            ).sort("image_id")
            values = frame.select(columns).to_numpy().astype(float)
            valid = np.isfinite(values).all(axis=1)
            frame = frame.filter(pl.Series(valid))
            values = values[valid]
            nodes = [
                {
                    "id": data.pseudo(r["image_id"]),
                    "dataset": r["dataset"],
                    "category": r["original_label"],
                }
                for r in frame.select("image_id", "dataset", "original_label").to_dicts()
            ]
            excluded = int((~valid).sum())
        else:
            rows = data.rows(mode)
            values = np.array(
                [[r["brightness"], i % 2, i % 7] for i, r in enumerate(rows)], dtype=float
            )
            columns = ["synthetic_brightness", "generated_shape_type", "generated_index_stratum"]
            nodes = [
                {"id": r["id"], "dataset": r["dataset"], "category": r["category"]} for r in rows
            ]
            excluded = 0
        if len(values) < 3:
            raise HTTPException(409, "At least three complete training observations required")
        if not np.any(np.var(values, axis=0) > 0):
            raise HTTPException(409, "Constant training features have no PCA variance")
        pca = PCA(n_components=3, svd_solver="full")
        coordinates = pca.fit_transform(StandardScaler().fit_transform(values))
        return {
            "nodes": nodes,
            "edges": [],
            "coordinates": coordinates.tolist(),
            "synthetic": mode == "synthetic",
            "explained_variance_ratio": pca.explained_variance_ratio_.tolist(),
            "features": columns,
            "excluded_missing_features": excluded,
            "fit_scope": "training_only",
            "method": "PCA of standardized metadata/quality features, not learned embeddings",
            "layout_semantics": "PC1/PC2/PC3 fitted on training-only quality features; no diagnostic interpretation",
        }

    @app.get("/api/v1/catalogue/export")
    def catalogue_export(mode: Mode = "real"):
        return JSONResponse(
            {
                "synthetic": mode == "synthetic",
                "scope": "training_only_authorized",
                "items": data.rows(mode),
            },
            headers={
                "Content-Disposition": 'attachment; filename="authorized-training-catalogue.json"'
            },
        )

    @app.get("/api/v1/reviews")
    def reviews(
        mode: Mode = "real",
        population: Population = "historical",
        page: Annotated[int, Query(ge=1)] = 1,
        size: Annotated[int, Query(ge=1, le=50)] = 10,
        status: Literal["all", "pending", "conflict", "agreed"] = "all",
        level: Literal["all", "A", "B", "C", "D"] = "all",
        search: Annotated[str, Query(max_length=100)] = "",
        reviewer: Annotated[str, Query(max_length=100)] = "",
        own_pending: bool = False,
    ):
        pairs, records, revision, consensus, protocol = data.review_snapshot(mode, population)
        metadata = {fingerprint(sorted([p["left"], p["right"]])): p for p in pairs}
        own = {
            r["pair_id"] for r in records if r["reviewer"].casefold() == reviewer.strip().casefold()
        }
        filtered = [
            r
            for r in consensus
            if (status == "all" or r["status"] == status)
            and (level == "all" or metadata[r["pair_id"]].get("level", "C") == level)
            and (not own_pending or r["pair_id"] not in own)
            and (
                not search
                or search.casefold()
                in " ".join(
                    [
                        data.pseudo(r["left"]),
                        data.pseudo(r["right"]),
                        metadata[r["pair_id"]].get("level", "C"),
                    ]
                ).casefold()
            )
        ]
        items = [
            {
                **{k: r[k] for k in ["status", "reviewer_count", "decision"]},
                "id": data.pseudo(r["pair_id"]),
                "left": data.pseudo(r["left"]) if mode == "real" else r["left"],
                "right": data.pseudo(r["right"]) if mode == "real" else r["right"],
                "priority": metadata[r["pair_id"]].get("level", "C"),
                "critical_link": bool(metadata[r["pair_id"]].get("quotient_bridge")),
            }
            for r in filtered[(page - 1) * size : page * size]
        ]
        return {
            "items": items,
            "total": len(filtered),
            "revision": revision,
            "protocol_token": fingerprint(protocol),
            "records": len(records),
            "conflicts": sum(r["status"] == "conflict" for r in consensus),
            "agreed": sum(r["status"] == "agreed" for r in consensus),
            "write_enabled": mode == "synthetic"
            or os.environ.get("DERMASCAN_ALLOW_REAL_REVIEWS") == "1",
            "identity": "locally declared, not authenticated",
            "synthetic": mode == "synthetic",
            "population": population,
            "population_total": len(pairs),
            "individual_reviewed_pairs": len(own),
        }

    @app.post("/api/v1/reviews")
    def save_review(vote: Vote, mode: Mode = "synthetic", population: Population = "historical"):
        if mode == "real" and os.environ.get("DERMASCAN_ALLOW_REAL_REVIEWS") != "1":
            raise HTTPException(403, "Real review writes disabled; explicit local opt-in required")
        protocol_token = fingerprint(data.store(mode, population).protocol)
        if (
            mode == "real" or vote.protocol_token is not None
        ) and vote.protocol_token != protocol_token:
            raise HTTPException(409, "Review protocol changed; reload this population")
        pairs = data.pairs(mode, population)
        pair = next(
            (
                r
                for r in pairs
                if data.pseudo(fingerprint(sorted([r["left"], r["right"]]))) == vote.pair_id
            ),
            None,
        )
        if pair is None:
            raise HTTPException(404, "Pair unavailable")
        try:
            initial_reference = (
                data.references.resolve().require().token if mode == "real" else None
            )

            def validate_reference():
                if initial_reference is not None:
                    current = data.references.resolve(force=True)
                    if current.token != initial_reference or current.status not in {
                        "candidate",
                        "approved",
                    }:
                        raise ReviewConflict("Scientific reference changed before commit")
                    if fingerprint(data.store(mode, population).protocol) != protocol_token:
                        raise ReviewConflict("Review population changed before commit")

            data.store(mode, population, writable=True).append(
                pair,
                vote.reviewer,
                vote.decision,
                vote.reason,
                vote.confidence,
                datetime.now(UTC).isoformat(),
                expected_revision=vote.revision,
                validate=validate_reference,
            )
        except ReviewConflict as error:
            raise HTTPException(409, str(error)) from error
        return {"saved": True, "synthetic": mode == "synthetic"}

    @app.get("/api/v1/reviews/export")
    def review_export(mode: Mode = "synthetic", population: Population = "historical"):
        if mode != "synthetic":
            raise HTTPException(
                403, "Identified medical review exports remain local to the established P2 workflow"
            )
        store = data.store(mode, population)
        records, revision = store.snapshot()
        return {
            "synthetic": True,
            "records": records,
            "consensus": store.consensus(data.pairs(mode, population), records),
            "revision": revision,
        }

    @app.get("/api/v1/reviews/history")
    def review_history(
        pair_id: Annotated[str, Query(max_length=80)],
        mode: Mode = "synthetic",
        reviewer: Annotated[str, Query(max_length=100)] = "",
        population: Population = "historical",
    ):
        pairs = data.pairs(mode, population)
        allowed = {data.pseudo(fingerprint(sorted([p["left"], p["right"]]))) for p in pairs}
        if pair_id not in allowed:
            raise HTTPException(404, "Pair unavailable")
        records, revision = data.store(mode, population).snapshot()
        matching = [r for r in records if data.pseudo(r["pair_id"]) == pair_id]
        latest = {
            r["pair_id"] for r in records if r["reviewer"].casefold() == reviewer.strip().casefold()
        }
        return {
            "synthetic": mode == "synthetic",
            "revision": revision,
            "individual_reviewed_pairs": len(latest),
            "items": [
                {
                    "reviewer": data.pseudo(r["reviewer"].casefold()),
                    "decision": r["decision"],
                    "date": r["date"],
                    "reason": r["reason"]
                    if mode == "synthetic"
                    else "Local identified rationale retained in the P2 ledger",
                }
                for r in matching[-100:]
            ],
            "scope": "last 100 records of this pair; declared identities, not authentication",
        }

    @app.get("/api/v1/images/{identifier}")
    def image(
        identifier: str,
        mode: Mode = "synthetic",
        mask: bool = False,
        contour: bool = False,
        purpose: Literal["training", "review"] = "training",
        population: Population = "historical",
    ):
        if audience == "p3" and (mask or contour or purpose == "review"):
            raise HTTPException(403, "P2 review images and derived masks are unavailable to P3")
        value = data.image(
            identifier, mode, mask or contour, review=purpose == "review", population=population
        )
        if contour:
            binary = value.convert("L")
            value = ImageChops.subtract(binary, binary.filter(ImageFilter.MinFilter(3)))
        stream = io.BytesIO()
        value.save(stream, format="PNG")
        return Response(stream.getvalue(), media_type="image/png")

    @app.get("/api/v1/masks")
    def masks(
        mode: Mode = "real",
        image: Annotated[str | None, Query(max_length=80)] = None,
    ):
        if audience == "p3":
            raise HTTPException(403, "Mask and contour routes are restricted to P2")
        if mode == "synthetic":
            synthetic_identifier = image or "shape-1"
            mask = np.array(data.image(synthetic_identifier, mode, True).convert("L"))
            return {
                "synthetic": True,
                "summary": mask_morphology(mask),
                "detail": mask_morphology(mask),
                "image": synthetic_identifier,
                "real_segmentation_performance": None,
            }
        eligible = data.rows("real")
        mask_rows = data.read("data/unified/v0.3.0/auxiliary_masks.parquet")
        mask_ids = (
            {data.pseudo(r["parent_image_id"]) for r in mask_rows.to_dicts()}
            if mask_rows is not None
            else set()
        )
        candidate = (
            image
            if image in mask_ids
            else next((r["id"] for r in eligible if r["id"] in mask_ids), None)
        )
        if image is not None and image not in mask_ids:
            raise HTTPException(404, "Mask unavailable")
        identifier: str | None = str(candidate) if candidate is not None else None
        provenance = data.read("reports/v0.4.0/mask_provenance.json") or {}
        if provenance.get("research_use_rights_verified") is not True:
            identifier = None
        detail = (
            mask_morphology(np.array(data.image(identifier, mode, True))) if identifier else None
        )
        return {
            "synthetic": False,
            "summary": data.read("reports/v0.5.0/masks/mask_audit_summary.json"),
            "image": identifier,
            "detail": detail,
            "individual_viewer": "training-only, parent and SHA bound; EXIF-free derivatives",
            "real_segmentation_performance": None,
        }

    @app.get("/api/v1/evaluation")
    def evaluation(mode: Mode = "real"):
        if mode == "real":
            from dermascan.official_results import model_states

            return model_states(data.root, data.references.resolve())
        value = data.read("reports/synthetic-smoke-v0.6.0-release/evaluation/metrics.json")
        if value is None:
            return {"synthetic": True, "status": "unavailable", "metrics": None}
        checked = metrics_view(value)
        if checked["synthetic"] is not True:
            raise HTTPException(409, "Incorrect result space")
        return {
            "synthetic": True,
            "status": "synthetic_trained_smoke",
            "result": aggregate_export(checked),
        }

    @app.get("/api/v1/pipeline")
    def pipeline(mode: Mode = "real"):
        from dermascan.official_results import model_states
        from dermascan.research_pipeline import pipeline_states

        pipeline_root = data.root if mode == "real" else data.state / "synthetic-science"
        snapshot = (
            data.references.resolve()
            if mode == "real"
            else ReferenceResolver(pipeline_root, "synthetic").resolve()
        )
        return {
            **pipeline_states(pipeline_root, snapshot, model_states(pipeline_root, snapshot)),
            "synthetic": mode == "synthetic",
        }

    @app.get("/api/v1/reports")
    def reports():
        return {
            "items": [
                {"id": name, "title": label, "available": (data.root / path).is_file()}
                for name, label, path in [
                    ("science", "Rapport scientifique P2", "docs/p2/REPORT_V06.md"),
                    ("acceptance", "Recette et validation", "RECETTE_COMPLETE_P2.md"),
                    ("freeze", "Protocole de gel", "docs/p2/FREEZE_PROTOCOL.md"),
                ]
            ]
        }

    @app.get("/api/v1/reports/{identifier}")
    def download_report(identifier: str):
        allow = {
            "science": "docs/p2/REPORT_V06.md",
            "acceptance": "RECETTE_COMPLETE_P2.md",
            "freeze": "docs/p2/FREEZE_PROTOCOL.md",
        }
        if identifier not in allow:
            raise HTTPException(404, "Report unavailable")
        path = safe_path(data.root, allow[identifier])
        if not path.is_file():
            raise HTTPException(404, "Report unavailable")
        snapshot = data.references.resolve().require()
        ref = (
            snapshot.registry.artifacts.get(BOUND_ARTIFACTS[allow[identifier]])
            if snapshot.registry
            else None
        )
        if ref is None or ref.checked(data.root) != path:
            raise HTTPException(503, "Report reference unavailable")
        return Response(
            path.read_bytes(),
            media_type="text/markdown",
            headers={"Content-Disposition": f'attachment; filename="{identifier}.md"'},
        )

    static = static or base / "apps/research-dashboard/out"
    if static.is_dir():
        app.mount("/", StaticFiles(directory=static, html=True), name="research-ui")
    return app
