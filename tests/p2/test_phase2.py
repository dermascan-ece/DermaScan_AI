import hashlib
import json
import stat
import zipfile

import httpx
import numpy as np
import polars as pl
import pytest

from dermascan.acquisition import acquire_public, import_drive, public_plan
from dermascan.benchmark import benchmark, sql_summary
from dermascan.catalogue import apply_decisions, unify
from dermascan.data import audit, identity_groups, near_duplicates
from dermascan.evaluation import aggregate_export, evaluate, fit_artifact
from dermascan.ingestion import download, prepare
from dermascan.inventory import archive_members, inventory, safe_extract
from dermascan.io import sha256, write_json
from dermascan.metrics import group_bootstrap, subgroup_gap_intervals
from dermascan.schema import validate_metadata
from dermascan.split import approve_split, freeze_split, verify_split


@pytest.mark.parametrize(
    "names",
    [
        ["../escape"],
        ["C:/escape"],
        ["dir/CON.txt"],
        ["a."],
        ["A.txt", "a.txt"],
        ["file", "file/child"],
    ],
)
def test_archive_rejects_all_names_before_writing(tmp_path, names):
    archive = tmp_path / "unsafe.zip"
    with zipfile.ZipFile(archive, "w") as stream:
        for name in names:
            stream.writestr(name, "unsafe")
    destination = tmp_path / "out"
    with pytest.raises(ValueError):
        safe_extract(archive, destination)
    assert not destination.exists()


def test_archive_symlink_crc_and_original_preservation(tmp_path):
    archive = tmp_path / "symlink.zip"
    info = zipfile.ZipInfo("link")
    info.create_system = 3
    info.external_attr = (stat.S_IFLNK | 0o777) << 16
    with zipfile.ZipFile(archive, "w") as stream:
        stream.writestr(info, "../escape")
    with pytest.raises(ValueError, match="link"):
        archive_members(archive)
    archive = tmp_path / "valid.zip"
    with zipfile.ZipFile(archive, "w") as stream:
        stream.writestr("nested/file.txt", "safe")
    safe_extract(archive, tmp_path / "out")
    safe_extract(archive, tmp_path / "out")
    (tmp_path / "out/nested/file.txt").write_text("changed")
    with pytest.raises(ValueError, match="changed"):
        safe_extract(archive, tmp_path / "out")
    raw = bytearray(archive.read_bytes())
    with zipfile.ZipFile(archive) as stream:
        member = stream.infolist()[0]
        offset = member.header_offset + 30 + len(member.filename.encode())
    raw[offset] ^= 1
    corrupt = tmp_path / "corrupt.zip"
    corrupt.write_bytes(raw)
    with pytest.raises(zipfile.BadZipFile):
        safe_extract(corrupt, tmp_path / "bad-out")
    assert not (tmp_path / "bad-out/nested/file.txt").exists()


def test_inventory_does_not_infer_dataset_from_filename(tmp_path):
    archive = tmp_path / "unknown.zip"
    with zipfile.ZipFile(archive, "w") as stream:
        stream.writestr("HAM10000/ISIC_00001.jpg", b"not an image")
        stream.writestr("metadata.csv", "image_id,label\nx,unknown\ny,unknown\n")
        stream.writestr("README.md", "Source unverified")
        stream.writestr("notes.json", '{"license": "unknown"}')
    result = inventory(archive, tmp_path / "inventory", verify_crc=True)
    assert result["image_count"] == 1
    assert result["file_count"] == 4
    assert result["documents"][0]["data_rows"] == 2
    assert result["status"].startswith("logical_quarantine")
    assert result["crc_verified"] is True


