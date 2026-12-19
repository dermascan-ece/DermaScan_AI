"""Command-line interface for P2 workflows."""

from pathlib import Path
from typing import Annotated

import typer
from rich.console import Console

from dermascan.data import audit, near_duplicates
from dermascan.demo import demo
from dermascan.evaluation import (
    EvaluationConfig,
    compare,
    evaluate,
    fit_artifact,
    read_artifact,
    save_export,
)
from dermascan.ingestion import download, extract_zip, prepare, registry
from dermascan.io import read_table, sha256, write_json
from dermascan.reporting import report
from dermascan.robustness import variants
from dermascan.schema import validate_metadata
from dermascan.split import approve_split, freeze_split, verify_split

app = typer.Typer(help="DermaScanAI Data & Evaluation Engine", no_args_is_help=True)
data_app = typer.Typer(help="Licences, ingestion, audit et découpage", no_args_is_help=True)
app.add_typer(data_app, name="data")
console = Console()
ExistingFile = Annotated[Path, typer.Argument(exists=True, dir_okay=False)]


@data_app.command("verify-local")
def verify_local_command(
    catalogue: ExistingFile,
    image_root: Path,
    split: Path,
    package: Path,
    output: Path,
    full: bool = False,
    archive: Path | None = None,
) -> None:
    from dermascan.verification import verify_local

    console.print_json(
        data=verify_local(catalogue, image_root, split, package, output, full, archive)
    )


@app.command("smoke-train")
def smoke_train_command(output: Path, tracking: Path = Path("mlruns")) -> None:
    from dermascan.smoke_training import smoke_training

    console.print_json(data=smoke_training(output, tracking))


@data_app.command("prepare-freeze")
def prepare_freeze_command(
    candidate: Path, pairs: ExistingFile, decisions: ExistingFile, output: Path
) -> None:
    from dermascan.freeze_protocol import prepare_freeze

    console.print_json(data=prepare_freeze(candidate, pairs, decisions, output))


@data_app.command("freeze-test")
def freeze_test_command(
    protocol: ExistingFile,
    approval_a: ExistingFile,
    approval_b: ExistingFile,
    p3_approval: ExistingFile,
    output: Path,
) -> None:
    from dermascan.freeze_protocol import freeze_candidate

    console.print_json(data=freeze_candidate(protocol, approval_a, approval_b, output, p3_approval))


@app.command("evaluate-model")
def evaluate_model_command(
    split: Path,
    package: Path,
    calibration_predictions: ExistingFile,
    test_predictions: ExistingFile,
    config: ExistingFile,
    output: Path,
    mlflow_directory: Path | None = None,
) -> None:
    from dermascan.model_pipeline import evaluate_model

    console.print_json(
        data=evaluate_model(
            split,
            package,
            calibration_predictions,
            test_predictions,
            config,
            output,
            mlflow_directory,
        )
    )


@data_app.command("prioritize")
def prioritize_command(
    catalogue: ExistingFile, pairs: ExistingFile, image_root: Path, output: Path
) -> None:
    """Prioriser les candidats dHash traversants, sans confirmer leur identité."""
    from dermascan.review_store import organize_queue
    from dermascan.similarity import rank_pairs

    console.print_json(data=rank_pairs(catalogue, pairs, image_root, output))
    console.print_json(data=organize_queue(output / "ranked_pairs.json", output / "review"))


@data_app.command("split-study")
def split_study_command(catalogue: ExistingFile, pairs: ExistingFile, output: Path) -> None:
    from dermascan.split_study import compare_strategies

    console.print_json(data=compare_strategies(catalogue, pairs, output))


@data_app.command("p3-package")
def package_command(split: Path, output: Path) -> None:
    from dermascan.data_package import build_package

    console.print_json(data=build_package(split, output))


@data_app.command("mask-audit")
def mask_audit_command(
    masks: ExistingFile,
    photographs: ExistingFile,
    image_root: Path,
    output: Path,
    provenance: Path | None = None,
) -> None:
    from dermascan.segmentation import audit_mask_assets

    console.print_json(data=audit_mask_assets(masks, photographs, image_root, output, provenance))


@data_app.command("registry")
def show_registry(config: Path = Path("configs/datasets.yaml")) -> None:
    console.print_json(data=registry(config))


@data_app.command("download")
def download_command(
    url: str,
    destination: Path,
    sha256: str,
    license_reviewed: bool = False,
    max_bytes: int = 5_000_000_000,
) -> None:
    """Télécharger un fichier autorisé depuis HTTPS avec SHA-256 officiel."""
    console.print(
        download(url, destination, sha256, license_reviewed=license_reviewed, max_bytes=max_bytes)
    )


