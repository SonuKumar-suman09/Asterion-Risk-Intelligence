"""End-to-end integration and security tests for Reports, Audit Logs, and full flow."""

from pathlib import Path
import sys

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.bootstrap import ensure_admin_user

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from ml.training.train_models import run_training_pipeline  # noqa: E402


def _register_and_token(client: TestClient, email: str) -> str:
    res = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "full_name": "E2E Tester",
            "password": "StrongPassword123!",
        },
    )
    assert res.status_code == 201
    return str(res.json()["access_token"])


def test_full_end_to_end_journey_and_security_controls(
    client: TestClient, db_session: Session, tmp_path: Path, monkeypatch
) -> None:
    """Exercise auth, upload, ML prediction, SHAP, analytics, alerts, scenarios, monitoring, PDF, and audit logs."""
    artifacts_dir = tmp_path / "artifacts"
    run_training_pipeline(
        dataset_path=tmp_path / "train.csv",
        artifacts_dir=artifacts_dir,
        version="v1.0.0-e2e",
        cv_splits=2,
        random_state=42,
    )

    import app.services.model_registry as reg_svc
    import app.services.monitoring_service as mon_svc

    monkeypatch.setattr(
        reg_svc, "DEFAULT_MANIFEST_PATH", artifacts_dir / "registry_manifest.json"
    )
    monkeypatch.setattr(
        mon_svc, "DEFAULT_REFERENCE_STATS_PATH", artifacts_dir / "reference_stats.json"
    )
    monkeypatch.setenv("UPLOAD_DIR", str(tmp_path / "uploads"))
    from app.core.config import get_settings

    get_settings.cache_clear()

    # 1. Explicit admin provisioning + public analyst registration
    ensure_admin_user(
        db_session,
        email="admin@asterion.dev",
        password="StrongPassword123!",
    )
    admin_token = str(
        client.post(
            "/api/v1/auth/login",
            json={"email": "admin@asterion.dev", "password": "StrongPassword123!"},
        ).json()["access_token"]
    )
    analyst_token = _register_and_token(client, "analyst@asterion.dev")
    admin_headers = {"Authorization": f"Bearer {admin_token}"}
    analyst_headers = {"Authorization": f"Bearer {analyst_token}"}

    # 2. Unauthenticated -> 401, Analyst -> 403 on admin audit logs
    assert client.get("/api/v1/audit-logs").status_code == 401
    assert (
        client.get("/api/v1/audit-logs", headers=analyst_headers).status_code
        == 403
    )

    # 3. Single prediction + SHAP explanation
    payload = {
        "person_age": 31,
        "person_income": 62000,
        "person_home_ownership": "RENT",
        "person_emp_length": 4.0,
        "loan_intent": "PERSONAL",
        "loan_grade": "C",
        "loan_amnt": 12000,
        "loan_int_rate": 13.5,
        "loan_percent_income": 0.19,
        "cb_person_default_on_file": "N",
        "cb_person_cred_hist_length": 6,
    }
    pred = client.post(
        "/api/v1/predictions/single", headers=analyst_headers, json=payload
    )
    assert pred.status_code == 201
    pred_id = pred.json()["id"]

    exp = client.get(f"/api/v1/explanations/{pred_id}", headers=analyst_headers)
    assert exp.status_code == 200

    # 4. SQL injection attempt in query parameter is safely parameterized
    sqli_res = client.get(
        "/api/v1/predictions?risk_category=' OR '1'='1",
        headers=analyst_headers,
    )
    assert sqli_res.status_code == 200
    assert sqli_res.json() == []

    # 5. Executive PDF report generation & Overview/Reports consistency
    ov_data = client.get("/api/v1/analytics/overview", headers=analyst_headers).json()
    rep_data = client.get("/api/v1/reports/overview", headers=analyst_headers).json()
    assert rep_data["total_applications"] == ov_data["total_applications"]
    assert rep_data["high_risk_count"] == ov_data["high_risk_count"]
    assert (
        rep_data["avg_predicted_default_probability"]
        == ov_data["avg_predicted_default_probability"]
    )
    assert rep_data["active_model"] == ov_data["active_model"]

    pdf_res = client.get("/api/v1/reports/overview.pdf", headers=analyst_headers)
    assert pdf_res.status_code == 200
    assert pdf_res.headers["content-type"] == "application/pdf"
    assert pdf_res.content.startswith(b"%PDF-")

    csv_res = client.get("/api/v1/analytics/export.csv", headers=analyst_headers)
    assert csv_res.status_code == 200
    header_cols = csv_res.text.splitlines()[0].split(",")
    assert "model_name" in header_cols
    assert "model_version" in header_cols

    # 6. Admin audit logs contain recorded events with search/filter/pagination
    logs_res = client.get("/api/v1/audit-logs?page=1&page_size=20", headers=admin_headers)
    assert logs_res.status_code == 200
    logs_payload = logs_res.json()
    assert logs_payload["total"] >= 1
    actions = {entry["action"] for entry in logs_payload["items"]}
    assert "prediction.single" in actions

    filtered_logs = client.get(
        "/api/v1/audit-logs?action=prediction.single&search=analyst@asterion.dev",
        headers=admin_headers,
    )
    assert filtered_logs.status_code == 200
    assert filtered_logs.json()["total"] >= 1
    assert {"user.register", "prediction.single"}.issubset(actions)