def test_inventory_reads_xlsx_and_pdf(tmp_path):
    pytest.importorskip("openpyxl")
    pytest.importorskip("pypdf")
    from openpyxl import Workbook
    from pypdf import PdfWriter

    book = Workbook()
    book.active.append(["image_id", "label"])
    book.active.append(["x", "unknown"])
    book.save(tmp_path / "metadata.xlsx")
    writer = PdfWriter()
    writer.add_blank_page(100, 100)
    with (tmp_path / "reference.pdf").open("wb") as stream:
        writer.write(stream)
    result = inventory(tmp_path, tmp_path / "inventory")
    assert any(item.get("pages") == 1 for item in result["documents"])
    assert any(item.get("sheets", [{}])[0].get("rows") == 2 for item in result["documents"])


def test_drive_local_import_checks_provider_digest(tmp_path):
    source = tmp_path / "downloaded.zip"
    source.write_bytes(b"authorized fixture")
    target = tmp_path / "original/raw.zip"
    expected = sha256(source)
    import_drive(target, source, expected, source.stat().st_size)
    assert sha256(target) == expected
    assert json.loads(target.with_suffix(".provenance.json").read_text())["status"].endswith(
        "quarantine"
    )
    with pytest.raises(ValueError, match="SHA-256"):
        import_drive(tmp_path / "wrong.zip", source, "0" * 64, source.stat().st_size)
    assert source.read_bytes() == b"authorized fixture"


def test_public_acquisition_dry_run_does_not_write(monkeypatch, tmp_path):
    monkeypatch.setattr(
        "dermascan.acquisition.public_plan",
        lambda _: {"dataset": "fixture", "evidence": {}, "files": []},
    )
    result = acquire_public("fixture", tmp_path / "acquisition", dry_run=True)
    assert result["dataset"] == "fixture"
    assert not (tmp_path / "acquisition").exists()


def test_official_plans_do_not_accept_changed_license(monkeypatch):
    original = httpx.Client
    transport = httpx.MockTransport(
        lambda request: httpx.Response(
            200,
            json={
                "data": {
                    "latestVersion": {
                        "versionNumber": 4,
                        "versionMinorNumber": 0,
                        "termsOfUse": "different license",
                        "files": [],
                    }
                }
            },
        )
    )
    monkeypatch.setattr(
        "dermascan.acquisition.httpx.Client",
        lambda **kwargs: original(transport=transport, **kwargs),
    )
    with pytest.raises(ValueError, match="license"):
        public_plan("ham10000")


def test_md5_source_digest_and_local_sha256(monkeypatch, tmp_path):
    content = b"publisher MD5 fixture"
    original = httpx.Client
    monkeypatch.setattr(
        "dermascan.ingestion.httpx.Client",
        lambda **kwargs: original(
            transport=httpx.MockTransport(lambda request: httpx.Response(200, content=content)),
            **kwargs,
        ),
    )
    path = download(
        "https://example.com/data",
        tmp_path / "file",
        hashlib.md5(content, usedforsecurity=False).hexdigest(),
        license_reviewed=True,
        checksum_algorithm="md5",
        expected_size=len(content),
    )
    provenance = json.loads(path.with_suffix(".provenance.json").read_text())
    assert provenance["sha256"] == hashlib.sha256(content).hexdigest()
    assert provenance["source_checksum"]["algorithm"] == "md5"


def test_audit_content_cache_and_stale_corruption(image, tmp_path, catalogue):
    frame = catalogue.head(1).with_columns(pl.lit(image.name).alias("image_path"))
    output = tmp_path / "audit"
    audit(frame, tmp_path, output)
    audit(frame, tmp_path, output)
    summary = json.loads((output / "audit.json").read_text())
    assert summary["performance"]["cache_hits"] == 1
    image.write_bytes(b"corrupt now")
    result = audit(frame, tmp_path, output)
    assert result["audit_status"][0] == "unreadable"
    assert "image_hash" not in result.columns or result["image_hash"][0] is None
    assert json.loads((output / "audit.json").read_text())["exact_duplicate_groups"] == []


def test_augmentation_is_grouped_with_original(catalogue):
    frame = catalogue.head(3).with_columns(
        pl.Series("patient_id", ["a", "b", "c"]),
        pl.Series("augmentation_parent_id", [None, "ham:0", "ham:0"]),
    )
    assert len(set(identity_groups(frame))) == 1


