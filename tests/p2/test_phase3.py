import json
import zipfile

import numpy as np
import polars as pl
import pytest
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    balanced_accuracy_score,
    brier_score_loss,
    f1_score,
    log_loss,
    matthews_corrcoef,
    roc_auc_score,
)
from typer.testing import CliRunner

from dermascan.cli import app
from dermascan.data import identity_groups
from dermascan.drive_catalogue import build_catalogue
from dermascan.io import sha256
from dermascan.local_import import import_local
from dermascan.metrics import binary_metrics, calibration_metrics
from dermascan.p3_export import export_predictions
from dermascan.pair_review import conservative_constraints, review_html
from dermascan.phase3 import audit_masks
from dermascan.split import freeze_split, verify_split


def test_pad_reused_lesion_numbers_do_not_merge_different_patients(catalogue):
    frame = catalogue.head(2).with_columns(
        pl.lit("pad_ufes_20").alias("dataset"),
        pl.Series("patient_id", ["PAT_1", "PAT_2"]),
        pl.lit("same_raw_number").alias("lesion_id"),
    )
    assert len(set(identity_groups(frame))) == 2
    assert len(set(identity_groups(frame.with_columns(pl.lit(None).alias("patient_id"))))) == 2


def test_gps_tag_quarantines_without_reading_or_exporting_coordinates(
    catalogue, image, tmp_path, monkeypatch
):
    from PIL import Image

    from dermascan.privacy import inspect_privacy

    monkeypatch.setattr(
        Image.Image, "getexif", lambda self: {34853: "synthetic secret coordinates"}
    )
    frame = catalogue.head(1).with_columns(pl.lit(image.name).alias("image_path"))
    result, summary = inspect_privacy(frame, image.parent, tmp_path / "privacy.json")
    assert result["usage_status"][0] == "quarantine"
    assert summary["gps_tag_files"] == 1
    assert summary["coordinates_read_or_exported"] is False
    assert "synthetic secret coordinates" not in (tmp_path / "privacy.json").read_text()


def test_local_phase_end_to_end_on_small_archive(catalogue, tmp_path):
    from PIL import Image

    from dermascan.data import audit
    from dermascan.phase3 import run_local_phase

    root = tmp_path / "project"
    images = root / "data/raw/ham10000"
    images.mkdir(parents=True)
    frame = catalogue.with_columns(
        pl.Series("image_path", [f"{i}.jpg" for i in range(len(catalogue))])
    )
    rng = np.random.default_rng(42)
    for i in range(len(frame)):
        Image.fromarray(rng.integers(0, 256, (32, 32, 3), dtype=np.uint8)).save(images / f"{i}.jpg")
    ham = root / "reports/real/ham10000-v4/audit"
    audited = audit(frame, images, ham, synthetic=True)
    freeze_split(audited, root / "data/splits/ham10000-v4-candidate", candidate=True)
    mask = tmp_path / "mask.png"
    Image.fromarray(np.array([[0, 255]], dtype=np.uint8)).save(mask)
    pad_image = tmp_path / "pad.png"
    Image.new("RGB", (32, 32), "red").save(pad_image)
    pad = tmp_path / "pad.csv"
    pad.write_text(
        "patient_id,lesion_id,age,gender,region,fitspatrick,diagnostic,img_id\nPAT_1,1,50,FEMALE,ARM,3,ACK,PAT_1_1_1.png\n"
    )
    archive_path = tmp_path / "tiny.zip"
    with zipfile.ZipFile(archive_path, "w") as archive:
        archive.write(images / "0.jpg", "raw/HAM10000/HAM10000_images_part_1/0.jpg")
        archive.write(mask, "raw/HAM10000/0_segmentation.png")
        archive.write(pad_image, "raw/pad-ufes-20/imgs_part_1/PAT_1_1_1.png")
        archive.write(
            images / "1.jpg",
            "raw/ISIC2016_Task3_Test_Images/ISBI2016_ISIC_Part3_Training_Data/ISIC_1.jpg",
        )
        archive.writestr(
            "raw/ISIC2016_Task3_Test_Images/ISBI2016_ISIC_Part3_Training_GroundTruth.csv",
            "ISIC_1,benign\n",
        )
        archive.writestr(
            "raw/ISIC2016_Task3_Test_Images/__MACOSX/._fake.jpg", b"\x00\x05\x16\x07metadata"
        )
    summary = run_local_phase(archive_path, root, pad, synthetic=True)
    assert summary["synthetic"] is True
    assert summary["dataset_count"] == 3 and summary["photographs"] == 3
    assert summary["quarantined_photographs"] == 1
    result = json.loads((root / "reports/real/unified-v0.3.0/pipeline_manifest.json").read_text())
    assert result["split_frozen"] is False
    assert result["reused_files"] == 1
    assert result["official_model_metrics"] is None
    assert (root / "data/unified/v0.3.0/external_test_manifest.parquet").exists()


