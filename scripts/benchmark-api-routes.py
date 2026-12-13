"""Comparable repeated localhost read-only route benchmark, with warmup and timing."""

import argparse
import asyncio
import json
import statistics
import time
from pathlib import Path
from urllib.parse import urlsplit

import httpx
import numpy as np


async def run(url: str) -> dict:
    target = urlsplit(url)
    if (
        target.scheme != "http"
        or target.hostname != "127.0.0.1"
        or target.username
        or target.password
        or target.query
        or target.fragment
        or target.path not in {"", "/"}
        or not target.port
        or not 1024 <= target.port <= 65535
    ):
        raise ValueError("Only an explicit loopback service is authorized")
    paths = ["overview", "catalogue?size=30&page=2&search=", "graph"]
    results = []
    async with httpx.AsyncClient(base_url=url, timeout=60, trust_env=False) as client:
        health = (await client.get("/api/v1/health")).json()
        if health.get("scope") != "P2-local-research":
            raise ValueError("Incorrect service")
        for path in paths:
            warm = await client.get("/api/v1/" + path)
            warm.raise_for_status()
            for concurrency in [1, 4, 12]:
                for repetition in range(3):
                    gate = asyncio.Semaphore(concurrency)
                    samples, errors, server = [], [], []

                    async def one(
                        gate=gate, path=path, samples=samples, errors=errors, server=server
                    ):
                        async with gate:
                            start = time.perf_counter()
                            response = await client.get("/api/v1/" + path)
                            samples.append(1000 * (time.perf_counter() - start))
                            errors.append(response.status_code != 200)
                            server.append(response.headers.get("server-timing"))

                    start = time.perf_counter()
                    await asyncio.gather(*(one() for _ in range(36)))
                    results.append(
                        {
                            "route": path,
                            "concurrency": concurrency,
                            "repetition": repetition,
                            "requests": len(samples),
                            "errors": sum(errors),
                            "p50_ms": statistics.median(samples),
                            "p95_ms": float(np.percentile(samples, 95)),
                            "wall_seconds": time.perf_counter() - start,
                            "server_timing": server,
                        }
                    )
    return {
        "protocol": "route-load-1",
        "warmup_per_route": 1,
        "requests_per_cell": 36,
        "repetitions": 3,
        "service_pid": health.get("pid"),
        "results": results,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", required=True)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    result = asyncio.run(run(args.url))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in result.items() if k != "results"}))
