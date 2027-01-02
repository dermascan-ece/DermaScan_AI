"""Données synthétiques partagées par les tests du modèle M0."""

import csv
from pathlib import Path

import numpy as np
from PIL import Image

from src.api.main import CLASSES

# Couleur de base propre à chaque classe : le modèle doit pouvoir les distinguer.
COULEURS = {
    "akiec": (200, 120, 60),
    "bcc": (60, 120, 200),
    "bkl": (120, 200, 60),
    "df": (200, 200, 120),
    "mel": (40, 20, 20),
    "nv": (150, 100, 80),
    "vasc": (220, 40, 60),
}


def _image(couleur: tuple[int, int, int], graine: int) -> Image.Image:
    rng = np.random.default_rng(graine)
    bruit = rng.integers(-10, 11, size=(64, 64, 3))
    tableau = np.clip(np.array(couleur)[None, None, :] + bruit, 0, 255).astype(np.uint8)
    return Image.fromarray(tableau, mode="RGB")


def creer_jeu(dossier_racine: Path) -> tuple[Path, Path]:
    """Crée un faux découpage (6 train, 2 val par classe) et ses images JPEG."""
    dossier = dossier_racine / "images"
    dossier.mkdir()
    lignes = []
    for classe_index, classe in enumerate(CLASSES):
        for k in range(8):
            image_id = f"{classe}_{k}"
            split = "train" if k < 6 else "val"
            graine = classe_index * 100 + k
            _image(COULEURS[classe], graine).save(
                dossier / f"{image_id}.jpg", "JPEG", quality=95
            )
            lignes.append(
                {
                    "image_id": image_id,
                    "lesion_id": image_id,
                    "dx": classe,
                    "split": split,
                }
            )
    chemin_csv = dossier_racine / "split.csv"
    with chemin_csv.open("w", encoding="utf-8", newline="") as fichier:
        writer = csv.DictWriter(
            fichier, fieldnames=["image_id", "lesion_id", "dx", "split"]
        )
        writer.writeheader()
        writer.writerows(lignes)
    return chemin_csv, dossier
