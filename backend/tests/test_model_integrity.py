"""Tests verifying strict model artifact existence, SHA-256 checksum, and version matching."""

from pathlib import Path
import sys

import joblib
import pytest
from fastapi import HTTPException
from sqlalchemy.orm import Session

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.services.model_registry import get_active_model, sync_manifest_to_db  # noqa: E402
from app.services.prediction_service import load_model_bundle  # noqa: E402
from ml.training.train_models import run_training_pipeline  # noqa: E402


def test_strict_model_integrity_rejects_missing_tampered_or_mismatched_artifacts(
    db_session: Session, tmp_path: Path
) -> None:
    """Verify no silent fallback on missing artifact, checksum mismatch, or version mismatch."""
    artifacts_dir = tmp_path / "artifacts"
    manifest = run_training_pipeline(
        dataset_path=tmp_path / "train.csv",
        artifacts_dir=artifacts_dir,
        version="v1.0.0-int",
        cv_splits=2,
        random_state=42,
    )
    assert all("artifact_sha256" in m for m in manifest["models"])

    sync_manifest_to_db(db_session, artifacts_dir / "registry_manifest.json")
    active = get_active_model(db_session)
    assert active is not None

    # 1. Valid bundle loads cleanly
    bundle = load_model_bundle(active)
    assert bundle["model_name"] == active.model_name
    assert bundle["version"] == active.version

    # 2. Bundle metadata mismatch -> 503
    original_path = Path(active.artifact_path)
    tampered_bundle = dict(bundle)
    tampered_bundle["version"] = "v9.9.9-wrong"
    wrong_ver_path = tmp_path / "wrong_ver.joblib"
    joblib.dump(tampered_bundle, wrong_ver_path)
    active.artifact_path = str(wrong_ver_path)
    active.feature_schema = {**active.feature_schema, "artifact_sha256": None}
    with pytest.raises(HTTPException) as exc_ver:
        load_model_bundle(active)
    assert exc_ver.value.status_code == 503
    assert "metadata mismatch" in exc_ver.value.detail

    # 3. Checksum mismatch -> 503
    active.artifact_path = str(original_path)
    active.feature_schema = {**active.feature_schema, "artifact_sha256": "0" * 64}
    with pytest.raises(HTTPException) as exc_sha:
        load_model_bundle(active)
    assert exc_sha.value.status_code == 503
    assert "checksum mismatch" in exc_sha.value.detail

    # 4. Missing artifact -> 503 (never falls back to active_model.joblib)
    active.artifact_path = str(tmp_path / "nonexistent_model.joblib")
    with pytest.raises(HTTPException) as exc_miss:
        load_model_bundle(active)
    assert exc_miss.value.status_code == 503
    assert "Refusing silent fallback" in exc_miss.value.detail
