"""Append-only local review ledger: declared reviewers, explicit consensus, no fake humans."""

import json
import sqlite3
from collections import Counter
from collections.abc import Callable
from contextlib import closing
from datetime import datetime
from pathlib import Path
from typing import Any

from dermascan.io import fingerprint, write_json

DECISIONS = (
    "confirmed_duplicate",
    "same_lesion",
    "same_patient",
    "independent",
    "uncertain",
    "quarantine",
)
RELATED = {"confirmed_duplicate", "same_lesion", "same_patient"}


class ReviewConflict(ValueError):
    """The ledger changed since the user's last snapshot."""


class ReviewStore:
    def __init__(self, path: Path, protocol: str, *, read_only: bool = False):
        self.read_only = read_only
        if read_only:
            self.path, self.protocol = path, protocol
            return
        path.parent.mkdir(parents=True, exist_ok=True)
        self.path, self.protocol = path, protocol
        with closing(sqlite3.connect(path)) as connection:
            connection.execute(
                "CREATE TABLE IF NOT EXISTS reviews (sequence INTEGER PRIMARY KEY, pair_id TEXT, reviewer TEXT, protocol TEXT, payload TEXT)"
            )

    def append(
        self,
        pair: dict[str, Any],
        reviewer: str,
        decision: str,
        reason: str,
        confidence: float,
        timestamp: str,
        expected_revision: int | None = None,
        validate: Callable[[], None] | None = None,
    ) -> dict[str, Any]:
        if self.read_only:
            raise PermissionError("This review store was opened read-only")
        if (
            decision not in DECISIONS
            or not reviewer.strip()
            or not reason.strip()
            or not 0 <= confidence <= 1
        ):
            raise ValueError(
                "Named reviewer, decision, reason and confidence in [0,1] are required"
            )
        date = datetime.fromisoformat(timestamp)
        if date.tzinfo is None:
            raise ValueError("Review date requires an explicit timezone")
        if pair["left"] == pair["right"]:
            raise ValueError("A pair must contain two different image IDs")
        pair_id = fingerprint(sorted([pair["left"], pair["right"]]))
        record = {
            "pair_id": pair_id,
            "left": pair["left"],
            "right": pair["right"],
            "reviewer": reviewer.strip(),
            "decision": decision,
            "reason": reason.strip(),
            "confidence": float(confidence),
            "date": timestamp,
            "protocol_version": self.protocol,
            "provenance": "declared_human_review_not_cryptographically_authenticated",
        }
        with closing(sqlite3.connect(self.path)) as connection:
            connection.execute("BEGIN IMMEDIATE")
            revision = connection.execute(
                "SELECT COALESCE(MAX(sequence),0) FROM reviews WHERE protocol=?", (self.protocol,)
            ).fetchone()[0]
            if expected_revision is not None and revision != expected_revision:
                raise ReviewConflict("Review changed; refresh the ledger before saving")
            connection.execute(
                "INSERT INTO reviews (pair_id, reviewer, protocol, payload) VALUES (?,?,?,?)",
                (pair_id, reviewer.strip().casefold(), self.protocol, json.dumps(record)),
            )
            if validate is not None:
                validate()
            connection.commit()
        return record

    def snapshot(self) -> tuple[list[dict[str, Any]], int]:
        if self.read_only and not self.path.is_file():
            return [], 0
        target = self.path.resolve().as_uri() + "?mode=ro" if self.read_only else str(self.path)
        with closing(sqlite3.connect(target, uri=self.read_only)) as connection:
            rows = connection.execute(
                "SELECT sequence,payload FROM reviews WHERE protocol=? ORDER BY sequence",
                (self.protocol,),
            ).fetchall()
        return [json.loads(row[1]) for row in rows], rows[-1][0] if rows else 0

    def records(self) -> list[dict[str, Any]]:
        return self.snapshot()[0]

    def consensus(
        self, pairs: list[dict[str, Any]], records: list[dict[str, Any]] | None = None
    ) -> list[dict[str, Any]]:
        latest: dict[str, dict[str, dict[str, Any]]] = {}
        for record in self.records() if records is None else records:
            latest.setdefault(record["pair_id"], {})[record["reviewer"].casefold()] = record
        results = []
        for pair in pairs:
            pair_id = fingerprint(sorted([pair["left"], pair["right"]]))
            votes = list(latest.get(pair_id, {}).values())
            decisions = {v["decision"] for v in votes}
            agreed = len(votes) >= 2 and len(decisions) == 1
            decision = next(iter(decisions)) if agreed else None
            results.append(
                {
                    "pair_id": pair_id,
                    "left": pair["left"],
                    "right": pair["right"],
                    "reviewer_count": len(votes),
                    "decision": decision,
                    "status": "agreed" if agreed else "conflict" if len(votes) >= 2 else "pending",
                    "eligible_binary_label": int(decision in RELATED)
                    if agreed and decision in RELATED | {"independent"}
                    else None,
                }
            )
        return results

    def export(self, output: Path, pairs: list[dict[str, Any]]) -> dict[str, Any]:
        records, _ = self.snapshot()
        result = {
            "protocol_version": self.protocol,
            "records": records,
            "consensus": self.consensus(pairs, records),
        }
        write_json(output, result)
        return result


