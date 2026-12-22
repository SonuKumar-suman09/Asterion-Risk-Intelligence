"""Regression tests for SEC-01 (Alert IDOR), SEC-02 (Prod guards & rate limit), SEC-03 (CSV)."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.core.rate_limit import reset_rate_limits
from app.main import create_app
from app.services.analytics_service import _sanitize_csv_cell


def _register(client: TestClient, email: str) -> str:
    res = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "full_name": "Security Tester",
            "password": "StrongPassword123!",
        },
    )
    assert res.status_code == 201
    return str(res.json()["access_token"])


def test_alert_ownership_isolation_blocks_other_analyst(
    client: TestClient, tmp_path: Path, monkeypatch
) -> None:
    """SEC-01: Analyst B cannot list or review Analyst A's anomaly alerts."""
    reset_rate_limits()
    monkeypatch.setenv("UPLOAD_DIR", str(tmp_path / "uploads"))
    get_settings.cache_clear()

    token_a = _register(client, "analysa@asterion.dev")
    token_b = _register(client, "analysb@asterion.dev")
    headers_a = {"Authorization": f"Bearer {token_a}"}
    headers_b = {"Authorization": f"Bearer {token_b}"}

    rows = [
        "person_age,person_income,person_home_ownership,person_emp_length,"
        "loan_intent,loan_grade,loan_amnt,loan_int_rate,loan_percent_income,"
        "cb_person_default_on_file,cb_person_cred_hist_length,loan_status"
    ]
    for i in range(20):
        rows.append(
            f"{28 + (i % 5)},{55000 + i * 500},RENT,4,PERSONAL,B,10000,11.0,0.18,N,5,0"
        )
    rows.append("95,2500000,OTHER,55,VENTURE,G,350000,38.0,0.95,Y,60,0")
    csv_bytes = ("\n".join(rows) + "\n").encode("utf-8")

    up = client.post(
        "/api/v1/datasets/upload",
        headers=headers_a,
        files={"file": ("a.csv", csv_bytes, "text/csv")},
    ).json()
    scan = client.post(
        "/api/v1/alerts/scan",
        headers=headers_a,
        json={"dataset_id": up["id"], "contamination": 0.05},
    ).json()
    alert_id = scan["alerts"][0]["id"]

    # Analyst B sees empty list and gets 403 on reviewing Analyst A's alert
    assert client.get("/api/v1/alerts", headers=headers_b).json() == []
    rev_b = client.patch(
        f"/api/v1/alerts/{alert_id}/review",
        headers=headers_b,
        json={"status": "dismissed"},
    )
    assert rev_b.status_code == 403


def test_production_guards_and_auth_rate_limit(
    client: TestClient, monkeypatch
) -> None:
    """SEC-02: Prod rejects default JWT secret, disables /docs, and rate-limits login."""
    monkeypatch.setenv("ENVIRONMENT", "production")
    monkeypatch.setenv(
        "JWT_SECRET_KEY", "dev-secret-key-change-in-production-min-32-bytes"
    )
    get_settings.cache_clear()

    with pytest.raises(RuntimeError, match="JWT_SECRET_KEY"):
        create_app()

    monkeypatch.setenv(
        "JWT_SECRET_KEY", "a-very-strong-unique-prod-secret-key-over-32-chars"
    )
    get_settings.cache_clear()
    prod_app = create_app()
    with TestClient(prod_app) as prod_client:
        assert prod_client.get("/docs").status_code == 404
        assert prod_client.get("/redoc").status_code == 404

    monkeypatch.setenv("ENVIRONMENT", "development")
    get_settings.cache_clear()

    # Auth rate limit triggers 429 after 30 attempts
    reset_rate_limits()
    for _ in range(30):
        res = client.post(
            "/api/v1/auth/login",
            json={"email": "nobody@asterion.dev", "password": "WrongPassword123!"},
        )
        assert res.status_code == 401
    throttled = client.post(
        "/api/v1/auth/login",
        json={"email": "nobody@asterion.dev", "password": "WrongPassword123!"},
    )
    assert throttled.status_code == 429
    reset_rate_limits()


def test_csv_export_neutralizes_formula_injection() -> None:
    """SEC-03: Leading =, +, -, @ characters are prefixed with apostrophe."""
    assert _sanitize_csv_cell("=CMD|'/C calc'!A0") == "'=CMD|'/C calc'!A0"
    assert _sanitize_csv_cell("+1+1") == "'+1+1"
    assert _sanitize_csv_cell("-100") == "'-100"
    assert _sanitize_csv_cell("@SUM(A1:A2)") == "'@SUM(A1:A2)"
    assert _sanitize_csv_cell("PERSONAL") == "PERSONAL"
