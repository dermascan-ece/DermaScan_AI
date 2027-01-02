import json
from pathlib import Path

from src.api.main import CLASSES
from src.models.entrainer_m0 import main


def test_point_d_entree_entraine_evalue_et_sauvegarde(
    tmp_path: Path, jeu: tuple[Path, Path]
) -> None:
    chemin_csv, dossier = jeu
    sortie = tmp_path / "modeles" / "m0.joblib"
    metriques = tmp_path / "resultats" / "m0_validation.json"

    code = main(
        [
            "--split",
            str(chemin_csv),
            "--images",
            str(dossier),
            "--sortie",
            str(sortie),
            "--metriques",
            str(metriques),
        ]
    )

    assert code == 0
    assert sortie.exists()
    resultats = json.loads(metriques.read_text(encoding="utf-8"))
    assert resultats["n_test"] == 2 * len(CLASSES)
    assert set(resultats["sensibilite_par_classe"]) == set(CLASSES)
    assert set(resultats["auc_par_classe"]) == set(CLASSES)
    assert all(0.0 <= v <= 1.0 for v in resultats["sensibilite_par_classe"].values())
