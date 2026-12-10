"""Sparse evidence graph: distinguish publisher identity from visual hypotheses."""

import json
import time
from collections import Counter
from pathlib import Path
from typing import Any

import networkx as nx
import numpy as np
import plotly.graph_objects as go
import polars as pl

from dermascan.io import fingerprint, sha256, write_json


def evidence_graph(frame: pl.DataFrame, pairs: list[dict[str, Any]]) -> nx.Graph:
    graph = nx.Graph()
    rows = {r["image_id"]: r for r in frame.sort("image_id").to_dicts()}
    graph.add_nodes_from(rows)

    def edge(a, b, kind, **metadata):
        if a == b:
            return
        if not graph.has_edge(a, b):
            graph.add_edge(a, b, kinds=[], **metadata)
        graph[a][b]["kinds"] = sorted(set(graph[a][b]["kinds"]) | {kind})
        graph[a][b].update(metadata)

    # Stars are sufficient to preserve connectivity; not all-pairs cliques.
    seen: dict[tuple[str, ...], str] = {}
    for identifier, row in rows.items():
        for field in ["image_hash", "patient_id", "lesion_id", "confirmed_relation_group"]:
            value = row.get(field)
            if not value:
                continue
            key: tuple[str, ...] = (
                (field, str(value))
                if field in {"image_hash", "confirmed_relation_group"}
                else (field, row["dataset"], str(value))
            )
            if field == "lesion_id" and row["dataset"] == "pad_ufes_20":
                if not row.get("patient_id"):
                    continue
                key += (str(row["patient_id"]),)
            if key in seen:
                edge(seen[key], identifier, field)
            else:
                seen[key] = identifier
    for pair in pairs:
        a, b = pair["left"], pair["right"]
        if a not in rows or b not in rows:
            raise ValueError("Graph pair references an unknown image")
        edge(
            a,
            b,
            "visual_hypothesis",
            distances=pair.get("distances", {}),
            pair_id=fingerprint(sorted([a, b])),
        )
    return graph


