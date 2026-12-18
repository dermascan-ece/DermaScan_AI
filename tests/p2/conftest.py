import json
import os
import uuid
from datetime import datetime
from pathlib import Path

import numpy as np
import polars as pl
import pytest
from PIL import Image

from dermascan.compat import UTC
from dermascan.evaluation import EvaluationConfig
from dermascan.freeze_protocol import CRITERIA, prepare_freeze
from dermascan.io import sha256, write_json
from dermascan.split import freeze_split
from dermascan.statistical_inputs import scientific_parameters


def pytest_sessionstart(session: pytest.Session) -> None:
    """Use a short, per-process temp root on Windows and avoid shared basetemp races."""
    root = Path.cwd() / ".pytest_runs"
    root.mkdir(exist_ok=True)
    unique = root / f"run-{os.getpid()}-{uuid.uuid4().hex[:8]}"
    unique.mkdir(parents=True, exist_ok=True)
    factory = getattr(session.config, "_tmp_path_factory", None)
    if factory is not None:
        factory._basetemp = unique  # type: ignore[attr-defined]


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
def config(request) -> EvaluationConfig:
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
        **getattr(request, "param", {}),
    )


@pytest.fixture
def image(tmp_path: Path) -> Path:
    path = tmp_path / "sample.png"
    Image.fromarray(np.random.default_rng(42).integers(0, 256, (32, 32, 3), dtype=np.uint8)).save(
        path
    )
    return path


@pytest.fixture
def protocol_fixture(catalogue, tmp_path, config, request):
    image_type = getattr(request, "param", "clinical")
    frame = catalogue.with_columns(
        pl.lit(image_type).alias("image_type"), pl.lit("fixture terms").alias("license")
    )
    candidate = tmp_path / "candidate"
    freeze_split(frame, candidate, candidate=True, synthetic=image_type == "synthetic")
    pairs = tmp_path / "pairs.json"
    write_json(pairs, [])
    upstream = tmp_path / "complete-synthetic-pairs.json"
    write_json(upstream, [])
    write_json(
        pairs.with_suffix(".sources.json"),
        {
            "candidate_manifest_sha256": sha256(candidate / "split_manifest.json"),
            "coverage_statement": "Complete synthetic fixture by construction; no medical claims",
            "sources": [{"path": upstream.name, "sha256": sha256(upstream), "pair_count": 0}],
        },
    )
    decisions = tmp_path / "decisions.json"
    write_json(decisions, {"protocol_version": "fixture-not-human", "records": []})
    bundle = tmp_path / "bundle"
    prepare_freeze(candidate, pairs, decisions, bundle)
    protocol = bundle / "protocol.json"
    content = json.loads(protocol.read_text())
    content["dataset_version"] = "fixture-v1"
    content["statistical_parameters"] = scientific_parameters(config.model_dump())
    content["mapping"] = {
        "classes": ["negative", "positive"],
        "labels": {"negative": "negative", "positive": "positive"},
        "positive_labels": ["positive"],
        "endpoint": "Synthetic fixture",
    }
    write_json(protocol, content)
    write_json(
        bundle / "P3.json",
        {
            "role": "P3",
            "reviewer": "SYNTHETIC Fixture P3",
            "reviewed_at": datetime.now(UTC).isoformat(),
            "protocol_sha256": sha256(protocol),
            **dict.fromkeys(CRITERIA, True),
            "notes": "Synthetic test only, never actual P3 approval",
        },
    )
    approvals = []
    for role, reviewer in [("P2-A", "SYNTHETIC Fixture A"), ("P2-B", "SYNTHETIC Fixture B")]:
        path = bundle / f"{role}.json"
        write_json(
            path,
            {
                "role": role,
                "reviewer": reviewer,
                "reviewed_at": datetime.now(UTC).isoformat(),
                "protocol_sha256": sha256(protocol),
                **dict.fromkeys(CRITERIA, True),
                "notes": "Synthetic test only, never actual human approval",
            },
        )
        approvals.append(path)
    return candidate, protocol, approvals, tmp_path / "frozen"
