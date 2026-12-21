"""Integration tests for Executive Overview, Portfolio Analytics, and CSV export."""

from pathlib import Path
import sys

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from ml.training.train_models import run_training_pipeline  # noqa: E402


def _register_and_token(client: TestClient, email: str) -> str:
    res = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "full_name": "Analytics Tester",
            "password": "StrongPassword123!",
        },
    )
    assert res.status_code == 201
    return str(res.json()["access_token"])


def test_overview_portfolio_and_csv_export(
    client: TestClient, tmp_path: Path, monkeypatch
) -> None:
    """Verify analytics return honest empty states when empty and real metrics after scoring."""
    artifacts_dir = tmp_path / "artifacts"
    run_training_pipeline(
        dataset_path=tmp_path / "train.csv",
        artifacts_dir=artifacts_dir,
        version="v1.0.0-ana",
        cv_splits=2,
        random_state=42,
    )

    import app.services.model_registry as reg_svc

    monkeypatch.setattr(
        reg_svc, "DEFAULT_MANIFEST_PATH", artifacts_dir / "registry_manifest.json"
    )
    monkeypatch.setenv("UPLOAD_DIR", str(tmp_path / "uploads"))
    from app.core.config import get_settings

    get_settings.cache_clear()

    _admin = _register_and_token(client, "admin@asterion.dev")
    token = _register_and_token(client, "analyst@asterion.dev")
    headers = {"Authorization": f"Bearer {token}"}

    # Empty state check
    empty_ov = client.get("/api/v1/analytics/overview", headers=headers)
    assert empty_ov.status_code == 200
    assert empty_ov.json()["total_applications"] == 0
    assert empty_ov.json()["avg_predicted_default_probability"] is None
    assert empty_ov.json()["verified_default_rate"] is None

    # Upload dataset and score 3 rows
    csv_content = (
        "person_age,person_income,person_home_ownership,person_emp_length,"
        "loan_intent,loan_grade,loan_amnt,loan_int_rate,loan_percent_income,"
        "cb_person_default_on_file,cb_person_cred_hist_length,loan_status\n"
        "32,85000,MORTGAGE,6,HOMEIMPROVEMENT,A,10000,7.5,0.12,N,8,0\n"
        "24,32000,RENT,1,MEDICAL,E,12000,19.5,0.38,Y,2,1\n"
        "29,55000,OWN,4,PERSONAL,B,8000,10.5,0.15,N,5,0\n"
    )
    up_res = client.post(
        "/api/v1/datasets/upload",
        headers=headers,
        files={"file": ("portfolio.csv", csv_content.encode("utf-8"), "text/csv")},
    )
    assert up_res.status_code == 201
    dataset_id = up_res.json()["id"]

    batch_res = client.post(
        "/api/v1/predictions/batch",
        headers=headers,
        json={"dataset_id": dataset_id},
    )
    assert batch_res.status_code == 201

    ov = client.get("/api/v1/analytics/overview", headers=headers).json()
    assert ov["total_applications"] == 3
    assert ov["verified_outcome_count"] == 3
    assert round(ov["verified_default_rate"], 4) == round(1 / 3, 4)
    assert ov["active_model"]["model_version"] if "model_version" in ov["active_model"] else ov["active_model"]["version"] == "v1.0.0-ana"

    port = client.get(
        f"/api/v1/analytics/portfolio?dataset_id={dataset_id}", headers=headers
    ).json()
    assert port["total_records"] == 3
    assert len(port["correlation_matrix"]) > 0
    assert len(port["loan_grade_analysis"]) == 3

    csv_res = client.get("/api/v1/analytics/export.csv", headers=headers)
    assert csv_res.status_code == 200
    assert "text/csv" in csv_res.headers["content-type"]
    lines = csv_res.text.strip().splitlines()
    assert len(lines) == 4  # header + 3 predictions
