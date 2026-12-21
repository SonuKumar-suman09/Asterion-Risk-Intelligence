"""Pydantic schemas for the ML Model Registry."""

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class ModelMetricResponse(BaseModel):
    """Evaluation metrics for a registered model version."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    split: str
    accuracy: float
    precision_score: float
    recall_score: float
    f1_score: float
    roc_auc: float
    pr_auc: float
    log_loss: float
    brier_score: float | None
    confusion_matrix: dict[str, Any]
    recorded_at: datetime


class ModelVersionResponse(BaseModel):
    """Registered ML model version with metadata and evaluation metrics."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    model_name: str
    version: str
    artifact_path: str
    feature_schema: dict[str, Any]
    hyperparameters: dict[str, Any]
    calibration_report: dict[str, Any] = {}
    is_active: bool
    trained_at: datetime
    metrics: list[ModelMetricResponse] = []
