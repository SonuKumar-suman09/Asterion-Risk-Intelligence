"""Explainable AI (SHAP) REST API endpoints."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.entities import Prediction, User
from app.schemas.explanation import (
    FeatureContribution,
    GlobalExplanationResponse,
    GlobalImportanceItem,
    LocalExplanationResponse,
)
from app.services.shap_service import (
    compute_global_shap_importance,
    get_or_compute_local_explanation,
)

router = APIRouter(prefix="/explanations", tags=["Explainability"])


@router.get("/global/importance", response_model=GlobalExplanationResponse)
def get_global_importance(
    sample_size: int = Query(default=200, ge=20, le=500),
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> GlobalExplanationResponse:
    """Return global SHAP feature importance for the active model."""
    result = compute_global_shap_importance(db, sample_size=sample_size)
    return GlobalExplanationResponse(
        model_name=result["model_name"],
        model_version=result["model_version"],
        sample_size=result["sample_size"],
        features=[GlobalImportanceItem(**f) for f in result["features"]],
    )


@router.get("/{prediction_id}", response_model=LocalExplanationResponse)
def get_local_explanation(
    prediction_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> LocalExplanationResponse:
    """Return local SHAP waterfall contributions for a specific prediction."""
    prediction = db.get(Prediction, prediction_id)
    if prediction is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Prediction not found.",
        )
    if current_user.role != "admin" and prediction.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have access to this prediction explanation.",
        )

    explanation, mv = get_or_compute_local_explanation(
        prediction=prediction, db=db
    )
    contributions = [
        FeatureContribution(**c)
        for c in explanation.shap_values.get("contributions", [])
    ]
    return LocalExplanationResponse(
        prediction_id=prediction.id,
        model_name=mv.model_name,
        model_version=mv.version,
        default_probability=prediction.default_probability,
        risk_category=prediction.risk_category,
        base_value=explanation.base_value,
        contributions=contributions,
        top_risk_increasing=[
            FeatureContribution(**c) for c in explanation.top_risk_increasing
        ],
        top_risk_decreasing=[
            FeatureContribution(**c) for c in explanation.top_risk_decreasing
        ],
        created_at=explanation.created_at,
    )
