import csv
import io
from collections.abc import Iterator
from pathlib import Path

import numpy as np
import pytest
from fastapi.testclient import TestClient
from PIL import Image

from src.api.main import CLASSES, app
from src.models import m0
from src.models.features import NB_CARACTERISTIQUES, extraire_caracteristiques

from tests.donnees_synthetiques import COULEURS, _image


@pytest.fixture
def modele(jeu: tuple[Path, Path]) -> m0.ModeleM0:
    chemin_csv, dossier = jeu
    return m0.entrainer(chemin_csv, dossier)


def test_caracteristiques_taille_et_determinisme() -> None:
    image = _image((100, 150, 200), graine=1)
    premier = extraire_caracteristiques(image)
    second = extraire_caracteristiques(image)
    assert premier.shape == (NB_CARACTERISTIQUES,) == (33,)
    assert np.array_equal(premier, second)
    assert np.all(np.isfinite(premier))


def test_caracteristiques_acceptent_du_rgba_et_du_niveau_de_gris() -> None:
    assert extraire_caracteristiques(
        Image.new("RGBA", (40, 40), (1, 2, 3, 255))
    ).shape == (33,)
    assert extraire_caracteristiques(Image.new("L", (40, 40), 7)).shape == (33,)


def test_predict_renvoie_une_prediction_valide(modele: m0.ModeleM0) -> None:
    prediction = modele.predict(_image(COULEURS["mel"], graine=999))
    assert prediction.statut == "ok"
    assert prediction.categorie in CLASSES
    assert prediction.score is not None and 0.0 <= prediction.score <= 1.0
    assert prediction.incertitude is not None
    assert prediction.incertitude == pytest.approx(1.0 - prediction.score)
    assert prediction.recommandation in {"consulter", "ne_pas_consulter"}


def test_entrainement_respecte_l_ordre_des_classes(modele: m0.ModeleM0) -> None:
    assert tuple(modele.pipeline.classes_) == CLASSES


def test_recommandation_suit_la_regle_configuree(jeu: tuple[Path, Path]) -> None:
    chemin_csv, dossier = jeu
    toutes = m0.entrainer(chemin_csv, dossier)
    toutes.classes_a_consulter = frozenset(CLASSES)
    aucune = m0.entrainer(chemin_csv, dossier)
    aucune.classes_a_consulter = frozenset()
    image = _image(COULEURS["bcc"], graine=5)
    assert toutes.predict(image).recommandation == "consulter"
    assert aucune.predict(image).recommandation == "ne_pas_consulter"


def test_entrainer_refuse_une_classe_absente_du_train(
    tmp_path: Path, jeu: tuple[Path, Path]
) -> None:
    chemin_csv, dossier = jeu
    lignes = [
        ligne
        for ligne in csv.DictReader(chemin_csv.open(encoding="utf-8"))
        if not (ligne["dx"] == "vasc" and ligne["split"] == "train")
    ]
    sans_vasc = tmp_path / "sans_vasc.csv"
    with sans_vasc.open("w", encoding="utf-8", newline="") as fichier:
        writer = csv.DictWriter(
            fichier, fieldnames=["image_id", "lesion_id", "dx", "split"]
        )
        writer.writeheader()
        writer.writerows(lignes)
    with pytest.raises(ValueError, match="vasc"):
        m0.entrainer(sans_vasc, dossier)


def test_sauvegarde_et_rechargement_donnent_le_meme_resultat(
    tmp_path: Path, jeu: tuple[Path, Path]
) -> None:
    chemin_csv, dossier = jeu
    destination = tmp_path / "m0.joblib"
    modele = m0.entrainer(chemin_csv, dossier, destination=destination)
    recharge = m0.charger(destination)
    image = _image(COULEURS["nv"], graine=7)
    avant = modele.predict(image)
    apres = recharge.predict(image)
    assert avant == apres


@pytest.fixture
def client_avec_m0(modele: m0.ModeleM0) -> Iterator[TestClient]:
    ancien = app.state.predicteur
    app.state.predicteur = modele
    yield TestClient(app)
    app.state.predicteur = ancien


def test_m0_branche_sur_post_analyze(client_avec_m0: TestClient) -> None:
    tampon = io.BytesIO()
    _image(COULEURS["vasc"], graine=11).save(tampon, format="PNG")
    reponse = client_avec_m0.post(
        "/analyze", files={"file": ("lesion.png", tampon.getvalue(), "image/png")}
    )
    assert reponse.status_code == 200
    corps = reponse.json()
    assert corps["categorie"] in CLASSES
    assert 0.0 <= corps["score"] <= 1.0
