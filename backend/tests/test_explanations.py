"""Integration tests verifying SHAP explanations match exact model predictions."""

from pathlib import Path
import sys

import joblib
import numpy as np
import pandas as pd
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
            "full_name": "SHAP Tester",
            "password": "StrongPassword123!",
        },
    )
    assert res.status_code == 201
    return str(res.json()["access_token"])


def test_shap_local_and_global_match_exact_model(
    client: TestClient, tmp_path: Path, monkeypatch
) -> None:
    """Verify SHAP base_value + sum(shap_values) matches exact model decision output."""
    artifacts_dir = tmp_path / "artifacts"
    run_training_pipeline(
        dataset_path=tmp_path / "train.csv",
        artifacts_dir=artifacts_dir,
        version="v1.0.0-shap",
        cv_splits=2,
        random_state=42,
    )

    import app.services.model_registry as reg_svc

    monkeypatch.setattr(
        reg_svc, "DEFAULT_MANIFEST_PATH", artifacts_dir / "registry_manifest.json"
    )

    _admin_token = _register_and_token(client, "admin@asterion.dev")
    token1 = _register_and_token(client, "analyst1@asterion.dev")
    token2 = _register_and_token(client, "analyst2@asterion.dev")

    payload = {
        "person_age": 26,
        "person_income": 42000,
        "person_home_ownership": "RENT",
        "person_emp_length": 2.0,
        "loan_intent": "VENTURE",
        "loan_grade": "D",
        "loan_amnt": 15000,
        "loan_int_rate": 16.5,
        "loan_percent_income": 0.36,
        "cb_person_default_on_file": "Y",
        "cb_person_cred_hist_length": 3,
    }
    pred_res = client.post(
        "/api/v1/predictions/single",
        headers={"Authorization": f"Bearer {token1}"},
        json=payload,
    )
    assert pred_res.status_code == 201
    pred = pred_res.json()

    # Unauthorized user cannot read another analyst's explanation
    forbidden = client.get(
        f"/api/v1/explanations/{pred['id']}",
        headers={"Authorization": f"Bearer {token2}"},
    )
    assert forbidden.status_code == 403

    # Local explanation matches exact model & input
    exp_res = client.get(
        f"/api/v1/explanations/{pred['id']}",
        headers={"Authorization": f"Bearer {token1}"},
    )
    assert exp_res.status_code == 200
    exp = exp_res.json()
    assert exp["model_name"] == pred["model_name"]
    assert exp["model_version"] == pred["model_version"]
    assert "do not represent causal relationships" in exp["disclaimer"]

    # Verify additive SHAP property: base_value + sum(shap_values) == model margin
    bundle = joblib.load(artifacts_dir / f"{pred['model_name']}_{pred['model_version']}.joblib")
    base_pipeline = bundle["base_pipeline"]
    X_t = base_pipeline.named_steps["preprocessor"].transform(pd.DataFrame([payload]))
    clf = base_pipeline.named_steps["classifier"]

    shap_sum = exp["base_value"] + sum(c["shap_value"] for c in exp["contributions"])
    if hasattr(clf, "decision_function"):
        expected_margin = float(clf.decision_function(X_t)[0])
        assert np.isclose(shap_sum, expected_margin, atol=1e-3)

    # Global importance endpoint returns ranked features
    global_res = client.get(
        "/api/v1/explanations/global/importance?sample_size=50",
        headers={"Authorization": f"Bearer {token1}"},
    )
    assert global_res.status_code == 200
    g = global_res.json()
    assert len(g["features"]) > 0
    assert g["features"][0]["mean_abs_shap"] >= g["features"][-1]["mean_abs_shap"]
