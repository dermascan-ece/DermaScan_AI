"""Explicit, hash-bound P2-A/P2-B/P3 freeze; creates a new immutable release.

Approvals are local attestations, not authentication or a clinical validation.
Keep the seal digest independently to detect deliberate replacement as well.
"""

import json
import shutil
from datetime import datetime
from pathlib import Path
from typing import Any

import polars as pl

from dermascan.io import fingerprint, sha256, write_json
from dermascan.split import verify_split
from dermascan.statistical_inputs import SCIENTIFIC_CONFIG_KEYS, scientific_parameters

CRITERIA = [
    "review_decisions_validated",
    "unresolved_policy_approved",
    "licenses_reviewed",
    "distributions_reviewed",
    "category_mapping_approved",
    "known_leakage_absent",
    "external_independence_limits_reviewed",
    "test_labels_retained_by_P2",
    "statistical_parameters_approved",
    "known_pair_sources_complete",
]


def _pair_keys(value: Any) -> set[tuple[str, str]]:
    if not isinstance(value, list):
        raise ValueError("Pairs must be a complete JSON list")
    keys = set()
    for pair in value:
        if (
            not isinstance(pair, dict)
            or not all(isinstance(pair.get(k), str) and pair[k].strip() for k in ["left", "right"])
            or pair["left"] == pair["right"]
        ):
            raise ValueError("Every pair requires two distinct image identifiers")
        keys.add(tuple(sorted([pair["left"], pair["right"]])))
    return keys


def verify_pair_sources(candidate: Path, pairs: Path) -> dict[str, Any]:
    """Check the complete union against independently registered full source files.

    Human review must confirm the source inventory covers every known audit.
    Hashes detect changes; they cannot discover an intentionally omitted audit.
    """
    provenance_path = pairs.with_suffix(".sources.json")
    if not provenance_path.is_file():
        raise ValueError("Pair provenance missing: provide the complete .sources.json inventory")
    provenance = json.loads(provenance_path.read_text(encoding="utf-8"))
    if (
        not isinstance(provenance, dict)
        or provenance.get("candidate_manifest_sha256") != sha256(candidate / "split_manifest.json")
        or not isinstance(provenance.get("coverage_statement"), str)
        or not provenance["coverage_statement"].strip()
        or not isinstance(provenance.get("sources"), list)
        or not provenance["sources"]
    ):
        raise ValueError("Pair source inventory requires candidate binding and documented coverage")
    known: set[tuple[str, str]] = set()
    checked = []
    seen = set()
    for entry in provenance["sources"]:
        if not isinstance(entry, dict) or not isinstance(entry.get("path"), str):
            raise ValueError("Invalid full pair source")
        path = (provenance_path.parent / entry["path"]).resolve()
        if path == pairs.resolve() or path in seen:
            raise ValueError(
                "Register distinct upstream full pair sources, not the freeze input itself"
            )
        seen.add(path)
        if sha256(path) != entry.get("sha256"):
            raise ValueError("Full pair source changed")
        rows = json.loads(path.read_text(encoding="utf-8"))
        keys = _pair_keys(rows)
        if type(entry.get("pair_count")) is not int or len(rows) != entry["pair_count"]:
            raise ValueError("Full pair source count is inconsistent")
        known.update(keys)
        checked.append({"path": str(path), "sha256": sha256(path), "pair_count": len(rows)})
    rows = json.loads(pairs.read_text(encoding="utf-8"))
    selected = _pair_keys(rows)
    if selected != known or len(rows) != len(selected):
        raise ValueError(
            "Freeze pairs are incomplete, duplicated or differ from the full source union"
        )
    return {
        "inventory_path": str(provenance_path.resolve()),
        "inventory_sha256": sha256(provenance_path),
        "sources": checked,
        "unique_pairs": len(known),
        "coverage_statement": provenance["coverage_statement"],
    }


