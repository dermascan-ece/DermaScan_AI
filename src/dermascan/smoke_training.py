"""Actual fitting on synthetic photographs only; never reads any real test."""

import time
from pathlib import Path

import numpy as np
import polars as pl
from PIL import Image
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from dermascan.data import audit
from dermascan.evaluation import EvaluationConfig, evaluate, fit_artifact, save_export
from dermascan.io import write_json
from dermascan.reporting import report
from dermascan.split import freeze_split
from dermascan.tracking import track


def smoke_training(output: Path, tracking: Path) -> dict:
    if output.exists():
        raise ValueError("Use a fresh synthetic smoke run directory")
    started = time.perf_counter()
    images = output / "images"
    images.mkdir(parents=True)
    rng = np.random.default_rng(42)
    rows = []
    for i in range(180):
        label = "positive" if i % 2 else "negative"
        # A known artificial learning task, never a clinical simulation.
        pixels = np.clip(rng.normal(142 if i % 2 else 110, 38, (24, 24, 3)), 0, 255).astype(
            np.uint8
        )
        Image.fromarray(pixels).save(images / f"fixture_{i}.png")
        rows.append(
            {
                "image_id": f"synthetic-smoke:{i}",
                "dataset": "synthetic-smoke",
                "image_path": f"fixture_{i}.png",
                "original_label": label,
                "standardized_label": label,
                "patient_id": f"fixture-patient-{i}",
                "lesion_id": f"fixture-lesion-{i}",
                "image_type": "synthetic",
                "role": "internal",
                "usage_status": "reviewed",
                "license": "generated_synthetic_fixture",
            }
        )
    catalogue = audit(pl.DataFrame(rows), images, output / "audit", synthetic=True)
    freeze_split(catalogue, output / "splits", synthetic=True)
    references = {
        p: pl.read_parquet(output / f"splits/{p}.parquet") for p in ["train", "validation", "test"]
    }

    def features(frame):
        arrays = []
        for path in frame["image_path"]:
            with Image.open(images / path) as image:
                pixels = np.asarray(image, dtype=float) / 255
                arrays.append(np.r_[pixels.mean(axis=(0, 1)), pixels.std(axis=(0, 1))])
        return np.asarray(arrays)

    classes = ["negative", "positive"]
    model = make_pipeline(StandardScaler(), LogisticRegression(random_state=42, max_iter=500))
    model.fit(features(references["train"]), references["train"]["standardized_label"].to_numpy())
    predictions = {}
    for part in ["validation", "test"]:
        probabilities = model.predict_proba(features(references[part]))
        if list(model.classes_) != classes:
            raise ValueError("Synthetic estimator probability columns have an unexpected order")
        predictions[part] = pl.DataFrame(
            {
                "image_id": references[part]["image_id"],
                **{f"prob_{c}": probabilities[:, i] for i, c in enumerate(classes)},
            }
        )
        predictions[part].write_parquet(output / f"{part}_predictions.parquet")
    config = EvaluationConfig(
        model_version="P2_SMOKE_TEST_BASELINE",
        dataset_version="generated-fixtures-v0.5.0",
        endpoint="Artificial brightness task only; no clinical meaning",
        classes=classes,
        positive_labels=["positive"],
        bootstrap_repeats=50,
        synthetic=True,
    )
    artifact = fit_artifact(references["validation"], predictions["validation"], config)
    write_json(output / "validation_artifact.json", artifact)
    result = evaluate(references["test"], predictions["test"], artifact)
    save_export(output / "evaluation", result)
    report(result, output / "evaluation")
    run = track(result, tracking)
    evidence = {
        "model_version": "P2_SMOKE_TEST_BASELINE",
        "synthetic": True,
        "trained_estimator": "StandardScaler + LogisticRegression on generated image channel means/std",
        "train_images": len(references["train"]),
        "validation_images": len(references["validation"]),
        "synthetic_holdout_images": len(references["test"]),
        "real_medical_images_read": 0,
        "real_test_accessed": False,
        "official_M0": False,
        "clinical_validation": False,
        "mlflow_run_id": run,
        "seconds": time.perf_counter() - started,
    }
    write_json(output / "smoke_execution.json", evidence)
    return evidence