@data_app.command("extract")
def extract_command(archive: ExistingFile, destination: Path) -> None:
    extract_zip(archive, destination)
    console.print("Archive extraite après contrôle des chemins.")


@data_app.command("prepare")
def prepare_command(
    dataset: str,
    metadata: ExistingFile,
    image_root: Path,
    output: Path,
    mapping: Path | None = None,
    authorization: Path | None = None,
) -> None:
    """Harmoniser les métadonnées sans inventer de mapping médical."""
    frame = prepare(dataset, metadata, image_root, mapping, authorization)
    output.parent.mkdir(parents=True, exist_ok=True)
    frame.write_parquet(output)
    console.print(f"{len(frame)} annotations préparées; l’audit des images reste nécessaire.")


data_app.command("harmonize")(prepare_command)


@data_app.command("unify")
def unify_command(inputs: list[Path], output: Path = typer.Option(...)) -> None:
    from dermascan.catalogue import unify

    console.print_json(data=unify(inputs, output))


@data_app.command("clean")
def clean_command(catalogue: ExistingFile, decisions: ExistingFile, output: Path) -> None:
    from dermascan.catalogue import apply_decisions

    console.print_json(data=apply_decisions(read_table(catalogue), read_table(decisions), output))


@data_app.command("sql-summary")
def sql_command(catalogue: ExistingFile) -> None:
    from dermascan.benchmark import sql_summary

    console.print_json(data=sql_summary(catalogue))


@data_app.command("track-audit")
def track_audit_command(
    audit_summary: ExistingFile, split_manifest: ExistingFile, directory: Path, dataset_version: str
) -> None:
    from dermascan.tracking import track_audit

    console.print(
        track_audit(
            read_artifact(audit_summary), read_artifact(split_manifest), directory, dataset_version
        )
    )


@data_app.command("validate")
def validate_command(metadata: ExistingFile) -> None:
    console.print(f"{len(validate_metadata(read_table(metadata)))} lignes valides.")


@data_app.command("audit")
def audit_command(
    metadata: ExistingFile,
    image_root: Path,
    output: Path,
    hash_distance: int = 4,
    synthetic: bool = False,
) -> None:
    result = audit(read_table(metadata), image_root, output, hash_distance, synthetic=synthetic)
    console.print(f"Audit terminé : {len(result)} lignes. Revoir les signaux dans audit.md.")


@data_app.command("deduplicate")
def duplicate_command(catalogue: ExistingFile, output: Path, hash_distance: int = 4) -> None:
    """Exporter des candidats à revoir; aucune suppression ni fusion automatique."""
    write_json(output, near_duplicates(read_table(catalogue).to_dicts(), hash_distance))
    console.print(output)


@data_app.command("split")
def split_command(
    catalogue: ExistingFile,
    output: Path,
    seed: int = 42,
    validation_fraction: float = 0.15,
    test_fraction: float = 0.15,
) -> None:
    manifest = freeze_split(
        read_table(catalogue), output, seed, validation_fraction, test_fraction, candidate=True
    )
    console.print_json(data=manifest["counts"])


@data_app.command("approve-split")
def approve_command(directory: Path, review: ExistingFile) -> None:
    approve_split(directory, review)
    console.print("Découpage figé après revue documentée de deux membres.")


@data_app.command("acquire")
def acquire_command(dataset: str, output: Path, dry_run: bool = False) -> None:
    from dermascan.acquisition import acquire_public

    console.print_json(data=acquire_public(dataset, output, dry_run))


@data_app.command("import-drive")
def drive_command(destination: Path, local_archive: Path | None = None) -> None:
    from dermascan.acquisition import import_drive

    console.print(import_drive(destination, local_archive))


@data_app.command("inventory")
def inventory_command(source: Path, output: Path, verify_crc: bool = False) -> None:
    from dermascan.inventory import inventory

    result = inventory(source, output, verify_crc)
    console.print_json(
        data={key: result[key] for key in ["file_count", "image_count", "expanded_bytes", "status"]}
    )


@data_app.command("local-phase")
def local_phase_command(
    archive: Path = typer.Option(..., "--archive", exists=True, dir_okay=False, readable=True),
    pad_metadata: Path | None = None,
    expected_sha256: str | None = None,
) -> None:
    """Importer, auditer et proposer le candidat P2 0.3.0, sans entraîner de modèle."""
    from dermascan.phase3 import run_local_phase

    console.print_json(data=run_local_phase(archive, Path.cwd(), pad_metadata, expected_sha256))


