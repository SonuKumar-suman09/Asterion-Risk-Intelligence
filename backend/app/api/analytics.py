"""Analytics and CSV export endpoints for Executive Overview and Portfolio."""

from datetime import date
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.entities import User
from app.schemas.analytics import (
    OverviewAnalyticsResponse,
    PortfolioAnalyticsResponse,
)
from app.services.analytics_service import (
    compute_overview_analytics,
    compute_portfolio_analytics,
    export_predictions_csv,
)

router = APIRouter(prefix="/analytics", tags=["Analytics"])


@router.get("/overview", response_model=OverviewAnalyticsResponse)
def get_overview_analytics(
    date_from: date | None = Query(default=None),
    date_to: date | None = Query(default=None),
    risk_category: str | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> OverviewAnalyticsResponse:
    """Return Executive Dashboard KPIs, trends, and recent predictions."""
    data = compute_overview_analytics(
        db,
        user=current_user,
        date_from=date_from,
        date_to=date_to,
        risk_category=risk_category,
    )
    return OverviewAnalyticsResponse(**data)


@router.get("/portfolio", response_model=PortfolioAnalyticsResponse)
def get_portfolio_analytics(
    date_from: date | None = Query(default=None),
    date_to: date | None = Query(default=None),
    risk_category: str | None = Query(default=None),
    dataset_id: UUID | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PortfolioAnalyticsResponse:
    """Return Portfolio Analytics distributions, segments, and correlation matrix."""
    data = compute_portfolio_analytics(
        db,
        user=current_user,
        date_from=date_from,
        date_to=date_to,
        risk_category=risk_category,
        dataset_id=dataset_id,
    )
    return PortfolioAnalyticsResponse(**data)


@router.get("/export.csv")
def export_analytics_csv(
    date_from: date | None = Query(default=None),
    date_to: date | None = Query(default=None),
    risk_category: str | None = Query(default=None),
    dataset_id: UUID | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    """Export filtered predictions as a downloadable CSV file."""
    csv_text = export_predictions_csv(
        db,
        user=current_user,
        date_from=date_from,
        date_to=date_to,
        risk_category=risk_category,
        dataset_id=dataset_id,
    )
    return Response(
        content=csv_text,
        media_type="text/csv",
        headers={
            "Content-Disposition": 'attachment; filename="asterion_predictions_export.csv"'
        },
    )
