"""SHAP local and global explainability service aligned with exact model artifacts."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import shap
from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.entities import ModelVersion, Prediction, PredictionExplanation
from app.services.model_registry import REPO_ROOT, get_active_model
from app.services.prediction_service import (
    REQUIRED_FEATURE_ORDER,
    load_model_bundle,
)


def _compute_shap_for_matrix(
    classifier: Any,
    X_transformed: np.ndarray,
    background: np.ndarray | None = None,
) -> tuple[float, np.ndarray]:
    """Compute (base_value, shap_matrix) for LogReg, RandomForest, or XGBoost."""
    bg = background if background is not None else np.zeros((1, X_transformed.shape[1]))

    if hasattr(classifier, "coef_") and not hasattr(classifier, "estimators_"):
        explainer = shap.LinearExplainer(classifier, bg)
        raw_vals = np.asarray(explainer.shap_values(X_transformed), dtype=float)
        expected = explainer.expected_value
        base_val = (
            float(expected[0])
            if isinstance(expected, (list, np.ndarray))
            else float(expected)
        )
        return base_val, raw_vals

    explainer = shap.TreeExplainer(classifier)
    raw_vals = explainer.shap_values(X_transformed)

    # Handle binary classifiers returning list [class0, class1] or 3D (n, f, 2)
    if isinstance(raw_vals, list):
        shap_arr = np.asarray(raw_vals[1], dtype=float)
        ev = explainer.expected_value
        base_val = float(ev[1]) if isinstance(ev, (list, np.ndarray)) else float(ev)
    else:
        arr = np.asarray(raw_vals, dtype=float)
        if arr.ndim == 3:
            shap_arr = arr[:, :, 1]
            ev = explainer.expected_value
            base_val = (
                float(ev[1])
                if isinstance(ev, (list, np.ndarray)) and len(ev) > 1
                else float(np.asarray(ev).ravel()[0])
            )
        else:
            shap_arr = arr
            ev = explainer.expected_value
            base_val = (
                float(np.asarray(ev).ravel()[0])
                if isinstance(ev, (list, np.ndarray))
                else float(ev)
            )
    return base_val, shap_arr


def _format_contributions(
    feature_names: list[str], shap_vector: np.ndarray
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    items: list[dict[str, Any]] = []
    for name, val in zip(feature_names, shap_vector):
        fval = round(float(val), 6)
        direction = (
            "increases_risk"
            if fval > 1e-6
            else ("decreases_risk" if fval < -1e-6 else "neutral")
        )
        items.append(
            {
                "feature": name,
                "shap_value": fval,
                "abs_shap": round(abs(fval), 6),
                "direction": direction,
            }
        )

    sorted_all = sorted(items, key=lambda x: x["abs_shap"], reverse=True)
    increasing = [i for i in sorted_all if i["shap_value"] > 0][:5]
    decreasing = [i for i in sorted_all if i["shap_value"] < 0][:5]
    return sorted_all, increasing, decreasing


def get_or_compute_local_explanation(
    *,
    prediction: Prediction,
    db: Session,
) -> tuple[PredictionExplanation, ModelVersion]:
    """Return persisted local SHAP explanation or compute it using the exact prediction model."""
    mv = db.get(ModelVersion, prediction.model_version_id)
    if mv is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Associated model version not found.",
        )

    existing = db.scalar(
        select(PredictionExplanation).where(
            PredictionExplanation.prediction_id == prediction.id
        )
    )
    if existing is not None:
        return existing, mv

    bundle = load_model_bundle(mv)
    base_pipeline = bundle["base_pipeline"]
    feature_names: list[str] = bundle["feature_names"]
    preprocessor = base_pipeline.named_steps["preprocessor"]
    classifier = base_pipeline.named_steps["classifier"]

    row = {col: prediction.input_features[col] for col in REQUIRED_FEATURE_ORDER}
    df = pd.DataFrame([row])
    X_transformed = np.asarray(preprocessor.transform(df), dtype=float)

    base_val, shap_matrix = _compute_shap_for_matrix(classifier, X_transformed)
    shap_vec = shap_matrix[0]

    sorted_all, increasing, decreasing = _format_contributions(
        feature_names, shap_vec
    )

    explanation = PredictionExplanation(
        prediction_id=prediction.id,
        base_value=round(base_val, 6),
        shap_values={"contributions": sorted_all},
        top_risk_increasing=increasing,
        top_risk_decreasing=decreasing,
    )
    db.add(explanation)
    db.commit()
    db.refresh(explanation)
    return explanation, mv


def compute_global_shap_importance(
    db: Session,
    sample_size: int = 200,
) -> dict[str, Any]:
    """Compute mean |SHAP| feature importance for the active model on reference data."""
    active_model = get_active_model(db)
    if active_model is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No active model registered.",
        )

    bundle = load_model_bundle(active_model)
    base_pipeline = bundle["base_pipeline"]
    feature_names: list[str] = bundle["feature_names"]
    preprocessor = base_pipeline.named_steps["preprocessor"]
    classifier = base_pipeline.named_steps["classifier"]

    data_path = REPO_ROOT / "ml" / "data" / "credit_risk_dataset.csv"
    if data_path.exists():
        df = pd.read_csv(data_path)[REQUIRED_FEATURE_ORDER].head(sample_size)
        X_transformed = np.asarray(preprocessor.transform(df), dtype=float)
    else:
        # Fallback to zero-centered unit probe if benchmark CSV is not present
        X_transformed = np.eye(len(feature_names), dtype=float)

    _, shap_matrix = _compute_shap_for_matrix(
        classifier, X_transformed, background=X_transformed[:50]
    )
    mean_abs = np.mean(np.abs(shap_matrix), axis=0)

    items = [
        {"feature": name, "mean_abs_shap": round(float(val), 6)}
        for name, val in zip(feature_names, mean_abs)
    ]
    items.sort(key=lambda x: x["mean_abs_shap"], reverse=True)

    return {
        "model_name": active_model.model_name,
        "model_version": active_model.version,
        "sample_size": int(X_transformed.shape[0]),
        "features": items[:15],
    }
