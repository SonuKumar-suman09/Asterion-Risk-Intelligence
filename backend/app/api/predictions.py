"""Single, batch, history, and outcome prediction API endpoints."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.entities import ModelVersion, Prediction, User
from app.schemas.prediction import (
    BatchPredictionRequest,
    BatchPredictionResponse,
    CreditApplicationInput,
    OutcomeUpdateRequest,
    PredictionResponse,
)
from app.services.audit import record_audit_log
from app.services.prediction_service import (
    list_predictions_for_user,
    predict_dataset_batch,
    predict_single_application,
)

router = APIRouter(prefix="/predictions", tags=["Predictions"])


def _to_response(pred: Prediction, mv: ModelVersion) -> PredictionResponse:
    return PredictionResponse(
        id=pred.id,
        user_id=pred.user_id,
        dataset_id=pred.dataset_id,
        model_version_id=pred.model_version_id,
        model_name=mv.model_name,
        model_version=mv.version,
        input_features=pred.input_features,
        default_probability=pred.default_probability,
        risk_category=pred.risk_category,  # type: ignore[arg-type]
        actual_default=pred.actual_default,
        created_at=pred.created_at,
    )


@router.post(
    "/single",
    response_model=PredictionResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_single_prediction(
    payload: CreditApplicationInput,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PredictionResponse:
    """Predict default probability for a single validated applicant."""
    pred, mv = predict_single_application(
        features=payload.model_dump(),
        user=current_user,
        db=db,
    )
    record_audit_log(
        db,
        action="prediction.single",
        resource_type="prediction",
        user_id=current_user.id,
        resource_id=str(pred.id),
        details={
            "risk_category": pred.risk_category,
            "default_probability": pred.default_probability,
            "model_version": mv.version,
        },
    )
    return _to_response(pred, mv)


@router.post(
    "/batch",
    response_model=BatchPredictionResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_batch_prediction(
    payload: BatchPredictionRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> BatchPredictionResponse:
    """Run batch inference on an uploaded dataset using the active model."""
    result = predict_dataset_batch(
        dataset_id=payload.dataset_id,
        user=current_user,
        db=db,
    )
    record_audit_log(
        db,
        action="prediction.batch",
        resource_type="dataset",
        user_id=current_user.id,
        resource_id=str(payload.dataset_id),
        details={"processed_count": result["processed_count"]},
    )
    return BatchPredictionResponse(**result)


@router.get("", response_model=list[PredictionResponse])
def list_predictions(
    risk_category: str | None = Query(default=None),
    dataset_id: UUID | None = Query(default=None),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[PredictionResponse]:
    """List prediction history accessible to the current user."""
    rows = list_predictions_for_user(
        db=db,
        user=current_user,
        risk_category=risk_category,
        dataset_id=dataset_id,
        limit=limit,
        offset=offset,
    )
    return [_to_response(pred, mv) for pred, mv in rows]


@router.get("/{prediction_id}", response_model=PredictionResponse)
def get_prediction(
    prediction_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PredictionResponse:
    """Retrieve a single prediction record by ID."""
    pred = db.get(Prediction, prediction_id)
    if pred is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Prediction not found.",
        )
    if current_user.role != "admin" and pred.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have access to this prediction.",
        )
    mv = db.get(ModelVersion, pred.model_version_id)
    assert mv is not None
    return _to_response(pred, mv)


@router.patch("/{prediction_id}/outcome", response_model=PredictionResponse)
def record_verified_outcome(
    prediction_id: UUID,
    payload: OutcomeUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PredictionResponse:
    """Record a verified actual default outcome label for monitoring."""
    pred = db.get(Prediction, prediction_id)
    if pred is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Prediction not found.",
        )
    if current_user.role != "admin" and pred.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have access to this prediction.",
        )
    pred.actual_default = payload.actual_default
    db.add(pred)
    db.commit()
    db.refresh(pred)
    mv = db.get(ModelVersion, pred.model_version_id)
    assert mv is not None
    return _to_response(pred, mv)
