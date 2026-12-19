"""Model-independent batched probability export, without training or loading weights."""

from collections.abc import Callable
from pathlib import Path
from typing import Any

import numpy as np
import polars as pl
from PIL import Image, ImageOps

from dermascan.evaluation_guard import ExternalContext, same_frame
from dermascan.io import fingerprint, safe_path, sha256, write_json


def export_predictions(
    reference: pl.DataFrame,
    image_root: Path,
    predict_batch: Callable[[list[Image.Image]], np.ndarray],
    classes: list[str],
    output: Path,
    batch_size: int = 32,
    *,
    package: Path | None = None,
    partition: str | None = None,
    model_info: dict[str, Any] | None = None,
    weights: Path | None = None,
    external_context: ExternalContext | None = None,
) -> pl.DataFrame:
    """P3 supplies preprocessing/inference and an explicit probability class order.

    RGB images are detached from closed source files. No resize or normalization
    is guessed. Invalid or partial predictions never produce a final export.
    """
    if batch_size < 1 or len(classes) < 2 or len(set(classes)) != len(classes):
        raise ValueError("Positive batch size and unique class names are required")
    if reference["image_id"].null_count() or reference["image_id"].n_unique() != len(reference):
        raise ValueError("Reference image IDs must be unique and non-null")
    if output.exists():
        raise ValueError("Version prediction exports instead of overwriting")
    if "usage_status" in reference.columns and "quarantine" in reference["usage_status"]:
        raise ValueError("Quarantined observations cannot be used for prediction exports")
    binding = {
        "official_ready": False,
        "scope": "technical callback only; not eligible for official evaluation",
    }
    if external_context is not None:
        if (
            package is not None
            or partition is not None
            or model_info is None
            or weights is None
            or external_context.prediction.resolve() != output.resolve()
        ):
            raise ValueError(
                "External export requires its own context, model_info, weights and matching output"
            )
        _, external_reference = external_context.cohort()
        if not same_frame(reference, pl.read_parquet(external_reference)):
            raise ValueError("External export reference is not registered")
        binding = external_context.export_binding(model_info, weights)
    elif any(value is not None for value in [package, partition, model_info, weights]):
        if package is None or partition is None or model_info is None or weights is None:
            raise ValueError("Official export requires package, partition, model_info and weights")
        from dermascan.prediction_provenance import export_binding

        binding = export_binding(package, partition, classes, model_info, weights)
        expected = pl.read_parquet(package / f"{partition}.parquet")
        if set(reference.columns) != set(expected.columns) or fingerprint(
            reference.sort("image_id").to_dicts()
        ) != fingerprint(expected.sort("image_id").to_dicts()):
            raise ValueError("Export reference differs from the registered approved package file")
    probabilities = []
    for batch in reference.iter_slices(batch_size):
        images = []
        for row in batch.to_dicts():
            path = safe_path(image_root, row["image_path"])
            if not row.get("image_hash") or sha256(path) != row["image_hash"]:
                raise ValueError(
                    "Image SHA-256 differs from the registered reference before inference"
                )
            with Image.open(path) as source:
                detached = ImageOps.exif_transpose(source).convert("RGB").copy()
                detached.getexif().clear()
                detached.info.clear()
                images.append(detached)
        values = np.asarray(predict_batch(images), dtype=float)
        if values.shape != (len(batch), len(classes)):
            raise ValueError("Predictor returned an invalid batch shape")
        probabilities.append(values)
    if not probabilities:
        raise ValueError("Cannot export predictions for an empty reference")
    values = np.concatenate(probabilities)
    result = pl.DataFrame(
        {
            "image_id": reference["image_id"],
            **{f"prob_{name}": values[:, i] for i, name in enumerate(classes)},
        }
    )
    # P3 must be able to export a blinded test without access to its true labels.
    if not np.isfinite(values).all() or np.any(values < 0) or np.any(values > 1):
        raise ValueError("Probabilities must be finite values in [0,1]")
    if not np.allclose(values.sum(axis=1), 1, atol=1e-6, rtol=0):
        raise ValueError("Class probabilities must sum to one")
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = output.with_suffix(".partial.parquet")
    result.write_parquet(temporary)
    temporary.replace(output)
    write_json(
        output.with_suffix(".provenance.json"),
        {
            "classes": classes,
            "rows": len(result),
            "prediction_sha256": sha256(output),
            "preprocessing": "Explicitly supplied by P3 callback; no automatic medical mapping",
            "model_provenance_required": True,
            **binding,
        },
    )
    return result
