"""Reusable preprocessing, feature engineering, and splitting modules."""

from ml.preprocessing.dataset_loader import (
    CATEGORICAL_FEATURES,
    NUMERIC_FEATURES,
    TARGET_COLUMN,
    clean_credit_risk_dataframe,
    ensure_benchmark_dataset,
    load_credit_risk_csv,
)
from ml.preprocessing.features import ENGINEERED_NUMERIC_FEATURES, FeatureEngineer
from ml.preprocessing.pipeline import (
    build_preprocessor,
    compute_eda_summary,
    get_feature_names,
    stratified_train_val_test_split,
)

__all__ = [
    "CATEGORICAL_FEATURES",
    "ENGINEERED_NUMERIC_FEATURES",
    "FeatureEngineer",
    "NUMERIC_FEATURES",
    "TARGET_COLUMN",
    "build_preprocessor",
    "clean_credit_risk_dataframe",
    "compute_eda_summary",
    "ensure_benchmark_dataset",
    "get_feature_names",
    "load_credit_risk_csv",
    "stratified_train_val_test_split",
]
