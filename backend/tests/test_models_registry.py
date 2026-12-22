"""Integration tests for ML training pipeline, evaluation, and Model Registry API."""

import json
from pathlib import Path
import sys

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.bootstrap import ensure_admin_user

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from ml.training.train_models import run_training_pipeline  # noqa: E402


def _register_user(client: TestClient, email: str) -> str:
    res = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "full_name": "Registry Tester",
            "password": "StrongPassword123!",
        },
    )
    assert res.status_code == 201
    return str(res.json()["access_token"])


def test_training_pipeline_and_model_registry_api(
    client: TestClient, db_session: Session, tmp_path: Path, monkeypatch
) -> None:
    """Verify training produces 3 calibrated models and registry API syncs/activates them."""
    artifacts_dir = tmp_path / "artifacts"
    dataset_path = tmp_path / "credit_risk.csv"

    manifest = run_training_pipeline(
        dataset_path=dataset_path,
        artifacts_dir=artifacts_dir,
        version="v1.0.0-test",
        cv_splits=2,
        random_state=42,
    )

    assert len(manifest["models"]) == 3
    names = {m["model_name"] for m in manifest["models"]}
    assert names == {"logistic_regression", "random_forest", "xgboost"}
    assert (artifacts_dir / "active_model.joblib").exists()
    assert (artifacts_dir / "reference_stats.json").exists()

    for entry in manifest["models"]:
        tm = entry["test_metrics"]
        assert 0.5 <= tm["roc_auc"] <= 1.0
        assert 0.0 <= tm["brier_score"] <= 1.0
        assert set(tm["confusion_matrix"].keys()) == {"tn", "fp", "fn", "tp"}
        cal = entry["calibration_report"]
        assert cal["selected_method"] in ("sigmoid", "isotonic")
        assert set(cal["methods"].keys()) == {"uncalibrated", "sigmoid", "isotonic"}
        assert "ece" in cal["methods"]["sigmoid"]
        assert len(cal["methods"]["sigmoid"]["curve"]) > 0

    # Point registry service to tmp manifest for isolated API test
    import app.services.model_registry as reg_svc

    monkeypatch.setattr(
        reg_svc, "DEFAULT_MANIFEST_PATH", artifacts_dir / "registry_manifest.json"
    )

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
    analyst_token = _register_user(client, "analyst@asterion.dev")

    # Analyst cannot trigger sync
    forbidden_sync = client.post(
        "/api/v1/models/sync",
        headers={"Authorization": f"Bearer {analyst_token}"},
    )
    assert forbidden_sync.status_code == 403

    # Admin syncs manifest
    sync_res = client.post(
        "/api/v1/models/sync",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert sync_res.status_code == 200
    models = sync_res.json()
    assert len(models) == 3

    # Active model endpoint returns champion
    active_res = client.get(
        "/api/v1/models/active",
        headers={"Authorization": f"Bearer {analyst_token}"},
    )
    assert active_res.status_code == 200
    active_id = active_res.json()["id"]

    # Admin can switch active model
    other = next(m for m in models if m["id"] != active_id)
    act_res = client.post(
        f"/api/v1/models/{other['id']}/activate",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert act_res.status_code == 200
    assert act_res.json()["is_active"] is True