def organize_queue(ranked_path: Path, output: Path, seed: int = 42) -> dict[str, Any]:
    import numpy as np
    import polars as pl

    rows = json.loads(ranked_path.read_text(encoding="utf-8"))
    parent = {p[side]: p[side] for p in rows for side in ["left", "right"]}

    def find(value):
        while parent[value] != value:
            parent[value] = parent[parent[value]]
            value = parent[value]
        return value

    for p in rows:
        parent[find(p["right"])] = find(p["left"])
    nodes: dict[str, list[str]] = {}
    for identifier in parent:
        nodes.setdefault(find(identifier), []).append(identifier)
    for p in rows:
        p["review_bundle"] = min(nodes[find(p["left"])])
        # An ordinal queueing convention, not a match probability or a new cutoff.
        geometry = (
            min(1.0, p["orb_inliers"] / 50)
            * p["orb_inlier_fraction"]
            * min(1.0, p["orb_spatial_coverage"] / 0.25)
        )
        p["queue_score"] = (
            0.45 * geometry
            + 0.25 * p["best_ssim"]
            + 0.15 * (1 - p["phash_distance"] / 64)
            + 0.15 * (1 - p["whash_distance"] / 64)
        )
    rows.sort(key=lambda p: ("ABCD".index(p["level"]), -p["queue_score"], p["pair_id"]))
    for index, p in enumerate(rows):
        p["queue_position"] = index + 1
    output.mkdir(parents=True, exist_ok=True)
    write_json(output / "queue.json", rows)
    pl.DataFrame(rows).write_parquet(output / "queue.parquet")
    rng = np.random.default_rng(seed)
    sample: list[dict[str, Any]] = []
    # Rank strata rather than manufactured calibrated B/D labels.
    for index, indices in enumerate(np.array_split(np.arange(len(rows)), 3)):
        chosen = rng.choice(indices, size=min(20, len(indices)), replace=False)
        sample.extend(
            {
                **rows[int(i)],
                "sampling_stratum": index,
                "stratum_population": len(indices),
                "inclusion_probability": min(20, len(indices)) / len(indices),
                "sampling_seed": seed,
            }
            for i in chosen
        )
    write_json(output / "human_calibration_sample.json", sample)
    bundles = [
        {
            "bundle_id": min(group),
            "images": len(group),
            "pairs": sum(p["left"] in group for p in rows),
            "identity_confirmed": False,
        }
        for group in nodes.values()
    ]
    result = {
        "pairs": len(rows),
        "unique_images": len(parent),
        "review_bundles": len(nodes),
        "largest_bundle_images": max(map(len, nodes.values()), default=0),
        "levels": dict(Counter(p["level"] for p in rows)),
        "human_sample_pairs": len(sample),
        "bundles": bundles,
        "score_status": "ordinal_uncalibrated",
        "calibration_status": "pending_two_reviewers; no human labels fabricated",
        "edges_do_not_confirm_transitive_identity": True,
    }
    write_json(output / "queue_summary.json", result)
    return result


