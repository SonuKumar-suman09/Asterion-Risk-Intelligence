"""Idempotent real-ML sample portfolio seeder for live demos and empty workspaces."""

from __future__ import annotations

import json
import sys
from pathlib import Path

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models.entities import Dataset, Prediction, User
from app.services.anomaly_service import run_isolation_forest_scan
from app.services.dataset_service import ingest_csv_bytes
from app.services.model_registry import DEFAULT_MANIFEST_PATH, sync_manifest_to_db
from app.services.prediction_service import predict_dataset_batch
from app.services.storage import get_storage_backend

REPO_ROOT = Path(__file__).resolve().parents[3]
SAMPLE_CSV_PATH = REPO_ROOT / "ml" / "data" / "sample_credit_risk.csv"
SAMPLE_DATASET_NAME = "Sample Credit Risk Portfolio (120 Rows)"
DEMO_EMAIL = "demo@asterion.dev"
DEMO_PASSWORD = "AsterionDemo@2026"


def _ensure_artifacts_exist() -> None:
    """Train ML artifacts if missing on disk (e.g., fresh container without .joblib files)."""
    if str(REPO_ROOT) not in sys.path:
        sys.path.insert(0, str(REPO_ROOT))
    if DEFAULT_MANIFEST_PATH.exists():
        manifest = json.loads(DEFAULT_MANIFEST_PATH.read_text(encoding="utf-8"))
        models = manifest.get("models", [])
        if isinstance(models, list):
            for entry in models:
                if entry.get("is_active"):
                    raw = str(entry.get("artifact_path", "")).replace("\\", "/")
                    if raw:
                        p = Path(raw)
                        if not p.is_absolute():
                            p = REPO_ROOT / p
                        if p.exists() or (REPO_ROOT / "ml" / "artifacts" / p.name).exists():
                            return
    from ml.training.train_models import run_training_pipeline

    run_training_pipeline(
        dataset_path=REPO_ROOT / "ml" / "data" / "credit_risk_dataset.csv",
        artifacts_dir=REPO_ROOT / "ml" / "artifacts",
        version="v1.0.0",
        cv_splits=3,
    )


def seed_sample_portfolio_for_user(
    db: Session, user: User
) -> tuple[Dataset, bool]:
    """Ingest bundled sample CSV idempotently, run real ML scoring, and scan anomalies."""
    storage = get_storage_backend()
    existing = db.scalar(
        select(Dataset)
        .where(
            Dataset.uploaded_by == user.id,
            Dataset.name == SAMPLE_DATASET_NAME,
        )
        .order_by(Dataset.created_at.desc())
        .limit(1)
    )
    if existing is not None and storage.exists(existing.file_path):
        has_preds = db.scalar(
            select(Prediction.id)
            .where(Prediction.dataset_id == existing.id)
            .limit(1)
        )
        if has_preds is None:
            _ensure_artifacts_exist()
            sync_manifest_to_db(db)
            predict_dataset_batch(dataset_id=existing.id, user=user, db=db)
        return existing, True

    if not SAMPLE_CSV_PATH.exists():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Bundled sample dataset is currently unavailable.",
        )

    _ensure_artifacts_exist()
    raw_bytes = SAMPLE_CSV_PATH.read_bytes()
    dataset = ingest_csv_bytes(
        raw_bytes=raw_bytes,
        filename="sample_credit_risk.csv",
        dataset_name=SAMPLE_DATASET_NAME,
        user=user,
        db=db,
    )
    sync_manifest_to_db(db)
    predict_dataset_batch(dataset_id=dataset.id, user=user, db=db)
    run_isolation_forest_scan(db=db, user=user, dataset_id=dataset.id)
    return dataset, False


def ensure_demo_workspace(db: Session) -> User:
    """Create the demo analyst account and pre-load a real scored portfolio if empty."""
    demo_user = db.scalar(select(User).where(User.email == DEMO_EMAIL))
    if demo_user is None:
        demo_user = User(
            email=DEMO_EMAIL,
            full_name="Asterion Demo Analyst",
            hashed_password=hash_password(DEMO_PASSWORD),
            role="analyst",
            is_active=True,
        )
        db.add(demo_user)
        db.commit()
        db.refresh(demo_user)

    has_dataset = db.scalar(
        select(Dataset.id).where(Dataset.uploaded_by == demo_user.id).limit(1)
    )
    if has_dataset is None and SAMPLE_CSV_PATH.exists():
        seed_sample_portfolio_for_user(db, demo_user)

    return demo_user
