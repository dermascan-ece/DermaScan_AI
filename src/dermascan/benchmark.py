"""Measured local metadata queries; no image arrays or untrusted code execution."""

import statistics
import time
import tracemalloc
from pathlib import Path
from typing import Any

import polars as pl

from dermascan.io import fingerprint, sha256, write_json


def sql_summary(path: Path) -> list[dict[str, Any]]:
    import duckdb

    with duckdb.connect() as connection:
        return (
            connection.execute(
                "SELECT dataset, original_label, count(*)::BIGINT AS n FROM read_parquet(?) GROUP BY dataset, original_label ORDER BY dataset, original_label",
                [str(path)],
            )
            .pl()
            .to_dicts()
        )


def benchmark(path: Path, output: Path, repeats: int = 5) -> dict[str, Any]:
    if repeats < 2:
        raise ValueError("Benchmark requires at least two repeats")

    def eager():
        return (
            pl.read_parquet(path)
            .group_by("dataset", "original_label")
            .len(name="n")
            .sort("dataset", "original_label")
            .to_dicts()
        )

    def lazy():
        return (
            pl.scan_parquet(path)
            .group_by("dataset", "original_label")
            .len(name="n")
            .sort("dataset", "original_label")
            .collect()
            .to_dicts()
        )

    measurements = {}
    reference = eager()
    for name, function in [
        ("polars_eager", eager),
        ("polars_lazy", lazy),
        ("duckdb_sql", lambda: sql_summary(path)),
    ]:
        durations = []
        peaks = []
        for _ in range(repeats):
            tracemalloc.start()
            started = time.perf_counter()
            actual = function()
            durations.append(time.perf_counter() - started)
            peaks.append(tracemalloc.get_traced_memory()[1])
            tracemalloc.stop()
            if actual != reference:
                raise AssertionError("Benchmark query results disagree")
        measurements[name] = {
            "median_seconds": statistics.median(durations),
            "min_seconds": min(durations),
            "max_python_tracked_bytes": max(peaks),
        }
    result = {
        "catalogue_sha256": sha256(path),
        "repeats": repeats,
        "result_rows": len(reference),
        "queries": measurements,
        "limitations": [
            "Warm filesystem cache; single machine; startup costs included.",
            "tracemalloc measures Python allocations, not total process RSS or native Polars/DuckDB/image memory.",
            "A small catalogue benchmark does not justify replacing an existing engine for larger workloads.",
        ],
    }
    write_json(output, result)
    return result


def benchmark_audit_cache(
    catalogue: Path, image_root: Path, output: Path, rows: int = 1000
) -> dict[str, Any]:
    import json

    from dermascan.data import audit

    if output.exists():
        raise ValueError("Use a new benchmark directory to guarantee an empty application cache")
    if rows < 1:
        raise ValueError("Benchmark row count must be positive")
    frame = pl.read_parquet(catalogue).head(rows)
    code = {file.name: sha256(file) for file in sorted(Path(__file__).parent.glob("*.py"))}
    measurements = {}
    results = []
    for mode in ["empty_application_cache", "populated_application_cache"]:
        started = time.perf_counter()
        results.append(audit(frame, image_root, output / "audit"))
        total_seconds = time.perf_counter() - started
        performance = json.loads((output / "audit/audit.json").read_text(encoding="utf-8"))[
            "performance"
        ]
        measurements[mode] = {"end_to_end_seconds": total_seconds, **performance}
    if not results[0].equals(results[1]):
        raise AssertionError("Audit caching changed scientific catalogue values")
    if code != {file.name: sha256(file) for file in sorted(Path(__file__).parent.glob("*.py"))}:
        raise ValueError("Source code changed during benchmark; do not interpret this run")
    result = {
        "rows": len(frame),
        "input_fingerprint": fingerprint(frame.to_dicts()),
        "source_code_sha256": code,
        "runs": measurements,
        "end_to_end_speedup": measurements["empty_application_cache"]["end_to_end_seconds"]
        / measurements["populated_application_cache"]["end_to_end_seconds"],
        "catalogues_identical": True,
        "limitations": [
            "Same code, inputs and output directory; application cache only is varied.",
            "Filesystem cache is not cleared; no claim about cold disk or total native memory.",
            "Subset measurements do not predict full-dataset or different-image workloads.",
        ],
    }
    write_json(output / "benchmark.json", result)
    return result
