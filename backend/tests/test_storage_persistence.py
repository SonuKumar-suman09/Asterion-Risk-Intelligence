"""Tests for persistent dataset storage abstraction and restart durability."""

from pathlib import Path

from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.services.storage import LocalStorageBackend, get_storage_backend


def test_local_storage_put_get_exists_delete(tmp_path: Path) -> None:
    """Verify LocalStorageBackend stores, retrieves, and cleans up files safely."""
    backend = LocalStorageBackend(tmp_path / "store")
    ref = backend.put_bytes("sample.csv", b"a,b\n1,2\n")
    assert ref == "local://sample.csv"
    assert backend.exists(ref)
    assert backend.get_bytes(ref) == b"a,b\n1,2\n"
    backend.delete(ref)
    assert not backend.exists(ref)


def test_dataset_persists_across_settings_reload(
    client: TestClient, tmp_path: Path, monkeypatch
) -> None:
    """Simulate a service restart by clearing settings cache and re-reading uploaded dataset."""
    upload_dir = tmp_path / "persistent_uploads"
    monkeypatch.setenv("UPLOAD_DIR", str(upload_dir))
    monkeypatch.setenv("STORAGE_BACKEND", "local")
    get_settings.cache_clear()

    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "storage@asterion.dev",
            "full_name": "Storage Tester",
            "password": "StrongPassword123!",
        },
    )
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    csv_content = (
        "person_age,person_income,person_home_ownership,person_emp_length,"
        "loan_intent,loan_grade,loan_amnt,loan_int_rate,loan_percent_income,"
        "cb_person_default_on_file,cb_person_cred_hist_length,loan_status\n"
        "30,65000,RENT,4,PERSONAL,B,12000,11.0,0.18,N,5,0\n"
    )
    up = client.post(
        "/api/v1/datasets/upload",
        headers=headers,
        files={"file": ("persist.csv", csv_content.encode("utf-8"), "text/csv")},
    )
    assert up.status_code == 201
    ds_id = up.json()["id"]

    # Simulate restart by clearing cached settings and re-instantiating storage backend
    get_settings.cache_clear()
    storage = get_storage_backend()
    assert storage.exists(f"local://{ds_id}.csv")

    detail = client.get(f"/api/v1/datasets/{ds_id}", headers=headers)
    assert detail.status_code == 200
    assert len(detail.json()["preview_rows"]) == 1