def test_local_import_streams_reuses_resumes_and_preserves_original(tmp_path):
    raw = tmp_path / "input.zip"
    reusable = tmp_path / "original.bin"
    reusable.write_bytes(b"original image bytes")
    with zipfile.ZipFile(raw, "w") as archive:
        archive.writestr("folder/image.bin", reusable.read_bytes())
        archive.writestr("new.bin", b"new bytes")
    digest = sha256(raw)
    out = tmp_path / "imported"
    reuse = {"image.bin": reusable}
    first = import_local(raw, out, digest, reuse)
    assert first["reused_files"] == 1
    assert not (out / "folder/image.bin").exists()
    assert (out / "new.bin").read_bytes() == b"new bytes"
    second = import_local(raw, out, digest, reuse)
    assert second["resumed_files"] == 2
    assert sha256(raw) == digest
    (out / "new.bin").write_bytes(b"tampered")
    with pytest.raises(ValueError, match="changed"):
        import_local(raw, out, digest, reuse)
    with pytest.raises(ValueError, match="SHA-256"):
        import_local(raw, tmp_path / "wrong", "0" * 64)


def test_import_interruption_between_rename_and_journal_can_resume(tmp_path):
    raw = tmp_path / "input.zip"
    with zipfile.ZipFile(raw, "w") as archive:
        archive.writestr("one.txt", b"content")
    out = tmp_path / "out"
    import_local(raw, out)
    (out / ".p2-import/completed.jsonl").write_text("")
    assert import_local(raw, out)["file_count"] == 1
    with (out / ".p2-import/completed.jsonl").open("a") as log:
        log.write('{"interrupted":')
    assert import_local(raw, out)["resumed_files"] == 1
    (out / ".p2-import/completed.jsonl").write_text("")
    (out / "one.txt").write_text("unrelated")
    with pytest.raises(ValueError, match="no overwrite"):
        import_local(raw, out)


@pytest.mark.parametrize("name", ["../escape", ".P2-Import/source.json", "dir/CON.txt"])
def test_local_import_rejects_malicious_members(tmp_path, name):
    raw = tmp_path / "input.zip"
    with zipfile.ZipFile(raw, "w") as archive:
        archive.writestr(name, "invalid")
    with pytest.raises(ValueError):
        import_local(raw, tmp_path / "out")


def test_import_insufficient_space_and_existing_directory(monkeypatch, tmp_path):
    raw = tmp_path / "input.zip"
    with zipfile.ZipFile(raw, "w") as archive:
        archive.writestr("one.txt", "data")

    class Disk:
        free = 1

    monkeypatch.setattr("dermascan.local_import.shutil.disk_usage", lambda _: Disk())
    with pytest.raises(ValueError, match="space"):
        import_local(raw, tmp_path / "out")
    out = tmp_path / "other"
    out.mkdir()
    (out / "existing").write_text("data")
    with pytest.raises(ValueError, match="new import"):
        import_local(raw, out)


def test_conservative_constraints_are_transitive_and_not_confirmed_duplicates(catalogue, tmp_path):
    pairs = [
        {"left": a, "right": b, "distances": {"perceptual_hash": 2}}
        for a, b in [("ham:0", "ham:10"), ("ham:10", "ham:20")]
    ]
    constrained = conservative_constraints(catalogue, pairs)
    groups = dict(zip(constrained["image_id"], identity_groups(constrained), strict=True))
    assert groups["ham:0"] == groups["ham:20"]
    assert "duplicate_group" not in constrained.columns
    split = tmp_path / "split"
    freeze_split(constrained, split, candidate=True)
    with pytest.raises(ValueError, match="not approved"):
        verify_split(split, require_frozen=True)


def test_review_html_contains_real_thumbnails_but_no_approved_decisions(catalogue, image, tmp_path):
    frame = catalogue.with_columns(
        pl.lit(image.name).alias("image_path"), pl.lit("fixture license").alias("license")
    )
    split = tmp_path / "split"
    freeze_split(frame, split, candidate=True)
    left = pl.read_parquet(split / "train.parquet")["image_id"][0]
    right = pl.read_parquet(split / "test.parquet")["image_id"][0]
    source = tmp_path / "catalogue.parquet"
    frame.write_parquet(source)
    pairs = tmp_path / "pairs.json"
    pairs.write_text(
        json.dumps(
            [
                {
                    "left": left,
                    "right": right,
                    "status": "review_required",
                    "priority": "both_hashes",
                    "distances": {"perceptual_hash": 2, "difference_hash": 3},
                }
            ]
        )
    )
    result = review_html(source, pairs, split, image.parent, tmp_path / "review")
    assert result["displayed_pairs"] == 1 and result["decisions_automatically_approved"] == 0
    text = (tmp_path / "review/review.html").read_text(encoding="utf-8")
    assert "data:image/jpeg;base64," in text and "human_proposals_not_split_approval" in text


