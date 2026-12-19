"""Reproducible local archive audit and conservative candidate release (no model fit)."""

import html
import json
import shutil
from collections import Counter
from pathlib import Path
from typing import Any

import numpy as np
import plotly.graph_objects as go
import polars as pl
from PIL import Image

from dermascan.data import audit
from dermascan.drive_catalogue import build_catalogue
from dermascan.io import fingerprint, sha256, write_json
from dermascan.local_import import import_local
from dermascan.pair_review import conservative_constraints, review_html
from dermascan.privacy import inspect_privacy
from dermascan.review import review_candidates
from dermascan.split import freeze_split


def audit_masks(catalogue: Path, output: Path) -> dict[str, Any]:
    masks = pl.read_parquet(catalogue).to_dicts()
    for row in masks:
        if sha256(Path(row["storage_path"])) != row["sha256"]:
            raise ValueError("Mask content changed since the verified import")
    signature = fingerprint([(r["member"], r["sha256"]) for r in masks])
    if output.exists():
        previous = json.loads(output.read_text())
        if previous.get("mask_fingerprint") == signature:
            return previous
    counts: Counter[str] = Counter()
    dimensions: Counter[str] = Counter()
    errors = []
    for row in masks:
        try:
            with Image.open(row["storage_path"]) as image:
                image.verify()
            with Image.open(row["storage_path"]) as image:
                values = np.asarray(image)
                dimensions[str(image.size)] += 1
                counts["readable"] += 1
                counts["binary_0_255"] += int(set(np.unique(values).tolist()).issubset({0, 255}))
                counts["nonempty"] += int(np.any(values))
        except (OSError, ValueError) as error:
            errors.append({"member": row["member"], "error": str(error)})
    result = {
        "total_masks": len(masks),
        "mask_fingerprint": signature,
        "counts": dict(counts),
        "dimensions": dict(dimensions),
        "errors": errors,
        "classification_photographs": False,
        "license_status": "quarantine_pending_mask_annotation_rights",
    }
    write_json(output, result)
    return result


def data_summary(frame: pl.DataFrame, pairs: list[dict[str, Any]]) -> dict[str, Any]:
    readable = frame.filter(pl.col("audit_status") == "readable")
    reviewed = readable.filter(pl.col("usage_status") == "reviewed")
    datasets = {}
    for name in sorted(frame["dataset"].unique()):
        subset = frame.filter(pl.col("dataset") == name)
        datasets[name] = {
            "photographs": len(subset),
            "readable": subset.filter(pl.col("audit_status") == "readable").height,
            "unique_sha256": subset["image_hash"].drop_nulls().n_unique(),
            "source_labels": dict(subset["original_label"].value_counts().iter_rows()),
            "license": subset["license"].unique().to_list(),
            "usage_status": dict(subset["usage_status"].value_counts().iter_rows()),
            "missing_metadata": {
                key: subset[key].null_count()
                for key in ["patient_id", "lesion_id", "skin_tone", "age", "sex"]
            },
            "annotated_skin_tone": dict(
                subset["skin_tone"].drop_nulls().value_counts().iter_rows()
            ),
            "patients_when_annotated": subset["patient_id"].drop_nulls().n_unique(),
            "raw_lesion_ids_when_annotated": subset["lesion_id"].drop_nulls().n_unique(),
        }
    return {
        "version": "0.3.0",
        "synthetic": False,
        "dataset_count": len(datasets),
        "photographs": len(frame),
        "readable_photographs": len(readable),
        "unique_readable_sha256": readable["image_hash"].n_unique(),
        "unique_reviewed_sha256": reviewed["image_hash"].n_unique(),
        "quarantined_photographs": frame.filter(pl.col("usage_status") == "quarantine").height,
        "datasets": datasets,
        "cross_dataset_similarity_pairs": sum(p["cross_dataset"] for p in pairs),
        "cross_dataset_pairs_by_priority": dict(
            Counter(p["priority"] for p in pairs if p["cross_dataset"])
        ),
        "exact_duplicate_pairs": sum(p["status"] == "exact" for p in pairs),
        "exact_cross_dataset_pairs": sum(
            p["status"] == "exact" and p["cross_dataset"] for p in pairs
        ),
        "limitations": [
            "Unique means byte-identical SHA-256 deduplication only, not unique patients or lesions.",
            "Reviewed image rights do not mean approved clinical endpoint or final test.",
            "PAD mirrored metadata remains quarantined; DDI is not present.",
            "Unknown patient identity prevents claiming patient-level external independence.",
        ],
    }


def write_unique_views(frame: pl.DataFrame, data: Path) -> None:
    if frame["image_hash"].null_count():
        raise ValueError("Unique views require audited SHA-256 for every row")
    # Exact-byte views only: keep all annotations in the full catalogue and
    # publish an alias ledger rather than deleting or merging medical labels.
    representatives = frame.sort("image_id").unique(
        subset=["image_hash"], keep="first", maintain_order=True
    )
    representatives.write_parquet(data / "unique_photographs.parquet")
    representatives.filter(pl.col("usage_status") == "reviewed").write_parquet(
        data / "reviewed_unique_photographs.parquet"
    )
    mapping = representatives.select(
        "image_hash", pl.col("image_id").alias("representative_image_id")
    )
    aliases = (
        frame.select("image_id", "image_hash")
        .join(mapping, on="image_hash")
        .filter(pl.col("image_id") != pl.col("representative_image_id"))
    )
    aliases.write_parquet(data / "exact_aliases.parquet")
    write_json(
        data / "cleaning_manifest.json",
        {
            "rule": "Exact SHA-256 only; deterministic lexicographic representative; no label merge",
            "input_photographs": len(frame),
            "unique_photographs": len(representatives),
            "aliases": len(aliases),
            "raw_files_deleted": 0,
        },
    )