def validate_statistical_plan(protocol: dict[str, Any]) -> dict[str, Any]:
    from dermascan.evaluation import EvaluationConfig

    plan = protocol.get("statistical_parameters")
    if not isinstance(plan, dict) or not set(SCIENTIFIC_CONFIG_KEYS).issubset(plan):
        raise ValueError("Complete approved statistical parameters are required")
    mapping = protocol["mapping"]
    config = EvaluationConfig(
        model_version="protocol-validation",
        dataset_version=protocol["dataset_version"],
        endpoint=mapping["endpoint"],
        classes=mapping["classes"],
        positive_labels=mapping["positive_labels"],
        **{key: plan[key] for key in SCIENTIFIC_CONFIG_KEYS},
    )
    expected = scientific_parameters(config.model_dump())
    if plan != expected:
        raise ValueError("Approved statistical methods or parameters are incomplete or unsupported")
    return expected


def prepare_freeze(candidate: Path, pairs: Path, decisions: Path, output: Path) -> dict[str, Any]:
    manifest = verify_split(candidate)
    if manifest.get("frozen") or output.exists():
        raise ValueError("Prepare a fresh review bundle for an unfrozen candidate")
    pair_provenance = verify_pair_sources(candidate, pairs)
    frame = pl.concat(
        [
            pl.read_parquet(candidate / f"{p}.parquet")
            for p in ["train", "validation", "test", "external"]
        ]
    )
    if (
        set(frame["usage_status"]) != {"reviewed"}
        or "license" not in frame.columns
        or frame["license"].null_count()
    ):
        raise ValueError("Every included row requires reviewed rights and an explicit license")
    export = json.loads(decisions.read_text(encoding="utf-8"))
    if not isinstance(export.get("records"), list) or not export.get("protocol_version"):
        raise ValueError("Provide the actual protocol-bound review export, even when empty")
    output.mkdir(parents=True)
    bundle = {
        "schema_version": "freeze-1",
        "candidate": str(candidate.resolve()),
        "candidate_manifest_sha256": sha256(candidate / "split_manifest.json"),
        "candidate_catalogue_fingerprint": fingerprint(frame.sort("image_id").to_dicts()),
        "reviewed_distributions": manifest["counts"],
        "exclusion_ledger_sha256": sha256(candidate / "excluded_private.parquet")
        if (candidate / "excluded_private.parquet").exists()
        else None,
        "dataset_version": "",
        "pairs": str(pairs.resolve()),
        "pairs_sha256": sha256(pairs),
        "pair_provenance": pair_provenance,
        "statistical_parameters": None,
        "decisions": str(decisions.resolve()),
        "decisions_sha256": sha256(decisions),
        "unresolved_policy": "co_locate_all",
        "review_record_count": len(export["records"]),
        "mapping": {
            "classes": sorted(frame["original_label"].unique().to_list()),
            "labels": {},
            "positive_labels": [],
            "endpoint": "",
        },
        "licenses": sorted(frame["license"].unique().to_list()),
        "dataset_versions": sorted(frame["dataset_version"].unique().to_list())
        if "dataset_version" in frame.columns
        else ["fixture"],
        "status": "draft_requires_P2A_P2B_P3_approvals",
    }
    write_json(output / "protocol.json", bundle)
    for role in ["P2-A", "P2-B", "P3"]:
        write_json(
            output / f"approval-{role}.template.json",
            {
                "reviewer": "",
                "role": role,
                "reviewed_at": "",
                "protocol_sha256": "",
                **dict.fromkeys(CRITERIA, False),
                "notes": "",
            },
        )
    return bundle


def _validate_reviews(protocol: Path, approvals: list[Path]) -> list[dict[str, Any]]:
    records = []
    for path in approvals:
        record = json.loads(path.read_text(encoding="utf-8"))
        if (
            not record.get("reviewer", "").strip()
            or not record.get("notes", "").strip()
            or record.get("protocol_sha256") != sha256(protocol)
        ):
            raise ValueError("Named review, notes and exact protocol hash are required")
        if not all(record.get(c) is True for c in CRITERIA):
            raise ValueError("Every scientific freeze criterion requires explicit human approval")
        date = datetime.fromisoformat(record.get("reviewed_at", ""))
        if date.tzinfo is None:
            raise ValueError("Review date must include a timezone")
        records.append(record)
    if (
        len(records) != 3
        or len({r["reviewer"].strip().casefold() for r in records}) != 3
        or {r.get("role") for r in records} != {"P2-A", "P2-B", "P3"}
    ):
        raise ValueError("Distinct P2-A, P2-B and P3 approvals are required")
    return records