def test_batched_p3_export_aligns_ids_and_rejects_invalid_probabilities(catalogue, image, tmp_path):
    frame = catalogue.head(5).with_columns(
        pl.lit(image.name).alias("image_path"), pl.lit(sha256(image)).alias("image_hash")
    )
    batch_sizes = []

    def predictor(images):
        batch_sizes.append(len(images))
        return np.tile([0.6, 0.4], (len(images), 1))

    out = tmp_path / "predictions.parquet"
    result = export_predictions(
        frame, image.parent, predictor, ["negative", "positive"], out, batch_size=2
    )
    assert batch_sizes == [2, 2, 1] and result["image_id"].to_list() == frame["image_id"].to_list()
    with pytest.raises(ValueError, match="overwriting"):
        export_predictions(frame, image.parent, predictor, ["negative", "positive"], out)
    with pytest.raises(ValueError, match="sum to one"):
        export_predictions(
            frame,
            image.parent,
            lambda images: np.ones((len(images), 2)),
            ["negative", "positive"],
            tmp_path / "bad.parquet",
        )
    assert not (tmp_path / "bad.parquet").exists()


@pytest.mark.parametrize("seed", [0, 23, 42])
def test_metrics_agree_with_sklearn_on_imbalanced_tied_scores(seed):
    rng = np.random.default_rng(seed)
    y = np.r_[np.zeros(181, dtype=int), np.ones(19, dtype=int)]
    p = np.round(rng.uniform(0.01, 0.99, len(y)), 1)
    predicted = p >= 0.5
    result = binary_metrics(y, p, 0.5)
    for key, value in {
        "accuracy": accuracy_score(y, predicted),
        "balanced_accuracy": balanced_accuracy_score(y, predicted),
        "f1": f1_score(y, predicted),
        "mcc": matthews_corrcoef(y, predicted),
        "auroc": roc_auc_score(y, p),
        "auprc": average_precision_score(y, p),
        "brier": brier_score_loss(y, p),
    }.items():
        assert result[key] == pytest.approx(value)
    assert calibration_metrics(y, np.column_stack([1 - p, p]))["nll"] == pytest.approx(
        log_loss(y, np.column_stack([1 - p, p]))
    )


def test_archive_adapter_preserves_training_labels_despite_test_parent_directory(tmp_path):
    root = tmp_path / "raw"
    root.mkdir()
    source = root / "isic.csv"
    source.write_text("ISIC_0000000,benign\n")
    image = root / "isic.jpg"
    image.write_bytes(b"fixture image")
    masks = root / "mask.png"
    from PIL import Image

    Image.fromarray(np.array([[0, 255]], dtype=np.uint8)).save(masks)
    ham = pl.DataFrame({"image_id": ["ham10000:ISIC_0000001"], "image_hash": ["0" * 64]})
    ham.write_parquet(root / "ham.parquet")
    entries = [
        {
            "member": "raw/ISIC2016_Task3_Test_Images/ISBI2016_ISIC_Part3_Training_GroundTruth.csv",
            "storage_path": str(source),
            "sha256": sha256(source),
        },
        {
            "member": "raw/ISIC2016_Task3_Test_Images/ISBI2016_ISIC_Part3_Training_Data/ISIC_0000000.jpg",
            "storage_path": str(image),
            "sha256": sha256(image),
        },
        {
            "member": "raw/HAM10000/ISIC_0000001_segmentation.png",
            "storage_path": str(masks),
            "sha256": sha256(masks),
        },
    ]
    manifest = root / "manifest.json"
    manifest.write_text(json.dumps({"files": entries, "archive_sha256": "fixture"}))
    f = build_catalogue(manifest, root / "ham.parquet", root / "output", root)
    assert (
        len(f) == 1 and f["source_partition"][0] == "train" and f["original_label"][0] == "benign"
    )
    report = audit_masks(root / "output/auxiliary_masks.parquet", root / "mask-report.json")
    assert report["counts"]["binary_0_255"] == 1
    assert audit_masks(root / "output/auxiliary_masks.parquet", root / "mask-report.json") == report


def test_import_cli_and_dvc_absent_from_main_environment(tmp_path):
    import importlib.util

    assert importlib.util.find_spec("dvc") is None
    assert importlib.util.find_spec("diskcache") is None
    raw = tmp_path / "source.zip"
    with zipfile.ZipFile(raw, "w") as archive:
        archive.writestr("file.txt", "data")
    result = CliRunner().invoke(
        app, ["data", "import-local", "--archive", str(raw), "--output", str(tmp_path / "out")]
    )
    assert result.exit_code == 0, result.exception
