from fastapi.testclient import TestClient

from src.api.main import app

client = TestClient(app)


def test_health_renvoie_ok() -> None:
    reponse = client.get("/health")
    assert reponse.status_code == 200
    assert reponse.json() == {"status": "ok"}
