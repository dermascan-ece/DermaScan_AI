"""API DermaScan : point d'entrée FastAPI.

Routes :
- GET /health
- POST /analyze : contrat proposé dans docs/interface.md (à valider par P3, P4 et P5).

Le modèle n'est pas encore branché : tant qu'aucun prédicteur n'est installé dans
``app.state.predicteur``, POST /analyze répond 503 (modele_indisponible).
GET /model-info et GET /metrics suivront (issue #11).
"""

from __future__ import annotations

import io
from dataclasses import dataclass
from typing import Any, Literal, Protocol

from fastapi import FastAPI, File, Request, UploadFile
from fastapi.responses import JSONResponse
from PIL import Image
from pydantic import BaseModel, Field

FORMATS_ACCEPTES = frozenset({"JPEG", "PNG"})
TAILLE_MAX_OCTETS = 10 * 1024 * 1024
AVERTISSEMENT = (
    "DermaScan est un projet pédagogique. Ce n'est pas un dispositif médical : "
    "en cas de doute, consultez un dermatologue."
)

Statut = Literal["ok", "qualite_insuffisante"]
Recommandation = Literal["consulter", "ne_pas_consulter"]


@dataclass(frozen=True)
class Prediction:
    """Résultat renvoyé par un prédicteur (P3)."""

    statut: Statut
    categorie: str | None
    score: float | None
    incertitude: float | None
    recommandation: Recommandation | None


class Predicteur(Protocol):
    """Interface attendue du modèle : une image RGB en entrée, une Prediction en sortie."""

    def predict(self, image: Image.Image) -> Prediction: ...


class ErreurApi(Exception):
    """Erreur renvoyée au client sous la forme {"erreur": code, "message": texte}."""

    def __init__(self, status_code: int, code: str, message: str) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message


class ReponseAnalyse(BaseModel):
    categorie: Literal["akiec", "bcc", "bkl", "df", "mel", "nv", "vasc"]
    score: float = Field(ge=0.0, le=1.0)
    incertitude: float = Field(ge=0.0, le=1.0)
    recommandation: Recommandation
    avertissement: str


app = FastAPI(
    title="DermaScan AI",
    description=(
        "Aide à l'orientation de lésions cutanées. "
        "Projet pédagogique, ce n'est pas un dispositif médical."
    ),
)
app.state.predicteur = None


@app.exception_handler(ErreurApi)
async def gerer_erreur_api(request: Request, exc: ErreurApi) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content={"erreur": exc.code, "message": exc.message},
    )


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


def _lire_image(contenu: bytes) -> Image.Image:
    """Décode une image JPEG ou PNG et la renvoie en RGB, ou lève ErreurApi."""
    try:
        with Image.open(io.BytesIO(contenu)) as brute:
            format_image = brute.format
            brute.verify()
        with Image.open(io.BytesIO(contenu)) as image:
            image_rgb = image.convert("RGB")
    except Exception as exc:  # Pillow lève des types d'erreur variés selon le fichier
        raise ErreurApi(
            400, "image_invalide", "Le fichier n'est pas une image lisible."
        ) from exc

    if format_image not in FORMATS_ACCEPTES:
        raise ErreurApi(
            400, "image_invalide", "Format non pris en charge : JPEG ou PNG attendu."
        )
    return image_rgb


@app.post("/analyze", response_model=ReponseAnalyse)
async def analyser(
    request: Request,
    file: UploadFile | None = File(default=None),
) -> ReponseAnalyse:
    if file is None:
        raise ErreurApi(400, "image_invalide", "Champ « file » absent de la requête.")

    contenu = await file.read(TAILLE_MAX_OCTETS + 1)
    if len(contenu) > TAILLE_MAX_OCTETS:
        raise ErreurApi(
            413, "image_trop_volumineuse", "Fichier au-delà de la limite de 10 Mo."
        )

    image = _lire_image(contenu)

    predicteur: Predicteur | None = request.app.state.predicteur
    if predicteur is None:
        raise ErreurApi(503, "modele_indisponible", "Le modèle n'est pas chargé.")

    prediction = predicteur.predict(image)
    if prediction.statut == "qualite_insuffisante":
        raise ErreurApi(
            422,
            "qualite_insuffisante",
            "Image rejetée : qualité insuffisante pour l'analyse.",
        )

    # Pydantic valide la forme de la réponse : un prédicteur incohérent produit une erreur 500.
    donnees: dict[str, Any] = {
        "categorie": prediction.categorie,
        "score": prediction.score,
        "incertitude": prediction.incertitude,
        "recommandation": prediction.recommandation,
        "avertissement": AVERTISSEMENT,
    }
    return ReponseAnalyse.model_validate(donnees)
