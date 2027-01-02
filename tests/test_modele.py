from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from src.api.main import CLASSES, InfoModele, Metriques, app


@pytest.fixture
def client() -> Iterator[TestClient]:
    anciens = (app.state.info_modele, app.state.metriques)
    app.state.info_modele, app.state.metriques = None, None
    yield TestClient(app)
    app.state.info_modele, app.state.metriques = anciens


def _info() -> InfoModele:
    return InfoModele(
        nom="M0",
        version="0.1",
        classes=list(CLASSES),
        jeu_test="HAM10000 (test, PR 15)",
    )


def _metriques() -> Metriques:
    return Metriques(
        jeu_test="HAM10000 (test)",
        n_test=1497,
        sensibilite_par_classe={c: 0.8 for c in CLASSES},
        auc_par_classe={c: 0.95 for c in CLASSES},
    )


def test_model_info_sans_modele_renvoie_503(client: TestClient) -> None:
    reponse = client.get("/model-info")
    assert reponse.status_code == 503
    assert reponse.json()["erreur"] == "modele_indisponible"


def test_model_info_renvoie_la_fiche(client: TestClient) -> None:
    app.state.info_modele = _info()
    reponse = client.get("/model-info")
    assert reponse.status_code == 200
    assert reponse.json() == {
        "nom": "M0",
        "version": "0.1",
        "classes": list(CLASSES),
        "jeu_test": "HAM10000 (test, PR 15)",
    }


def test_metrics_sans_resultats_renvoie_503(client: TestClient) -> None:
    reponse = client.get("/metrics")
    assert reponse.status_code == 503
    assert reponse.json()["erreur"] == "modele_indisponible"


def test_metrics_renvoie_les_resultats(client: TestClient) -> None:
    app.state.metriques = _metriques()
    reponse = client.get("/metrics")
    assert reponse.status_code == 200
    corps = reponse.json()
    assert corps["n_test"] == 1497
    assert set(corps["sensibilite_par_classe"]) == set(CLASSES)


def test_info_refuse_un_ordre_de_classes_different() -> None:
    with pytest.raises(ValidationError):
        InfoModele(
            nom="M0",
            version="0.1",
            classes=list(reversed(CLASSES)),
            jeu_test="HAM10000",
        )


def test_metriques_refuse_une_valeur_hors_de_0_1() -> None:
    with pytest.raises(ValidationError):
        Metriques(
            jeu_test="HAM10000",
            n_test=10,
            sensibilite_par_classe={"mel": 1.2},
            auc_par_classe={"mel": 0.9},
        )


def test_metriques_refuse_une_classe_inconnue() -> None:
    with pytest.raises(ValidationError):
        Metriques.model_validate(
            {
                "jeu_test": "HAM10000",
                "n_test": 10,
                "sensibilite_par_classe": {"melanome": 0.9},
                "auc_par_classe": {"melanome": 0.9},
            }
        )
