"""Read-only loopback catalogue concurrency benchmark; never persist response rows."""

import argparse
import asyncio
import time
from pathlib import Path
from urllib.parse import urlsplit

import httpx
import numpy as np

from dermascan.io import write_json

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("url")
parser.add_argument("output", type=Path)
args = parser.parse_args()
url = urlsplit(args.url)
if url.scheme != "http" or url.hostname != "127.0.0.1" or not url.port or url.path:
    raise ValueError("An explicit loopback service is required")


async def main():
    results = []
    async with httpx.AsyncClient(base_url=args.url, timeout=120) as client:
        reference = (await client.get("/api/v1/references")).json()["token"]
        for concurrency in [1, 4, 12]:
            gate = asyncio.Semaphore(concurrency)

            async def read(index, gate=gate):
                async with gate:
                    started = time.perf_counter()
                    response = await client.get(
                        "/api/v1/catalogue",
                        params={"mode": "real", "page": index % 5 + 1},
                        headers={"X-P2-Reference": reference},
                    )
                    response.raise_for_status()
                    return (time.perf_counter() - started) * 1000

            started = time.perf_counter()
            samples = await asyncio.gather(*(read(i) for i in range(36)))
            results.append(
                {
                    "concurrency": concurrency,
                    "requests": 36,
                    "median_ms": float(np.median(samples)),
                    "p95_ms": float(np.percentile(samples, 95)),
                    "elapsed_seconds": time.perf_counter() - started,
                }
            )
    write_json(args.output, {"results": results, "response_rows_persisted": False})


asyncio.run(main())
