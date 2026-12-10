"""Evidence-based adapters for the inspected raw.zip release; no guessed diagnoses."""

import csv
import json
from collections import Counter
from pathlib import Path

import polars as pl

from dermascan.io import sha256, write_json
from dermascan.schema import validate_metadata


def build_catalogue(
    manifest_path: Path,
    ham_catalogue: Path,
    output: Path,
    root: Path,
    pad_metadata: Path | None = None,
) -> pl.DataFrame:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    rows = []
    ham = {
        row["image_id"].split(":", 1)[1]: row for row in pl.read_parquet(ham_catalogue).to_dicts()
    }
    records = manifest["files"]
    labels = {}
    for record in records:
        name = record["member"]
        if name.endswith("_GroundTruth.csv") and "ISBI2016_ISIC_Part3_" in name:
            source_partition = "test" if "_Test_" in Path(name).name else "train"
            with Path(record["storage_path"]).open(newline="", encoding="utf-8-sig") as stream:
                for identifier, label in csv.reader(stream):
                    key = (source_partition, identifier)
                    if key in labels:
                        raise ValueError("Duplicate ISIC source label")
                    labels[key] = label
    pad = {}
    if pad_metadata:
        frame = pl.read_csv(pad_metadata, infer_schema=False, null_values=["", "UNK", "NA"])
        if frame["img_id"].n_unique() != len(frame):
            raise ValueError("PAD image IDs are not unique")
        pad = {row["img_id"]: row for row in frame.to_dicts()}
    counts: Counter[str] = Counter()
    auxiliary = []
    for record in records:
        name = record["member"]
        path = Path(name)
        storage = Path(record["storage_path"])
        if "__MACOSX" in path.parts or path.name.startswith("._"):
            with storage.open("rb") as stream:
                magic = stream.read(4)
            if magic not in {b"\x00\x05\x16\x07", b"\x00\x05\x16\x00"}:
                raise ValueError("Unexpected file in AppleDouble location; inspect manually")
            counts["appledouble"] += 1
            continue
        if path.suffix.lower() not in {".jpg", ".jpeg", ".png"}:
            counts["non_image_files"] += 1
            continue
        if path.name.endswith("_segmentation.png"):
            identifier = path.stem.removesuffix("_segmentation")
            auxiliary.append(
                {
                    **record,
                    "parent_image_id": f"ham10000:{identifier}",
                    "asset_type": "segmentation_mask",
                    "usage_status": "quarantine",
                }
            )
            counts["segmentation_masks"] += 1
            continue
        relative = storage.resolve().relative_to(root.resolve()).as_posix()
        if "/HAM10000_images_part_" in name:
            original = ham.get(path.stem)
            if not original or original["image_hash"] != record["sha256"]:
                raise ValueError("HAM member is not byte-identical to the official audited copy")
            row = {**original, "image_path": relative, "source_partition": None}
            counts["ham_photographs"] += 1
        elif "/ISBI2016_ISIC_Part3_" in name and path.suffix.lower() == ".jpg":
            partition = "test" if "/ISBI2016_ISIC_Part3_Test_Data/" in name else "train"
            isic_label = labels.get((partition, path.stem))
            if isic_label is None:
                raise ValueError("ISIC image has no matching source ground truth")
            row = {
                "image_id": f"isic2016:{path.stem}",
                "dataset": "isic2016",
                "source_dataset": "ISIC 2016 Part 3",
                "image_path": relative,
                "original_label": isic_label,
                "role": "external",
                "image_type": "dermoscopic",
                "source_partition": partition,
                "license": "CC0 1.0",
                "usage_status": "reviewed",
                "source_metadata_json": json.dumps(
                    {"source_label": isic_label, "source_partition": partition}
                ),
                "identity_limitations": "Patient and lesion IDs unavailable; image ID is not a patient ID",
            }
            counts["isic2016_photographs"] += 1
        elif "/pad-ufes-20/" in name:
            source = pad.get(path.name)
            row = {
                "image_id": f"pad_ufes_20:{path.name}",
                "dataset": "pad_ufes_20",
                "source_dataset": "PAD-UFES-20 v1, local images / mirrored metadata",
                "image_path": relative,
                "original_label": source["diagnostic"] if source else "unknown",
                "patient_id": source["patient_id"] if source else None,
                "lesion_id": source["lesion_id"] if source else None,
                "age": float(source["age"]) if source and source.get("age") else None,
                "sex": source.get("gender") if source else None,
                "anatomical_site": source.get("region") if source else None,
                "skin_tone": source.get("fitspatrick") if source else None,
                "skin_tone_source": "PAD-UFES-20:mirrored_original_annotation"
                if source and source.get("fitspatrick")
                else None,
                "role": "external",
                "image_type": "clinical",
                "license": "CC BY 4.0",
                "usage_status": "quarantine",
                "source_metadata_json": json.dumps(source, sort_keys=True),
                "metadata_provenance_status": "mirror_not_byte_verified_against_publisher",
            }
            counts["pad_photographs"] += 1
        else:
            raise ValueError(f"Unattributed image asset requires review: {name}")
        rows.append(
            {
                **row,
                "dataset_version": "local-v1",
                "archive_member": name,
                "archive_sha256": manifest["archive_sha256"],
                "archive_member_sha256": record["sha256"],
            }
        )
    if pad and set(pad) != {
        row["image_id"].split(":", 1)[1] for row in rows if row["dataset"] == "pad_ufes_20"
    }:
        raise ValueError("PAD metadata and local photographs have different image ID sets")
    frame = validate_metadata(pl.DataFrame(rows, infer_schema_length=None))
    output.mkdir(parents=True, exist_ok=True)
    frame.write_parquet(output / "photographs.parquet")
    pl.DataFrame(auxiliary).write_parquet(output / "auxiliary_masks.parquet")
    write_json(
        output / "inventory_summary.json",
        {
            "dataset_count": frame["dataset"].n_unique(),
            "counts": dict(counts),
            "photographs": len(frame),
            "auxiliary_assets_not_photographs": len(auxiliary),
            "archive_file_count": len(records),
            "pdf_files": sum(Path(r["member"]).suffix.lower() == ".pdf" for r in records),
            "pdf_statement": "Document presence is inventoried separately; no PDF content analysis is implied.",
            "pad_metadata_sha256": sha256(pad_metadata) if pad_metadata else None,
            "limitations": [
                "PAD metadata mirror is quarantined pending provenance review.",
                "ISIC original train/test labels are preserved; never repurposed as an independent patient split.",
                "Segmentation masks and AppleDouble files are not classification photographs.",
            ],
        },
    )
    return frame
