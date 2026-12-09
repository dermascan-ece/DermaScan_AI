"""Optional local-only MLflow tracking of aggregate evaluation artifacts."""

import json
import os
import tempfile
from pathlib import Path
from typing import Any


def track(result: dict[str, Any], directory: Path) -> str:
    import mlflow

    directory = directory.resolve()
    directory.mkdir(parents=True, exist_ok=True)
    # No remote URI is accepted by this wrapper.
    os.environ["MLFLOW_ALLOW_FILE_STORE"] = "true"
    mlflow.set_tracking_uri(directory.as_uri())
    mlflow.set_experiment("DermaScanAI-P2")
    with mlflow.start_run(run_name=result["model_version"]) as run:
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
        aggregate = {key: value for key, value in result.items() if key != "errors"}
        with tempfile.TemporaryDirectory() as temporary:
            artifact = Path(temporary) / "evaluation.json"
            artifact.write_text(json.dumps(aggregate, indent=2, allow_nan=False), encoding="utf-8")
            mlflow.log_artifact(str(artifact))
        return str(run.info.run_id)