def test_quarantine_and_blank_id_prevent_splitting(catalogue, tmp_path):
    quarantined = catalogue.with_columns(pl.lit("quarantine").alias("usage_status"))
    with pytest.raises(ValueError, match="Quarantined"):
        freeze_split(quarantined, tmp_path / "split", synthetic=True)
    empty_ids = catalogue.with_columns(
        pl.lit("  ").alias("patient_id"), pl.lit("").alias("lesion_id")
    )
    with pytest.raises(ValueError, match="patient_id"):
        freeze_split(empty_ids, tmp_path / "split", synthetic=True)
    assert validate_metadata(catalogue.drop("usage_status"))["usage_status"].unique().to_list() == [
        "quarantine"
    ]


def test_candidate_requires_two_named_reviewers(catalogue, tmp_path):
    directory = tmp_path / "candidate"
    freeze_split(catalogue, directory, candidate=True, synthetic=True)
    with pytest.raises(ValueError, match="not approved"):
        verify_split(directory, require_frozen=True)
    review = tmp_path / "review.json"
    write_json(review, {"reviewers": ["a"]})
    with pytest.raises(ValueError, match="Two distinct"):
        approve_split(directory, review)
    write_json(
        review,
        {
            "reviewers": ["synthetic-a", "synthetic-b"],
            "grouping_reviewed": True,
            "duplicates_reviewed": True,
            "licenses_reviewed": True,
            "external_independence_reviewed": True,
            "notes": "Synthetic test approval, not a real team decision",
        },
    )
    approve_split(directory, review)
    assert verify_split(directory, require_frozen=True)["frozen"] is True
    with pytest.raises(ValueError, match="already frozen"):
        approve_split(directory, review)


def test_manifest_cannot_reference_outside_files(catalogue, tmp_path):
    directory = tmp_path / "split"
    freeze_split(catalogue, directory, synthetic=True)
    path = directory / "split_manifest.json"
    manifest = json.loads(path.read_text())
    manifest["files"] = {"../outside": "0" * 64}
    write_json(path, manifest)
    with pytest.raises(ValueError, match="exactly"):
        verify_split(directory)


def test_cleaning_is_reversible_and_cross_source_overlap(catalogue, tmp_path):
    decisions = pl.DataFrame(
        {
            "image_id": ["ham:0"],
            "decision": ["exclude"],
            "reason": ["reviewed fixture"],
            "reviewer": ["fixture"],
            "date": ["2026-12-10"],
        }
    )
    result = apply_decisions(catalogue, decisions, tmp_path / "cleaned")
    assert result == {
        "input_images": 80,
        "retained_images": 79,
        "excluded_images": 1,
        "raw_images_deleted": 0,
    }
    assert pl.read_parquet(tmp_path / "cleaned/excluded.parquet")["image_id"].to_list() == ["ham:0"]
    a = tmp_path / "a.parquet"
    b = tmp_path / "b.parquet"
    catalogue.write_parquet(a)
    catalogue.head(1).with_columns(
        pl.lit("other:0").alias("image_id"),
        pl.lit("other").alias("dataset"),
        pl.lit("external").alias("role"),
    ).write_parquet(b)
    unified = unify([a, b], tmp_path / "unified")
    assert unified["exact_duplicate_groups"][0]["cross_dataset"] is True


def test_bootstrap_insufficient_valid_replicates_are_not_reported():
    count = 0

    def metric(indices):
        nonlocal count
        count += 1
        return {"value": 1.0 if count % 5 == 0 else None}

    result = group_bootstrap(np.array(["a", "b", "c"]), metric, 100, keys=("value",))["value"]
    assert result["valid_replicates"] == 20
    assert result["lower"] is None
    assert result["status"] == "insufficient_valid_replicates"


