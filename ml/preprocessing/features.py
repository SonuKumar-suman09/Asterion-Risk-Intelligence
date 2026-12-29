"""Leakage-safe domain feature engineering transformer."""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin

ENGINEERED_NUMERIC_FEATURES: list[str] = [
    "loan_to_income_ratio",
    "income_per_emp_year",
    "credit_history_to_age_ratio",
    "high_interest_flag",
    "debt_service_stress",
]


class FeatureEngineer(BaseEstimator, TransformerMixin):
    """Deterministic row-wise credit risk feature engineering.

    All derived features depend strictly on a single applicant's attributes,
    preventing any cross-row or target leakage.
    """

    def fit(self, X: pd.DataFrame, y: pd.Series | None = None) -> "FeatureEngineer":
        """Stateless transformer; returns self."""
        return self

    def transform(self, X: pd.DataFrame) -> pd.DataFrame:
        """Add engineered financial risk features to a copy of X."""
        df = X.copy()

        raw_income = pd.to_numeric(df["person_income"], errors="coerce")
        income = raw_income.where(raw_income > 0, np.nan)
        loan_amnt = pd.to_numeric(df["loan_amnt"], errors="coerce")
        emp_len = pd.to_numeric(df["person_emp_length"], errors="coerce").fillna(0.0).clip(lower=0.0)
        raw_age = pd.to_numeric(df["person_age"], errors="coerce")
        age = raw_age.where(raw_age > 0, np.nan)
        cred_hist = pd.to_numeric(df["cb_person_cred_hist_length"], errors="coerce")
        int_rate = pd.to_numeric(df["loan_int_rate"], errors="coerce")
        loan_pct_inc = pd.to_numeric(df["loan_percent_income"], errors="coerce")

        df["loan_to_income_ratio"] = (loan_amnt / income).fillna(0.0)
        df["income_per_emp_year"] = (income / (emp_len + 1.0)).fillna(0.0)
        df["credit_history_to_age_ratio"] = (cred_hist / age).fillna(0.0)
        df["high_interest_flag"] = (int_rate >= 15.0).astype(float)
        df["debt_service_stress"] = (loan_pct_inc * int_rate).fillna(0.0)
        return df
