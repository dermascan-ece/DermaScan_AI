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
from dermascan.io import read_table, write_json
from dermascan.reporting import report
from dermascan.robustness import variants
from dermascan.schema import validate_metadata
from dermascan.split import freeze_split, verify_split

app = typer.Typer(help="DermaScanAI Data & Evaluation Engine", no_args_is_help=True)
data_app = typer.Typer(help="Licences, ingestion, audit et découpage", no_args_is_help=True)
app.add_typer(data_app, name="data")
console = Console()
ExistingFile = Annotated[Path, typer.Argument(exists=True, dir_okay=False)]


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
) -> None:
    """Harmoniser les métadonnées sans inventer de mapping médical."""
    frame = prepare(dataset, metadata, image_root, mapping)
    output.parent.mkdir(parents=True, exist_ok=True)
    frame.write_parquet(output)
    console.print(f"{len(frame)} annotations préparées; l’audit des images reste nécessaire.")


@data_app.command("validate")
def validate_command(metadata: ExistingFile) -> None:
    console.print(f"{len(validate_metadata(read_table(metadata)))} lignes valides.")


@data_app.command("audit")
def audit_command(
    metadata: ExistingFile, image_root: Path, output: Path, hash_distance: int = 4
) -> None:
    result = audit(read_table(metadata), image_root, output, hash_distance)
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
    manifest = freeze_split(read_table(catalogue), output, seed, validation_fraction, test_fraction)
    console.print_json(data=manifest["counts"])


@data_app.command("verify-split")
def verify_command(directory: Path) -> None:
    verify_split(directory)
    console.print("Empreintes du découpage figé vérifiées.")


@app.command("fit")
def fit_command(
    validation: ExistingFile, predictions: ExistingFile, config: ExistingFile, output: Path
) -> None:
    """Fixer calibration, seuils et rejet sur validation uniquement."""
    if (validation.parent / "split_manifest.json").exists():
        verify_split(validation.parent)
    settings = EvaluationConfig.model_validate_json(config.read_text(encoding="utf-8"))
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
    if (reference.parent / "split_manifest.json").exists():
        verify_split(reference.parent)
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
) -> None:
    settings = EvaluationConfig.model_validate_json(config.read_text(encoding="utf-8"))
    result = compare(
        read_table(reference),
        read_table(left),
        read_table(right),
        settings.classes,
        settings.positive_labels,
        settings.bootstrap_repeats,
        settings.seed,
    )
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


@app.command("pipeline")
def pipeline_command(metadata: ExistingFile, image_root: Path, output: Path) -> None:
    """Auditer puis figer le découpage des métadonnées harmonisées."""
    catalogue = audit(read_table(metadata), image_root, output / "audit")
    freeze_split(catalogue, output / "splits")
    console.print("Pipeline données terminé; revue croisée P2 avant entraînement P3.")


@app.command("demo")
def demo_command(output: Path = Path("reports/synthetic-demo")) -> None:
    """Exécuter un parcours intégral SYNTHÉTIQUE sans donnée médicale."""
    demo(output)
    console.print("DÉMONSTRATION SYNTHÉTIQUE terminée :", output / "evaluation/evaluation.html")


@app.command("export-schema")
def schema_command(output: Path) -> None:
    from dermascan.evaluation import EvaluationExport

    write_json(output, EvaluationExport.model_json_schema())


if __name__ == "__main__":
    app()
