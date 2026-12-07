from fastapi.testclient import TestClient
from pytest import MonkeyPatch
from sqlalchemy.exc import SQLAlchemyError

from app.main import app
from app.ops import router

client = TestClient(app)


def test_liveness_without_database(monkeypatch: MonkeyPatch) -> None:
    monkeypatch.delenv("DATABASE_URL", raising=False)
    response = client.get("/health/live")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_readiness_without_database(monkeypatch: MonkeyPatch) -> None:
    monkeypatch.delenv("DATABASE_URL", raising=False)
    response = client.get("/health/ready")
    assert response.status_code == 503
    assert response.json()["code"] == "database_unavailable"
    assert response.json()["request_id"]


def test_readiness_with_database(monkeypatch: MonkeyPatch) -> None:
    monkeypatch.setattr(router, "database_ready", lambda: True)
    response = client.get("/health/ready")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_readiness_does_not_expose_database_error(monkeypatch: MonkeyPatch) -> None:
    def broken_database() -> bool:
        raise SQLAlchemyError("internal diagnostic")

    monkeypatch.setattr(router, "database_ready", broken_database)
    response = client.get("/health/ready")
    assert response.status_code == 503
    assert "internal diagnostic" not in response.text
