"""Inference service loading trained joblib pipelines for predictions."""

from __future__ import annotations

import hashlib
import io
import sys
from pathlib import Path
from typing import Any
from uuid import UUID

import joblib
import pandas as pd
from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.entities import Dataset, ModelVersion, Prediction, User
from app.services.model_registry import REPO_ROOT, get_active_model
from app.services.storage import get_storage_backend

REQUIRED_FEATURE_ORDER = [
    "person_age",
    "person_income",
    "person_home_ownership",
    "person_emp_length",
    "loan_intent",
    "loan_grade",
    "loan_amnt",
    "loan_int_rate",
    "loan_percent_income",
    "cb_person_default_on_file",
    "cb_person_cred_hist_length",
]


def categorize_risk(probability: float) -> str:
    """Map predicted default probability to documented risk tiers."""
    if probability < 0.25:
        return "low"
    if probability < 0.55:
        return "medium"
    return "high"


def load_model_bundle(model_version: ModelVersion) -> dict[str, Any]:
    """Load serialized joblib bundle with strict existence, SHA-256, and version checks."""
    if str(REPO_ROOT) not in sys.path:
        sys.path.insert(0, str(REPO_ROOT))
    raw_path = model_version.artifact_path.replace("\\", "/")
    artifact_path = Path(raw_path)
    if not artifact_path.is_absolute():
        artifact_path = REPO_ROOT / artifact_path
    elif not artifact_path.exists() and "ml/artifacts/" in raw_path:
        artifact_path = REPO_ROOT / "ml" / "artifacts" / Path(raw_path).name

    if not artifact_path.exists():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                f"Model artifact not found for {model_version.model_name} "
                f"({model_version.version}). Refusing silent fallback."
            ),
        )

    expected_sha = (model_version.feature_schema or {}).get("artifact_sha256")
    if expected_sha:
        actual_sha = hashlib.sha256(artifact_path.read_bytes()).hexdigest()
        if actual_sha != expected_sha:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=(
                    f"Model artifact checksum mismatch for {model_version.model_name} "
                    f"({model_version.version})."
                ),
            )

    bundle: dict[str, Any] = joblib.load(artifact_path)
    if (
        bundle.get("model_name") != model_version.model_name
        or bundle.get("version") != model_version.version
    ):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                f"Model bundle metadata mismatch: expected "
                f"{model_version.model_name} ({model_version.version})."
            ),
        )
    return bundle


def _get_active_model_or_503(db: Session) -> ModelVersion:
    active = get_active_model(db)
    if active is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="No active ML model is registered. Train and sync models first.",
        )
    return active


def predict_single_application(
    *,
    features: dict[str, Any],
    user: User,
    db: Session,
) -> tuple[Prediction, ModelVersion]:
    """Score a single validated credit application and persist the prediction."""
    active_model = _get_active_model_or_503(db)
    bundle = load_model_bundle(active_model)
    calibrated_model = bundle["calibrated_model"]

    df = pd.DataFrame([{col: features[col] for col in REQUIRED_FEATURE_ORDER}])
    prob = float(calibrated_model.predict_proba(df)[0, 1])
    prob = round(min(max(prob, 0.0), 1.0), 6)
    risk = categorize_risk(prob)

    pred = Prediction(
        user_id=user.id,
        dataset_id=None,
        model_version_id=active_model.id,
        input_features=features,
        default_probability=prob,
        risk_category=risk,
    )
    db.add(pred)
    db.commit()
    db.refresh(pred)
    return pred, active_model


def predict_dataset_batch(
    *,
    dataset_id: UUID,
    user: User,
    db: Session,
    max_rows: int = 5000,
) -> dict[str, Any]:
    """Score all rows in an authorized dataset CSV using the active model."""
    dataset = db.get(Dataset, dataset_id)
    if dataset is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Dataset not found.",
        )
    if user.role != "admin" and dataset.uploaded_by != user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have access to this dataset.",
        )

    storage = get_storage_backend()
    if not storage.exists(dataset.file_path):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Dataset CSV file is missing in storage.",
        )

    df = pd.read_csv(io.BytesIO(storage.get_bytes(dataset.file_path)))
    if df.empty:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Dataset contains no rows to score.",
        )

    df = df.head(max_rows).copy()
    df.columns = [str(c).strip() for c in df.columns]

    # Apply confirmed dataset column mapping if incoming headers differ from canonical names
    if dataset.column_mapping:
        rename_map = {
            raw: canonical
            for canonical, raw in dataset.column_mapping.items()
            if raw in df.columns and canonical not in df.columns
        }
        if rename_map:
            df = df.rename(columns=rename_map)

    active_model = _get_active_model_or_503(db)
    schema = active_model.feature_schema or {}
    expected_cols = (
        list(schema.get("raw_numeric", [])) + list(schema.get("raw_categorical", []))
    ) or REQUIRED_FEATURE_ORDER

    missing_cols = set(expected_cols) - set(df.columns)
    if missing_cols:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=(
                f"Dataset '{dataset.name}' is incompatible with active model "
                f"{active_model.model_name} ({active_model.version}): missing features "
                f"{sorted(missing_cols)}."
            ),
        )

    bundle = load_model_bundle(active_model)
    calibrated_model = bundle["calibrated_model"]

    features_df = df[expected_cols]
    probs = calibrated_model.predict_proba(features_df)[:, 1]

    target_col = dataset.target_column or "loan_status"
    has_actual = target_col in df.columns
    breakdown = {"low": 0, "medium": 0, "high": 0}
    records_dict = (
        features_df.astype(object)
        .where(pd.notnull(features_df), None)
        .to_dict(orient="records")
    )

    for idx, raw_row in enumerate(records_dict):
        prob = round(min(max(float(probs[idx]), 0.0), 1.0), 6)
        risk = categorize_risk(prob)
        breakdown[risk] += 1

        actual_val: bool | None = None
        if has_actual:
            raw_status = df.iloc[idx][target_col]
            if pd.notnull(raw_status):
                low = str(raw_status).strip().lower()
                if low in ("1", "1.0", "true", "charged off", "default"):
                    actual_val = True
                elif low in ("0", "0.0", "false", "fully paid"):
                    actual_val = False

        db.add(
            Prediction(
                user_id=user.id,
                dataset_id=dataset.id,
                model_version_id=active_model.id,
                input_features=raw_row,
                default_probability=prob,
                risk_category=risk,
                actual_default=actual_val,
            )
        )

    db.commit()
    return {
        "dataset_id": dataset.id,
        "processed_count": len(records_dict),
        "risk_breakdown": breakdown,
        "model_name": active_model.model_name,
        "model_version": active_model.version,
    }


def list_predictions_for_user(
    *,
    db: Session,
    user: User,
    risk_category: str | None = None,
    dataset_id: UUID | None = None,
    limit: int = 50,
    offset: int = 0,
) -> list[tuple[Prediction, ModelVersion]]:
    """Query predictions visible to the current user with optional filters."""
    stmt = (
        select(Prediction, ModelVersion)
        .join(ModelVersion, Prediction.model_version_id == ModelVersion.id)
        .order_by(Prediction.created_at.desc())
    )
    if user.role != "admin":
        stmt = stmt.where(Prediction.user_id == user.id)
    if risk_category:
        stmt = stmt.where(Prediction.risk_category == risk_category)
    if dataset_id:
        stmt = stmt.where(Prediction.dataset_id == dataset_id)

    stmt = stmt.offset(offset).limit(limit)
    return list(db.execute(stmt).all())  # type: ignore[arg-type]
