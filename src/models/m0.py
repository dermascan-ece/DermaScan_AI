"""Modèle M0 : régression logistique sur caractéristiques handcraftées (modèle de référence).

Entraînement sur le découpage figé `splits/ham10000_split.csv` (split = train uniquement).
Le jeu de test n'est jamais utilisé ici.
"""

from __future__ import annotations

import csv
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import joblib
import numpy as np
from PIL import Image
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from src.api.main import CLASSES, Prediction, Recommandation
from src.models.features import extraire_caracteristiques

# PROVISOIRE : la règle « consulter / ne pas consulter » n'est pas validée (docs/interface.md, point 1).
CLASSES_A_CONSULTER_PROVISOIRE: frozenset[str] = frozenset({"mel", "bcc", "akiec"})
GRAINE = 42


def charger_lignes(chemin_csv: Path, split: str) -> list[tuple[str, str]]:
    """Renvoie les couples (image_id, dx) du découpage demandé."""
    with chemin_csv.open(encoding="utf-8", newline="") as fichier:
        return [
            (ligne["image_id"], ligne["dx"])
            for ligne in csv.DictReader(fichier)
            if ligne["split"] == split
        ]


def _matrice(
    lignes: Iterable[tuple[str, str]], dossier_images: Path
) -> tuple[np.ndarray, np.ndarray]:
    caracteristiques: list[np.ndarray] = []
    etiquettes: list[str] = []
    for image_id, dx in lignes:
        with Image.open(dossier_images / f"{image_id}.jpg") as image:
            caracteristiques.append(extraire_caracteristiques(image))
        etiquettes.append(dx)
    return np.vstack(caracteristiques), np.asarray(etiquettes)


@dataclass
class ModeleM0:
    """Pipeline (standardisation + régression logistique) qui implémente le contrat `Predicteur`."""

    pipeline: Any
    classes_a_consulter: frozenset[str] = CLASSES_A_CONSULTER_PROVISOIRE

    def predict(self, image: Image.Image) -> Prediction:
        vecteur = extraire_caracteristiques(image).reshape(1, -1)
        probabilites = self.pipeline.predict_proba(vecteur)[0]
        indice = int(np.argmax(probabilites))
        categorie = str(self.pipeline.classes_[indice])
        score = float(probabilites[indice])
        recommandation: Recommandation = (
            "consulter" if categorie in self.classes_a_consulter else "ne_pas_consulter"
        )
        return Prediction(
            statut="ok",
            categorie=categorie,
            score=score,
            incertitude=1.0 - score,
            recommandation=recommandation,
        )


def entrainer(
    chemin_csv: Path, dossier_images: Path, destination: Path | None = None
) -> ModeleM0:
    """Entraîne M0 sur le split `train`. Lève ValueError si une classe manque dans ce split."""
    lignes = charger_lignes(chemin_csv, "train")
    presentes: set[str] = {dx for _, dx in lignes}
    manquantes = [classe for classe in CLASSES if classe not in presentes]
    if manquantes:
        raise ValueError(f"Classes absentes du split train : {manquantes}")

    X, y = _matrice(lignes, dossier_images)
    pipeline = make_pipeline(
        StandardScaler(),
        LogisticRegression(max_iter=5000, class_weight="balanced", random_state=GRAINE),
    )
    pipeline.fit(X, y)

    # L'ordre des colonnes de predict_proba doit correspondre à CLASSES (contrat de docs/interface.md).
    if tuple(pipeline.classes_) != CLASSES:
        raise ValueError(f"Ordre des classes inattendu : {list(pipeline.classes_)}")

    modele = ModeleM0(pipeline=pipeline)
    if destination is not None:
        joblib.dump(modele.pipeline, destination)
    return modele


def charger(chemin: Path) -> ModeleM0:
    """Recharge un modèle M0 sauvegardé par `entrainer`."""
    return ModeleM0(pipeline=joblib.load(chemin))
