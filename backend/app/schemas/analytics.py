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
    ece: float | None = None
    evaluation_split: str | None = None
    evaluated_at: datetime | None = None
    evaluation_dataset: str | None = None


class ScatterPoint(BaseModel):
    person_income: float
    loan_amnt: float
    default_probability: float
    risk_category: str
    loan_grade: str | None = None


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
    total_dataset_applications: int = 0
    high_risk_count: int
    medium_risk_count: int
    low_risk_count: int
    avg_predicted_default_probability: float | None
    verified_outcome_count: int
    verified_default_rate: float | None
    risk_distribution: list[RiskBucket]
    monthly_trends: list[MonthlyTrendPoint]
    probability_distribution: list[HistogramBin] = []
    loan_purpose_analysis: list[CategoryBreakdownItem] = []
    home_ownership_analysis: list[CategoryBreakdownItem] = []
    income_vs_loan_scatter: list[ScatterPoint] = []
    available_loan_intents: list[str] = []
    available_home_ownerships: list[str] = []
    active_model: ActiveModelSummary | None
    recent_predictions: list[RecentPredictionItem]
    recent_total: int = 0
    recent_page: int = 1
    recent_page_size: int = 10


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