def analyze_graph(catalogue: Path, pairs_path: Path, output: Path) -> dict[str, Any]:
    started = time.perf_counter()
    frame = pl.read_parquet(catalogue)
    pairs = json.loads(pairs_path.read_text(encoding="utf-8"))
    graph = evidence_graph(frame, pairs)
    components = sorted(nx.connected_components(graph), key=lambda c: (-len(c), min(c)))
    largest = graph.subgraph(components[0]).copy()
    rows = {r["image_id"]: r for r in frame.to_dicts()}
    bridges = []
    for a, b in nx.bridges(largest):
        attrs = largest[a][b]
        if set(attrs["kinds"]) != {"visual_hypothesis"}:
            continue
        copy = nx.subgraph_view(largest, filter_edge=lambda u, v, a=a, b=b: {u, v} != {a, b})
        side = len(nx.node_connected_component(copy, a))
        bridges.append(
            {
                "left": a,
                "right": b,
                **attrs,
                "smaller_side_images": min(side, len(largest) - side),
                "relation_confirmed": False,
            }
        )
    articulations = sorted(nx.articulation_points(largest))
    # Contract only verified identity components to expose visual chains between lesions.
    confirmed = nx.Graph()
    confirmed.add_nodes_from(largest)
    confirmed.add_edges_from(
        (a, b) for a, b, d in largest.edges(data=True) if set(d["kinds"]) - {"visual_hypothesis"}
    )
    identity_components = sorted(nx.connected_components(confirmed), key=min)
    identity_map = {n: min(c) for c in identity_components for n in c}
    contracted = nx.Graph()
    for c in identity_components:
        contracted.add_node(min(c), images=len(c))
    for a, b, attrs in largest.edges(data=True):
        u, v = identity_map[a], identity_map[b]
        if u != v:
            if not contracted.has_edge(u, v):
                contracted.add_edge(u, v, image_pairs=[])
            contracted[u][v]["image_pairs"].append({"left": a, "right": b, **attrs})
    quotient_bridges = {frozenset(e) for e in nx.bridges(contracted)}
    quotient_articulations = set(nx.articulation_points(contracted))
    communities = nx.community.louvain_communities(contracted, seed=42)
    community_map = {
        n: i for i, c in enumerate(sorted(communities, key=lambda c: (-len(c), min(c)))) for n in c
    }
    diagnostic = contracted.copy()
    diagnostic.remove_edges_from(tuple(e) for e in quotient_bridges)
    largest_after_bridge_removal = max(
        sum(contracted.nodes[n]["images"] for n in c) for c in nx.connected_components(diagnostic)
    )
    queue = []
    for u, v, attrs in contracted.edges(data=True):
        bridge = frozenset([u, v]) in quotient_bridges
        impact = 0
        if bridge:
            view = nx.subgraph_view(contracted, filter_edge=lambda a, b, u=u, v=v: {a, b} != {u, v})
            side = nx.node_connected_component(view, u)
            size = sum(contracted.nodes[n]["images"] for n in side)
            impact = min(size, len(largest) - size)
        for p in attrs["image_pairs"]:
            a, b = p["left"], p["right"]
            queue.append(
                {
                    **p,
                    "identity_left": u,
                    "identity_right": v,
                    "quotient_bridge": bridge,
                    "bridge_smaller_side_images": impact,
                    "bridge_support_image_pairs": len(attrs["image_pairs"]),
                    "single_pair_removal_is_graph_cut": bridge and len(attrs["image_pairs"]) == 1,
                    "community_left": community_map[u],
                    "community_right": community_map[v],
                    "cross_exploratory_community": community_map[u] != community_map[v],
                    "incident_to_quotient_articulation": u in quotient_articulations
                    or v in quotient_articulations,
                    "source_labels_differ": rows[a]["original_label"] != rows[b]["original_label"],
                    "decision": "unreviewed",
                    "automatic_edge_removal": False,
                }
            )
    queue.sort(
        key=lambda p: (
            -p["bridge_smaller_side_images"],
            -p["incident_to_quotient_articulation"],
            -p["source_labels_differ"],
            p["left"],
            p["right"],
        )
    )
    for i, p in enumerate(queue):
        p["graph_review_position"] = i + 1
    degrees = Counter(dict(largest.degree()).values())
    kinds = Counter(k for _, _, d in largest.edges(data=True) for k in d["kinds"])
    visual = [d for _, _, d in largest.edges(data=True) if "visual_hypothesis" in d["kinds"]]
    dist = {
        field: dict(
            sorted(
                Counter(
                    d.get("distances", {}).get(field)
                    for d in visual
                    if field in d.get("distances", {})
                ).items()
            )
        )
        for field in ["difference_hash", "perceptual_hash"]
    }
    result = {
        "version": "0.5.0",
        "catalogue_sha256": sha256(catalogue),
        "pairs_sha256": sha256(pairs_path),
        "graph_nodes": len(graph),
        "graph_edges": graph.number_of_edges(),
        "component_size_distribution": dict(Counter(map(len, components))),
        "largest_component": {
            "nodes": len(largest),
            "edges": largest.number_of_edges(),
            "degree_distribution": dict(sorted(degrees.items())),
            "edge_evidence_counts": dict(kinds),
            "articulation_points": len(articulations),
            "visual_bridges": len(bridges),
            "reliable_identity_components": len(identity_components),
            "quotient_edges": contracted.number_of_edges(),
            "quotient_bridges": len(quotient_bridges),
            "quotient_articulations": len(quotient_articulations),
            "exploratory_communities": len(communities),
            "largest_component_images_if_all_visual_bridge_bundles_were_removed": largest_after_bridge_removal,
            "bridge_removal_is_diagnostic_only": True,
            "source_label_conflicts_within_confirmed_identity_groups": sum(
                len({rows[n]["original_label"] for n in c}) > 1 for c in identity_components
            ),
            "distances": dist,
            "source_label_counts": dict(Counter(rows[n]["original_label"] for n in largest)),
            "known_patients": len(
                {rows[n].get("patient_id") for n in largest if rows[n].get("patient_id")}
            ),
            "known_lesion_ids": len(
                {rows[n].get("lesion_id") for n in largest if rows[n].get("lesion_id")}
            ),
            "visual_pairs_between_distinct_source_labels": sum(
                rows[a]["original_label"] != rows[b]["original_label"]
                for a, b, d in largest.edges(data=True)
                if "visual_hypothesis" in d["kinds"]
            ),
        },
        "automatic_edge_removals": 0,
        "human_confirmations": 0,
        "seconds": time.perf_counter() - started,
        "limitations": [
            "Source labels differing across a visual edge do not prove an annotation error.",
            "Identity stars preserve connectivity but their articulation topology is not intrinsic to the original clinical relation; quotient graph is the visual chaining view.",
            "A graph bridge is a structural review priority, never evidence of independence or an instruction to delete it.",
        ],
    }
    output.mkdir(parents=True, exist_ok=True)
    write_json(output / "graph_summary.json", result)
    write_json(output / "bridge_review_queue.json", queue)
    bridge_queue = [
        {
            **p,
            "level": "C",
            "review_bundle": min(p["identity_left"], p["identity_right"]),
            "queue_position": i + 1,
            "reason": "Structural bridge bundle; no relation confirmed or independence inferred",
            "independence": "unknown",
            "dhash_distance": p.get("distances", {}).get("difference_hash"),
            "phash_distance": p.get("distances", {}).get("perceptual_hash"),
        }
        for i, p in enumerate(p for p in queue if p["quotient_bridge"])
    ]
    write_json(output / "review/queue.json", bridge_queue)
    write_json(
        output / "visual_bridges.json", sorted(bridges, key=lambda r: -r["smaller_side_images"])
    )
    write_json(output / "articulation_points.json", articulations)
    pl.DataFrame(
        [
            {
                "image_id": n,
                "degree": largest.degree(n),
                "identity_group": identity_map[n],
                "articulation": n in set(articulations),
            }
            for n in sorted(largest)
        ]
    ).write_parquet(output / "component_nodes.parquet")
    # Plot contracted identities, avoiding a misleading hairball of same-lesion stars.
    positions = nx.spring_layout(contracted, seed=42, iterations=35)
    edge_x = []
    edge_y = []
    for u, v in contracted.edges():
        edge_x += [float(positions[u][0]), float(positions[v][0]), None]
        edge_y += [float(positions[u][1]), float(positions[v][1]), None]
    figure = go.Figure(
        go.Scattergl(
            x=edge_x,
            y=edge_y,
            mode="lines",
            line={"width": 0.6, "color": "#91a7bb"},
            hoverinfo="skip",
            name="Hypothèses visuelles",
        )
    )
    nodes = sorted(contracted)
    figure.add_trace(
        go.Scattergl(
            x=[float(positions[n][0]) for n in nodes],
            y=[float(positions[n][1]) for n in nodes],
            mode="markers",
            text=[
                f"{n}<br>{contracted.nodes[n]['images']} photos; degré {contracted.degree(n)}"
                for n in nodes
            ],
            hoverinfo="text",
            marker={
                "size": [6 + 2 * np.log1p(contracted.nodes[n]["images"]) for n in nodes],
                "color": [contracted.degree(n) for n in nodes],
                "colorscale": "Viridis",
                "showscale": True,
            },
            name="Groupes d'identité documentée",
        )
    )
    figure.update_layout(
        title="Chaînage visuel entre groupes d'identité documentée — aucune liaison supprimée",
        xaxis={"visible": False},
        yaxis={"visible": False},
        height=650,
        template="plotly_white",
    )
    figure.write_html(output / "similarity_graph.html", include_plotlyjs=True)
    figure.write_json(output / "graph_plotly.json")
    return result


