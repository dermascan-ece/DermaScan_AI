"""Summarize private synthetic V8 heaps; report aggregate counts, never strings/data."""

import argparse
import json
from collections import Counter
from pathlib import Path

from dermascan.io import write_json

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("directory", type=Path)
args = parser.parse_args()
results = []
for path in sorted(args.directory.glob("*.heapsnapshot")):
    raw = json.loads(path.read_text(encoding="utf-8"))
    meta = raw["snapshot"]["meta"]
    nf, ef = meta["node_fields"], meta["edge_fields"]
    nodes, edges, strings = raw["nodes"], raw["edges"], raw["strings"]
    nw, ew = len(nf), len(ef)
    ni, ei = {k: nf.index(k) for k in nf}, {k: ef.index(k) for k in ef}
    types = meta["node_types"][ni["type"]]
    edge_types = meta["edge_types"][ei["type"]]
    starts, cursor, totals = {}, 0, Counter()
    for offset in range(0, len(nodes), nw):
        starts[offset] = cursor
        cursor += nodes[offset + ni["edge_count"]] * ew
        totals[types[nodes[offset + ni["type"]]]] += nodes[offset + ni["self_size"]]

    def properties(
        offset,
        starts=starts,
        nodes=nodes,
        ni=ni,
        ew=ew,
        edge_types=edge_types,
        edges=edges,
        ei=ei,
        strings=strings,
    ):
        start = starts[offset]
        for index in range(start, start + nodes[offset + ni["edge_count"]] * ew, ew):
            kind = edge_types[edges[index + ei["type"]]]
            name = strings[edges[index + ei["name_or_index"]]] if kind == "property" else None
            yield kind, name, edges[index + ei["to_node"]]

    roots, queries = [], 0
    for offset in range(0, len(nodes), nw):
        if types[nodes[offset + ni["type"]]] != "object":
            continue
        props = {name: target for kind, name, target in properties(offset) if kind == "property"}
        if {"queryHash", "queryKey", "state"}.issubset(props):
            queries += 1
            state = {
                name: target
                for kind, name, target in properties(props["state"])
                if kind == "property"
            }
            if "data" in state:
                roots.append(state["data"])
    seen, pending, data_bytes = set(), roots[:], 0
    while pending:
        offset = pending.pop()
        if offset in seen or types[nodes[offset + ni["type"]]] not in {
            "object",
            "array",
            "string",
            "concatenated string",
            "sliced string",
            "number",
            "bigint",
        }:
            continue
        seen.add(offset)
        data_bytes += nodes[offset + ni["self_size"]]
        pending.extend(
            target
            for kind, name, target in properties(offset)
            if kind in {"property", "element"}
            and name not in {"__proto__", "prototype", "constructor"}
        )
    results.append(
        {
            "stage": path.stem,
            "node_count": len(nodes) // nw,
            "self_bytes_by_type": dict(totals),
            "query_objects_detected": queries,
            "query_data_reachable_self_bytes_lower_bound": data_bytes,
            "query_data_nodes": len(seen),
        }
    )
write_json(
    args.directory / "analysis.json",
    {
        "synthetic": True,
        "scope": "Reachability lower bound, not a dominator/retained-size calculation; shared code and native GPU allocations excluded from attribution",
        "results": results,
    },
)
