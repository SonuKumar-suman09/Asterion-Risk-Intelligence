"""Pydantic schemas for Early Warning System anomaly detection and alerts."""

from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class AnomalyScanRequest(BaseModel):
    """Trigger an Isolation Forest anomaly scan on a dataset or recent predictions."""

    dataset_id: UUID | None = None
    contamination: float = Field(default=0.05, ge=0.01, le=0.25)


class AlertReviewRequest(BaseModel):
    """Analyst review payload for updating alert status and notes."""

    status: Literal["reviewed", "dismissed"]
    review_notes: str | None = Field(default=None, max_length=1000)


class AlertResponse(BaseModel):
    """Persisted anomaly alert record."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    prediction_id: UUID | None
    reviewed_by: UUID | None
    anomaly_score: float
    severity: Literal["low", "medium", "high", "critical"]
    rule_triggered: str
    feature_snapshot: dict[str, Any]
    status: Literal["open", "reviewed", "dismissed"]
    review_notes: str | None
    created_at: datetime
    reviewed_at: datetime | None
    disclaimer: str = (
        "Anomalies highlight unusual statistical patterns for analyst review; "
        "they do not automatically classify fraud or loan default."
    )


class AnomalyScanResponse(BaseModel):
    """Summary returned after running an Isolation Forest scan."""

    scanned_count: int
    anomalies_detected: int
    alerts: list[AlertResponse]
