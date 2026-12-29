"""Unit tests for Phase 4 ML preprocessing, feature engineering, and leakage prevention."""

from pathlib import Path
import sys

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from ml.preprocessing import (  # noqa: E402
    build_preprocessor,
    clean_credit_risk_dataframe,
    compute_eda_summary,
    ensure_benchmark_dataset,
    get_feature_names,
    load_credit_risk_csv,
    stratified_train_val_test_split,
)
from ml.preprocessing.features import ENGINEERED_NUMERIC_FEATURES, FeatureEngineer  # noqa: E402


def test_benchmark_dataset_cleaning_splitting_and_zero_leakage(tmp_path: Path) -> None:
    """Verify dataset generation, outlier/duplicate cleaning, stratified splits, and fit-on-train-only."""
    csv_path = ensure_benchmark_dataset(
        output_path=tmp_path / "credit_risk_test.csv",
        n_samples=600,
        random_state=7,
    )
    df = load_credit_risk_csv(csv_path)
    eda = compute_eda_summary(df)
    assert eda["row_count"] == 600
    assert "0" in eda["target_distribution"] and "1" in eda["target_distribution"]

    # Inject an outlier and duplicate to verify cleaning
    bad_row = df.iloc[[0]].copy()
    bad_row["person_age"] = 145
    augmented = pd.concat([df, df.iloc[[0]], bad_row], ignore_index=True)

    cleaned, report = clean_credit_risk_dataframe(augmented)
    assert report["duplicates_removed"] == 1
    assert report["age_outliers_nullified"] == 1

    X_train, X_val, X_test, y_train, y_val, y_test = stratified_train_val_test_split(
        cleaned, val_size=0.15, test_size=0.15, random_state=42
    )
    assert len(X_train) + len(X_val) + len(X_test) == len(cleaned)
    # Stratified target rates should be closely aligned
    assert abs(y_train.mean() - y_test.mean()) < 0.03

    preprocessor = build_preprocessor()
    X_train_t = preprocessor.fit_transform(X_train)
    X_val_t = preprocessor.transform(X_val)
    X_test_t = preprocessor.transform(X_test)

    feature_names = get_feature_names(preprocessor)
    assert X_train_t.shape[1] == len(feature_names)
    assert X_val_t.shape[1] == X_train_t.shape[1]
    assert X_test_t.shape[1] == X_train_t.shape[1]
    assert not np.isnan(X_train_t).any()
    assert not np.isnan(X_val_t).any()
    assert not np.isnan(X_test_t).any()
    assert "loan_to_income_ratio" in feature_names


def test_feature_engineer_and_cleaning_edge_cases() -> None:
    """Ensure FeatureEngineer avoids inf/NaN on edge values and cleaning coerces strings."""
    df = pd.DataFrame(
        [
            {
                "person_age": "not-a-number",
                "person_income": -5000,
                "person_home_ownership": "RENT",
                "person_emp_length": -1,
                "loan_intent": "PERSONAL",
                "loan_grade": "B",
                "loan_amnt": 10000,
                "loan_int_rate": 16.5,
                "loan_percent_income": 0.2,
                "cb_person_default_on_file": "N",
                "cb_person_cred_hist_length": 4,
                "loan_status": 0,
            }
        ]
    )

    cleaned, _ = clean_credit_risk_dataframe(df)
    assert pd.isna(cleaned.loc[0, "person_age"])
    assert pd.isna(cleaned.loc[0, "person_emp_length"])

    engineered = FeatureEngineer().transform(df)
    for col in ENGINEERED_NUMERIC_FEATURES:
        val = float(engineered.loc[0, col])
        assert np.isfinite(val), f"Non-finite value for {col}: {val}"
