"""Evidence-derived pipeline states. File presence is not a successful execution."""

import json
import os
import time
import uuid
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

from dermascan.compat import UTC
from dermascan.io import safe_path, write_json
from dermascan.scientific_references import ReferenceSnapshot, file_ref

STEPS = [
    ("acquisition", "Acquisition"),
    ("ingestion", "Ingestion"),
    ("audit", "Audit"),
    ("deduplication", "Déduplication"),
    ("harmonisation", "Harmonisation"),
    ("split", "Découpage"),
    ("approval", "Approbation"),
    ("freeze", "Gel"),
    ("predictions", "Prédictions"),
    ("calibration", "Calibration"),
    ("evaluation", "Évaluation"),
    ("reports", "Rapports"),
]


@contextmanager
def recorded_run(root: Path, step: str, reference_token: str, outputs: list[Path]):
    """Local Python jobs can record actual bounded start/end evidence; never HTTP."""
    if step not in dict(STEPS):
        raise ValueError("Unknown pipeline step")
    path = safe_path(root, f"data/research/runs/{step}.json")
    run = {
        "run_id": uuid.uuid4().hex,
        "step": step,
        "reference_token": reference_token,
        "pid": os.getpid(),
        "started_utc": datetime.now(UTC).isoformat(),
        "status": "running",
        "outputs": [],
    }
    import psutil

    run["process_started"] = psutil.Process().create_time()
    write_json(path, run)
    started = time.perf_counter()
    try:
        yield run
        run.update(status="verified", outputs=[file_ref(root, p).model_dump() for p in outputs])
    except BaseException:
        run.update(status="invalid")
        raise
    finally:
        run.update(
            ended_utc=datetime.now(UTC).isoformat(), duration_seconds=time.perf_counter() - started
        )
        write_json(path, run)


def pipeline_states(root: Path, snapshot: ReferenceSnapshot, models: dict) -> dict:
    items = []
    registry = snapshot.registry
    for key, label in STEPS:
        status, evidence, duration = "unavailable", "No registered artifact or execution", None
        if registry and key in registry.artifacts:
            try:
                registry.artifacts[key].checked(root)
                status, evidence = "available", "Hash-bound artifact; execution not attested"
            except (OSError, ValueError):
                status, evidence = "invalid", "Registered artifact missing or changed"
        if key == "split":
            status = {"candidate": "available", "approved": "approved"}.get(
                snapshot.status, snapshot.status
            )
            evidence = (
                "Validated split manifest"
                if snapshot.status in {"candidate", "approved"}
                else "Reference chain unavailable"
            )
        if key in {"approval", "freeze"}:
            status = (
                "approved"
                if key == "approval" and snapshot.status == "approved"
                else "frozen"
                if snapshot.status == "approved"
                else "human_pending"
            )
            if snapshot.status == "invalid":
                status = "invalid"
            evidence = (
                "Protocol-bound declarations, not authenticated identities"
                if snapshot.status == "approved"
                else "No valid approved release"
            )
        if key in {"predictions", "calibration", "evaluation"}:
            states = [m["status"] for m in models["models"]]
            status = (
                "verified"
                if "verified" in states
                else "invalid"
                if "invalid" in states
                else "blocked"
            )
            evidence = (
                "Registered model lineage checks"
                if status == "verified"
                else "Valid approved model artifacts required"
            )
        run_path = safe_path(root, f"data/research/runs/{key}.json")
        if run_path.is_file():
            try:
                run = json.loads(run_path.read_text(encoding="utf-8"))
                if run["step"] != key or run["reference_token"] != snapshot.token:
                    status, evidence = "stale", "Run belongs to another scientific reference"
                elif run["status"] == "running":
                    # Process liveness alone does not establish job success.
                    import psutil

                    try:
                        alive = psutil.Process(run["pid"]).create_time() == run["process_started"]
                    except psutil.Error:
                        alive = False
                    status, evidence = (
                        ("running", "Recorded job process exists")
                        if alive
                        else ("stale", "Interrupted job; no successful completion")
                    )
                elif run["status"] == "verified":
                    from dermascan.scientific_references import FileRef

                    if not run["outputs"] or not isinstance(
                        run.get("duration_seconds"), (int, float)
                    ):
                        raise ValueError("Incomplete completion evidence")
                    for ref in run["outputs"]:
                        FileRef.model_validate(ref).checked(root)
                    if status not in {"invalid", "blocked", "human_pending", "unavailable"}:
                        duration = run["duration_seconds"]
                        status, evidence = "verified", "Completed run with verified output hashes"
                else:
                    status, evidence = "invalid", "Recorded job did not complete successfully"
            except (OSError, ValueError, KeyError, TypeError):
                status, evidence = "invalid", "Invalid run record"
        items.append(
            {
                "id": key,
                "name": label,
                "status": status,
                "evidence": evidence,
                "duration_seconds": duration,
                "modified_utc": None,
                "sha256": None,
            }
        )
    return {"steps": items, "reference": snapshot.public(), "trigger_sensitive_operations": False}
