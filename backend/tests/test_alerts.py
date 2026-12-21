"""Integration tests for Isolation Forest anomaly detection and alert triage."""

from pathlib import Path

from fastapi.testclient import TestClient

from app.core.config import get_settings


def _register_and_token(client: TestClient, email: str) -> str:
    res = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "full_name": "Alert Tester",
            "password": "StrongPassword123!",
        },
    )
    assert res.status_code == 201
    return str(res.json()["access_token"])


def test_isolation_forest_scan_and_alert_review_workflow(
    client: TestClient, tmp_path: Path, monkeypatch
) -> None:
    """Verify Isolation Forest detects extreme outliers, persists alerts, and supports review."""
    monkeypatch.setenv("UPLOAD_DIR", str(tmp_path / "uploads"))
    get_settings.cache_clear()

    token = _register_and_token(client, "analyst@asterion.dev")
    headers = {"Authorization": f"Bearer {token}"}

    # Build 20 normal rows + 1 extreme multivariate outlier
    rows = [
        "person_age,person_income,person_home_ownership,person_emp_length,"
        "loan_intent,loan_grade,loan_amnt,loan_int_rate,loan_percent_income,"
        "cb_person_default_on_file,cb_person_cred_hist_length,loan_status"
    ]
    for i in range(20):
        rows.append(
            f"{28 + (i % 5)},{55000 + i * 500},RENT,4,PERSONAL,B,10000,11.0,0.18,N,5,0"
        )
    # Extreme outlier
    rows.append("95,2500000,OTHER,55,VENTURE,G,350000,38.0,0.95,Y,60,0")
    csv_content = "\n".join(rows) + "\n"

    up_res = client.post(
        "/api/v1/datasets/upload",
        headers=headers,
        files={"file": ("outliers.csv", csv_content.encode("utf-8"), "text/csv")},
    )
    assert up_res.status_code == 201
    dataset_id = up_res.json()["id"]

    scan_res = client.post(
        "/api/v1/alerts/scan",
        headers=headers,
        json={"dataset_id": dataset_id, "contamination": 0.05},
    )
    assert scan_res.status_code == 201
    scan_data = scan_res.json()
    assert scan_data["scanned_count"] == 21
    assert scan_data["anomalies_detected"] >= 1
    first_alert = scan_data["alerts"][0]
    assert first_alert["status"] == "open"
    assert "do not automatically classify fraud" in first_alert["disclaimer"]

    # List open alerts
    list_res = client.get("/api/v1/alerts?status=open", headers=headers)
    assert list_res.status_code == 200
    assert len(list_res.json()) >= 1

    # Review alert
    rev_res = client.patch(
        f"/api/v1/alerts/{first_alert['id']}/review",
        headers=headers,
        json={"status": "reviewed", "review_notes": "Verified high-income outlier."},
    )
    assert rev_res.status_code == 200
    assert rev_res.json()["status"] == "reviewed"
    assert rev_res.json()["review_notes"] == "Verified high-income outlier."
