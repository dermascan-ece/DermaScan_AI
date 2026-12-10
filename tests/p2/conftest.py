from pathlib import Path

import numpy as np
import polars as pl
import pytest
from PIL import Image

from dermascan.evaluation import EvaluationConfig


@pytest.fixture
def catalogue() -> pl.DataFrame:
    return pl.DataFrame(
        [
            {
                "image_id": f"ham:{i}",
                "dataset": "ham",
                "image_path": f"{i}.png",
                "original_label": "positive" if i % 2 else "negative",
                "standardized_label": "positive" if i % 2 else "negative",
                "patient_id": f"p{i // 2}",
                "lesion_id": f"l{i}",
                "role": "internal",
                "usage_status": "reviewed",
                "image_type": "synthetic",
                "audit_status": "readable",
                "image_hash": f"{i:064x}",
                "skin_tone": None,
                "skin_tone_source": None,
            }
            for i in range(80)
        ]
    )


@pytest.fixture
def references(catalogue: pl.DataFrame) -> tuple[pl.DataFrame, pl.DataFrame]:
    validation = catalogue.head(40).with_columns(pl.lit("validation").alias("split"))
    test = catalogue.tail(40).with_columns(pl.lit("test").alias("split"))
    return validation, test


@pytest.fixture
def predictions():
    def make(frame: pl.DataFrame, perfect: bool = True) -> pl.DataFrame:
        probability = np.array(
            [0.85 if x == "positive" else 0.15 for x in frame["standardized_label"]]
        )
        if not perfect:
            probability[::3] = 1 - probability[::3]
        return pl.DataFrame(
            {
                "image_id": frame["image_id"],
                "prob_negative": 1 - probability,
                "prob_positive": probability,
            }
        )

    return make


@pytest.fixture
def config() -> EvaluationConfig:
    return EvaluationConfig(
        model_version="SYNTHETIC-TEST",
        dataset_version="fixture-v1",
        endpoint="Synthetic fixture",
        classes=["negative", "positive"],
        positive_labels=["positive"],
        temperature_scaling=False,
        bootstrap_repeats=30,
        min_subgroup_size=2,
        synthetic=True,
    )


@pytest.fixture
def image(tmp_path: Path) -> Path:
    path = tmp_path / "sample.png"
    Image.fromarray(np.random.default_rng(42).integers(0, 256, (32, 32, 3), dtype=np.uint8)).save(
        path
    )
    return path
