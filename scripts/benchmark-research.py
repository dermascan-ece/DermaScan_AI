"""Bounded local HTTP benchmark; reads aggregates only and never submits a review."""

import argparse
import asyncio
import json
import statistics
import time
from pathlib import Path
from urllib.parse import urlsplit

import httpx
import numpy as np


async def benchmark(url: str, output: Path, rounds: int = 20) -> dict:
    target = urlsplit(url)
    if (
        target.scheme != "http"
        or target.hostname not in {"127.0.0.1", "localhost"}
        or target.username is not None
        or target.password is not None
        or target.port is None
        or not 1024 <= target.port <= 65535
        or target.path not in {"", "/"}
        or target.query
        or target.fragment
    ):
        raise ValueError("Benchmark is restricted to localhost")
    results = []
    for concurrency in [1, 4, 12]:
        samples, statuses = [], []
        gate = asyncio.Semaphore(concurrency)
        async with httpx.AsyncClient(base_url=url, timeout=30) as client:

            async def one(i, gate=gate, samples=samples, statuses=statuses, client=client):
                async with gate:
                    started = time.perf_counter()
                    path = ["overview", "catalogue?size=30&page=2&search=", "graph"][i % 3]
                    response = await client.get("/api/v1/" + path)
                    samples.append((time.perf_counter() - started) * 1000)
                    statuses.append(response.status_code)

            started = time.perf_counter()
            await asyncio.gather(*(one(i) for i in range(rounds * concurrency)))
            elapsed = time.perf_counter() - started
        results.append(
            {
                "concurrency": concurrency,
                "requests": len(samples),
                "p50_ms": statistics.median(samples),
                "p95_ms": float(np.percentile(samples, 95)),
                "p99_ms": float(np.percentile(samples, 99)),
                "requests_per_second": len(samples) / elapsed,
                "errors": sum(s != 200 for s in statuses),
                "wall_seconds": elapsed,
            }
        )
    result = {
        "target": url,
        "aggregate_reads_only": True,
        "results": results,
        "gpu_memory": None,
        "cpu_memory": "Not measured by this HTTP-only client",
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://127.0.0.1:8530")
    parser.add_argument(
        "--output", type=Path, default=Path("reports/verification/nextgen-load.json")
    )
    parser.add_argument("--rounds", type=int, default=20, choices=range(1, 101))
    args = parser.parse_args()
    print(json.dumps(asyncio.run(benchmark(args.url, args.output, args.rounds)), indent=2))
