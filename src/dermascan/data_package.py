"""P3 handoff with blind test features, train-only weights and a map-style dataset."""

import json
from collections import Counter
from pathlib import Path
from typing import Any

import numpy as np
import polars as pl
from PIL import Image, ImageOps
from sklearn.model_selection import GroupShuffleSplit

from dermascan.data import identity_groups
from dermascan.io import safe_path, sha256, write_json
from dermascan.split import verify_split

FEATURE_COLUMNS = [
    "image_id",
    "dataset",
    "image_path",
    "image_hash",
    "image_type",
    "split",
    "group_id",
]


def build_package(split: Path, output: Path) -> dict[str, Any]:
    source = verify_split(split)
    if output.exists():
        raise ValueError("Data packages are immutable; use a new version directory")
    output.mkdir(parents=True)
    train = pl.read_parquet(split / "train.parquet")
    validation = pl.read_parquet(split / "validation.parquet")
    test = pl.read_parquet(split / "test.parquet")
    classes = sorted(train["original_label"].unique().to_list())
    mapping = {label: i for i, label in enumerate(classes)}
    train.write_parquet(output / "train.parquet")
    validation.write_parquet(output / "validation.parquet")
    test.select([c for c in FEATURE_COLUMNS if c in test.columns]).write_parquet(
        output / "test_inputs.parquet"
    )
    groups = np.array(identity_groups(validation))
    if len(set(groups)) < 2:
        raise ValueError("Validation needs independent components for a calibration reserve")
    tuning, calibration = next(
        GroupShuffleSplit(n_splits=1, test_size=0.5, random_state=43).split(groups, groups=groups)
    )
    validation[tuning.tolist()].with_columns(
        pl.lit("tuning").alias("validation_role")
    ).write_parquet(output / "validation_tuning.parquet")
    calibration_frame = validation[calibration.tolist()].with_columns(
        pl.lit("calibration_and_thresholds").alias("validation_role")
    )
    calibration_frame.write_parquet(output / "calibration.parquet")
    # P2-only calibration reference, next to its approved source split manifest.
    calibration_frame.write_parquet(split / "calibration.parquet")
    counts = Counter(train["original_label"])
    class_weights = {label: len(train) / (len(classes) * counts[label]) for label in classes}
    write_json(
        output / "class_mapping.json",
        {
            "version": "source-label-identity-v1",
            "classes": classes,
            "class_to_index": mapping,
            "risk_mapping": None,
            "clinical_endpoint_approved": False,
            "scope": "Original source codes preserved; clinical mapping requires P3 review",
        },
    )
    write_json(
        output / "train_class_weights.json",
        {
            "class_counts": dict(counts),
            "class_weights": class_weights,
            "definition": "n_train / (n_classes * n_train_class)",
            "computed_from": "train_only",
            "do_not_automatically_combine_with_weighted_sampling": True,
        },
    )
    files = {p.name: sha256(p) for p in sorted(output.iterdir()) if p.is_file()}
    approved = bool(source.get("frozen") and source.get("approval"))
    result = {
        "version": "0.4.0",
        "status": "approved_split" if approved else "candidate_not_for_training",
        "training_allowed": approved,
        "source_split_manifest_sha256": sha256(split / "split_manifest.json"),
        "files": files,
        "test_labels_in_package": False,
        "test_reference_retained_by_P2": True,
        "private_test_reference_sha256": sha256(split / "test.parquet"),
        "test_rows": len(test),
        "calibration_rows": len(calibration),
        "validation_tuning_rows": len(tuning),
        "calibration_and_tuning_group_overlap": bool(
            set(groups[tuning]) & set(groups[calibration])
        ),
        "calibration_missing_source_classes": sorted(
            set(classes) - set(calibration_frame["original_label"])
        ),
        "class_mapping_requires_P3_clinical_review": True,
        "limitations": [
            "Public source image IDs can be searched externally; withholding columns is workflow discipline, not cryptographic label secrecy.",
            "Masks are never inputs to the photograph-only loader or test package.",
            "Regenerate this package after team approval; current candidate remains blocked for training.",
        ],
    }
    write_json(output / "package_manifest.json", result)
    return result


def verify_package(directory: Path) -> dict[str, Any]:
    manifest = json.loads((directory / "package_manifest.json").read_text(encoding="utf-8"))
    allowed = {
        "train.parquet",
        "validation.parquet",
        "validation_tuning.parquet",
        "calibration.parquet",
        "test_inputs.parquet",
        "class_mapping.json",
        "train_class_weights.json",
    }
    if set(manifest["files"]) != allowed:
        raise ValueError("Package must contain exactly the expected file manifest")
    for name, digest in manifest["files"].items():
        if sha256(safe_path(directory, name)) != digest:
            raise ValueError("Data package file changed")
    test = pl.read_parquet(directory / "test_inputs.parquet")
    if not set(test.columns).issubset(FEATURE_COLUMNS):
        raise ValueError("Blind test contains a non-whitelisted field")
    return manifest


class PhotoDataset:
    """PyTorch-compatible map-style object; torch is not a dependency of P2.

    DataLoader accepts __len__/__getitem__ without inheritance. Default images
    are RGB HWC uint8 arrays; P3 supplies explicit resize/CHW/normalization.
    """

    def __init__(
        self,
        directory: Path,
        split_name: str,
        image_root: Path,
        transform=None,
        *,
        inspection_only: bool = False,
    ):
        manifest = verify_package(directory)
        if not manifest["training_allowed"] and not inspection_only:
            raise ValueError(
                "Candidate protocol is not approved; training/evaluation loader is blocked"
            )
        if split_name not in {
            "train",
            "validation",
            "validation_tuning",
            "calibration",
            "test_inputs",
        }:
            raise ValueError("Unknown package split")
        self.rows = pl.read_parquet(directory / f"{split_name}.parquet").to_dicts()
        self.mapping = json.loads((directory / "class_mapping.json").read_text())["class_to_index"]
        self.root, self.transform = image_root, transform
        self.blind = split_name == "test_inputs"

    def __len__(self):
        return len(self.rows)

    def __getitem__(self, index):
        row = self.rows[index]
        path = safe_path(self.root, row["image_path"])
        if sha256(path) != row["image_hash"]:
            raise ValueError("Image bytes differ from package manifest")
        with Image.open(path) as source:
            image = ImageOps.exif_transpose(source).convert("RGB").copy()
            image.getexif().clear()
            image.info.clear()
        result = {
            "image_id": row["image_id"],
            "image": self.transform(image) if self.transform else np.asarray(image).copy(),
        }
        if not self.blind:
            result["label"] = self.mapping[row["original_label"]]
        return result
