"""Pydantic schemas for single and batch credit default predictions."""

from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class CreditApplicationInput(BaseModel):
    """Validated applicant features matching the credit_risk_v1 schema."""

    person_age: int = Field(ge=18, le=100)
    person_income: float = Field(gt=0)
    person_home_ownership: Literal["RENT", "OWN", "MORTGAGE", "OTHER"]
    person_emp_length: float = Field(ge=0, le=70)
    loan_intent: Literal[
        "EDUCATION",
        "MEDICAL",
        "VENTURE",
        "PERSONAL",
        "DEBTCONSOLIDATION",
        "HOMEIMPROVEMENT",
    ]
    loan_grade: Literal["A", "B", "C", "D", "E", "F", "G"]
    loan_amnt: float = Field(gt=0)
    loan_int_rate: float = Field(ge=0, le=100)
    loan_percent_income: float = Field(ge=0, le=1)
    cb_person_default_on_file: Literal["Y", "N"]
    cb_person_cred_hist_length: int = Field(ge=0, le=80)


class BatchPredictionRequest(BaseModel):
    """Request payload for scoring all rows in an uploaded dataset."""

    dataset_id: UUID


class OutcomeUpdateRequest(BaseModel):
    """Record a verified actual default outcome for a prediction."""

    actual_default: bool


class PredictionResponse(BaseModel):
    """Stored credit default prediction with model traceability."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    dataset_id: UUID | None
    model_version_id: UUID
    model_name: str
    model_version: str
    input_features: dict[str, Any]
    default_probability: float
    risk_category: Literal["low", "medium", "high"]
    actual_default: bool | None
    created_at: datetime
    estimate_disclaimer: str = (
        "Model-estimated default probability; not a guaranteed credit outcome."
    )


class BatchPredictionResponse(BaseModel):
    """Summary returned after batch scoring a dataset."""

    dataset_id: UUID
    processed_count: int
    risk_breakdown: dict[str, int]
    model_name: str
    model_version: str
