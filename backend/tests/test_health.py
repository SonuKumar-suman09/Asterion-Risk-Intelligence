"""Healthcheck endpoint tests."""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_check_returns_ok() -> None:
    """Verify /health returns 200 OK with expected service metadata."""
    response = client.get("/health")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert "ASTERION" in payload["service"]
    assert payload["version"] == "0.1.0"
