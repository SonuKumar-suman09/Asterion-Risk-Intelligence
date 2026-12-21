"""Pydantic schemas for Executive Overview and Portfolio Analytics."""

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel


class RiskBucket(BaseModel):
    category: str
    count: int
    percentage: float


class MonthlyTrendPoint(BaseModel):
    month: str
    count: int
    avg_probability: float
    high_risk_count: int


class ActiveModelSummary(BaseModel):
    model_name: str
    version: str
    roc_auc: float | None = None
    pr_auc: float | None = None
    f1_score: float | None = None
    brier_score: float | None = None


class RecentPredictionItem(BaseModel):
    id: UUID
    default_probability: float
    risk_category: str
    actual_default: bool | None
    loan_amnt: float | None
    person_income: float | None
    loan_grade: str | None
    created_at: datetime


class OverviewAnalyticsResponse(BaseModel):
    total_applications: int
    high_risk_count: int
    medium_risk_count: int
    low_risk_count: int
    avg_predicted_default_probability: float | None
    verified_outcome_count: int
    verified_default_rate: float | None
    risk_distribution: list[RiskBucket]
    monthly_trends: list[MonthlyTrendPoint]
    active_model: ActiveModelSummary | None
    recent_predictions: list[RecentPredictionItem]


class HistogramBin(BaseModel):
    label: str
    count: int


class CategoryBreakdownItem(BaseModel):
    category: str
    count: int
    avg_probability: float


class CorrelationEntry(BaseModel):
    feature: str
    correlations: dict[str, float]


class PortfolioAnalyticsResponse(BaseModel):
    total_records: int
    risk_distribution: list[RiskBucket]
    default_distribution: list[CategoryBreakdownItem]
    income_distribution: list[HistogramBin]
    loan_amount_distribution: list[HistogramBin]
    interest_rate_distribution: list[HistogramBin]
    home_ownership_analysis: list[CategoryBreakdownItem]
    loan_intent_analysis: list[CategoryBreakdownItem]
    loan_grade_analysis: list[CategoryBreakdownItem]
    correlation_matrix: list[CorrelationEntry]
    monthly_trends: list[MonthlyTrendPoint]
