"""Pydantic schemas for local and global SHAP explanations."""

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel


class FeatureContribution(BaseModel):
    """Single feature attribution in a SHAP explanation."""

    feature: str
    shap_value: float
    abs_shap: float
    direction: Literal["increases_risk", "decreases_risk", "neutral"]


class LocalExplanationResponse(BaseModel):
    """Local SHAP waterfall explanation for a specific prediction."""

    prediction_id: UUID
    model_name: str
    model_version: str
    default_probability: float
    risk_category: str
    base_value: float
    contributions: list[FeatureContribution]
    top_risk_increasing: list[FeatureContribution]
    top_risk_decreasing: list[FeatureContribution]
    created_at: datetime
    disclaimer: str = (
        "SHAP values measure statistical feature attributions for this model "
        "estimate and do not represent causal relationships."
    )


class GlobalImportanceItem(BaseModel):
    """Global feature importance entry (mean |SHAP|)."""

    feature: str
    mean_abs_shap: float


class GlobalExplanationResponse(BaseModel):
    """Global SHAP feature importance for the active model."""

    model_name: str
    model_version: str
    sample_size: int
    features: list[GlobalImportanceItem]
    disclaimer: str = (
        "Global SHAP importance reflects average statistical attribution across "
        "sampled records, not causal impact."
    )
