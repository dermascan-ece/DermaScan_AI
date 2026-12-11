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
from dermascan.io import fingerprint, safe_path, sha256, write_json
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
    approved_mapping = source.get("approved_mapping")
    classes = (
        approved_mapping["classes"]
        if approved_mapping
        else sorted(train["original_label"].unique().to_list())
    )
    mapping = {
        label: classes.index(approved_mapping["labels"][label]) if approved_mapping else i
        for i, label in enumerate(sorted(train["original_label"].unique().to_list()))
    }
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
    # Calibration is hash-bound inside this package; never append an untracked
    # reference to an otherwise frozen split directory.
    counts = Counter(train["standardized_label"] if approved_mapping else train["original_label"])
    class_weights = {label: len(train) / (len(classes) * counts[label]) for label in classes}
    write_json(
        output / "class_mapping.json",
        {
            "version": "approved-protocol-mapping-v1"
            if approved_mapping
            else "source-label-identity-v1",
            "classes": classes,
            "class_to_index": mapping,
            "risk_mapping": {
                label: int(label in approved_mapping["positive_labels"]) for label in classes
            }
            if approved_mapping
            else None,
            "clinical_endpoint_approved": bool(approved_mapping),
            "scope": "Clinical mapping bound to the approved frozen protocol"
            if approved_mapping
            else "Original source codes preserved; clinical mapping requires P3 review",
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
    license_rows = (
        train.select([c for c in ["dataset", "license", "dataset_version"] if c in train.columns])
        .unique()
        .to_dicts()
    )
    write_json(
        output / "licenses.json",
        {
            "sources": license_rows,
            "commercial_use_not_presumed": True,
            "medical_images_not_in_package": True,
        },
    )
    (output / "README.txt").write_text(
        "P3 data manifests only. Candidate until protocol approved. Test labels stay with P2.\n"
        "Use PhotoDataset with the verified photograph root. No masks as photograph-only inputs.\n"
        "Source: https://doi.org/10.7910/DVN/DBW86T ; comply with its CC BY-NC 4.0 terms.\n"
        "For loading, prediction export, Colab/Kaggle and M0-M3: docs/p2/INTEGRATION_P3_V05.md\n"
        "Public IDs can be searched against public annotations; label separation is workflow discipline.\n",
        encoding="utf-8",
    )
    files = {p.name: sha256(p) for p in sorted(output.iterdir()) if p.is_file()}
    approved = bool(source.get("frozen") and source.get("approval") and approved_mapping)
    result = {
        "version": "0.6.0",
        "package_schema": "p3-1.1",
        "dataset_version": source.get("approved_dataset_version")
        or "candidate:" + sha256(split / "split_manifest.json"),
        "approval_summary": source.get("approval") if approved_mapping else None,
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
        "class_mapping_requires_P3_clinical_review": not bool(approved_mapping),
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
    if manifest.get("version") in {"0.5.0", "0.6.0"}:
        allowed |= {"licenses.json", "README.txt"}
    if set(manifest["files"]) != allowed:
        raise ValueError("Package must contain exactly the expected file manifest")
    if {p.name for p in directory.iterdir()} != allowed | {"package_manifest.json"}:
        raise ValueError("Unexpected package content could disclose private test labels")
    for name, digest in manifest["files"].items():
        if sha256(safe_path(directory, name)) != digest:
            raise ValueError("Data package file changed")
    test = pl.read_parquet(directory / "test_inputs.parquet")
    if not set(test.columns).issubset(FEATURE_COLUMNS):
        raise ValueError("Blind test contains a non-whitelisted field")
    if manifest.get("package_schema") == "p3-1.1":
        mapping = json.loads((directory / "class_mapping.json").read_text(encoding="utf-8"))
        approved = manifest["training_allowed"]
        if (
            approved != (manifest["status"] == "approved_split")
            or approved != mapping["clinical_endpoint_approved"]
            or approved == manifest["class_mapping_requires_P3_clinical_review"]
        ):
            raise ValueError("Package status and approved clinical mapping are inconsistent")
        if approved and (
            {r["role"] for r in manifest.get("approval_summary") or []} != {"P2-A", "P2-B", "P3"}
        ):
            raise ValueError("Approved package requires P2-A, P2-B and P3 attestations")
        tuning = pl.read_parquet(directory / "validation_tuning.parquet")
        calibration = pl.read_parquet(directory / "calibration.parquet")
        validation = pl.read_parquet(directory / "validation.parquet")
        if set(tuning["image_id"]) & set(calibration["image_id"]) or set(
            validation["image_id"]
        ) != set(tuning["image_id"]) | set(calibration["image_id"]):
            raise ValueError("Tuning/calibration partition membership is inconsistent")
        joined = pl.concat([tuning, calibration], how="diagonal_relaxed")
        joined_groups = identity_groups(joined)
        if (
            set(joined_groups[: len(tuning)]) & set(joined_groups[len(tuning) :])
            or len(calibration) != manifest["calibration_rows"]
            or len(tuning) != manifest["validation_tuning_rows"]
        ):
            raise ValueError("Calibration groups or counts differ from the package contract")
    return manifest


def verify_package_source(directory: Path, source: Path) -> dict[str, Any]:
    manifest = verify_package(directory)
    frozen = verify_split(source, require_frozen=True)
    if (
        not manifest["training_allowed"]
        or manifest["source_split_manifest_sha256"] != sha256(source / "split_manifest.json")
        or manifest["private_test_reference_sha256"] != sha256(source / "test.parquet")
        or manifest.get("dataset_version") != frozen.get("approved_dataset_version")
    ):
        raise ValueError("Package is not bound to the approved source release")
    for part in ["train", "validation", "test_inputs", "calibration", "validation_tuning"]:
        packaged = pl.read_parquet(directory / f"{part}.parquet")
        source_part = (
            "test"
            if part == "test_inputs"
            else "validation"
            if part in {"calibration", "validation_tuning"}
            else part
        )
        reference = pl.read_parquet(source / f"{source_part}.parquet")
        if part == "test_inputs":
            reference = reference.select([c for c in FEATURE_COLUMNS if c in reference.columns])
        if part in {"calibration", "validation_tuning"}:
            reference = reference.filter(pl.col("image_id").is_in(packaged["image_id"].to_list()))
            packaged = packaged.drop("validation_role")
        if set(reference.columns) != set(packaged.columns) or fingerprint(
            reference.sort("image_id").select(sorted(reference.columns)).to_dicts()
        ) != fingerprint(packaged.sort("image_id").select(sorted(packaged.columns)).to_dicts()):
            raise ValueError(
                f"Package reference {part} is not registered in the approved source data"
            )
    approved = frozen["approved_mapping"]
    mapping = json.loads((directory / "class_mapping.json").read_text(encoding="utf-8"))
    train = pl.read_parquet(source / "train.parquet")
    expected_mapping = {
        label: approved["classes"].index(approved["labels"][label])
        for label in sorted(train["original_label"].unique())
    }
    expected_risk = {
        label: int(label in approved["positive_labels"]) for label in approved["classes"]
    }
    if (
        mapping["classes"] != approved["classes"]
        or mapping["class_to_index"] != expected_mapping
        or mapping["risk_mapping"] != expected_risk
    ):
        raise ValueError("Package mapping is inconsistent with approved source")
    counts = dict(Counter(train["standardized_label"]))
    weights = json.loads((directory / "train_class_weights.json").read_text(encoding="utf-8"))
    expected_weights = {
        label: len(train) / (len(approved["classes"]) * counts[label])
        for label in approved["classes"]
    }
    if (
        weights["class_counts"] != counts
        or weights["class_weights"] != expected_weights
        or weights["computed_from"] != "train_only"
    ):
        raise ValueError("Package weights are inconsistent with approved training data")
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
