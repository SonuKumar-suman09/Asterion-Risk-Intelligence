"""Dataset-aware model training and evaluation across supported credit-risk profiles."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sklearn.calibration import CalibratedClassifierCV
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from xgboost import XGBClassifier

try:
    from sklearn.frozen import FrozenEstimator
except ImportError:  # pragma: no cover
    FrozenEstimator = None  # type: ignore[assignment]

from ml.datasets import get_dataset_profile
from ml.evaluation.metrics import (
    compute_calibration_report,
    compute_classification_metrics,
    select_champion_model,
)


def prepare_profile_dataframe(
    df: pd.DataFrame,
    *,
    profile_id: str,
    target_column: str | None = None,
    column_mapping: dict[str, str] | None = None,
) -> tuple[pd.DataFrame, pd.Series, list[str], list[str], dict[str, int]]:
    """Map columns, exclude leakage/identifiers, and binarize matured targets."""
    profile = get_dataset_profile(profile_id)
    work = df.copy()
    work.columns = [str(c).strip() for c in work.columns]

    if column_mapping:
        rename_map = {
            raw: canonical
            for canonical, raw in column_mapping.items()
            if raw in work.columns and canonical not in work.columns
        }
        if rename_map:
            work = work.rename(columns=rename_map)

    target_col = target_column or profile.target_column
    if not target_col or target_col not in work.columns:
        raise ValueError(f"Target column '{target_col}' not found in dataset.")

    # Drop exact duplicates before splitting to prevent train/test memorization
    before_dup = len(work)
    work = work.drop_duplicates().reset_index(drop=True)
    duplicates_removed = int(before_dup - len(work))

    # Map target labels according to profile semantics; exclude ambiguous/unmatured rows
    raw_target = work[target_col].astype(str).str.strip().str.lower()
    pos_set = {lbl.lower() for lbl in profile.positive_labels}
    neg_set = {lbl.lower() for lbl in profile.negative_labels}

    y_mapped = pd.Series(np.nan, index=work.index, dtype=float)
    y_mapped[raw_target.isin(pos_set)] = 1.0
    y_mapped[raw_target.isin(neg_set)] = 0.0

    valid_mask = y_mapped.notna()
    excluded_rows = int((~valid_mask).sum())
    work = work.loc[valid_mask].reset_index(drop=True)
    y = y_mapped.loc[valid_mask].astype(int).reset_index(drop=True)

    excluded_cols = (
        set(profile.identifier_columns)
        | set(profile.leakage_columns)
        | {target_col}
    )

    numeric_cols = [
        c for c in profile.numeric_features
        if c in work.columns and c not in excluded_cols
    ]
    categorical_cols = [
        c for c in profile.categorical_features
        if c in work.columns and c not in excluded_cols
    ]
    if not numeric_cols and not categorical_cols:
        candidate_cols = [c for c in work.columns if c not in excluded_cols]
        numeric_cols = [c for c in candidate_cols if pd.api.types.is_numeric_dtype(work[c])]
        categorical_cols = [c for c in candidate_cols if c not in numeric_cols]

    for col in numeric_cols:
        work[col] = pd.to_numeric(work[col], errors="coerce")

    X = work[numeric_cols + categorical_cols].copy()
    prep_stats = {
        "duplicates_removed": duplicates_removed,
        "excluded_ambiguous_target_rows": excluded_rows,
        "retained_rows": int(len(X)),
    }
    return X, y, numeric_cols, categorical_cols, prep_stats


def _build_profile_preprocessor(
    numeric_cols: list[str], categorical_cols: list[str]
) -> ColumnTransformer:
    transformers = []
    if numeric_cols:
        transformers.append(
            (
                "num",
                Pipeline(
                    steps=[
                        ("imputer", SimpleImputer(strategy="median")),
                        ("scaler", StandardScaler()),
                    ]
                ),
                numeric_cols,
            )
        )
    if categorical_cols:
        transformers.append(
            (
                "cat",
                Pipeline(
                    steps=[
                        ("imputer", SimpleImputer(strategy="most_frequent")),
                        ("encoder", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
                    ]
                ),
                categorical_cols,
            )
        )
    return ColumnTransformer(transformers=transformers, remainder="drop")


def train_models_for_profile(
    df: pd.DataFrame,
    *,
    profile_id: str,
    artifacts_dir: str | Path,
    version: str = "v1.0.0",
    target_column: str | None = None,
    column_mapping: dict[str, str] | None = None,
    cv_splits: int = 3,
    random_state: int = 42,
) -> dict[str, Any]:
    """Train, calibrate on validation, select champion, and evaluate on untouched test set."""
    profile = get_dataset_profile(profile_id)
    X, y, num_cols, cat_cols, prep_stats = prepare_profile_dataframe(
        df,
        profile_id=profile_id,
        target_column=target_column,
        column_mapping=column_mapping,
    )

    X_train, X_temp, y_train, y_temp = train_test_split(
        X, y, test_size=0.30, stratify=y, random_state=random_state
    )
    X_val, X_test, y_val, y_test = train_test_split(
        X_temp, y_temp, test_size=0.50, stratify=y_temp, random_state=random_state
    )

    pos_count = int((y_train == 1).sum())
    neg_count = int((y_train == 0).sum())
    scale_pos_weight = round(neg_count / max(pos_count, 1), 3)
    cv = StratifiedKFold(n_splits=cv_splits, shuffle=True, random_state=random_state)

    specs = [
        (
            "logistic_regression",
            LogisticRegression(class_weight="balanced", max_iter=1500, random_state=random_state),
        ),
        (
            "random_forest",
            RandomForestClassifier(
                n_estimators=150,
                max_depth=10,
                min_samples_leaf=3,
                class_weight="balanced_subsample",
                random_state=random_state,
                n_jobs=1,
            ),
        ),
        (
            "xgboost",
            XGBClassifier(
                n_estimators=150,
                max_depth=3,
                learning_rate=0.05,
                scale_pos_weight=scale_pos_weight,
                eval_metric="logloss",
                random_state=random_state,
                n_jobs=1,
            ),
        ),
    ]

    out_dir = Path(artifacts_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    trained_at = datetime.now(timezone.utc).isoformat()
    entries: list[dict[str, Any]] = []

    for model_name, estimator in specs:
        pipe = Pipeline(
            steps=[
                ("preprocessor", _build_profile_preprocessor(num_cols, cat_cols)),
                ("classifier", estimator),
            ]
        )
        cv_scores = cross_val_score(pipe, X_train, y_train, cv=cv, scoring="roc_auc", n_jobs=1)
        pipe.fit(X_train, y_train)

        if FrozenEstimator is not None:
            sig_cal = CalibratedClassifierCV(estimator=FrozenEstimator(pipe), method="sigmoid")
            iso_cal = CalibratedClassifierCV(estimator=FrozenEstimator(pipe), method="isotonic")
        else:  # pragma: no cover
            sig_cal = CalibratedClassifierCV(estimator=pipe, method="sigmoid", cv="prefit")
            iso_cal = CalibratedClassifierCV(estimator=pipe, method="isotonic", cv="prefit")

        sig_cal.fit(X_val, y_val)
        iso_cal.fit(X_val, y_val)

        brier_sig = brier_score_loss(y_val, sig_cal.predict_proba(X_val)[:, 1])
        brier_iso = brier_score_loss(y_val, iso_cal.predict_proba(X_val)[:, 1])
        sel_method, cal_model = (
            ("isotonic", iso_cal) if brier_iso < brier_sig else ("sigmoid", sig_cal)
        )

        val_probs = cal_model.predict_proba(X_val)[:, 1]
        val_metrics = compute_classification_metrics(y_val.to_numpy(), val_probs)
        feature_names = [
            n.split("__", 1)[-1]
            for n in pipe.named_steps["preprocessor"].get_feature_names_out()
        ]

        artifact_path = out_dir / f"{profile_id}_{model_name}_{version}.joblib"
        bundle = {
            "profile_id": profile_id,
            "model_name": model_name,
            "version": version,
            "calibrated_model": cal_model,
            "base_pipeline": pipe,
            "feature_names": feature_names,
            "trained_at": trained_at,
        }
        joblib.dump(bundle, artifact_path)
        sha256 = hashlib.sha256(artifact_path.read_bytes()).hexdigest()

        entries.append(
            {
                "profile_id": profile_id,
                "model_name": model_name,
                "version": version,
                "artifact_path": str(artifact_path),
                "artifact_sha256": sha256,
                "cv_roc_auc": round(float(np.mean(cv_scores)), 4),
                "validation_metrics": val_metrics,
                "feature_schema": {
                    "profile_id": profile_id,
                    "source_name": profile.source_name,
                    "target_column": target_column or profile.target_column,
                    "raw_numeric": num_cols,
                    "raw_categorical": cat_cols,
                    "transformed_features": feature_names,
                },
                "is_active": False,
                "_cal": cal_model,
                "_pipe": pipe,
                "_sig": sig_cal,
                "_iso": iso_cal,
                "_sel": sel_method,
            }
        )

    champion = select_champion_model(entries)
    champion["is_active"] = True

    for entry in entries:
        cal_m = entry.pop("_cal")
        pipe_m = entry.pop("_pipe")
        sig_m = entry.pop("_sig")
        iso_m = entry.pop("_iso")
        sel_m = entry.pop("_sel")

        entry["test_metrics"] = compute_classification_metrics(
            y_test.to_numpy(), cal_m.predict_proba(X_test)[:, 1]
        )
        entry["calibration_report"] = compute_calibration_report(
            y_true=y_test.to_numpy(),
            uncalibrated_probs=pipe_m.predict_proba(X_test)[:, 1],
            sigmoid_probs=sig_m.predict_proba(X_test)[:, 1],
            isotonic_probs=iso_m.predict_proba(X_test)[:, 1],
            selected_method=sel_m,
        )

    manifest = {
        "profile_id": profile_id,
        "preprocessing_stats": prep_stats,
        "champion_model": champion["model_name"],
        "models": entries,
    }
    (out_dir / f"{profile_id}_manifest.json").write_text(
        json.dumps(manifest, indent=2), encoding="utf-8"
    )
    return manifest