@data_app.command("import-local")
def import_local_command(
    archive: Path = typer.Option(..., "--archive", exists=True, dir_okay=False, readable=True),
    output: Path = Path("data/raw/local-import"),
    expected_sha256: str | None = None,
    reuse_catalogue: Path | None = None,
    reuse_root: Path = Path("data/raw/ham10000"),
) -> None:
    """Importer un ZIP local sans copier l’archive, avec journal de reprise et CRC."""
    from dermascan.io import safe_path
    from dermascan.local_import import import_local

    reuse = None
    if reuse_catalogue:
        reuse = {
            Path(row["image_path"]).name: safe_path(reuse_root, row["image_path"])
            for row in read_table(reuse_catalogue).to_dicts()
        }
    result = import_local(archive, output, expected_sha256, reuse)
    console.print_json(data={key: value for key, value in result.items() if key != "files"})


@data_app.command("verify-split")
def verify_command(directory: Path) -> None:
    verify_split(directory)
    console.print("Empreintes, distributions et groupes vérifiés; statut du découpage inchangé.")


@data_app.command("review-candidates")
def review_command(candidates: ExistingFile, split_directory: Path, output: Path) -> None:
    from dermascan.review import review_candidates

    console.print_json(data=review_candidates(candidates, split_directory, output))


@app.command("fit")
def fit_command(
    validation: ExistingFile, predictions: ExistingFile, config: ExistingFile, output: Path
) -> None:
    """Fixer calibration, seuils et rejet sur validation uniquement."""
    if (validation.parent / "split_manifest.json").exists():
        verify_split(validation.parent, require_frozen=True)
    settings = EvaluationConfig.model_validate_json(config.read_text(encoding="utf-8"))
    if not settings.synthetic:
        raise typer.BadParameter(
            "Use evaluate-model for real predictions; it binds the approved calibration reserve and frozen test"
        )
    artifact = fit_artifact(read_table(validation), read_table(predictions), settings)
    if output.exists():
        if read_artifact(output) != artifact:
            raise typer.BadParameter("L’artefact existe déjà; utiliser une nouvelle version")
    else:
        write_json(output, artifact)
    console.print("Artefact de validation figé :", output)


@app.command("evaluate")
def evaluate_command(
    reference: ExistingFile,
    predictions: ExistingFile,
    artifact: ExistingFile,
    output: Path,
    mlflow_directory: Path | None = None,
) -> None:
    """Évaluer toutes les observations puis les acceptées au seuil fixé."""
    if not read_artifact(artifact)["config"]["synthetic"]:
        raise typer.BadParameter("Use evaluate-model for official real predictions")
    if (reference.parent / "split_manifest.json").exists():
        verify_split(reference.parent, require_frozen=True)
    result = evaluate(read_table(reference), read_table(predictions), read_artifact(artifact))
    save_export(output, result, [reference, predictions, artifact])
    report(result, output)
    if mlflow_directory:
        from dermascan.tracking import track

        console.print("MLflow local :", track(result, mlflow_directory))
    console.print("Rapports et exports :", output)


