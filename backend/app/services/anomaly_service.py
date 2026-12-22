"""Isolation Forest anomaly detection service and severity rules."""

from __future__ import annotations

import io
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import UUID

import numpy as np
import pandas as pd
from fastapi import HTTPException, status
from sklearn.ensemble import IsolationForest
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.entities import Alert, Dataset, Prediction, User
from app.services.model_registry import REPO_ROOT
from app.services.storage import get_storage_backend

ANOMALY_NUMERIC_COLS = [
    "person_age",
    "person_income",
    "person_emp_length",
    "loan_amnt",
    "loan_int_rate",
    "loan_percent_income",
    "cb_person_cred_hist_length",
]


def classify_anomaly_severity(anomaly_score: float) -> tuple[str, str]:
    """Map positive Isolation Forest anomaly_score (-decision_function) to severity."""
    if anomaly_score >= 0.15:
        return "critical", "IsolationForest multivariate outlier (score >= 0.15)"
    if anomaly_score >= 0.08:
        return "high", "IsolationForest multivariate outlier (0.08 <= score < 0.15)"
    if anomaly_score >= 0.02:
        return "medium", "IsolationForest multivariate outlier (0.02 <= score < 0.08)"
    return "low", "IsolationForest mild multivariate outlier (score < 0.02)"


def run_isolation_forest_scan(
    *,
    db: Session,
    user: User,
    dataset_id: UUID | None = None,
    contamination: float = 0.05,
) -> tuple[int, list[Alert]]:
    """Run Isolation Forest on a dataset CSV or recent predictions and persist alerts."""
    prediction_ids: list[UUID | None] = []

    if dataset_id is not None:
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
        df = pd.read_csv(io.BytesIO(storage.get_bytes(dataset.file_path))).head(2000)
        prediction_ids = [None] * len(df)
    else:
        stmt = select(Prediction).order_by(Prediction.created_at.desc()).limit(500)
        if user.role != "admin":
            stmt = stmt.where(Prediction.user_id == user.id)
        preds = list(db.scalars(stmt).all())
        if not preds:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No predictions available to scan. Score applications or select a dataset.",
            )
        df = pd.DataFrame([p.input_features for p in preds])
        prediction_ids = [p.id for p in preds]

    for col in ANOMALY_NUMERIC_COLS:
        if col not in df.columns:
            df[col] = np.nan

    X_scan = df[ANOMALY_NUMERIC_COLS].apply(pd.to_numeric, errors="coerce")

    # If scanning a small set of predictions, fit IsolationForest on reference training data
    ref_path = REPO_ROOT / "ml" / "data" / "credit_risk_dataset.csv"
    if len(X_scan) < 20 and ref_path.exists():
        ref_df = pd.read_csv(ref_path)[ANOMALY_NUMERIC_COLS].head(2000)
        X_fit = ref_df.apply(pd.to_numeric, errors="coerce")
    else:
        X_fit = X_scan

    pipe = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
            (
                "iforest",
                IsolationForest(
                    contamination=contamination,
                    random_state=42,
                    n_estimators=100,
                ),
            ),
        ]
    )
    pipe.fit(X_fit)

    # Transform X_scan using fitted imputer & scaler, then score with IsolationForest
    X_t = pipe[:-1].transform(X_scan)
    iforest: IsolationForest = pipe.named_steps["iforest"]
    preds_label = iforest.predict(X_t)  # -1 = anomaly, 1 = normal
    raw_scores = iforest.decision_function(X_t)

    created_alerts: list[Alert] = []
    snapshots = (
        X_scan.astype(object)
        .where(pd.notnull(X_scan), None)
        .to_dict(orient="records")
    )

    for idx, label in enumerate(preds_label):
        if int(label) != -1:
            continue
        anomaly_score = round(float(-raw_scores[idx]), 4)
        severity, rule = classify_anomaly_severity(anomaly_score)
        alert = Alert(
            prediction_id=prediction_ids[idx],
            created_by=user.id,
            anomaly_score=anomaly_score,
            severity=severity,
            rule_triggered=rule,
            feature_snapshot=snapshots[idx],
            status="open",
        )
        db.add(alert)
        created_alerts.append(alert)

    db.commit()
    for a in created_alerts:
        db.refresh(a)

    return int(len(X_scan)), created_alerts


def list_alerts(
    db: Session,
    *,
    user: User,
    severity: str | None = None,
    alert_status: str | None = None,
    limit: int = 100,
) -> list[Alert]:
    """List persisted anomaly alerts scoped by user ownership (admins see all)."""
    stmt = select(Alert).order_by(Alert.created_at.desc()).limit(limit)
    if user.role != "admin":
        stmt = stmt.where(Alert.created_by == user.id)
    if severity:
        stmt = stmt.where(Alert.severity == severity)
    if alert_status:
        stmt = stmt.where(Alert.status == alert_status)
    return list(db.scalars(stmt).all())


def review_alert(
    *,
    db: Session,
    alert_id: UUID,
    reviewer: User,
    new_status: str,
    review_notes: str | None,
) -> Alert:
    """Mark an anomaly alert as reviewed or dismissed (owner or admin only)."""
    alert = db.get(Alert, alert_id)
    if alert is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Alert not found.",
        )
    if reviewer.role != "admin" and alert.created_by != reviewer.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to review this alert.",
        )
    alert.status = new_status
    alert.review_notes = review_notes
    alert.reviewed_by = reviewer.id
    alert.reviewed_at = datetime.now(timezone.utc)
    db.add(alert)
    db.commit()
    db.refresh(alert)
    return alert
