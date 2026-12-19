"""Inspect two real DataLoader batches; never train, infer or load model weights."""

import argparse
from pathlib import Path

import numpy as np
import torch
from torch.utils.data import DataLoader

from dermascan.data_package import PhotoDataset
from dermascan.io import write_json


def transform(image):
    # Pedagogical tensor conversion only, not an approved model preprocessing.
    return torch.from_numpy(np.asarray(image).copy()).permute(2, 0, 1).float() / 255


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--package", type=Path, default=Path("data/packages/P3-v0.5.0-final"))
    args = parser.parse_args()
    batches = {}
    for part in ["train", "test_inputs"]:
        dataset = PhotoDataset(
            args.package,
            part,
            Path("data/raw/ham10000"),
            transform=transform,
            inspection_only=True,
        )
        batches[part] = next(iter(DataLoader(dataset, batch_size=2, shuffle=False, num_workers=0)))
    if "label" not in batches["train"] or "label" in batches["test_inputs"]:
        raise ValueError("Training labels or blinded-test columns violate the handoff contract")
    report = {
        "torch": torch.__version__,
        "device": "cpu",
        "mode": "inspection_only_no_training_no_model_inference",
        "train_batch_shape": list(batches["train"]["image"].shape),
        "train_has_labels": True,
        "blind_batch_shape": list(batches["test_inputs"]["image"].shape),
        "blind_has_labels": False,
        "preprocessing": "Example float32 CHW /255 only; P3 must choose and approve actual model preprocessing",
        "masks_loaded": False,
        "model_weights_loaded": False,
        "optimizer_steps": 0,
    }
    write_json(Path("reports/verification/pytorch-loader-v0.5.0.json"), report)
    print(report)


if __name__ == "__main__":
    main()
