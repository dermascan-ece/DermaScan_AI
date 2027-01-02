"""Point d'entrée : entraîne M0, mesure sa validation et sauvegarde le modèle.

Le jeu de test n'est jamais lu : il reste figé jusqu'à la semaine 4.

Exemple :
    python -m src.models.entrainer_m0 --split splits/ham10000_split.csv --images <dossier> \
        --sortie models/m0.joblib --metriques models/m0_validation.json
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image
from sklearn.metrics import roc_auc_score

from src.api.main import CLASSES
from src.models import m0
from src.models.features import extraire_caracteristiques


def evaluer_validation(
    modele: m0.ModeleM0, chemin_csv: Path, dossier_images: Path
) -> dict[str, object]:
    """Sensibilité et AUC par classe sur le split `val`. Aucune valeur n'est inventée."""
    lignes = m0.charger_lignes(chemin_csv, "val")
    if not lignes:
        raise ValueError("Le split 'val' est vide.")
    caracteristiques = []
    for image_id, _ in lignes:
        with Image.open(dossier_images / f"{image_id}.jpg") as image:
            caracteristiques.append(extraire_caracteristiques(image))
    X = np.vstack(caracteristiques)
    y = np.asarray([dx for _, dx in lignes])
    probabilites = modele.pipeline.predict_proba(X)
    predictions = np.asarray(CLASSES)[probabilites.argmax(axis=1)]

    sensibilite: dict[str, float] = {}
    auc: dict[str, float] = {}
    for index, classe in enumerate(CLASSES):
        masque = y == classe
        if masque.sum() == 0:
            raise ValueError(f"Aucune image de la classe {classe} dans le split val.")
        sensibilite[classe] = float((predictions[masque] == classe).mean())
        auc[classe] = float(
            roc_auc_score((y == classe).astype(int), probabilites[:, index])
        )
    return {
        "jeu_test": "HAM10000 (validation, split val)",
        "n_test": len(lignes),
        "sensibilite_par_classe": sensibilite,
        "auc_par_classe": auc,
        "precision_globale": float((predictions == y).mean()),
    }


def main(argv: list[str] | None = None) -> int:
    parseur = argparse.ArgumentParser(description="Entraîne le modèle M0 de DermaScan.")
    parseur.add_argument(
        "--split", required=True, type=Path, help="CSV du découpage figé"
    )
    parseur.add_argument(
        "--images", required=True, type=Path, help="Dossier contenant <image_id>.jpg"
    )
    parseur.add_argument(
        "--sortie", required=True, type=Path, help="Fichier .joblib à créer"
    )
    parseur.add_argument(
        "--metriques", type=Path, help="Fichier JSON des métriques de validation"
    )
    args = parseur.parse_args(argv)

    args.sortie.parent.mkdir(parents=True, exist_ok=True)
    modele = m0.entrainer(args.split, args.images, destination=args.sortie)
    print(f"Modèle sauvegardé : {args.sortie}")

    resultats = evaluer_validation(modele, args.split, args.images)
    print(f"Précision globale (val) : {resultats['precision_globale']:.3f}")
    for classe in CLASSES:
        sens = resultats["sensibilite_par_classe"][classe]  # type: ignore[index]
        aucv = resultats["auc_par_classe"][classe]  # type: ignore[index]
        print(f"  {classe:<6} sensibilité {sens:.3f}   AUC {aucv:.3f}")

    if args.metriques is not None:
        args.metriques.parent.mkdir(parents=True, exist_ok=True)
        args.metriques.write_text(
            json.dumps(resultats, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        print(f"Métriques écrites : {args.metriques}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
