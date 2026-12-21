"""Integration tests for What-If Scenario Simulator consistency and persistence."""

from pathlib import Path
import sys

import numpy as np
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
            "full_name": "Scenario Tester",
            "password": "StrongPassword123!",
        },
    )
    assert res.status_code == 201
    return str(res.json()["access_token"])


def test_scenario_simulation_matches_production_predictions(
    client: TestClient, tmp_path: Path, monkeypatch
) -> None:
    """Verify simulator uses the exact active pipeline and persists delta accurately."""
    artifacts_dir = tmp_path / "artifacts"
    run_training_pipeline(
        dataset_path=tmp_path / "train.csv",
        artifacts_dir=artifacts_dir,
        version="v1.0.0-sim",
        cv_splits=2,
        random_state=42,
    )

    import app.services.model_registry as reg_svc

    monkeypatch.setattr(
        reg_svc, "DEFAULT_MANIFEST_PATH", artifacts_dir / "registry_manifest.json"
    )

    _admin = _register_and_token(client, "admin@asterion.dev")
    token = _register_and_token(client, "analyst@asterion.dev")
    headers = {"Authorization": f"Bearer {token}"}

    baseline = {
        "person_age": 28,
        "person_income": 45000,
        "person_home_ownership": "RENT",
        "person_emp_length": 2.0,
        "loan_intent": "PERSONAL",
        "loan_grade": "D",
        "loan_amnt": 18000,
        "loan_int_rate": 16.5,
        "loan_percent_income": 0.40,
        "cb_person_default_on_file": "N",
        "cb_person_cred_hist_length": 4,
    }
    modified = {
        **baseline,
        "person_income": 85000,
        "loan_amnt": 10000,
        "loan_int_rate": 9.5,
        "loan_percent_income": 0.12,
        "loan_grade": "B",
    }

    # Score both via /predictions/single to cross-check exact equality
    p_base = client.post(
        "/api/v1/predictions/single", headers=headers, json=baseline
    ).json()
    p_mod = client.post(
        "/api/v1/predictions/single", headers=headers, json=modified
    ).json()

    sim_res = client.post(
        "/api/v1/scenarios",
        headers=headers,
        json={
            "name": "Debt Reduction Test",
            "baseline_features": baseline,
            "modified_features": modified,
        },
    )
    assert sim_res.status_code == 201
    sim = sim_res.json()

    assert np.isclose(sim["baseline_probability"], p_base["default_probability"], atol=1e-6)
    assert np.isclose(sim["modified_probability"], p_mod["default_probability"], atol=1e-6)
    assert np.isclose(
        sim["probability_delta"],
        sim["modified_probability"] - sim["baseline_probability"],
        atol=1e-6,
    )
    assert "not guaranteed financial outcomes" in sim["disclaimer"]

    hist = client.get("/api/v1/scenarios", headers=headers)
    assert hist.status_code == 200
    assert len(hist.json()) == 1
