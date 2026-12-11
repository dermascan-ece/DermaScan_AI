"""Local-only P2 research adapter. No clinical routes, arbitrary file reads or freeze actions."""

import hashlib
import hmac
import io
import json
import logging
import os
import secrets
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Annotated, Any, Literal

import numpy as np
import polars as pl
from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageOps
from pydantic import BaseModel, ConfigDict, Field
from starlette.middleware.gzip import GZipMiddleware
from starlette.middleware.trustedhost import TrustedHostMiddleware

from dermascan.dashboard_inputs import metrics_view
from dermascan.evaluation import aggregate_export
from dermascan.io import fingerprint, safe_path, sha256
from dermascan.review_store import ReviewConflict, ReviewStore
from dermascan.segmentation import mask_morphology

Mode = Literal["real", "synthetic"]
CATALOGUE = "data/unified/v0.5.0/unified_catalogue.parquet"
TRAIN = "data/splits/v0.4.0/allhash_guard_unique/train.parquet"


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
        self.cache: dict[str, tuple[Any, Any]] = {}

    def pseudo(self, identifier: str) -> str:
        return "P2-" + hmac.new(self.key, identifier.encode(), hashlib.sha256).hexdigest()[:16]

    def read(self, relative: str) -> Any:
        path = safe_path(self.root, relative)
        if not path.is_file():
            return None
        stamp = path.stat().st_mtime_ns
        old = self.cache.get(relative)
        if old is not None and old[0] == stamp:
            return old[1]
        if path.suffix == ".parquet":
            value = pl.read_parquet(path)
        else:
            if path.stat().st_size > 30_000_000:
                raise ValueError("Report size limit")
            value = json.loads(path.read_text(encoding="utf-8"))
        if len(self.cache) >= 20:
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
        value = self.read("reports/real/unified-v0.5.0/data_summary.json")
        if not isinstance(value, dict):
            raise HTTPException(503, "Catalogue real unavailable; configure local data home")
        keys = [
            "dataset_count",
            "photographs",
            "readable_photographs",
            "unique_readable_sha256",
            "quarantined_photographs",
            "datasets",
        ]
        return {"synthetic": False, **{k: value[k] for k in keys}}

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
        frame, training = self.read(CATALOGUE), self.read(TRAIN)
        if frame is None or training is None:
            return []
        stamp = tuple(self.cache[p][0] for p in [CATALOGUE, TRAIN])
        cached = self.cache.get("authorized_rows")
        if cached is not None and cached[0] == stamp:
            return cached[1]
        selected = frame.filter(
            pl.col("image_id").is_in(training["image_id"].implode())
            & (pl.col("usage_status") == "reviewed")
            & pl.col("license").is_not_null()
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
            source_files = [
                CATALOGUE,
                "reports/v0.4.0/review/queue.json",
                "reports/v0.5.0/cross_dataset_review/queue.json",
            ]
            stamp = tuple(
                (self.root / p).stat().st_mtime_ns if (self.root / p).exists() else 0
                for p in source_files
            )
            cached = self.cache.get("public_graph")
            if cached is not None and cached[0] == stamp:
                return cached[1]
            frame = self.read(CATALOGUE)
            if frame is None:
                raise HTTPException(503, "Graph catalogue unavailable")
            frame = frame.filter(
                (pl.col("usage_status") == "reviewed") & pl.col("license").is_not_null()
            )
            allowed = set(frame["image_id"])
            pairs = (self.read(source_files[1]) or []) + (self.read(source_files[2]) or [])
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

    def pairs(self, mode: Mode) -> list[dict]:
        if mode == "synthetic":
            return [
                {"left": f"shape-{i}", "right": f"shape-{i + 1}", "level": "A" if i < 4 else "C"}
                for i in range(95)
            ]
        queue = self.read("reports/v0.4.0/review/queue.json") or []
        frame = self.read(CATALOGUE)
        if frame is None:
            return []
        allowed = set(
            frame.filter((pl.col("usage_status") == "reviewed") & pl.col("license").is_not_null())[
                "image_id"
            ]
        )
        return [r for r in queue if {r["left"], r["right"]}.issubset(allowed)]

    def store(self, mode: Mode) -> ReviewStore:
        if mode == "synthetic":
            return ReviewStore(
                self.state / "synthetic-reviews.sqlite3", "NEXTGEN-GEOMETRIC-DEMO-v1"
            )
        queue = self.root / "reports/v0.4.0/review/queue.json"
        catalogue = self.root / "data/unified/v0.3.0/ham_conservative.parquet"
        return ReviewStore(
            self.root / "data/reviews/v0.4.0.sqlite3",
            "similarity-v1:" + sha256(queue) + ":" + sha256(catalogue),
        )

    def image(self, identifier: str, mode: Mode, mask: bool) -> Image.Image:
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
        frame = self.read(CATALOGUE)
        if frame is None:
            raise HTTPException(404, "Image unavailable")
        # Only training photos or endpoints of registered, rights-reviewed P2 pairs.
        # No class labels or raw paths are sent with review images.
        eligible = {r["id"] for r in self.rows("real")}
        eligible.update(
            self.pseudo(p[side]) for p in self.pairs("real") for side in ["left", "right"]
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
    data = ResearchData(root, state)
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

    @app.middleware("http")
    async def boundaries(request: Request, call_next):
        started = time.perf_counter()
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
            response = await call_next(request)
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
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; connect-src 'self'; worker-src 'self' blob:; font-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'"
        )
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
        summary = data.summary(mode)
        pairs = data.pairs(mode)
        records, revision = data.store(mode).snapshot() if pairs else ([], 0)
        agreed = (
            sum(r["status"] == "agreed" for r in data.store(mode).consensus(pairs, records))
            if pairs
            else 0
        )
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
            "model_status": "not_evaluated",
            "test_frozen": False,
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

    @app.get("/api/v1/graph")
    def graph(mode: Mode = "real"):
        # Already a strictly constructed public DTO; avoid FastAPI's recursive
        # jsonable_encoder traversal over tens of thousands of graph elements.
        return JSONResponse(data.graph(mode))

    @app.get("/api/v1/projection")
    def projection(mode: Mode = "real"):
        from sklearn.decomposition import PCA
        from sklearn.preprocessing import StandardScaler

        if mode == "real":
            frame = data.read(CATALOGUE)
            training = data.read(TRAIN)
            if frame is None or training is None:
                raise HTTPException(503, "Training quality features unavailable")
            columns = ["image_width", "image_height", "brightness", "contrast", "blur_variance"]
            frame = frame.filter(
                pl.col("image_id").is_in(training["image_id"].implode())
                & (pl.col("usage_status") == "reviewed")
                & pl.col("license").is_not_null()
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
        page: Annotated[int, Query(ge=1)] = 1,
        size: Annotated[int, Query(ge=1, le=50)] = 10,
        status: Literal["all", "pending", "conflict", "agreed"] = "all",
    ):
        pairs = data.pairs(mode)
        store = data.store(mode)
        records, revision = store.snapshot()
        consensus = store.consensus(pairs, records)
        filtered = [r for r in consensus if status == "all" or r["status"] == status]
        items = [
            {
                **{k: r[k] for k in ["status", "reviewer_count", "decision"]},
                "id": data.pseudo(r["pair_id"]),
                "left": data.pseudo(r["left"]) if mode == "real" else r["left"],
                "right": data.pseudo(r["right"]) if mode == "real" else r["right"],
            }
            for r in filtered[(page - 1) * size : page * size]
        ]
        return {
            "items": items,
            "total": len(filtered),
            "revision": revision,
            "records": len(records),
            "conflicts": sum(r["status"] == "conflict" for r in consensus),
            "agreed": sum(r["status"] == "agreed" for r in consensus),
            "write_enabled": mode == "synthetic"
            or os.environ.get("DERMASCAN_ALLOW_REAL_REVIEWS") == "1",
            "identity": "locally declared, not authenticated",
            "synthetic": mode == "synthetic",
        }

    @app.post("/api/v1/reviews")
    def save_review(vote: Vote, mode: Mode = "synthetic"):
        if mode == "real" and os.environ.get("DERMASCAN_ALLOW_REAL_REVIEWS") != "1":
            raise HTTPException(403, "Real review writes disabled; explicit local opt-in required")
        pairs = data.pairs(mode)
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
            data.store(mode).append(
                pair,
                vote.reviewer,
                vote.decision,
                vote.reason,
                vote.confidence,
                datetime.now(UTC).isoformat(),
                expected_revision=vote.revision,
            )
        except ReviewConflict as error:
            raise HTTPException(409, str(error)) from error
        return {"saved": True, "synthetic": mode == "synthetic"}

    @app.get("/api/v1/reviews/export")
    def review_export(mode: Mode = "synthetic"):
        if mode != "synthetic":
            raise HTTPException(
                403, "Identified medical review exports remain local to the established P2 workflow"
            )
        store = data.store(mode)
        records, revision = store.snapshot()
        return {
            "synthetic": True,
            "records": records,
            "consensus": store.consensus(data.pairs(mode), records),
            "revision": revision,
        }

    @app.get("/api/v1/reviews/history")
    def review_history(
        pair_id: Annotated[str, Query(max_length=80)],
        mode: Mode = "synthetic",
        reviewer: Annotated[str, Query(max_length=100)] = "",
    ):
        pairs = data.pairs(mode)
        allowed = {data.pseudo(fingerprint(sorted([p["left"], p["right"]]))) for p in pairs}
        if pair_id not in allowed:
            raise HTTPException(404, "Pair unavailable")
        records, revision = data.store(mode).snapshot()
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
    def image(identifier: str, mode: Mode = "synthetic", mask: bool = False, contour: bool = False):
        value = data.image(identifier, mode, mask or contour)
        if contour:
            binary = value.convert("L")
            value = ImageChops.subtract(binary, binary.filter(ImageFilter.MinFilter(3)))
        stream = io.BytesIO()
        value.save(stream, format="PNG")
        return Response(stream.getvalue(), media_type="image/png")

    @app.get("/api/v1/masks")
    def masks(mode: Mode = "real"):
        if mode == "synthetic":
            image = np.array(data.image("shape-1", mode, True).convert("L"))
            return {
                "synthetic": True,
                "summary": mask_morphology(image),
                "detail": mask_morphology(image),
                "image": "shape-1",
                "real_segmentation_performance": None,
            }
        eligible = data.rows("real")
        mask_rows = data.read("data/unified/v0.3.0/auxiliary_masks.parquet")
        mask_ids = (
            {data.pseudo(r["parent_image_id"]) for r in mask_rows.to_dicts()}
            if mask_rows is not None
            else set()
        )
        identifier = next((r["id"] for r in eligible if r["id"] in mask_ids), None)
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
            return {
                "synthetic": False,
                "status": "not_evaluated",
                "models": [
                    {"name": n, "status": "not_evaluated"} for n in ["M0", "M1", "M2", "M3"]
                ],
                "metrics": None,
            }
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
    def pipeline():
        steps = [
            ("Acquisition", "reports/v0.6.0/sources/source_checks.json"),
            ("Ingestion", CATALOGUE),
            ("Audit", "reports/real/unified-v0.5.0/audit/audit.json"),
            ("Déduplication", "reports/v0.4.0/review/queue_summary.json"),
            ("Harmonisation", CATALOGUE),
            ("Découpage", "data/splits/v0.4.0/allhash_guard_unique/split_manifest.json"),
            ("Approbation", None),
            ("Gel", None),
            ("Prédictions", None),
            ("Calibration", None),
            ("Évaluation", None),
            ("Rapports", "docs/p2/REPORT_V06.md"),
        ]
        items = []
        for index, (name, relative) in enumerate(steps):
            path = safe_path(data.root, relative) if relative else None
            exists = path is not None and path.is_file()
            items.append(
                {
                    "id": str(index),
                    "name": name,
                    "status": "artifact_present"
                    if exists
                    else "human_pending"
                    if index in [6, 7]
                    else "not_available",
                    "modified_utc": datetime.fromtimestamp(path.stat().st_mtime, UTC).isoformat()
                    if exists and path
                    else None,
                    "duration_seconds": None,
                    "sha256": sha256(path) if exists and path else None,
                    "evidence": "Local artifact, not proof of a new execution"
                    if exists
                    else "No verified execution",
                }
            )
        return {"steps": items, "trigger_sensitive_operations": False}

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
        return Response(
            path.read_bytes(),
            media_type="text/markdown",
            headers={"Content-Disposition": f'attachment; filename="{identifier}.md"'},
        )

    static = static or base / "apps/research-dashboard/out"
    if static.is_dir():
        app.mount("/", StaticFiles(directory=static, html=True), name="research-ui")
    return app
