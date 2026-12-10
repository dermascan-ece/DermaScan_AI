"""Deterministic synthetic end-to-end demonstration. No clinical observations."""

from pathlib import Path

import numpy as np
import polars as pl
from PIL import Image

from dermascan.data import audit
from dermascan.evaluation import EvaluationConfig, evaluate, fit_artifact, save_export
from dermascan.io import write_json
from dermascan.reporting import report
from dermascan.split import freeze_split


def demo(output: Path) -> None:
    images = output / "images"
    images.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(42)
    rows = []
    for index in range(120):
        label = "positive" if index % 2 else "negative"
        path = images / f"synthetic_{index}.png"
        Image.fromarray(rng.integers(0, 256, (32, 32, 3), dtype=np.uint8)).save(path)
        rows.append(
            {
                "image_id": f"synthetic:{index}",
                "dataset": "synthetic",
                "image_path": path.name,
                "original_label": label,
                "standardized_label": label,
                "patient_id": f"synthetic-patient-{index}",
                "lesion_id": f"synthetic-lesion-{index}",
                "image_type": "synthetic",
                "skin_tone": None,
                "skin_tone_source": None,
                "role": "internal",
                "usage_status": "reviewed",
            }
        )
    catalogue = audit(pl.DataFrame(rows), images, output / "audit", synthetic=True)
    catalogue.write_parquet(output / "metadata.parquet")
    freeze_split(catalogue, output / "splits", synthetic=True)
    config = EvaluationConfig(
        model_version="SYNTHETIC-DEMO",
        dataset_version="synthetic-v1",
        endpoint="Synthetic positive vs negative; no clinical meaning",
        classes=["negative", "positive"],
        positive_labels=["positive"],
        bootstrap_repeats=50,
        synthetic=True,
    )
    write_json(output / "config.json", config.model_dump())
    references = {}
    predictions = {}
    for split in ["validation", "test"]:
        references[split] = pl.read_parquet(output / "splits" / f"{split}.parquet")
        prediction_rows = []
        for row in references[split].to_dicts():
            probability = float(
                np.clip(
                    (0.7 if row["standardized_label"] == "positive" else 0.3) + rng.normal(0, 0.25),
                    0.01,
                    0.99,
                )
            )
            prediction_rows.append(
                {
                    "image_id": row["image_id"],
                    "prob_negative": 1 - probability,
                    "prob_positive": probability,
                }
            )
        predictions[split] = pl.DataFrame(prediction_rows)
        predictions[split].write_parquet(output / f"{split}_predictions.parquet")
    artifact = fit_artifact(references["validation"], predictions["validation"], config)
    write_json(output / "validation_artifact.json", artifact)
    result = evaluate(references["test"], predictions["test"], artifact)
    save_export(output / "evaluation", result)
    report(result, output / "evaluation")