@app.command("compare")
def compare_command(
    reference: ExistingFile,
    left: ExistingFile,
    right: ExistingFile,
    config: ExistingFile,
    output: Path,
    release: Path | None = None,
    package: Path | None = None,
    left_model: str | None = None,
    right_model: str | None = None,
) -> None:
    contexts = None
    configs = None
    settings = EvaluationConfig.model_validate_json(config.read_text(encoding="utf-8"))
    if not settings.synthetic:
        if release is None or package is None or not left_model or not right_model:
            raise typer.BadParameter(
                "Official compare requires --release, --package, --left-model and --right-model"
            )
        from dermascan.data_package import verify_package_source
        from dermascan.prediction_provenance import verify_prediction_provenance

        source = verify_split(release, require_frozen=True)
        handoff = verify_package_source(package, release)
        if reference.resolve() != (release / "test.parquet").resolve() or handoff[
            "source_split_manifest_sha256"
        ] != sha256(release / "split_manifest.json"):
            raise typer.BadParameter(
                "Comparison reference must be the registered frozen test, not a moved copy"
            )
        approved = source["approved_mapping"]
        if (
            settings.classes != approved["classes"]
            or settings.endpoint != approved["endpoint"]
            or settings.dataset_version != source["approved_dataset_version"]
            or set(settings.positive_labels) != set(approved["positive_labels"])
        ):
            raise typer.BadParameter("Comparison endpoint or data version is not approved")
        for path, version in [(left, left_model), (right, right_model)]:
            verify_prediction_provenance(
                path, package, "test_inputs", version, settings.dataset_version, settings.classes
            )
        from dermascan.evaluation_guard import OfficialContext

        contexts = (
            OfficialContext(release, package, left),
            OfficialContext(release, package, right),
        )
        configs = (
            {**settings.model_dump(), "model_version": left_model},
            {**settings.model_dump(), "model_version": right_model},
        )
    result = compare(
        read_table(reference),
        read_table(left),
        read_table(right),
        settings.classes,
        settings.positive_labels,
        settings.bootstrap_repeats,
        settings.seed,
        contexts=contexts,
        configs=configs,
    )
    result["synthetic"] = settings.synthetic
    result["scope"] = (
        "explicit_synthetic_comparison_not_clinical"
        if settings.synthetic
        else "approved_frozen_reference_comparison"
    )
    result["reference_sha256"] = sha256(reference)
    write_json(output, result)
    console.print("Comparaison appariée :", output)


@app.command("calibration")
def calibration_command(metrics: ExistingFile, output: Path) -> None:
    """Exporter la calibration avant/après d’une évaluation déjà calculée."""
    write_json(output, read_artifact(metrics)["calibration"])


@app.command("fairness")
def fairness_command(metrics: ExistingFile, output: Path) -> None:
    result = read_artifact(metrics)
    write_json(
        output,
        {
            "subgroups": result["subgroup_metrics"],
            "absolute_gaps": result["absolute_subgroup_gaps"],
            "limitations": result["limitations"],
        },
    )


@app.command("robustness")
def robustness_command(
    image: ExistingFile, output: Path, dataset: str, protocol_reviewed: bool = False
) -> None:
    """Créer des perturbations pour ré-inférence P3; DDI reste bloqué."""
    console.print(variants(image, output, dataset, protocol_reviewed))


@app.command("report")
def report_command(metrics: ExistingFile, output: Path) -> None:
    report(read_artifact(metrics), output)
    console.print(output)


@app.command("benchmark")
def benchmark_command(catalogue: ExistingFile, output: Path, repeats: int = 5) -> None:
    from dermascan.benchmark import benchmark

    console.print_json(data=benchmark(catalogue, output, repeats))


@app.command("benchmark-audit")
def benchmark_audit_command(
    catalogue: ExistingFile, image_root: Path, output: Path, rows: int = 1000
) -> None:
    from dermascan.benchmark import benchmark_audit_cache

    console.print_json(data=benchmark_audit_cache(catalogue, image_root, output, rows))


@app.command("pipeline")
def pipeline_command(metadata: ExistingFile, image_root: Path, output: Path) -> None:
    """Auditer puis figer le découpage des métadonnées harmonisées."""
    catalogue = audit(read_table(metadata), image_root, output / "audit")
    freeze_split(catalogue, output / "splits", candidate=True)
    console.print(
        "Découpage candidat produit; approbation par deux membres requise avant usage final."
    )


@app.command("demo")
def demo_command(output: Path = Path("reports/synthetic-demo")) -> None:
    """Exécuter un parcours intégral SYNTHÉTIQUE sans donnée médicale."""
    demo(output)
    console.print("DÉMONSTRATION SYNTHÉTIQUE terminée :", output / "evaluation/evaluation.html")


@app.command("export-schema")
def schema_command(output: Path) -> None:
    from dermascan.evaluation import EvaluationExport

    write_json(output, EvaluationExport.model_json_schema())


@app.command("activate-research-reference")
def activate_research_reference(root: Path, registry: ExistingFile) -> None:
    """Activer des références existantes après validation; ne crée aucune approbation."""
    from dermascan.scientific_references import ReferenceRegistry, activate

    value = ReferenceRegistry.model_validate_json(registry.read_text(encoding="utf-8"))
    console.print_json(data=activate(root, value))


def main() -> None:
    import zipfile

    import httpx
    import polars as pl

    try:
        app()
    except (
        ValueError,
        OSError,
        httpx.HTTPError,
        pl.exceptions.PolarsError,
        zipfile.BadZipFile,
    ) as error:
        console.print(f"[red]Erreur :[/red] {error}")
        raise SystemExit(2) from None


if __name__ == "__main__":
    main()