def write_release_report(summary: dict[str, Any], output: Path) -> None:
    text = (
        "# Audit réel unifié — P2 0.3.0\n\n"
        if not summary["synthetic"]
        else "# Audit SYNTHÉTIQUE — P2 0.3.0\n\n"
    )
    text += "| Dataset | Photographies | Uniques SHA-256 | Statut |\n|---|---:|---:|---|\n"
    for name, item in summary["datasets"].items():
        text += f"| {name} | {item['photographs']} | {item['unique_sha256']} | {item['usage_status']} |\n"
    text += "\nLes masques et fichiers AppleDouble sont exclus des photographies. Les droits revus ne constituent pas une approbation clinique. Aucun modèle officiel évalué.\n\n"
    text += "\n".join("- " + item for item in summary["limitations"])
    text += (
        "\n\n## Statistiques détaillées et catégories originales\n\n```json\n"
        + json.dumps(summary, indent=2, ensure_ascii=False)
        + "\n```\n"
    )
    output.mkdir(parents=True, exist_ok=True)
    (output / "data_report.md").write_text(text, encoding="utf-8")
    figure = go.Figure(
        go.Bar(
            x=list(summary["datasets"]),
            y=[item["photographs"] for item in summary["datasets"].values()],
        )
    )
    figure.update_layout(title="Photographies par source", template="plotly_white", height=400)
    document = (
        '<!doctype html><html lang="fr"><meta charset="utf-8"><title>Audit P2 0.3.0</title><style>body{font:16px system-ui;max-width:1180px;margin:32px auto;padding:24px;color:#17283f;background:#f4f7fb}pre{white-space:pre-wrap;background:white;padding:24px;border-radius:12px}</style><h1>Audit des données P2</h1>'
        + figure.to_html(full_html=False, include_plotlyjs=True)
        + "<pre>"
        + html.escape(text)
        + "</pre></html>"
    )
    (output / "data_report.html").write_text(document, encoding="utf-8")


def run_local_phase(
    archive: Path,
    root: Path,
    pad_metadata: Path | None = None,
    expected_sha256: str | None = None,
    *,
    synthetic: bool = False,
) -> dict[str, Any]:
    """The versioned workflow is intentionally specific to this inspected release."""
    root = root.resolve()
    ham = root / "reports/real/ham10000-v4/audit"
    data = root / "data/unified/v0.3.0"
    reports = root / "reports/real/unified-v0.3.0"
    report = reports / "audit"
    catalogue = pl.read_parquet(ham / "catalogue.parquet")
    reuse = {
        Path(r["image_path"]).name: root / "data/raw/ham10000" / r["image_path"]
        for r in catalogue.to_dicts()
    }
    destination = root / "data/raw/drive-v1"
    imported = import_local(archive, destination, expected_sha256, reuse)
    metadata = build_catalogue(
        destination / ".p2-import/manifest.json",
        ham / "catalogue.parquet",
        data,
        root,
        pad_metadata,
    )
    report.mkdir(parents=True, exist_ok=True)
    if not (report / "quality_cache.sqlite3").exists():
        shutil.copyfile(ham / "quality_cache.sqlite3", report / "quality_cache.sqlite3")
    audited = audit(metadata, root, report, synthetic=synthetic)
    audited, privacy = inspect_privacy(audited, root, reports / "privacy_exif_audit.json")
    audited.write_parquet(report / "catalogue.parquet")
    masks = audit_masks(data / "auxiliary_masks.parquet", reports / "mask_audit.json")
    pairs = json.loads((report / "duplicate_candidates.json").read_text(encoding="utf-8"))
    summary = data_summary(audited, pairs)
    summary["synthetic"] = synthetic
    write_json(reports / "data_summary.json", summary)
    write_release_report(summary, reports)
    # This aggregate allowlist is the only input permitted to the optional DVC snapshot.
    write_json(root / "reports/shareable/data_summary.json", summary)
    audited.write_parquet(data / "unified_catalogue.parquet")
    write_unique_views(audited, data)
    audited.filter(pl.col("role") == "external").with_columns(
        pl.lit("external").alias("split")
    ).write_parquet(data / "external_test_manifest.parquet")
    audited.filter(pl.col("usage_status") == "quarantine").write_parquet(
        data / "quarantine.parquet"
    )
    constrained = conservative_constraints(
        catalogue, json.loads((ham / "duplicate_candidates.json").read_text())
    )
    constrained.write_parquet(data / "ham_conservative.parquet")
    split = root / "data/splits/ham-v0.3.0-conservative-candidate"
    split_manifest = freeze_split(constrained, split, candidate=True)
    review = review_candidates(
        ham / "duplicate_candidates.json", split, reports / "conservative_review"
    )
    review_html(
        ham / "catalogue.parquet",
        ham / "duplicate_candidates.json",
        root / "data/splits/ham10000-v4-candidate",
        root / "data/raw/ham10000",
        reports / "human_review",
    )
    write_json(
        reports / "pipeline_manifest.json",
        {
            "archive_sha256": imported["archive_sha256"],
            "reused_files": imported["reused_files"],
            "image_catalogue_sha256": sha256(data / "unified_catalogue.parquet"),
            "summary": summary,
            "masks": masks,
            "privacy": {key: value for key, value in privacy.items() if key != "flagged_files"},
            "split_counts": split_manifest["counts"],
            "split_frozen": split_manifest["frozen"],
            "candidate_review": review,
            "trained_models": [],
            "official_model_metrics": None,
        },
    )
    return summary
