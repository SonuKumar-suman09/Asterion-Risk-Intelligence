"""Model registry service for syncing ML artifacts and managing active models."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import UUID

import joblib
from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models.entities import ModelMetric, ModelVersion

REPO_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_MANIFEST_PATH = REPO_ROOT / "ml" / "artifacts" / "registry_manifest.json"


def sync_manifest_to_db(
    db: Session,
    manifest_path: Path = DEFAULT_MANIFEST_PATH,
) -> list[ModelVersion]:
    """Read `registry_manifest.json` and upsert ModelVersion + ModelMetric rows."""
    if not manifest_path.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Model registry manifest not found. Run ML training first.",
        )

    manifest: dict[str, Any] = json.loads(
        manifest_path.read_text(encoding="utf-8")
    )
    entries = manifest.get("models", [])
    synced: list[ModelVersion] = []

    for entry in entries:
        model_name = entry["model_name"]
        version = entry["version"]

        existing = db.scalar(
            select(ModelVersion)
            .where(
                ModelVersion.model_name == model_name,
                ModelVersion.version == version,
            )
            .options(selectinload(ModelVersion.metrics))
        )

        trained_at = datetime.fromisoformat(entry["trained_at"])
        if trained_at.tzinfo is None:
            trained_at = trained_at.replace(tzinfo=timezone.utc)

        feature_schema = dict(entry["feature_schema"])
        if entry.get("artifact_sha256"):
            feature_schema["artifact_sha256"] = entry["artifact_sha256"]

        if existing is None:
            mv = ModelVersion(
                model_name=model_name,
                version=version,
                artifact_path=entry["artifact_path"],
                feature_schema=feature_schema,
                hyperparameters=entry["hyperparameters"],
                calibration_report=entry.get("calibration_report", {}),
                is_active=bool(entry.get("is_active", False)),
                trained_at=trained_at,
            )
            db.add(mv)
            db.flush()

            tm = entry["test_metrics"]
            db.add(
                ModelMetric(
                    model_version_id=mv.id,
                    split="test",
                    accuracy=tm["accuracy"],
                    precision_score=tm["precision_score"],
                    recall_score=tm["recall_score"],
                    f1_score=tm["f1_score"],
                    roc_auc=tm["roc_auc"],
                    pr_auc=tm["pr_auc"],
                    log_loss=tm["log_loss"],
                    brier_score=tm.get("brier_score"),
                    confusion_matrix=tm["confusion_matrix"],
                )
            )
            synced.append(mv)
        else:
            existing.artifact_path = entry["artifact_path"]
            existing.feature_schema = feature_schema
            existing.hyperparameters = entry["hyperparameters"]
            existing.calibration_report = entry.get("calibration_report", {})
            existing.is_active = bool(entry.get("is_active", existing.is_active))
            synced.append(existing)

    db.commit()
    return list_registered_models(db)


def list_registered_models(db: Session) -> list[ModelVersion]:
    """List all registered model versions with their evaluation metrics."""
    stmt = (
        select(ModelVersion)
        .options(selectinload(ModelVersion.metrics))
        .order_by(ModelVersion.trained_at.desc(), ModelVersion.model_name.asc())
    )
    return list(db.scalars(stmt).all())


def get_active_model(db: Session) -> ModelVersion | None:
    """Return the currently active ModelVersion, auto-syncing manifest if DB is empty."""
    active = db.scalar(
        select(ModelVersion)
        .where(ModelVersion.is_active.is_(True))
        .options(selectinload(ModelVersion.metrics))
    )
    if active is None and DEFAULT_MANIFEST_PATH.exists():
        models = sync_manifest_to_db(db, DEFAULT_MANIFEST_PATH)
        for m in models:
            if m.is_active:
                return m
    return active


def activate_model_version(db: Session, model_id: UUID) -> ModelVersion:
    """Set a specific ModelVersion as active and update `active_model.joblib`."""
    target = db.scalar(
        select(ModelVersion)
        .where(ModelVersion.id == model_id)
        .options(selectinload(ModelVersion.metrics))
    )
    if target is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Model version not found.",
        )

    all_models = db.scalars(select(ModelVersion)).all()
    for m in all_models:
        m.is_active = m.id == target.id

    artifact_path = Path(target.artifact_path)
    if not artifact_path.is_absolute():
        artifact_path = REPO_ROOT / artifact_path
    if not artifact_path.exists():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Model artifact missing for {target.model_name} ({target.version}).",
        )
    bundle = joblib.load(artifact_path)
    joblib.dump(bundle, REPO_ROOT / "ml" / "artifacts" / "active_model.joblib")

    db.commit()
    db.refresh(target)
    return target
