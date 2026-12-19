"""Cold/warm CPU attribution for the same read-only ResearchData operations."""

import argparse
import cProfile
import io
import json
import pstats
import time
from pathlib import Path

from dermascan.research_api import ResearchData

parser = argparse.ArgumentParser()
parser.add_argument("--data", type=Path, required=True)
parser.add_argument("--output", type=Path, required=True)
args = parser.parse_args()
results = []
for phase, repeats in [("cold", 1), ("warm", 12)]:
    data = ResearchData(args.data, args.data / ".runtime/api-profile")
    operations = {
        "summary": lambda data=data: data.summary("real"),
        "catalogue": lambda data=data: data.rows("real"),
        "graph": lambda data=data: data.graph("real"),
        "ledger_consensus": lambda data=data: (
            data.review_snapshot("real")
            if hasattr(data, "review_snapshot")
            else data.store("real").consensus(data.pairs("real"))
        ),
    }
    for name, operation in operations.items():
        if phase == "warm":
            operation()
        profiler = cProfile.Profile()
        start = time.perf_counter()
        profiler.enable()
        for _ in range(repeats):
            operation()
        profiler.disable()
        wall = time.perf_counter() - start
        stream = io.StringIO()
        stats = pstats.Stats(profiler, stream=stream).strip_dirs().sort_stats("cumulative")
        stats.print_stats(24)
        results.append(
            {
                "phase": phase,
                "operation": name,
                "repeats": repeats,
                "wall_seconds": wall,
                "profile": stream.getvalue(),
            }
        )
args.output.parent.mkdir(parents=True, exist_ok=True)
args.output.write_text(
    json.dumps(
        {
            "scope": "direct CPU attribution, HTTP serialization/compression measured separately",
            "results": results,
        },
        indent=2,
    ),
    encoding="utf-8",
)
print("Read-only profile written:", args.output.name)
