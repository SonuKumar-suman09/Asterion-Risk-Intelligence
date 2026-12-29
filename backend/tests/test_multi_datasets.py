"""Tests for multi-dataset profiles, schema detection, relational aggregation, and training."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from fastapi.testclient import TestClient

from ml.datasets import (
    aggregate_home_credit_tables,
    confirm_and_validate_dataset,
    inspect_csv_bytes,
)
from ml.training.train_profile import (
    prepare_profile_dataframe,
    train_models_for_profile,
)


def _lending_club_df(n: int = 80) -> pd.DataFrame:
    rng = np.random.default_rng(123)
    statuses = rng.choice(["Fully Paid", "Charged Off", "Current"], size=n, p=[0.6, 0.25, 0.15])
    return pd.DataFrame(
        {
            "id": np.arange(1000, 1000 + n),
            "loan_amnt": rng.integers(3000, 35000, size=n),
            "int_rate": np.round(rng.uniform(6.0, 24.0, size=n), 2),
            "installment": np.round(rng.uniform(100, 1100, size=n), 2),
            "annual_inc": rng.integers(30000, 180000, size=n),
            "dti": np.round(rng.uniform(2.0, 35.0, size=n), 2),
            "fico_range_low": rng.integers(640, 790, size=n),
            "open_acc": rng.integers(2, 20, size=n),
            "revol_bal": rng.integers(500, 35000, size=n),
            "revol_util": np.round(rng.uniform(5.0, 95.0, size=n), 1),
            "total_acc": rng.integers(5, 40, size=n),
            "term": rng.choice(["36 months", "60 months"], size=n),
            "grade": rng.choice(["A", "B", "C", "D"], size=n),
            "emp_length": rng.choice(["2 years", "5 years", "10+ years"], size=n),
            "home_ownership": rng.choice(["RENT", "MORTGAGE", "OWN"], size=n),
            "verification_status": rng.choice(["Verified", "Not Verified"], size=n),
            "purpose": rng.choice(["debt_consolidation", "credit_card", "home_improvement"], size=n),
            # Post-origination leakage columns
            "total_pymnt": rng.uniform(0, 30000, size=n),
            "recoveries": np.where(statuses == "Charged Off", 1200.0, 0.0),
            "loan_status": statuses,
        }
    )


def test_lending_club_detection_target_window_and_leakage_exclusion(tmp_path: Path) -> None:
    """Verify LendingClub detection, Current-loan exclusion, and leakage column removal."""
    df = _lending_club_df(90)
    inspected = inspect_csv_bytes(df.to_csv(index=False).encode("utf-8"))
    assert inspected["detected_profile_id"] == "lending_club"
    assert "total_pymnt" in inspected["leakage_warnings"]
    assert "recoveries" in inspected["leakage_warnings"]

    validated = confirm_and_validate_dataset(df, profile_id="lending_club")
    assert validated["is_compatible_with_profile"] is True
    assert validated["target_summary"]["excluded_ambiguous_count"] > 0

    X, y, num_cols, cat_cols, prep = prepare_profile_dataframe(df, profile_id="lending_club")
    assert "total_pymnt" not in X.columns
    assert "recoveries" not in X.columns
    assert "id" not in X.columns
    assert prep["excluded_ambiguous_target_rows"] == validated["target_summary"]["excluded_ambiguous_count"]
    assert set(y.unique()).issubset({0, 1})

    manifest = train_models_for_profile(
        df, profile_id="lending_club", artifacts_dir=tmp_path / "lc_artifacts", cv_splits=2
    )
    assert manifest["profile_id"] == "lending_club"
    assert len(manifest["models"]) == 3


def test_home_credit_relational_aggregation_blocks_future_leakage() -> None:
    """Verify Home Credit adapter filters DAYS_CREDIT <= 0 and DAYS_DECISION <= 0."""
    apps = pd.DataFrame(
        {
            "SK_ID_CURR": [1, 2],
            "AMT_INCOME_TOTAL": [150000.0, 90000.0],
            "AMT_CREDIT": [300000.0, 180000.0],
            "TARGET": [0, 1],
        }
    )
    bureau = pd.DataFrame(
        {
            "SK_ID_CURR": [1, 1, 2],
            "DAYS_CREDIT": [-120, 15, -30],  # 15 is future relative to application and must be dropped
            "CREDIT_ACTIVE": ["Active", "Active", "Closed"],
            "AMT_CREDIT_SUM_DEBT": [10000.0, 999999.0, 5000.0],
            "AMT_CREDIT_SUM_OVERDUE": [0.0, 50000.0, 0.0],
        }
    )
    prev_app = pd.DataFrame(
        {
            "SK_ID_CURR": [1, 2, 2],
            "DAYS_DECISION": [-60, -10, 5],  # 5 is future and must be dropped
            "NAME_CONTRACT_STATUS": ["Approved", "Refused", "Approved"],
            "AMT_CREDIT": [50000.0, 20000.0, 800000.0],
        }
    )

    merged = aggregate_home_credit_tables(apps, bureau_df=bureau, previous_app_df=prev_app)
    row1 = merged.loc[merged["SK_ID_CURR"] == 1].iloc[0]
    row2 = merged.loc[merged["SK_ID_CURR"] == 2].iloc[0]
    assert row1["BUREAU_CREDIT_COUNT"] == 1
    assert row1["BUREAU_DEBT_SUM"] == 10000.0
    assert row2["PREV_APP_COUNT"] == 1
    assert row2["PREV_REFUSED_COUNT"] == 1


def test_onboarding_api_profiles_inspect_and_incompatible_batch_guard(
    client: TestClient,
) -> None:
    """Verify /datasets/profiles, /datasets/inspect, and 422 guard on incompatible batch scoring."""
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "multidataset@asterion.dev",
            "full_name": "Multi Dataset Tester",
            "password": "StrongPassword123!",
        },
    )
    assert reg.status_code == 201
    auth_headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}
    prof_res = client.get("/api/v1/datasets/profiles", headers=auth_headers)
    assert prof_res.status_code == 200
    profile_ids = {p["profile_id"] for p in prof_res.json()}
    assert {"credit_risk_v1", "lending_club", "uci_credit_card", "home_credit_default"}.issubset(profile_ids)

    df = _lending_club_df(25)
    csv_bytes = df.to_csv(index=False).encode("utf-8")

    inspect_res = client.post(
        "/api/v1/datasets/inspect",
        headers=auth_headers,
        files={"file": ("lc_sample.csv", csv_bytes, "text/csv")},
    )
    assert inspect_res.status_code == 200
    inspect_body = inspect_res.json()
    assert inspect_body["detected_profile_id"] == "lending_club"
    assert "total_pymnt" in inspect_body["leakage_warnings"]

    upload_res = client.post(
        "/api/v1/datasets/upload",
        headers=auth_headers,
        files={"file": ("lc_sample.csv", csv_bytes, "text/csv")},
        data={
            "name": "LendingClub QA",
            "profile_id": "lending_club",
            "target_column": "loan_status",
        },
    )
    assert upload_res.status_code == 201
    uploaded = upload_res.json()
    assert uploaded["profile_id"] == "lending_club"

    # Incompatible schema batch prediction against credit_risk_v1 active model must fail explicitly with 422
    batch_res = client.post(
        "/api/v1/predictions/batch",
        headers=auth_headers,
        json={"dataset_id": uploaded["id"]},
    )
    assert batch_res.status_code == 422
