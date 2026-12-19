import json
import shutil
import zipfile

import polars as pl
import pytest
from pandera.errors import SchemaError

from dermascan.data import audit, identity_groups, near_duplicates, quality
from dermascan.ingestion import download, extract_zip, prepare, registry
from dermascan.io import fingerprint, read_table, safe_path, sha256, write_json
from dermascan.schema import validate_metadata
from dermascan.split import freeze_split, verify_split


def test_metadata_provenance(catalogue):
    assert validate_metadata(catalogue)["skin_tone"].null_count() == 80
    annotated = catalogue.with_columns(pl.lit("I-II").alias("skin_tone"))
    with pytest.raises(ValueError, match="skin_tone_source"):
        validate_metadata(annotated)
    with pytest.raises(SchemaError):
        validate_metadata(pl.concat([catalogue, catalogue.head(1)]))
    with pytest.raises(ValueError, match="empty"):
        validate_metadata(catalogue.head(0))


def test_hash_io_and_paths(image, tmp_path):
    assert len(sha256(image)) == 64
    assert fingerprint({"a": 1, "b": 2}) == fingerprint({"b": 2, "a": 1})
    with pytest.raises(ValueError):
        safe_path(tmp_path, "../escape")
    with pytest.raises(ValueError):
        safe_path(tmp_path, str(image.resolve()))
    for extension in ["csv", "json", "parquet"]:
        path = tmp_path / f"table.{extension}"
        frame = pl.DataFrame({"a": [1, 2]})
        getattr(frame, f"write_{extension}")(path)
        assert read_table(path).equals(frame)
    with pytest.raises(ValueError):
        read_table(tmp_path / "unknown.dat")
    with pytest.raises(ValueError):
        write_json(tmp_path / "nan.json", {"x": float("nan")})


def test_audit_corruption_missing_and_exact_duplicates(image, tmp_path, catalogue):
    shutil.copyfile(image, tmp_path / "copy.png")
    (tmp_path / "corrupt.png").write_bytes(b"not an image")
    metadata = catalogue.head(4).with_columns(
        pl.Series("image_path", [image.name, "copy.png", "corrupt.png", "missing.png"])
    )
    result = audit(metadata, tmp_path, tmp_path / "audit")
    summary = json.loads((tmp_path / "audit/audit.json").read_text())
    assert summary["readable_images"] == 2
    assert summary["status"] == {"readable": 2, "unreadable": 1, "missing": 1}
    assert summary["exact_duplicate_groups"] == [["ham:0", "ham:1"]]
    assert summary["annotation_conflicts"] == [["ham:0", "ham:1"]]
    assert result["image_hash"][0] == result["image_hash"][1]
    assert (tmp_path / "corrupt.png").exists()
    assert quality(image)["image_width"] == 32


def test_perceptual_candidates_not_identity_merges():
    rows = [
        {"image_id": "a", "perceptual_hash": "0000000000000000", "image_hash": "a"},
        {"image_id": "b", "perceptual_hash": "0000000000000001", "image_hash": "b"},
    ]
    assert near_duplicates(rows, 1)[0]["status"] == "review_required"
    assert near_duplicates(rows, 0) == []
    with pytest.raises(ValueError):
        near_duplicates(rows, 65)


def test_transitive_patient_lesion_and_duplicate_components(catalogue):
    rows = catalogue.head(6).to_dicts()
    rows[2]["lesion_id"] = rows[1]["lesion_id"]
    rows[4]["image_hash"] = rows[3]["image_hash"]
    groups = identity_groups(pl.DataFrame(rows))
    assert len(set(groups)) == 1


def test_split_freezes_reproduces_and_detects_tampering(catalogue, tmp_path):
    a, b = tmp_path / "v1", tmp_path / "v2"
    first = freeze_split(catalogue, a, synthetic=True)
    second = freeze_split(catalogue.reverse(), b, synthetic=True)
    assert first["files"] == second["files"]
    assert freeze_split(catalogue, a, synthetic=True) == first
    seen = {}
    for name in ["train", "validation", "test"]:
        frame = pl.read_parquet(a / f"{name}.parquet")
        for patient in frame["patient_id"]:
            assert patient not in seen or seen[patient] == name
            seen[patient] = name
    assert sum(first["counts"][x]["images"] for x in ["train", "validation", "test"]) == len(
        catalogue
    )
    with pytest.raises(ValueError, match="different inputs"):
        freeze_split(catalogue, a, seed=7, synthetic=True)
    with (a / "test.parquet").open("ab") as stream:
        stream.write(b"tamper")
    with pytest.raises(ValueError, match="modified"):
        verify_split(a)


