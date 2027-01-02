"""Caractéristiques handcraftées pour le modèle M0 (régression logistique).

33 caractéristiques par image, calculées sur une version redimensionnée à 128 × 128 :
- 24 : histogrammes normalisés des canaux R, G, B (8 intervalles chacun) ;
- 6 : moyenne et écart-type des canaux H, S, V ;
- 3 : moyenne et écart-type de la luminance, moyenne de la norme du gradient (texture).
"""

from __future__ import annotations

import numpy as np
from PIL import Image

TAILLE = 128
NB_INTERVALLES = 8
NB_CARACTERISTIQUES = 3 * NB_INTERVALLES + 3 * 2 + 3


def extraire_caracteristiques(image: Image.Image) -> np.ndarray:
    """Renvoie le vecteur de 33 caractéristiques d'une image (déterministe)."""
    rgb = image.convert("RGB").resize((TAILLE, TAILLE), Image.Resampling.BILINEAR)
    tableau = np.asarray(rgb, dtype=np.float64) / 255.0

    caracteristiques: list[float] = []
    for canal in range(3):
        histogramme, _ = np.histogram(
            tableau[..., canal], bins=NB_INTERVALLES, range=(0.0, 1.0)
        )
        caracteristiques.extend(histogramme / histogramme.sum())

    hsv = np.asarray(rgb.convert("HSV"), dtype=np.float64) / 255.0
    for canal in range(3):
        caracteristiques.extend([hsv[..., canal].mean(), hsv[..., canal].std()])

    luminance = np.asarray(rgb.convert("L"), dtype=np.float64) / 255.0
    gradient_y, gradient_x = np.gradient(luminance)
    norme_gradient = np.hypot(gradient_x, gradient_y)
    caracteristiques.extend([luminance.mean(), luminance.std(), norme_gradient.mean()])

    vecteur = np.asarray(caracteristiques, dtype=np.float64)
    assert vecteur.shape == (NB_CARACTERISTIQUES,)
    return vecteur