def freeze_candidate(
    protocol_path: Path,
    approval_a: Path,
    approval_b: Path,
    output: Path,
    p3_approval: Path | None = None,
) -> dict[str, Any]:
    protocol = json.loads(protocol_path.read_text(encoding="utf-8"))
    if p3_approval is None:
        raise ValueError("P3 approval is required in addition to the two P2 reviewers")
    reviews = _validate_reviews(protocol_path, [approval_a, approval_b, p3_approval])
    candidate = Path(protocol["candidate"])
    source = verify_split(candidate)
    if (
        source.get("frozen")
        or sha256(candidate / "split_manifest.json") != protocol["candidate_manifest_sha256"]
    ):
        raise ValueError("Candidate changed after review preparation")
    for name in ["pairs", "decisions"]:
        if sha256(Path(protocol[name])) != protocol[name + "_sha256"]:
            raise ValueError("Review evidence changed")
    if protocol.get("pair_provenance") != verify_pair_sources(candidate, Path(protocol["pairs"])):
        raise ValueError("Complete pair source provenance changed after review preparation")
    if output.exists():
        raise ValueError("Frozen releases are immutable; use a documented new version")
    frames = {
        p: pl.read_parquet(candidate / f"{p}.parquet")
        for p in ["train", "validation", "test", "external"]
    }
    combined = pl.concat(list(frames.values()))
    if (
        protocol["candidate_catalogue_fingerprint"]
        != fingerprint(combined.sort("image_id").to_dicts())
        or protocol["reviewed_distributions"] != source["counts"]
    ):
        raise ValueError("Candidate catalogue or reviewed distributions changed")
    if (
        protocol.get("exclusion_ledger_sha256") is not None
        and sha256(candidate / "excluded_private.parquet") != protocol["exclusion_ledger_sha256"]
    ):
        raise ValueError("Exclusion ledger changed")
    if (
        set(combined["usage_status"]) != {"reviewed"}
        or combined["license"].null_count()
        or set(combined["license"]) != set(protocol["licenses"])
    ):
        raise ValueError("Rights changed or are not reviewed")
    mapping = protocol["mapping"]
    if not protocol.get("dataset_version", "").strip():
        raise ValueError("An approved dataset version is required")
    labels = mapping.get("labels", {})
    classes = mapping.get("classes", [])
    if (
        set(labels) != set(combined["original_label"])
        or set(labels.values()) != set(classes)
        or len(set(classes)) != len(classes)
        or not set(mapping.get("positive_labels", [])) < set(classes)
        or not mapping.get("positive_labels")
        or not mapping.get("endpoint", "").strip()
    ):
        raise ValueError("Complete approved category mapping and binary endpoint are required")
    export = json.loads(Path(protocol["decisions"]).read_text(encoding="utf-8"))
    statistical_plan = validate_statistical_plan(protocol)
    # Rebuild consensus from append records; never trust an edited exported consensus.
    import tempfile

    from dermascan.review_store import ReviewStore

    with tempfile.TemporaryDirectory() as temporary:
        store = ReviewStore(Path(temporary) / "reviews.sqlite", export["protocol_version"])
        pairs = json.loads(Path(protocol["pairs"]).read_text(encoding="utf-8"))
        for r in export["records"]:
            if r["protocol_version"] != export["protocol_version"]:
                raise ValueError("Mixed review protocols")
            store.append(r, r["reviewer"], r["decision"], r["reason"], r["confidence"], r["date"])
        consensus = store.consensus(pairs)
    if any(c["status"] == "conflict" for c in consensus):
        raise ValueError("Review disagreements must be resolved before freezing")
    decisions = {frozenset([c["left"], c["right"]]): c for c in consensus}
    from dermascan.review_store import apply_consensus

    included_ids = set(combined["image_id"])
    checked = apply_consensus(
        combined, [c for c in consensus if {c["left"], c["right"]}.issubset(included_ids)]
    )
    if checked.filter(pl.col("usage_status") == "quarantine").height:
        raise ValueError("Agreed quarantined observations must be excluded before freeze")
    assignments = {r["image_id"]: r["split"] for r in combined.to_dicts()}
    if protocol["unresolved_policy"] not in {"co_locate_all", "exclude_from_evaluation"}:
        raise ValueError("Unknown conservative policy")
    for pair in pairs:
        a, b = pair["left"], pair["right"]
        if a not in assignments or b not in assignments:
            continue  # Excluded rows stay out of this release.
        decision = decisions.get(frozenset([a, b]), {})
        independent = (
            decision.get("status") == "agreed" and decision.get("decision") == "independent"
        )
        if not independent and assignments[a] != assignments[b]:
            raise ValueError("Unresolved or related pair crosses a partition")
        if (
            protocol["unresolved_policy"] == "exclude_from_evaluation"
            and not independent
            and decision.get("status") != "agreed"
            and ({assignments[a], assignments[b]} & {"validation", "test", "external"})
        ):
            raise ValueError("Unresolved endpoint remains in an evaluation partition")
    output.mkdir(parents=True)
    created_directory = output.resolve()
    try:
        files = {}
        for name, frame in frames.items():
            mapped = [labels[x] for x in frame["original_label"]]
            frame.with_columns(
                pl.Series("standardized_label", mapped, dtype=pl.String)
            ).write_parquet(output / f"{name}.parquet")
            files[name + ".parquet"] = sha256(output / f"{name}.parquet")
        receipt = {
            "schema_version": "freeze-1",
            "protocol": protocol,
            "protocol_sha256": sha256(protocol_path),
            "reviews": reviews,
            "files": files,
            "reviewed_records": len(export["records"]),
            "validated_consensus": consensus,
            "review_records": export["records"],
            "known_cross_partition_pairs": 0,
            "authenticity": "locally_declared_human_attestations_not_identity_authentication",
        }
        write_json(output / "freeze_receipt.json", receipt)
        manifest = {
            **source,
            "files": files,
            "frozen": True,
            "status": "frozen_after_protocol_review",
            "schema_version": "2.0",
            "approval": reviews,
            "approved_mapping": mapping,
            "approved_dataset_version": protocol["dataset_version"],
            "approved_statistical_parameters": statistical_plan,
            "freeze_receipt_sha256": sha256(output / "freeze_receipt.json"),
        }
        write_json(output / "split_manifest.json", manifest)
        write_json(
            output / "freeze_seal.json",
            {
                "manifest_sha256": sha256(output / "split_manifest.json"),
                "receipt_sha256": sha256(output / "freeze_receipt.json"),
                "retain_this_seal_digest_independently": True,
            },
        )
        verify_split(output, require_frozen=True)
    except Exception:
        # Delete only the newly created fixed output, never the source candidate.
        if output.resolve() != created_directory or created_directory == candidate.resolve():
            raise ValueError("Refusing cleanup outside the newly created release") from None
        shutil.rmtree(created_directory)
        raise
    return manifest


def verify_freeze_seal(directory: Path, manifest: dict[str, Any]) -> None:
    seal = json.loads((directory / "freeze_seal.json").read_text(encoding="utf-8"))
    if (
        seal["manifest_sha256"] != sha256(directory / "split_manifest.json")
        or seal["receipt_sha256"] != sha256(directory / "freeze_receipt.json")
        or manifest.get("freeze_receipt_sha256") != seal["receipt_sha256"]
    ):
        raise ValueError("Frozen manifest or receipt seal changed")
    receipt = json.loads((directory / "freeze_receipt.json").read_text(encoding="utf-8"))
    if (
        receipt["files"] != manifest["files"]
        or receipt["reviews"] != manifest["approval"]
        or receipt["protocol"]["mapping"] != manifest["approved_mapping"]
        or validate_statistical_plan(receipt["protocol"])
        != manifest.get("approved_statistical_parameters")
        or receipt["protocol"]["dataset_version"] != manifest["approved_dataset_version"]
    ):
        raise ValueError("Frozen receipt does not bind the data files")
