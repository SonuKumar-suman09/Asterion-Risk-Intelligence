"""Model Monitoring & Drift REST API endpoints."""

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.entities import User
from app.schemas.model_registry import ModelVersionResponse
from app.schemas.monitoring import (
    CostOptimizationRequest,
    CostOptimizationResponse,
    DriftResponse,
    MonitoringOverviewResponse,
    MonitoringSnapshotResponse,
)
from app.services.monitoring_service import (
    capture_monitoring_snapshot,
    compute_cost_optimization,
    compute_feature_drift,
    compute_monitoring_overview,
    list_monitoring_snapshots,
)

router = APIRouter(prefix="/monitoring", tags=["Model Monitoring"])


@router.get("/overview", response_model=MonitoringOverviewResponse)
def get_monitoring_overview(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MonitoringOverviewResponse:
    """Return model versions, prediction volumes, verified-outcome metrics, and fairness stats."""
    data = compute_monitoring_overview(db, user=current_user)
    return MonitoringOverviewResponse(
        monitoring_timestamp=data["monitoring_timestamp"],
        reference_row_count=data["reference_row_count"],
        registered_models=[
            ModelVersionResponse.model_validate(m)
            for m in data["registered_models"]
        ],
        prediction_volume_total=data["prediction_volume_total"],
        prediction_distribution=data["prediction_distribution"],
        verified_outcome_count=data["verified_outcome_count"],
        live_performance_status=data["live_performance_status"],
        live_performance=data["live_performance"],
        fairness_evaluation=data["fairness_evaluation"],
        fairness_summary=data["fairness_summary"],
    )


@router.get("/drift", response_model=DriftResponse)
def get_monitoring_drift(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DriftResponse:
    """Return Population Stability Index (PSI) and feature distribution shifts."""
    data = compute_feature_drift(db, user=current_user)
    return DriftResponse(**data)


@router.post("/cost-optimization", response_model=CostOptimizationResponse)
def optimize_decision_threshold(
    payload: CostOptimizationRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CostOptimizationResponse:
    """Evaluate precision-recall trade-off and expected INR cost across thresholds."""
    data = compute_cost_optimization(
        db,
        user=current_user,
        cost_fp_inr=payload.cost_fp_inr,
        cost_fn_inr=payload.cost_fn_inr,
    )
    return CostOptimizationResponse(**data)


@router.post(
    "/snapshots",
    response_model=MonitoringSnapshotResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_monitoring_snapshot(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MonitoringSnapshotResponse:
    """Capture a historical drift and verified-outcome monitoring snapshot."""
    snap = capture_monitoring_snapshot(db, user=current_user)
    return MonitoringSnapshotResponse.model_validate(snap)


@router.get("/snapshots", response_model=list[MonitoringSnapshotResponse])
def get_monitoring_snapshots(
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[MonitoringSnapshotResponse]:
    """List historical drift snapshots ordered chronologically."""
    snaps = list_monitoring_snapshots(db)
    return [MonitoringSnapshotResponse.model_validate(s) for s in snaps]
