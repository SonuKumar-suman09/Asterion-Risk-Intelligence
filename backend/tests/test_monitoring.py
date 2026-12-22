"""Integration tests for PSI drift, live verified performance, and fairness evaluation."""

from pathlib import Path
import sys

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.services.monitoring_service import compute_psi  # noqa: E402
from ml.training.train_models import run_training_pipeline  # noqa: E402


def _register_and_token(client: TestClient, email: str) -> str:
    res = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "full_name": "Monitoring Tester",
            "password": "StrongPassword123!",
        },
    )
    assert res.status_code == 201
    return str(res.json()["access_token"])


def test_psi_calculation_properties() -> None:
    """Identical distributions yield PSI ~ 0; shifted distributions yield high PSI."""
    identical = compute_psi([0.2, 0.3, 0.5], [0.2, 0.3, 0.5])
    assert identical == 0.0

    shifted = compute_psi([0.5, 0.3, 0.2], [0.1, 0.2, 0.7])
    assert shifted > 0.25


def test_monitoring_overview_drift_and_verified_performance(
    client: TestClient, tmp_path: Path, monkeypatch
) -> None:
    """Verify live_performance is None without labels and populated once verified labels exist."""
    artifacts_dir = tmp_path / "artifacts"
    run_training_pipeline(
        dataset_path=tmp_path / "train.csv",
        artifacts_dir=artifacts_dir,
        version="v1.0.0-mon",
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

    _admin = _register_and_token(client, "admin@asterion.dev")
    token = _register_and_token(client, "analyst@asterion.dev")
    headers = {"Authorization": f"Bearer {token}"}

    # Score 1 application without verified outcome -> live_performance must be None
    client.post(
        "/api/v1/predictions/single",
        headers=headers,
        json={
            "person_age": 30,
            "person_income": 60000,
            "person_home_ownership": "RENT",
            "person_emp_length": 4.0,
            "loan_intent": "PERSONAL",
            "loan_grade": "B",
            "loan_amnt": 10000,
            "loan_int_rate": 10.5,
            "loan_percent_income": 0.17,
            "cb_person_default_on_file": "N",
            "cb_person_cred_hist_length": 5,
        },
    )

    ov_unverified = client.get("/api/v1/monitoring/overview", headers=headers).json()
    assert ov_unverified["prediction_volume_total"] == 1
    assert ov_unverified["live_performance"] is None
    assert len(ov_unverified["fairness_evaluation"]) >= 2

    # Upload & score 5+ rows with verified loan_status labels -> live_performance populated
    csv_rows = [
        "person_age,person_income,person_home_ownership,person_emp_length,"
        "loan_intent,loan_grade,loan_amnt,loan_int_rate,loan_percent_income,"
        "cb_person_default_on_file,cb_person_cred_hist_length,loan_status",
        "32,85000,MORTGAGE,6,HOMEIMPROVEMENT,A,10000,7.5,0.12,N,8,0",
        "24,28000,RENT,1,MEDICAL,E,12000,19.5,0.43,Y,2,1",
        "29,55000,OWN,4,PERSONAL,B,8000,10.5,0.15,N,5,0",
        "22,25000,RENT,0.5,VENTURE,F,11000,21.0,0.44,Y,2,1",
        "40,95000,MORTGAGE,10,EDUCATION,A,15000,7.0,0.16,N,12,0",
    ]
    up = client.post(
        "/api/v1/datasets/upload",
        headers=headers,
        files={"file": ("mon.csv", ("\n".join(csv_rows) + "\n").encode(), "text/csv")},
    ).json()
    client.post(
        "/api/v1/predictions/batch",
        headers=headers,
        json={"dataset_id": up["id"]},
    )

    ov_verified = client.get("/api/v1/monitoring/overview", headers=headers).json()
    assert ov_verified["verified_outcome_count"] == 5
    assert ov_verified["live_performance"] is not None
    assert ov_verified["live_performance"]["roc_auc"] is not None
    assert "person_home_ownership" in ov_verified["fairness_summary"]
    assert any(row["tpr"] is not None for row in ov_verified["fairness_evaluation"])

    drift = client.get("/api/v1/monitoring/drift", headers=headers).json()
    assert drift["current_sample_count"] == 6
    assert drift["sample_size_warning"] is not None
    assert drift["prediction_drift_psi"] is not None
    assert len(drift["features"]) > 0
    assert drift["overall_psi"] is not None

    # Historical snapshot capture & listing
    snap_res = client.post("/api/v1/monitoring/snapshots", headers=headers)
    assert snap_res.status_code == 201
    snap = snap_res.json()
    assert snap["reference_dataset_version"] == "credit_risk_v1"
    assert snap["current_sample_count"] == 6
    assert snap["verified_roc_auc"] is not None

    snaps_list = client.get("/api/v1/monitoring/snapshots", headers=headers)
    assert snaps_list.status_code == 200
    assert len(snaps_list.json()) == 1

    # Cost optimization threshold sweep on verified outcomes
    cost_res = client.post(
        "/api/v1/monitoring/cost-optimization",
        headers=headers,
        json={"cost_fp_inr": 2000, "cost_fn_inr": 60000},
    )
    assert cost_res.status_code == 200
    cost_data = cost_res.json()
    assert cost_data["available"] is True
    assert cost_data["verified_sample_count"] == 5
    assert len(cost_data["thresholds"]) == 17
    assert cost_data["optimal_threshold"] is not None
    assert "not actual financial losses" in cost_data["disclaimer"]
