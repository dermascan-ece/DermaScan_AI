"""P3 supplies an explicitly selected trusted module:function callback; no weights loaded here."""

import argparse
import importlib
import json
import re
from pathlib import Path

import polars as pl

from dermascan.data_package import verify_package
from dermascan.p3_export import export_predictions


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--package", type=Path, required=True)
    parser.add_argument(
        "--partition", choices=["validation_tuning", "calibration", "test_inputs"], required=True
    )
    parser.add_argument("--image-root", type=Path, required=True)
    parser.add_argument(
        "--adapter",
        required=True,
        help="Trusted Python module:function returning [N,C] probabilities",
    )
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--model-info", type=Path, required=True)
    parser.add_argument("--weights", type=Path, required=True)
    args = parser.parse_args()
    manifest = verify_package(args.package)
    if not manifest["training_allowed"]:
        raise ValueError("Official probability export requires an approved package")
    if not re.fullmatch(r"[A-Za-z_]\w*(\.[A-Za-z_]\w*)*:[A-Za-z_]\w*", args.adapter):
        raise ValueError("Adapter must be a Python module:function identifier")
    module, function = args.adapter.split(":")
    callback = getattr(importlib.import_module(module), function)
    classes = json.loads((args.package / "class_mapping.json").read_text())["classes"]
    frame = pl.read_parquet(args.package / f"{args.partition}.parquet")
    info = json.loads(args.model_info.read_text(encoding="utf-8"))
    export_predictions(
        frame,
        args.image_root,
        callback,
        classes,
        args.output,
        package=args.package,
        partition=args.partition,
        model_info=info,
        weights=args.weights,
    )
    print(f"Validated export: {args.output}")


if __name__ == "__main__":
    main()