def human_agreement_report(
    store: ReviewStore, pairs: list[dict[str, Any]], output: Path
) -> dict[str, Any]:
    consensus = store.consensus(pairs)
    eligible = [row for row in consensus if row["eligible_binary_label"] is not None]
    double = [row for row in consensus if row["reviewer_count"] >= 2]
    result = {
        "reviewed_by_two": len(double),
        "agreed_binary_labels": len(eligible),
        "agreement_fraction": sum(row["status"] == "agreed" for row in double) / len(double)
        if double
        else None,
        "labels_by_class": dict(Counter(row["eligible_binary_label"] for row in eligible)),
        "calibration_available": len(eligible) >= 20
        and len({row["eligible_binary_label"] for row in eligible}) == 2,
        "clinical_prioritization_precision": None,
        "clinical_prioritization_recall": None,
        "limitations": [
            "Agreement is not a diagnostic gold standard. A stratified sample needs inclusion-weighted estimates.",
            "No thresholds are fitted or clinical error rates claimed without adequate independent human reference labels.",
        ],
    }
    write_json(output, result)
    return result


def merge_review_exports(
    exports: list[Path], aliases: dict[str, str], output: Path
) -> dict[str, Any]:
    """Canonicalize IDs and preserve original protocol provenance; never invent votes."""
    from dermascan.io import sha256

    sources = [{"sha256": sha256(path), "name": path.name} for path in exports]
    protocol = "consolidated-v05:" + fingerprint({"sources": sources, "aliases": aliases})
    records = []
    for path in exports:
        export = json.loads(path.read_text(encoding="utf-8"))
        for row in export["records"]:
            if row["protocol_version"] != export["protocol_version"]:
                raise ValueError("Review source mixes protocols")
            a, b = aliases.get(row["left"], row["left"]), aliases.get(row["right"], row["right"])
            if a == b:
                if row["decision"] == "independent":
                    raise ValueError("Independent vote contradicts an exact SHA alias")
                continue
            records.append(
                {
                    **row,
                    "left": a,
                    "right": b,
                    "pair_id": fingerprint(sorted([a, b])),
                    "source_protocol_version": row["protocol_version"],
                    "source_export_sha256": sha256(path),
                    "protocol_version": protocol,
                }
            )
    records.sort(key=lambda r: datetime.fromisoformat(r["date"]).timestamp())
    result = {
        "protocol_version": protocol,
        "sources": sources,
        "records": records,
        "human_decisions_created": 0,
        "canonicalization_only": True,
    }
    write_json(output, result)
    return result


def apply_consensus(frame, consensus: list[dict[str, Any]]):
    import polars as pl

    from dermascan.data import identity_groups

    rows = frame.to_dicts()
    ids = {row["image_id"] for row in rows}
    known = (
        frame.drop("split_constraint_group") if "split_constraint_group" in frame.columns else frame
    )
    known_groups = dict(zip(known["image_id"], identity_groups(known), strict=True))
    parent = {identifier: identifier for identifier in ids}

    def find(value):
        while parent[value] != value:
            parent[value] = parent[parent[value]]
            value = parent[value]
        return value

    existing: dict[str, str] = {}
    for row in rows:
        group = row.get("confirmed_relation_group")
        if group:
            if group in existing:
                parent[find(row["image_id"])] = find(existing[group])
            else:
                existing[group] = row["image_id"]
    quarantined = set()
    for decision in consensus:
        if decision["status"] != "agreed":
            continue
        a, b = decision["left"], decision["right"]
        if not {a, b}.issubset(ids):
            raise ValueError("Review includes unknown image IDs")
        if decision["decision"] == "independent" and known_groups[a] == known_groups[b]:
            raise ValueError(
                "Independent decision contradicts a known identity; correct source provenance explicitly"
            )
        if decision["decision"] in RELATED:
            parent[find(a)] = find(b)
        if decision["decision"] == "quarantine":
            quarantined.update([a, b])
    components: dict[str, list[str]] = {}
    for identifier in ids:
        components.setdefault(find(identifier), []).append(identifier)
    groups = {
        identifier: "reviewed-relation:" + min(group)
        for group in components.values()
        if len(group) > 1
        for identifier in group
    }
    for row in rows:
        row["confirmed_relation_group"] = groups.get(row["image_id"])
        if row["image_id"] in quarantined:
            row["usage_status"] = "quarantine"
    return pl.DataFrame(rows, infer_schema_length=None)