def test_subgroup_gap_ci_resamples_same_subjects():
    y = np.tile([0, 1], 20)
    scores = np.where(y == 0, 0.1, np.r_[np.full(20, 0.9), np.full(20, 0.2)])
    groups = np.repeat([f"p{i}" for i in range(20)], 2)
    labels = np.repeat(["I-II", "V-VI"], 20)
    result = subgroup_gap_intervals(y, scores, groups, labels, ["I-II", "V-VI"], 0.5, 30, 42)
    assert result["sensitivity"]["lower"] is None
    assert result["sensitivity"]["bootstrap_percentiles_diagnostic_only"] == [1, 1]
    assert result["auroc"]["lower"] is None
    assert result["auroc"]["degenerate"]


def test_aggregate_allowlist_never_adds_row_level_outputs(references, predictions, config):
    validation, test = references
    result = evaluate(
        test, predictions(test), fit_artifact(validation, predictions(validation), config)
    )
    result["new_private_field"] = [{"patient_id": "must-not-be-exported"}]
    result["provenance"]["external_cohort"] = {
        "reference_file": "private-test-labels.parquet",
        "cohort_version": "fixture",
        "independence_status": "unknown",
    }
    exported = aggregate_export(result)
    assert (
        "errors" not in exported
        and "binary_errors" not in exported
        and "new_private_field" not in exported
    )
    assert "uncertainty_confidence_intervals" in exported
    assert "reference_file" not in exported["provenance"]["external_cohort"]


def test_sql_query_benchmark_matches_polars(catalogue, tmp_path):
    pytest.importorskip("duckdb")
    path = tmp_path / "catalogue.parquet"
    catalogue.write_parquet(path)
    assert sum(row["n"] for row in sql_summary(path)) == 80
    result = benchmark(path, tmp_path / "benchmark.json", repeats=2)
    assert result["result_rows"] == 2
    assert set(result["queries"]) == {"polars_eager", "polars_lazy", "duckdb_sql"}


def test_original_dataverse_csv_under_tab_name_is_preserved(image, tmp_path):
    metadata = tmp_path / "original.tab"
    metadata.write_text(f"image_id,dx,lesion_id,dataset\n{image.stem},mel,lesion,original-site\n")
    frame = prepare("ham10000", metadata, tmp_path)
    assert frame["source_dataset"][0] == "ham10000"
    assert frame["source_dataset_original"][0] == "original-site"
    assert json.loads(frame["source_metadata_json"][0])["dataset"] == "original-site"


def test_similarity_candidate_limit_and_second_hash():
    rows = [
        {"image_id": str(i), "image_hash": str(i), "perceptual_hash": "0", "difference_hash": "1"}
        for i in range(5)
    ]
    with pytest.raises(ValueError, match="Too many"):
        near_duplicates(rows, max_candidates=1)
    assert near_duplicates(rows, hash_column="difference_hash")[0]["method"] == "difference_hash"


@pytest.mark.parametrize("issue", [None, "restricted", "changed_version", "missing_file"])
def test_ham_plan_selects_only_reviewed_training_distribution(monkeypatch, issue):
    filenames = [
        "HAM10000_images_part_1.zip",
        "HAM10000_images_part_2.zip",
        "HAM10000_metadata.tab",
        "ISIC2018_Task3_Test_Images.zip",
    ]
    files = [
        {
            "restricted": issue == "restricted" and i == 0,
            "dataFile": {
                "id": i,
                "filename": name,
                "filesize": 10,
                "checksum": {"type": "MD5", "value": "0" * 32},
            },
        }
        for i, name in enumerate(filenames)
    ]
    if issue == "missing_file":
        files = files[1:]
    body = {
        "data": {
            "latestVersion": {
                "versionNumber": 5 if issue == "changed_version" else 4,
                "versionMinorNumber": 0,
                "termsOfUse": "Creative Commons Attribution-NonCommercial 4.0",
                "files": files,
            }
        }
    }
    original = httpx.Client
    monkeypatch.setattr(
        "dermascan.acquisition.httpx.Client",
        lambda **kwargs: original(
            transport=httpx.MockTransport(lambda request: httpx.Response(200, json=body)), **kwargs
        ),
    )
    if issue:
        with pytest.raises(ValueError):
            public_plan("ham10000")
    else:
        plan = public_plan("ham10000")
        assert len(plan["files"]) == 3
        assert not any("Test_Images" in item["name"] for item in plan["files"])
        assert all("format=original" in item["url"] for item in plan["files"])


