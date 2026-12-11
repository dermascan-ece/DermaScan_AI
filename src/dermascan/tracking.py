"""Optional local-only MLflow tracking of aggregate evaluation artifacts."""

import json
import os
import tempfile
from pathlib import Path
from typing import Any

from dermascan.evaluation import aggregate_export


def track(result: dict[str, Any], directory: Path) -> str:
    import mlflow

    directory = directory.resolve()
    directory.mkdir(parents=True, exist_ok=True)
    # No remote URI is accepted by this wrapper.
    os.environ["MLFLOW_ALLOW_FILE_STORE"] = "true"
    mlflow.set_tracking_uri(directory.as_uri())
    mlflow.set_experiment("DermaScanAI-P2")
    with mlflow.start_run(run_name=result["model_version"]) as run:
        mlflow.set_tags(
            {"synthetic": str(result["synthetic"]).lower(), "run_type": "model_evaluation"}
        )
        mlflow.log_params(
            {
                "dataset_version": result["dataset_version"],
                "endpoint": result["endpoint"],
                "synthetic": result["synthetic"],
                "reference_signature": result["provenance"]["reference_signature"],
                "validation_artifact": result["provenance"]["validation_artifact_hash"],
                "git_sha": result["provenance"]["git_sha"],
                "seed": result["provenance"]["config"]["seed"],
                "python": result["provenance"]["python"],
            }
        )
        mlflow.log_metrics(
            {
                key: value
                for key, value in result["metrics"].items()
                if isinstance(value, (int, float)) and value is not None
            }
        )
        aggregate = aggregate_export(result)
        with tempfile.TemporaryDirectory() as temporary:
            artifact = Path(temporary) / "evaluation.json"
            artifact.write_text(json.dumps(aggregate, indent=2, allow_nan=False), encoding="utf-8")
            mlflow.log_artifact(str(artifact))
        return str(run.info.run_id)


def track_audit(
    summary: dict[str, Any], split: dict[str, Any], directory: Path, dataset_version: str
) -> str:
    import mlflow

    directory = directory.resolve()
    directory.mkdir(parents=True, exist_ok=True)
    os.environ["MLFLOW_ALLOW_FILE_STORE"] = "true"
    mlflow.set_tracking_uri(directory.as_uri())
    mlflow.set_experiment("DermaScanAI-P2-Data")
    with mlflow.start_run(run_name=f"audit-{dataset_version}") as run:
        mlflow.set_tags({"synthetic": "false", "run_type": "data_audit"})
        mlflow.log_params(
            {
                "dataset_version": dataset_version,
                "split_frozen": split["frozen"],
                "catalogue_fingerprint": split["request"]["catalogue"],
                "seed": split["request"]["seed"],
            }
        )
        mlflow.log_metrics(
            {
                "referenced_images": summary["total_images"],
                "readable_images": summary["readable_images"],
                "exact_duplicate_groups": len(summary["exact_duplicate_groups"]),
                "similarity_candidates": summary["near_duplicate_candidates"],
                "audit_wall_seconds": summary["performance"]["wall_seconds"],
            }
        )
        mlflow.log_dict(
            {
                "classes": summary["distributions"]["original_label"],
                "missing_metadata": summary["missing_metadata"],
                "quality_signals": summary.get("quality_flag_counts", {}),
                "limitations": summary["limitations"],
            },
            "audit_aggregates.json",
        )
        return str(run.info.run_id)


def local_runs(
    directory: Path, synthetic: bool, errors: list[str] | None = None
) -> list[dict[str, Any]]:
    import yaml

    records: list[dict[str, Any]] = []
    if not directory.is_dir():
        return records
    for path in sorted(directory.rglob("meta.yaml")):
        tag = path.parent / "tags/synthetic"
        if not tag.is_file() or (tag.read_text().strip().lower() == "true") != synthetic:
            continue
        try:
            metadata = yaml.safe_load(path.read_text(encoding="utf-8"))
            if not isinstance(metadata, dict) or not metadata.get("run_id"):
                raise ValueError("métadonnées de run incomplètes")
        except (OSError, ValueError, yaml.YAMLError) as error:
            if errors is not None:
                errors.append(f"Run local ignoré ({path.parent.name}) : {error}")
            continue
        records.append(
            {
                "run_id": metadata.get("run_id"),
                "name": metadata.get("run_name"),
                "status": metadata.get("status"),
                "start_time": metadata.get("start_time"),
                "run_type": (path.parent / "tags/run_type").read_text()
                if (path.parent / "tags/run_type").is_file()
                else "unknown",
            }
        )
    return records
