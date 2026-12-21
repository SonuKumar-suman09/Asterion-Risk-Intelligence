"""Leakage-safe sklearn preprocessing pipeline, EDA summary, and stratified splitting."""

from __future__ import annotations

from typing import Any

import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from ml.preprocessing.dataset_loader import (
    ALL_FEATURE_COLUMNS,
    CATEGORICAL_FEATURES,
    NUMERIC_FEATURES,
    TARGET_COLUMN,
)
from ml.preprocessing.features import ENGINEERED_NUMERIC_FEATURES, FeatureEngineer


def build_preprocessor() -> Pipeline:
    """Build a leakage-safe preprocessing pipeline (FeatureEngineer + ColumnTransformer).

    Numeric features: Median imputation -> StandardScaler.
    Categorical features: Most-frequent imputation -> OneHotEncoder(handle_unknown='ignore').
    """
    all_numeric = NUMERIC_FEATURES + ENGINEERED_NUMERIC_FEATURES

    numeric_pipeline = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
        ]
    )

    categorical_pipeline = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="most_frequent")),
            (
                "encoder",
                OneHotEncoder(handle_unknown="ignore", sparse_output=False),
            ),
        ]
    )

    column_transformer = ColumnTransformer(
        transformers=[
            ("num", numeric_pipeline, all_numeric),
            ("cat", categorical_pipeline, CATEGORICAL_FEATURES),
        ],
        remainder="drop",
    )

    return Pipeline(
        steps=[
            ("feature_engineer", FeatureEngineer()),
            ("column_transformer", column_transformer),
        ]
    )


def get_feature_names(fitted_preprocessor: Pipeline) -> list[str]:
    """Extract ordered human-readable feature names from a fitted preprocessor."""
    ct: ColumnTransformer = fitted_preprocessor.named_steps["column_transformer"]
    raw_names = ct.get_feature_names_out()
    return [name.split("__", 1)[-1] for name in raw_names]


def stratified_train_val_test_split(
    df: pd.DataFrame,
    *,
    val_size: float = 0.15,
    test_size: float = 0.15,
    random_state: int = 42,
) -> tuple[
    pd.DataFrame,
    pd.DataFrame,
    pd.DataFrame,
    pd.Series,
    pd.Series,
    pd.Series,
]:
    """Perform stratified 70/15/15 (configurable) train/validation/test split."""
    X = df[ALL_FEATURE_COLUMNS].copy()
    y = df[TARGET_COLUMN].astype(int).copy()

    holdout_size = val_size + test_size
    X_train, X_temp, y_train, y_temp = train_test_split(
        X,
        y,
        test_size=holdout_size,
        stratify=y,
        random_state=random_state,
    )

    relative_test_size = test_size / holdout_size
    X_val, X_test, y_val, y_test = train_test_split(
        X_temp,
        y_temp,
        test_size=relative_test_size,
        stratify=y_temp,
        random_state=random_state,
    )
    return X_train, X_val, X_test, y_train, y_val, y_test


def compute_eda_summary(df: pd.DataFrame) -> dict[str, Any]:
    """Compute exploratory data analysis summary statistics."""
    target_counts = (
        df[TARGET_COLUMN].value_counts(normalize=True).round(4).to_dict()
        if TARGET_COLUMN in df.columns
        else {}
    )
    missing_counts = {
        col: int(cnt) for col, cnt in df.isna().sum().items() if cnt > 0
    }
    numeric_summary = (
        df[NUMERIC_FEATURES].describe().round(3).to_dict()
    )
    return {
        "row_count": int(len(df)),
        "column_count": int(len(df.columns)),
        "duplicate_rows": int(df.duplicated().sum()),
        "target_distribution": {str(k): float(v) for k, v in target_counts.items()},
        "missing_counts": missing_counts,
        "numeric_summary": numeric_summary,
    }
