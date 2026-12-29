import io
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from PIL import Image
from pydantic import ValidationError

from src.api import main
from src.api.main import AVERTISSEMENT, Prediction, app


def _image_octets(
    format_image: str, couleur: tuple[int, int, int] = (200, 150, 120)
) -> bytes:
    tampon = io.BytesIO()
    Image.new("RGB", (32, 32), couleur).save(tampon, format=format_image)
    return tampon.getvalue()


class PredicteurFactice:
    """Remplace le modèle de P3 : renvoie toujours la même prédiction."""

    def __init__(self, prediction: Prediction) -> None:
        self.prediction = prediction
        self.images_recues: list[Image.Image] = []

    def predict(self, image: Image.Image) -> Prediction:
        self.images_recues.append(image)
        return self.prediction


PREDICTION_OK = Prediction(
    statut="ok",
    categorie="mel",
    score=0.87,
    incertitude=0.13,
    recommandation="consulter",
)


@pytest.fixture
def client() -> Iterator[TestClient]:
    ancien = app.state.predicteur
    app.state.predicteur = None
    yield TestClient(app)
    app.state.predicteur = ancien


@pytest.fixture
def predicteur(client: TestClient) -> PredicteurFactice:
    faux = PredicteurFactice(PREDICTION_OK)
    app.state.predicteur = faux
    return faux


def test_analyze_sans_modele_renvoie_503(client: TestClient) -> None:
    reponse = client.post(
        "/analyze", files={"file": ("lesion.png", _image_octets("PNG"), "image/png")}
    )
    assert reponse.status_code == 503
    assert reponse.json()["erreur"] == "modele_indisponible"


def test_analyze_png_valide_renvoie_la_prediction(
    client: TestClient, predicteur: PredicteurFactice
) -> None:
    reponse = client.post(
        "/analyze", files={"file": ("lesion.png", _image_octets("PNG"), "image/png")}
    )
    assert reponse.status_code == 200
    assert reponse.json() == {
        "categorie": "mel",
        "score": 0.87,
        "incertitude": 0.13,
        "recommandation": "consulter",
        "avertissement": AVERTISSEMENT,
    }


def test_analyze_transmet_une_image_rgb_au_modele(
    client: TestClient, predicteur: PredicteurFactice
) -> None:
    # Image en mode RGBA : le modèle doit recevoir du RGB.
    tampon = io.BytesIO()
    Image.new("RGBA", (16, 16), (10, 20, 30, 255)).save(tampon, format="PNG")
    client.post(
        "/analyze", files={"file": ("lesion.png", tampon.getvalue(), "image/png")}
    )
    assert len(predicteur.images_recues) == 1
    assert predicteur.images_recues[0].mode == "RGB"


def test_analyze_jpeg_valide_est_accepte(
    client: TestClient, predicteur: PredicteurFactice
) -> None:
    reponse = client.post(
        "/analyze", files={"file": ("lesion.jpg", _image_octets("JPEG"), "image/jpeg")}
    )
    assert reponse.status_code == 200


def test_analyze_sans_fichier_renvoie_400(
    client: TestClient, predicteur: PredicteurFactice
) -> None:
    reponse = client.post("/analyze")
    assert reponse.status_code == 400
    assert reponse.json()["erreur"] == "image_invalide"


def test_analyze_fichier_non_image_renvoie_400(
    client: TestClient, predicteur: PredicteurFactice
) -> None:
    reponse = client.post(
        "/analyze",
        files={"file": ("texte.png", b"ceci n'est pas une image", "image/png")},
    )
    assert reponse.status_code == 400
    assert reponse.json()["erreur"] == "image_invalide"


def test_analyze_format_non_accepte_renvoie_400(
    client: TestClient, predicteur: PredicteurFactice
) -> None:
    reponse = client.post(
        "/analyze", files={"file": ("lesion.gif", _image_octets("GIF"), "image/gif")}
    )
    assert reponse.status_code == 400
    assert reponse.json()["erreur"] == "image_invalide"


def test_analyze_fichier_trop_volumineux_renvoie_413(
    client: TestClient, predicteur: PredicteurFactice, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(main, "TAILLE_MAX_OCTETS", 100)
    reponse = client.post(
        "/analyze", files={"file": ("lesion.png", _image_octets("PNG"), "image/png")}
    )
    assert reponse.status_code == 413
    assert reponse.json()["erreur"] == "image_trop_volumineuse"


def test_analyze_qualite_insuffisante_renvoie_422(client: TestClient) -> None:
    app.state.predicteur = PredicteurFactice(
        Prediction(
            statut="qualite_insuffisante",
            categorie=None,
            score=None,
            incertitude=None,
            recommandation=None,
        )
    )
    reponse = client.post(
        "/analyze", files={"file": ("lesion.png", _image_octets("PNG"), "image/png")}
    )
    assert reponse.status_code == 422
    assert reponse.json()["erreur"] == "qualite_insuffisante"


def test_analyze_prediction_incoherente_ne_passe_pas(client: TestClient) -> None:
    # Un prédicteur qui renvoie une catégorie hors des 7 classes doit faire échouer la réponse,
    # pas la laisser sortir silencieusement.
    app.state.predicteur = PredicteurFactice(
        Prediction(
            statut="ok",
            categorie="inconnue",
            score=0.5,
            incertitude=0.5,
            recommandation="consulter",
        )
    )
    with pytest.raises(ValidationError):
        client.post(
            "/analyze",
            files={"file": ("lesion.png", _image_octets("PNG"), "image/png")},
        )
