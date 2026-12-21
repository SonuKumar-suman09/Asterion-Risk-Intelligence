"""What-If Scenario Simulator REST API endpoints."""

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.entities import ModelVersion, Scenario, User
from app.schemas.scenario import ScenarioCreateRequest, ScenarioResponse
from app.services.audit import record_audit_log
from app.services.scenario_service import (
    categorize_scenario_pair,
    list_scenarios_for_user,
    simulate_and_save_scenario,
)

router = APIRouter(prefix="/scenarios", tags=["Scenario Simulator"])


def _to_response(sc: Scenario, mv: ModelVersion) -> ScenarioResponse:
    base_cat, mod_cat = categorize_scenario_pair(
        sc.baseline_probability, sc.modified_probability
    )
    return ScenarioResponse(
        id=sc.id,
        user_id=sc.user_id,
        model_version_id=sc.model_version_id,
        model_name=mv.model_name,
        model_version=mv.version,
        name=sc.name,
        baseline_features=sc.baseline_features,
        modified_features=sc.modified_features,
        baseline_probability=sc.baseline_probability,
        modified_probability=sc.modified_probability,
        probability_delta=sc.probability_delta,
        baseline_risk_category=base_cat,
        modified_risk_category=mod_cat,
        created_at=sc.created_at,
    )


@router.post(
    "",
    response_model=ScenarioResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_scenario(
    payload: ScenarioCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ScenarioResponse:
    """Simulate baseline vs. modified features using the active production model."""
    scenario, mv = simulate_and_save_scenario(
        name=payload.name,
        baseline_features=payload.baseline_features.model_dump(),
        modified_features=payload.modified_features.model_dump(),
        user=current_user,
        db=db,
    )
    record_audit_log(
        db,
        action="scenario.create",
        resource_type="scenario",
        user_id=current_user.id,
        resource_id=str(scenario.id),
        details={
            "name": scenario.name,
            "probability_delta": scenario.probability_delta,
        },
    )
    return _to_response(scenario, mv)


@router.get("", response_model=list[ScenarioResponse])
def get_scenarios(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ScenarioResponse]:
    """List saved What-If scenarios for the current user."""
    rows = list_scenarios_for_user(db=db, user=current_user)
    return [_to_response(sc, mv) for sc, mv in rows]
