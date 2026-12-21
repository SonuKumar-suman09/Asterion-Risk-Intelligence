"""Integration tests for CSV upload, validation, quality reports, and RBAC."""

from pathlib import Path

from fastapi.testclient import TestClient

from app.core.config import get_settings


def _register_and_get_token(client: TestClient, email: str) -> str:
    res = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "full_name": "Dataset Tester",
            "password": "StrongPassword123!",
        },
    )
    assert res.status_code == 201
    return str(res.json()["access_token"])


def test_csv_upload_quality_report_preview_and_delete(
    client: TestClient, tmp_path: Path, monkeypatch
) -> None:
    """Verify valid CSV upload computes quality metrics, preview rows, and cleans up on delete."""
    monkeypatch.setenv("UPLOAD_DIR", str(tmp_path / "uploads"))
    get_settings.cache_clear()

    # First user = admin, second = analyst1, third = analyst2
    _register_and_get_token(client, "admin@asterion.dev")
    token1 = _register_and_get_token(client, "analyst1@asterion.dev")
    token2 = _register_and_get_token(client, "analyst2@asterion.dev")

    csv_content = (
        "person_age,person_income,person_home_ownership,person_emp_length,"
        "loan_intent,loan_grade,loan_amnt,loan_int_rate,loan_percent_income,"
        "cb_person_default_on_file,cb_person_cred_hist_length,loan_status\n"
        "25,50000,RENT,3,PERSONAL,B,10000,11.5,0.20,N,4,0\n"
        "25,50000,RENT,3,PERSONAL,B,10000,11.5,0.20,N,4,0\n"
        "16,-100,OWN,,EDUCATION,A,5000,9.5,0.10,N,2,0\n"
    )

    upload_res = client.post(
        "/api/v1/datasets/upload",
        headers={"Authorization": f"Bearer {token1}"},
        files={"file": ("credit_sample.csv", csv_content.encode("utf-8"), "text/csv")},
        data={"name": "Q4 Credit Sample"},
    )
    assert upload_res.status_code == 201
    ds = upload_res.json()
    assert ds["name"] == "Q4 Credit Sample"
    assert ds["row_count"] == 3
    assert ds["column_count"] == 12
    assert ds["duplicate_count"] == 1
    assert ds["invalid_count"] == 1
    assert ds["quality_report"]["missing_by_column"]["person_emp_length"] == 1

    dataset_id = ds["id"]

    # Another analyst cannot access analyst1's dataset
    forbidden = client.get(
        f"/api/v1/datasets/{dataset_id}",
        headers={"Authorization": f"Bearer {token2}"},
    )
    assert forbidden.status_code == 403

    # Owner can inspect detail & preview rows
    detail_res = client.get(
        f"/api/v1/datasets/{dataset_id}?limit=2",
        headers={"Authorization": f"Bearer {token1}"},
    )
    assert detail_res.status_code == 200
    detail = detail_res.json()
    assert len(detail["columns"]) == 12
    assert len(detail["preview_rows"]) == 2
    assert detail["total_preview_rows"] == 3

    # Delete removes DB record and file
    del_res = client.delete(
        f"/api/v1/datasets/{dataset_id}",
        headers={"Authorization": f"Bearer {token1}"},
    )
    assert del_res.status_code == 204
    assert list((tmp_path / "uploads").glob("*.csv")) == []


def test_csv_validation_rejects_bad_uploads(client: TestClient) -> None:
    """Reject non-CSV files, empty files, and missing required schema columns."""
    token = _register_and_get_token(client, "validator@asterion.dev")
    headers = {"Authorization": f"Bearer {token}"}

    # Non-CSV
    res_ext = client.post(
        "/api/v1/datasets/upload",
        headers=headers,
        files={"file": ("script.py", b"print('hi')", "text/plain")},
    )
    assert res_ext.status_code == 400

    # Empty CSV
    res_empty = client.post(
        "/api/v1/datasets/upload",
        headers=headers,
        files={"file": ("empty.csv", b"", "text/csv")},
    )
    assert res_empty.status_code == 400

    # Missing required columns
    res_schema = client.post(
        "/api/v1/datasets/upload",
        headers=headers,
        files={"file": ("bad_cols.csv", b"col_a,col_b\n1,2\n", "text/csv")},
    )
    assert res_schema.status_code == 422
    assert "Missing required credit-risk schema columns" in res_schema.json()["detail"]

    # Schema endpoint works
    schema_res = client.get("/api/v1/datasets/schema", headers=headers)
    assert schema_res.status_code == 200
    assert len(schema_res.json()) == 12
