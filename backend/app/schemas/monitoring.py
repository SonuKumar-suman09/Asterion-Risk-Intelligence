"""Pydantic schemas for Model Monitoring, PSI drift, and fairness evaluation."""

from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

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
    low_sample_warning: bool = False
    avg_predicted_probability: float
    high_risk_rate: float
    verified_default_rate: float | None
    tpr: float | None = None
    fpr: float | None = None
    fnr: float | None = None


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
    fairness_summary: dict[str, Any] = {}
    fairness_note: str = (
        "Fairness evaluation uses non-protected, legally appropriate lending "
        "attributes (home ownership and loan intent) to monitor disparate risk-tier rates. "
        "Fairness metrics alone do not establish legal compliance."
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
    reference_dataset_version: str = "credit_risk_v1"
    reference_row_count: int
    current_sample_count: int
    sample_size_warning: str | None = None
    overall_psi: float | None
    overall_status: str
    prediction_drift_psi: float | None = None
    prediction_drift_status: str = "unavailable"
    features: list[FeatureDriftItem]


class MonitoringSnapshotResponse(BaseModel):
    """Historical drift and verified-outcome monitoring snapshot."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    reference_dataset_version: str
    reference_row_count: int
    current_sample_count: int
    overall_psi: float | None
    overall_status: str
    verified_outcome_count: int
    verified_roc_auc: float | None
    feature_psi_summary: dict[str, Any]
    recorded_at: datetime


class CostOptimizationRequest(BaseModel):
    """Configurable hypothetical cost assumptions in INR (₹)."""

    cost_fp_inr: float = Field(default=5000.0, gt=0)
    cost_fn_inr: float = Field(default=50000.0, gt=0)


class ThresholdEvaluationPoint(BaseModel):
    threshold: float
    precision: float
    recall: float
    f1_score: float
    false_positives: int
    false_negatives: int
    expected_total_cost_inr: float
    expected_cost_per_app_inr: float


class CostOptimizationResponse(BaseModel):
    available: bool
    message: str
    verified_sample_count: int
    cost_fp_inr: float
    cost_fn_inr: float
    optimal_threshold: float | None
    min_expected_total_cost_inr: float | None
    thresholds: list[ThresholdEvaluationPoint]
    disclaimer: str = (
        "Expected costs are hypothetical decision-analysis estimates based on "
        "configured FP/FN assumptions (₹), not actual financial losses."
    )
