"""Prepare integer-only graph input from local authorized pair metadata."""

import json
import os
import statistics
import time
from pathlib import Path

import networkx as nx

from dermascan.io import write_json

root = Path(os.environ.get("DERMASCAN_DATA_HOME", "."))
pairs = json.loads((root / "reports/v0.4.0/review/queue.json").read_text(encoding="utf-8"))
ids = sorted({p[s] for p in pairs for s in ["left", "right"]})
index = {n: i for i, n in enumerate(ids)}
edges = [[index[p["left"]], index[p["right"]]] for p in pairs]
samples = []
for _ in range(30):
    started = time.perf_counter()
    graph = nx.Graph()
    graph.add_nodes_from(range(len(ids)))
    graph.add_edges_from(edges)
    count = nx.number_connected_components(graph)
    samples.append((time.perf_counter() - started) * 1000)
write_json(
    Path("work/nextgen-graph-input.json"),
    {
        "n": len(ids),
        "edges": edges,
        "expected": count,
        "python_median_ms": statistics.median(samples),
    },
)
print("Integer-only graph fixture prepared; no original identifiers exported.")
