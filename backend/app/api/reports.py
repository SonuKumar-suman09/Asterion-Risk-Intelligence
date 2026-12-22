"""Reports (PDF/JSON) and Admin Audit Log REST API endpoints."""

from datetime import date, datetime, time, timezone
from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import Response
from pydantic import BaseModel, ConfigDict
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.api.analytics import validate_analytics_filters
from app.api.deps import get_current_user, require_admin
from app.core.database import get_db
from app.models.entities import AuditLog, User
from app.services.analytics_service import compute_overview_analytics
from app.services.report_service import generate_overview_pdf

router = APIRouter(tags=["Reports & Governance"])


class AuditLogResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID | None
    user_email: str | None = None
    action: str
    resource_type: str
    resource_id: str | None
    details: dict[str, Any]
    ip_address: str | None
    created_at: datetime


class AuditLogPageResponse(BaseModel):
    items: list[AuditLogResponse]
    total: int
    page: int
    page_size: int
    available_actions: list[str]
    available_resources: list[str]


@router.get("/reports/overview")
def get_report_overview(
    date_from: date | None = Query(default=None),
    date_to: date | None = Query(default=None),
    risk_category: str | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Return structured executive risk report summary matching Overview KPIs."""
    validate_analytics_filters(date_from, date_to, risk_category)
    return compute_overview_analytics(
        db,
        user=current_user,
        date_from=date_from,
        date_to=date_to,
        risk_category=risk_category or None,
    )


@router.get("/reports/overview.pdf")
def download_overview_pdf(
    date_from: date | None = Query(default=None),
    date_to: date | None = Query(default=None),
    risk_category: str | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    """Generate and download an Executive Risk Summary PDF report."""
    validate_analytics_filters(date_from, date_to, risk_category)
    pdf_bytes = generate_overview_pdf(
        db,
        user=current_user,
        date_from=date_from,
        date_to=date_to,
        risk_category=risk_category or None,
    )
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": 'attachment; filename="asterion_risk_report.pdf"'
        },
    )


@router.get("/audit-logs", response_model=AuditLogPageResponse)
def list_audit_logs(
    search: str | None = Query(default=None),
    action: str | None = Query(default=None),
    resource_type: str | None = Query(default=None),
    date_from: date | None = Query(default=None),
    date_to: date | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> AuditLogPageResponse:
    """List append-only security and governance audit logs (Admin only)."""
    if date_from is not None and date_to is not None and date_from > date_to:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="date_from cannot be after date_to.",
        )

    conditions: list[Any] = []
    if action:
        conditions.append(AuditLog.action == action)
    if resource_type:
        conditions.append(AuditLog.resource_type == resource_type)
    if date_from is not None:
        conditions.append(
            AuditLog.created_at >= datetime.combine(date_from, time.min, tzinfo=timezone.utc)
        )
    if date_to is not None:
        conditions.append(
            AuditLog.created_at <= datetime.combine(date_to, time.max, tzinfo=timezone.utc)
        )
    if search and search.strip():
        pattern = f"%{search.strip()}%"
        conditions.append(
            or_(
                AuditLog.action.ilike(pattern),
                AuditLog.resource_type.ilike(pattern),
                User.email.ilike(pattern),
            )
        )

    count_stmt = (
        select(func.count(AuditLog.id))
        .select_from(AuditLog)
        .outerjoin(User, AuditLog.user_id == User.id)
        .where(*conditions)
    )
    total = int(db.scalar(count_stmt) or 0)

    rows = db.execute(
        select(AuditLog, User.email)
        .outerjoin(User, AuditLog.user_id == User.id)
        .where(*conditions)
        .order_by(AuditLog.created_at.desc(), AuditLog.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()

    items = [
        AuditLogResponse(
            id=entry.id,
            user_id=entry.user_id,
            user_email=user_email,
            action=entry.action,
            resource_type=entry.resource_type,
            resource_id=entry.resource_id,
            details=entry.details,
            ip_address=entry.ip_address,
            created_at=entry.created_at,
        )
        for entry, user_email in rows
    ]

    available_actions = sorted(
        db.scalars(select(AuditLog.action).distinct()).all()
    )
    available_resources = sorted(
        db.scalars(select(AuditLog.resource_type).distinct()).all()
    )

    return AuditLogPageResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        available_actions=available_actions,
        available_resources=available_resources,
    )
