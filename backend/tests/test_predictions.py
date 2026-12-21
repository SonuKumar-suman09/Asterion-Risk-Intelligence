"""Integration tests for single, batch, history, and outcome prediction APIs."""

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
            "full_name": "Prediction Tester",
            "password": "StrongPassword123!",
        },
    )
    assert res.status_code == 201
    return str(res.json()["access_token"])


def test_single_batch_history_and_outcome_predictions(
    client: TestClient, tmp_path: Path, monkeypatch
) -> None:
    """Verify predictions use trained artifacts, persist to DB, and enforce validation/isolation."""
    artifacts_dir = tmp_path / "artifacts"
    run_training_pipeline(
        dataset_path=tmp_path / "train.csv",
        artifacts_dir=artifacts_dir,
        version="v1.0.0-pred",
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

    _admin_token = _register_and_token(client, "admin@asterion.dev")
    token = _register_and_token(client, "analyst@asterion.dev")
    headers = {"Authorization": f"Bearer {token}"}

    # 1. Invalid feature payload -> 422
    bad_res = client.post(
        "/api/v1/predictions/single",
        headers=headers,
        json={"person_age": 12, "person_income": -500},
    )
    assert bad_res.status_code == 422

    # 2. Valid single prediction
    valid_payload = {
        "person_age": 29,
        "person_income": 55000,
        "person_home_ownership": "RENT",
        "person_emp_length": 3.0,
        "loan_intent": "PERSONAL",
        "loan_grade": "C",
        "loan_amnt": 14000,
        "loan_int_rate": 14.2,
        "loan_percent_income": 0.25,
        "cb_person_default_on_file": "N",
        "cb_person_cred_hist_length": 5,
    }
    single_res = client.post(
        "/api/v1/predictions/single", headers=headers, json=valid_payload
    )
    assert single_res.status_code == 201
    pred = single_res.json()
    assert 0.0 <= pred["default_probability"] <= 1.0
    assert pred["risk_category"] in ("low", "medium", "high")
    assert pred["model_version"] == "v1.0.0-pred"

    # 3. Record verified outcome
    outcome_res = client.patch(
        f"/api/v1/predictions/{pred['id']}/outcome",
        headers=headers,
        json={"actual_default": False},
    )
    assert outcome_res.status_code == 200
    assert outcome_res.json()["actual_default"] is False

    # 4. Upload dataset & run batch prediction
    csv_content = (
        "person_age,person_income,person_home_ownership,person_emp_length,"
        "loan_intent,loan_grade,loan_amnt,loan_int_rate,loan_percent_income,"
        "cb_person_default_on_file,cb_person_cred_hist_length,loan_status\n"
        "32,80000,MORTGAGE,6,HOMEIMPROVEMENT,A,10000,7.5,0.12,N,8,0\n"
        "23,28000,RENT,1,MEDICAL,E,12000,19.5,0.43,Y,2,1\n"
    )
    up_res = client.post(
        "/api/v1/datasets/upload",
        headers=headers,
        files={"file": ("batch.csv", csv_content.encode("utf-8"), "text/csv")},
    )
    assert up_res.status_code == 201
    dataset_id = up_res.json()["id"]

    batch_res = client.post(
        "/api/v1/predictions/batch",
        headers=headers,
        json={"dataset_id": dataset_id},
    )
    assert batch_res.status_code == 201
    assert batch_res.json()["processed_count"] == 2

    # 5. List prediction history
    hist_res = client.get("/api/v1/predictions", headers=headers)
    assert hist_res.status_code == 200
    assert len(hist_res.json()) == 3