@pytest.mark.parametrize("issue", [None, "private", "license", "not_ready"])
def test_pad_plan_requires_public_license_and_completed_archive(monkeypatch, issue):
    state = {
        "dataset": {
            "snapshot": {
                "is_confidential": issue == "private",
                "licence": {
                    "url": "different"
                    if issue == "license"
                    else "https://creativecommons.org/licenses/by/4.0"
                },
            }
        }
    }

    def handler(request):
        if "/zip" in str(request.url):
            return httpx.Response(
                200,
                json={
                    "status": "PENDING" if issue == "not_ready" else "FINISH",
                    "url": "https://example.com/archive.zip",
                    "size": 100,
                    "sha256_hash": "0" * 64,
                },
            )
        return httpx.Response(
            200, text="<script>window.INITIAL_STATE = " + json.dumps(state) + "</script>"
        )

    original = httpx.Client
    monkeypatch.setattr(
        "dermascan.acquisition.httpx.Client",
        lambda **kwargs: original(transport=httpx.MockTransport(handler), **kwargs),
    )
    if issue:
        with pytest.raises(ValueError):
            public_plan("pad_ufes_20")
    else:
        assert public_plan("pad_ufes_20")["files"][0]["checksum"] == "0" * 64


def test_public_acquisition_writes_verified_manifest(monkeypatch, tmp_path):
    content = b"authorized publisher fixture"
    digest = hashlib.sha256(content).hexdigest()
    plan = {
        "dataset": "fixture",
        "version": "1",
        "license": "fixture terms",
        "source": "https://example.com/record",
        "evidence": {},
        "files": [
            {
                "name": "fixture.bin",
                "url": "https://example.com/file",
                "size": len(content),
                "algorithm": "sha256",
                "checksum": digest,
            }
        ],
    }
    monkeypatch.setattr("dermascan.acquisition.public_plan", lambda _: plan)
    original = httpx.Client
    monkeypatch.setattr(
        "dermascan.ingestion.httpx.Client",
        lambda **kwargs: original(
            transport=httpx.MockTransport(lambda request: httpx.Response(200, content=content)),
            **kwargs,
        ),
    )
    result = acquire_public("fixture", tmp_path / "acquisition")
    assert result["files"][0]["sha256"] == digest
    assert result["status"] == "downloaded_and_verified"
    assert (tmp_path / "acquisition/acquisition_manifest.json").exists()


def test_completed_partial_recovers_without_network(monkeypatch, tmp_path):
    content = b"completed partial download"
    destination = tmp_path / "archive.zip"
    destination.with_suffix(".zip.part").write_bytes(content)

    def forbidden(*args, **kwargs):
        raise AssertionError("Network must not be used")

    monkeypatch.setattr("dermascan.ingestion.httpx.Client", forbidden)
    download(
        "https://example.com/archive",
        destination,
        hashlib.sha256(content).hexdigest(),
        license_reviewed=True,
        expected_size=len(content),
    )
    assert destination.read_bytes() == content
    assert destination.with_suffix(".zip.provenance.json").exists()


def test_download_rejects_http_redirect(monkeypatch, tmp_path):
    original = httpx.Client
    monkeypatch.setattr(
        "dermascan.ingestion.httpx.Client",
        lambda **kwargs: original(
            transport=httpx.MockTransport(
                lambda request: httpx.Response(
                    302, headers={"location": "http://example.com/insecure"}
                )
            ),
            **kwargs,
        ),
    )
    with pytest.raises(ValueError, match="HTTPS"):
        download("https://example.com/data", tmp_path / "file", "0" * 64, license_reviewed=True)
