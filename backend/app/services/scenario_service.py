"""What-If Scenario Simulator service using the exact production pipeline."""

from __future__ import annotations

from typing import Any

import pandas as pd
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.entities import ModelVersion, Scenario, User
from app.services.prediction_service import (
    REQUIRED_FEATURE_ORDER,
    _get_active_model_or_503,
    categorize_risk,
    load_model_bundle,
)


def simulate_and_save_scenario(
    *,
    name: str,
    baseline_features: dict[str, Any],
    modified_features: dict[str, Any],
    user: User,
    db: Session,
) -> tuple[Scenario, ModelVersion]:
    """Run baseline and modified inputs through the active calibrated pipeline."""
    active_model = _get_active_model_or_503(db)
    bundle = load_model_bundle(active_model)
    calibrated_model = bundle["calibrated_model"]

    df = pd.DataFrame(
        [
            {col: baseline_features[col] for col in REQUIRED_FEATURE_ORDER},
            {col: modified_features[col] for col in REQUIRED_FEATURE_ORDER},
        ]
    )
    probs = calibrated_model.predict_proba(df)[:, 1]

    base_prob = round(min(max(float(probs[0]), 0.0), 1.0), 6)
    mod_prob = round(min(max(float(probs[1]), 0.0), 1.0), 6)
    delta = round(mod_prob - base_prob, 6)

    scenario = Scenario(
        user_id=user.id,
        model_version_id=active_model.id,
        name=name.strip(),
        baseline_features=baseline_features,
        modified_features=modified_features,
        baseline_probability=base_prob,
        modified_probability=mod_prob,
        probability_delta=delta,
    )
    db.add(scenario)
    db.commit()
    db.refresh(scenario)
    return scenario, active_model


def list_scenarios_for_user(
    *, db: Session, user: User, limit: int = 50
) -> list[tuple[Scenario, ModelVersion]]:
    """List saved scenarios visible to the current user."""
    stmt = (
        select(Scenario, ModelVersion)
        .join(ModelVersion, Scenario.model_version_id == ModelVersion.id)
        .order_by(Scenario.created_at.desc())
        .limit(limit)
    )
    if user.role != "admin":
        stmt = stmt.where(Scenario.user_id == user.id)
    return list(db.execute(stmt).all())  # type: ignore[arg-type]


def categorize_scenario_pair(
    base_prob: float, mod_prob: float
) -> tuple[str, str]:
    """Return (baseline_risk_category, modified_risk_category)."""
    return categorize_risk(base_prob), categorize_risk(mod_prob)