def cross_dataset_review(catalogue: Path, pairs_path: Path, output: Path) -> dict[str, Any]:
    frame = pl.read_parquet(catalogue)
    rows = {r["image_id"]: r for r in frame.to_dicts()}
    pairs = [
        p for p in json.loads(pairs_path.read_text(encoding="utf-8")) if p.get("cross_dataset")
    ]
    pairs.sort(
        key=lambda p: (
            ["both_hashes", "phash_only", "dhash_only"].index(p["priority"]),
            p["left"],
            p["right"],
        )
    )
    queue = []
    for i, pair in enumerate(pairs):
        left, right = rows[pair["left"]], rows[pair["right"]]
        queue.append(
            {
                **pair,
                "pair_id": fingerprint(sorted([pair["left"], pair["right"]])),
                "level": "C",
                "review_bundle": " / ".join(sorted([left["dataset"], right["dataset"]])),
                "queue_position": i + 1,
                "dhash_distance": pair.get("distances", {}).get("difference_hash"),
                "phash_distance": pair.get("distances", {}).get("perceptual_hash"),
                "reason": "Cross-dataset visual hypothesis, not a confirmed relation",
                "independence": "unknown",
                "view_permissions_checked_per_image": True,
            }
        )
    summary = {
        "pairs": len(queue),
        "priority_counts": dict(Counter(p["priority"] for p in pairs)),
        "dataset_pairs": dict(Counter(p["review_bundle"] for p in queue)),
        "exact_SHA_cross_pairs": sum(
            rows[p["left"]]["image_hash"] == rows[p["right"]]["image_hash"] for p in pairs
        ),
        "human_reviews_created": 0,
        "automatically_resolved": 0,
        "PAD_image_display": "blocked_while_provenance_quarantined",
        "catalogue_sha256": sha256(catalogue),
        "pairs_source_sha256": sha256(pairs_path),
    }
    write_json(output / "queue.json", queue)
    write_json(output / "summary.json", summary)
    return summary
