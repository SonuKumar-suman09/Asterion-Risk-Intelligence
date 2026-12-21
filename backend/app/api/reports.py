"""Reports (PDF/JSON) and Admin Audit Log REST API endpoints."""

from datetime import datetime
from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response
from pydantic import BaseModel, ConfigDict
from sqlalchemy import select
from sqlalchemy.orm import Session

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
    action: str
    resource_type: str
    resource_id: str | None
    details: dict[str, Any]
    ip_address: str | None
    created_at: datetime


@router.get("/reports/overview")
def get_report_overview(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Return structured executive risk report summary."""
    return compute_overview_analytics(db, user=current_user)


@router.get("/reports/overview.pdf")
def download_overview_pdf(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    """Generate and download an Executive Risk Summary PDF report."""
    pdf_bytes = generate_overview_pdf(db, user=current_user)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": 'attachment; filename="asterion_risk_report.pdf"'
        },
    )


@router.get("/audit-logs", response_model=list[AuditLogResponse])
def list_audit_logs(
    limit: int = Query(default=100, ge=1, le=500),
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> list[AuditLogResponse]:
    """List immutable security and governance audit logs (Admin only)."""
    logs = db.scalars(
        select(AuditLog).order_by(AuditLog.created_at.desc()).limit(limit)
    ).all()
    return [AuditLogResponse.model_validate(entry) for entry in logs]
