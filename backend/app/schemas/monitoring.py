"""Pydantic schemas for Model Monitoring, PSI drift, and fairness evaluation."""

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel

from app.schemas.model_registry import ModelVersionResponse


class ScoreBin(BaseModel):
    bin_label: str
    count: int


class LivePerformanceMetrics(BaseModel):
    verified_count: int
    accuracy: float
    precision_score: float
    recall_score: float
    f1_score: float
    roc_auc: float | None
    pr_auc: float | None
    brier_score: float


class FairnessGroupMetric(BaseModel):
    attribute: str
    group: str
    count: int
    avg_predicted_probability: float
    high_risk_rate: float
    verified_default_rate: float | None


class MonitoringOverviewResponse(BaseModel):
    monitoring_timestamp: datetime
    reference_row_count: int
    registered_models: list[ModelVersionResponse]
    prediction_volume_total: int
    prediction_distribution: list[ScoreBin]
    verified_outcome_count: int
    live_performance_status: str
    live_performance: LivePerformanceMetrics | None
    fairness_evaluation: list[FairnessGroupMetric]
    fairness_note: str = (
        "Fairness evaluation uses non-protected, legally appropriate lending "
        "attributes (home ownership and loan intent) to monitor disparate risk-tier rates."
    )


class FeatureDriftItem(BaseModel):
    feature: str
    feature_type: Literal["numeric", "categorical"]
    psi: float
    status: Literal["stable", "moderate_shift", "significant_drift"]
    reference_summary: str
    current_summary: str


class DriftResponse(BaseModel):
    monitoring_timestamp: datetime
    reference_row_count: int
    current_sample_count: int
    overall_psi: float | None
    overall_status: str
    features: list[FeatureDriftItem]
