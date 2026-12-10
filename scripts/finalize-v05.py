"""Rebuild local closure artifacts; never approve, freeze, train or download images."""

import json
import shutil
import tempfile
from pathlib import Path

import polars as pl

from dermascan.data_package import build_package, verify_package
from dermascan.freeze_protocol import prepare_freeze
from dermascan.graph_analysis import analyze_graph, cross_dataset_review
from dermascan.io import sha256, write_json
from dermascan.review_store import ReviewStore, merge_review_exports
from dermascan.split_closure import compare_closure


def main():
    data = Path("data/unified/v0.5.0")
    reports = Path("reports/v0.5.0")
    data.mkdir(parents=True, exist_ok=True)
    reports.mkdir(parents=True, exist_ok=True)
    split = Path("data/splits/v0.4.0/allhash_guard_unique")
    frame = pl.concat(
        [pl.read_parquet(split / f"{p}.parquet") for p in ["train", "validation", "test"]]
    )
    frame.write_parquet(data / "ham_unique.parquet")
    aliases = json.loads(Path("data/splits/v0.4.0/exact_alias_map.json").read_text())
    pairs = []
    for pair in json.loads(
        Path(
            "reports/real/unified-v0.3.0/conservative_review/candidate_review_pairs.json"
        ).read_text()
    ):
        a, b = aliases[pair["left"]], aliases[pair["right"]]
        if a != b:
            pairs.append({**pair, "left": a, "right": b})
    write_json(data / "canonical_pairs.json", pairs)
    summary = analyze_graph(
        data / "ham_unique.parquet", data / "canonical_pairs.json", reports / "graph"
    )
    cross_dataset_review(
        Path("data/unified/v0.4.0/unified_catalogue.parquet"),
        Path("reports/real/unified-v0.3.0/audit/duplicate_candidates.json"),
        reports / "cross_dataset_review",
    )
    queues = [
        (
            Path("reports/v0.4.0/review/queue.json"),
            Path("data/unified/v0.3.0/ham_conservative.parquet"),
            Path("data/reviews/v0.4.0.sqlite3"),
        ),
        (
            reports / "graph/review/queue.json",
            data / "ham_unique.parquet",
            Path("data/reviews/graph-v0.5.0.sqlite3"),
        ),
    ]
    exports = []
    for index, (queue, catalogue, ledger) in enumerate(queues):
        protocol = "similarity-v1:" + sha256(queue) + ":" + sha256(catalogue)
        store = ReviewStore(ledger, protocol)
        export_path = reports / f"review_export_{index}.private.json"
        store.export(export_path, json.loads(queue.read_text()))
        exports.append(export_path)
    merged = merge_review_exports(exports, aliases, reports / "merged_review_export.private.json")
    with tempfile.TemporaryDirectory() as temporary:
        store = ReviewStore(Path(temporary) / "merged.sqlite", merged["protocol_version"])
        for row in merged["records"]:
            store.append(
                row, row["reviewer"], row["decision"], row["reason"], row["confidence"], row["date"]
            )
        consensus = store.consensus(pairs)
    study = compare_closure(
        split, data / "canonical_pairs.json", queues[0][0], consensus, Path("data/splits/v0.5.0")
    )
    package = Path("data/packages/P3-v0.5.0-final")
    if package.exists():
        verify_package(package)
    else:
        build_package(split, package)
    bundle = Path("data/reviews/freeze-v0.5.0-audit")
    if not bundle.exists():
        prepare_freeze(
            split,
            data / "canonical_pairs.json",
            reports / "merged_review_export.private.json",
            bundle,
        )
    full = pl.read_parquet("data/unified/v0.4.0/unified_catalogue.parquet").with_columns(
        pl.lit("0.5.0").alias("dataset_version")
    )
    full.write_parquet(data / "unified_catalogue.parquet")
    previous = json.loads(Path("reports/real/unified-v0.4.0/data_summary.json").read_text())
    previous.update(
        version="0.5.0",
        graph_component_images=summary["largest_component"]["nodes"],
        real_human_review_records=len(merged["records"]),
    )
    write_json(Path("reports/shareable/data_summary.json"), previous)
    current = Path("reports/real/unified-v0.5.0")
    (current / "audit").mkdir(parents=True, exist_ok=True)
    for filename in ["audit.json", "duplicate_candidates.json"]:
        shutil.copyfile(
            Path("reports/real/unified-v0.4.0/audit") / filename, current / "audit" / filename
        )
    shutil.copyfile(data / "unified_catalogue.parquet", current / "audit/catalogue.parquet")
    write_json(current / "data_summary.json", previous)
    from dermascan.scientific_figures import closure_figures

    closure_figures(reports, Path("data/splits/v0.5.0/split_comparison.json"), reports / "figures")
    write_json(
        reports / "execution.json",
        {
            "version": "0.5.0",
            "photographs": len(full),
            "unique_global_sha256": full["image_hash"].n_unique(),
            "graph_nodes": summary["graph_nodes"],
            "largest_graph_component": summary["largest_component"]["nodes"],
            "real_review_records": len(merged["records"]),
            "split_frozen": False,
            "official_model_metrics": None,
            "p3_package_verified": True,
            "freeze_templates_created": True,
            "split_B_generated": study["studies"]["B_after_actual_review"]["generated"],
        },
    )
    print("Rapports 0.5.0 et propositions actualisés; aucune validation humaine créée.")


if __name__ == "__main__":
    main()
