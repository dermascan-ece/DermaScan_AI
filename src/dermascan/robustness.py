"""Controlled technical perturbations; clinical validity needs P3 review."""

import io
from pathlib import Path

from PIL import Image, ImageEnhance, ImageFilter

from dermascan.io import sha256, write_json


def variants(
    image: Path, output: Path, dataset: str, protocol_reviewed: bool = False
) -> dict[str, str]:
    if dataset.lower() == "ddi":
        raise ValueError(
            "DDI transformations blocked pending written clarification of its agreement"
        )
    if not protocol_reviewed:
        raise ValueError(
            "Review the perturbation protocol and dataset terms before transforming images"
        )
    output.mkdir(parents=True, exist_ok=True)
    with Image.open(image) as source:
        rgb = source.convert("RGB")
        compressed = io.BytesIO()
        rgb.save(compressed, format="JPEG", quality=35)
        compressed.seek(0)
        transforms = {
            "blur": rgb.filter(ImageFilter.GaussianBlur(radius=1.5)),
            "dark": ImageEnhance.Brightness(rgb).enhance(0.65),
            "contrast": ImageEnhance.Contrast(rgb).enhance(0.7),
            "low_resolution": rgb.resize((max(1, rgb.width // 2), max(1, rgb.height // 2))).resize(
                rgb.size
            ),
            "jpeg": Image.open(compressed).convert("RGB"),
        }
        hashes = {}
        for name, transformed in transforms.items():
            path = output / f"{name}.png"
            transformed.save(path)
            hashes[name] = sha256(path)
    write_json(
        output / "perturbation_manifest.json",
        {
            "source_sha256": sha256(image),
            "dataset": dataset,
            "parameters": {
                "blur_radius": 1.5,
                "brightness": 0.65,
                "contrast": 0.7,
                "resolution_factor": 0.5,
                "jpeg_quality": 35,
            },
            "output_sha256": hashes,
            "protocol_reviewed": True,
            "limitation": "Technical perturbations do not establish clinical label preservation. Re-run P3 inference, then use paired compare on unchanged image IDs.",
        },
    )
    return hashes
