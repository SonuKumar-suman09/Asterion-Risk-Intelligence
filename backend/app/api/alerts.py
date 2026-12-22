"""Early Warning System anomaly detection and alert management endpoints."""

from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.entities import User
from app.schemas.alert import (
    AlertResponse,
    AlertReviewRequest,
    AnomalyScanRequest,
    AnomalyScanResponse,
)
from app.services.anomaly_service import (
    list_alerts,
    review_alert,
    run_isolation_forest_scan,
)
from app.services.audit import record_audit_log

router = APIRouter(prefix="/alerts", tags=["Early Warning"])


@router.post(
    "/scan",
    response_model=AnomalyScanResponse,
    status_code=status.HTTP_201_CREATED,
)
def scan_for_anomalies(
    payload: AnomalyScanRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AnomalyScanResponse:
    """Run Isolation Forest anomaly detection on a dataset or recent predictions."""
    scanned_count, alerts = run_isolation_forest_scan(
        db=db,
        user=current_user,
        dataset_id=payload.dataset_id,
        contamination=payload.contamination,
    )
    record_audit_log(
        db,
        action="alerts.scan",
        resource_type="alert",
        user_id=current_user.id,
        details={
            "scanned_count": scanned_count,
            "anomalies_detected": len(alerts),
        },
    )
    return AnomalyScanResponse(
        scanned_count=scanned_count,
        anomalies_detected=len(alerts),
        alerts=[AlertResponse.model_validate(a) for a in alerts],
    )


@router.get("", response_model=list[AlertResponse])
def get_alerts(
    severity: str | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[AlertResponse]:
    """List anomaly alerts accessible to the current user."""
    alerts = list_alerts(
        db, user=current_user, severity=severity, alert_status=status_filter
    )
    return [AlertResponse.model_validate(a) for a in alerts]


@router.patch("/{alert_id}/review", response_model=AlertResponse)
def review_alert_endpoint(
    alert_id: UUID,
    payload: AlertReviewRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AlertResponse:
    """Mark an anomaly alert as reviewed or dismissed with analyst notes."""
    updated = review_alert(
        db=db,
        alert_id=alert_id,
        reviewer=current_user,
        new_status=payload.status,
        review_notes=payload.review_notes,
    )
    record_audit_log(
        db,
        action="alerts.review",
        resource_type="alert",
        user_id=current_user.id,
        resource_id=str(updated.id),
        details={"status": updated.status},
    )
    return AlertResponse.model_validate(updated)
