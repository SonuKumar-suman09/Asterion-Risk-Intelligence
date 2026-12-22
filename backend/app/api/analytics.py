"""Analytics and CSV export endpoints for Executive Overview and Portfolio."""

from datetime import date
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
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

VALID_RISK_CATEGORIES = {"low", "medium", "high"}


def validate_analytics_filters(
    date_from: date | None,
    date_to: date | None,
    risk_category: str | None,
) -> None:
    """Reject inverted date ranges and unknown risk tiers."""
    if date_from is not None and date_to is not None and date_from > date_to:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="date_from cannot be after date_to.",
        )
    if risk_category is not None and risk_category != "" and risk_category not in VALID_RISK_CATEGORIES:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="risk_category must be one of: low, medium, high.",
        )


@router.get("/overview", response_model=OverviewAnalyticsResponse)
def get_overview_analytics(
    date_from: date | None = Query(default=None),
    date_to: date | None = Query(default=None),
    risk_category: str | None = Query(default=None),
    loan_intent: str | None = Query(default=None),
    home_ownership: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> OverviewAnalyticsResponse:
    """Return Executive Dashboard KPIs, trends, BI charts, and paginated predictions."""
    validate_analytics_filters(date_from, date_to, risk_category)
    data = compute_overview_analytics(
        db,
        user=current_user,
        date_from=date_from,
        date_to=date_to,
        risk_category=risk_category or None,
        loan_intent=loan_intent or None,
        home_ownership=home_ownership or None,
        page=page,
        page_size=page_size,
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
    validate_analytics_filters(date_from, date_to, risk_category)
    data = compute_portfolio_analytics(
        db,
        user=current_user,
        date_from=date_from,
        date_to=date_to,
        risk_category=risk_category or None,
        dataset_id=dataset_id,
    )
    return PortfolioAnalyticsResponse(**data)


@router.get("/export.csv")
def export_analytics_csv(
    date_from: date | None = Query(default=None),
    date_to: date | None = Query(default=None),
    risk_category: str | None = Query(default=None),
    loan_intent: str | None = Query(default=None),
    home_ownership: str | None = Query(default=None),
    dataset_id: UUID | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    """Export filtered predictions as a downloadable CSV file."""
    validate_analytics_filters(date_from, date_to, risk_category)
    csv_text = export_predictions_csv(
        db,
        user=current_user,
        date_from=date_from,
        date_to=date_to,
        risk_category=risk_category or None,
        loan_intent=loan_intent or None,
        home_ownership=home_ownership or None,
        dataset_id=dataset_id,
    )
    return Response(
        content=csv_text,
        media_type="text/csv",
        headers={
            "Content-Disposition": 'attachment; filename="asterion_predictions_export.csv"'
        },
    )