@pytest.mark.parametrize(
    "change,match",
    [
        ({"audit_status": "unreadable"}, "readable"),
        ({"patient_id": None, "lesion_id": None}, "patient_id"),
    ],
)
def test_split_rejects_unsafe_catalogues(catalogue, tmp_path, change, match):
    bad = catalogue.with_columns([pl.lit(value).alias(key) for key, value in change.items()])
    with pytest.raises(ValueError, match=match):
        freeze_split(bad, tmp_path / "split", synthetic=True)


def test_external_overlap_rejected(catalogue, tmp_path):
    row = catalogue.head(1).with_columns(
        pl.lit("external:0").alias("image_id"),
        pl.lit("other").alias("dataset"),
        pl.lit("external").alias("role"),
    )
    with pytest.raises(ValueError, match="overlap"):
        freeze_split(pl.concat([catalogue, row]), tmp_path / "split", synthetic=True)
    row = row.with_columns(pl.lit("external-unique-hash").alias("image_hash"))
    result = freeze_split(pl.concat([catalogue, row]), tmp_path / "external-safe", synthetic=True)
    assert result["counts"]["external"]["images"] == 1


@pytest.mark.parametrize("v,t", [(0, 0.15), (0.8, 0.3), (-0.1, 0.2)])
def test_invalid_split_fractions(catalogue, tmp_path, v, t):
    with pytest.raises(ValueError):
        freeze_split(catalogue, tmp_path / "split", validation_fraction=v, test_fraction=t)


def test_ingestion_preserves_annotations_and_requires_review(image, tmp_path):
    metadata = tmp_path / "metadata.csv"
    metadata.write_text(f"image_id,dx,lesion_id,age\n{image.stem},mel,lesion-1,45\n")
    prepared = prepare("ham10000", metadata, tmp_path)
    assert prepared["original_label"][0] == "mel"
    assert prepared["risk_label"][0] is None
    assert prepared["skin_tone"][0] is None
    mapping = tmp_path / "mapping.yaml"
    mapping.write_text("labels: {}")
    with pytest.raises(ValueError, match="reviewed_by"):
        prepare("ham10000", metadata, tmp_path, mapping)
    mapping.write_text(
        "reviewed_by: test\nendpoint: melanoma-v-rest\nlabels:\n  mel:\n    standardized_label: melanoma\n    risk_label: 1\n"
    )
    assert prepare("ham10000", metadata, tmp_path, mapping)["risk_label"][0] == 1
    assert registry()["datasets"]["ddi"]["access"] == "individual_registration"


def test_safe_archive_extraction(tmp_path):
    archive = tmp_path / "test.zip"
    with zipfile.ZipFile(archive, "w") as stream:
        stream.writestr("../escape.txt", "bad")
    with pytest.raises(ValueError):
        extract_zip(archive, tmp_path / "expanded")
    with zipfile.ZipFile(archive, "w") as stream:
        stream.writestr("nested/valid.txt", "safe")
    extract_zip(archive, tmp_path / "expanded")
    assert (tmp_path / "expanded/nested/valid.txt").read_text() == "safe"
    with pytest.raises(ValueError, match="size"):
        extract_zip(archive, tmp_path / "limited", max_bytes=1)


def test_download_license_and_checksum_gates(tmp_path):
    with pytest.raises(ValueError, match="license"):
        download("https://example.com/data", tmp_path / "file", "0" * 64, license_reviewed=False)
    with pytest.raises(ValueError, match="HTTPS"):
        download("http://example.com/data", tmp_path / "file", "0" * 64, license_reviewed=True)
    with pytest.raises(ValueError, match="SHA-256"):
        download("https://example.com/data", tmp_path / "file", "invented", license_reviewed=True)
