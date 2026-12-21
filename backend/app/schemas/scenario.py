"""Pydantic schemas for What-If Scenario Simulator."""

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.prediction import CreditApplicationInput


class ScenarioCreateRequest(BaseModel):
    """Request to simulate baseline vs. modified applicant features."""

    name: str = Field(min_length=2, max_length=255)
    baseline_features: CreditApplicationInput
    modified_features: CreditApplicationInput


class ScenarioResponse(BaseModel):
    """Saved scenario simulation with probability comparison."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    model_version_id: UUID
    model_name: str
    model_version: str
    name: str
    baseline_features: dict[str, Any]
    modified_features: dict[str, Any]
    baseline_probability: float
    modified_probability: float
    probability_delta: float
    baseline_risk_category: str
    modified_risk_category: str
    created_at: datetime
    disclaimer: str = (
        "Simulated results are statistical model estimates from the active "
        "pipeline, not guaranteed financial outcomes."
    )
