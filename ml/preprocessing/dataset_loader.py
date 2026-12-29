"""Credit risk dataset loading, cleaning, and benchmark preparation."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

NUMERIC_FEATURES: list[str] = [
    "person_age",
    "person_income",
    "person_emp_length",
    "loan_amnt",
    "loan_int_rate",
    "loan_percent_income",
    "cb_person_cred_hist_length",
]

CATEGORICAL_FEATURES: list[str] = [
    "person_home_ownership",
    "loan_intent",
    "loan_grade",
    "cb_person_default_on_file",
]

TARGET_COLUMN = "loan_status"

ALL_FEATURE_COLUMNS = NUMERIC_FEATURES + CATEGORICAL_FEATURES


def load_credit_risk_csv(csv_path: str | Path) -> pd.DataFrame:
    """Load a credit risk CSV and validate presence of required columns."""
    path = Path(csv_path)
    if not path.exists():
        raise FileNotFoundError(f"Dataset file not found: {path}")

    df = pd.read_csv(path)
    df.columns = [str(c).strip() for c in df.columns]

    missing = set(ALL_FEATURE_COLUMNS + [TARGET_COLUMN]) - set(df.columns)
    if missing:
        raise ValueError(f"Missing required columns: {sorted(missing)}")
    return df


def clean_credit_risk_dataframe(
    df: pd.DataFrame, *, drop_duplicates: bool = True
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Apply documented domain cleaning rules before train/val/test splitting.

    Decisions:
    1. Exact duplicate rows are removed to prevent train/test memorization leakage.
    2. Impossible ages (> 100 or < 18) and employment lengths (> 60) are set to NaN
       for median imputation inside the training-only preprocessor, or filtered if target is invalid.
    3. Rows with missing target (`loan_status`) are dropped.
    """
    cleaned = df.copy()
    report: dict[str, Any] = {"initial_rows": int(len(cleaned))}

    if TARGET_COLUMN in cleaned.columns:
        cleaned = cleaned.dropna(subset=[TARGET_COLUMN])
        cleaned[TARGET_COLUMN] = cleaned[TARGET_COLUMN].astype(int)
        cleaned = cleaned[cleaned[TARGET_COLUMN].isin([0, 1])]

    if drop_duplicates:
        before_dup = len(cleaned)
        cleaned = cleaned.drop_duplicates().reset_index(drop=True)
        report["duplicates_removed"] = int(before_dup - len(cleaned))
    else:
        report["duplicates_removed"] = 0

    # Coerce numeric feature columns before outlier checks so malformed strings become NaN
    for col in NUMERIC_FEATURES:
        if col in cleaned.columns:
            cleaned[col] = pd.to_numeric(cleaned[col], errors="coerce")

    # Domain outlier treatment: convert impossible sensor/entry errors to NaN
    # so they are imputed using training-fold medians without data leakage.
    age_outliers = (cleaned["person_age"] < 18) | (cleaned["person_age"] > 100)
    emp_outliers = (cleaned["person_emp_length"] < 0) | (
        cleaned["person_emp_length"] > 60
    )
    cleaned.loc[age_outliers, "person_age"] = np.nan
    cleaned.loc[emp_outliers, "person_emp_length"] = np.nan

    report["age_outliers_nullified"] = int(age_outliers.sum())
    report["emp_length_outliers_nullified"] = int(emp_outliers.sum())
    report["final_rows"] = int(len(cleaned))
    return cleaned, report


def ensure_benchmark_dataset(
    output_path: str | Path = Path("ml/data/credit_risk_dataset.csv"),
    n_samples: int = 12000,
    random_state: int = 42,
) -> Path:
    """Create a realistic benchmark credit risk CSV if no external Kaggle CSV is present.

    Follows the exact `credit_risk_v1` schema (11 features + `loan_status`),
    including realistic missingness (~3% in emp_length/int_rate) and ~22% default rate.
    """
    path = Path(output_path)
    if path.exists():
        return path

    path.parent.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(random_state)

    age = np.clip(rng.normal(28.5, 6.2, n_samples).round(), 19, 75).astype(float)
    income = np.clip(rng.lognormal(mean=10.9, sigma=0.55, size=n_samples), 12000, 350000).round(0)
    emp_len = np.clip(rng.exponential(4.2, n_samples).round(1), 0, 40)

    home_ownership = rng.choice(
        ["RENT", "MORTGAGE", "OWN", "OTHER"],
        size=n_samples,
        p=[0.50, 0.41, 0.08, 0.01],
    )
    loan_intent = rng.choice(
        [
            "EDUCATION",
            "MEDICAL",
            "VENTURE",
            "PERSONAL",
            "DEBTCONSOLIDATION",
            "HOMEIMPROVEMENT",
        ],
        size=n_samples,
        p=[0.20, 0.19, 0.17, 0.17, 0.16, 0.11],
    )
    loan_grade = rng.choice(
        ["A", "B", "C", "D", "E", "F", "G"],
        size=n_samples,
        p=[0.33, 0.32, 0.20, 0.10, 0.03, 0.015, 0.005],
    )

    grade_rate_base = {"A": 7.2, "B": 10.8, "C": 13.5, "D": 16.4, "E": 19.2, "F": 21.5, "G": 23.8}
    int_rate = np.array([grade_rate_base[g] for g in loan_grade]) + rng.normal(0, 1.1, n_samples)
    int_rate = np.clip(int_rate, 5.4, 26.0).round(2)

    loan_amnt = np.clip(rng.normal(9600, 5800, n_samples), 500, 35000).round(-2)
    loan_pct_inc = np.clip(loan_amnt / income, 0.01, 0.85).round(2)

    cred_hist = np.clip((age - 18) * rng.uniform(0.25, 0.8, n_samples), 1, 35).round(0)
    default_on_file = np.where(
        np.isin(loan_grade, ["D", "E", "F", "G"]) | (rng.random(n_samples) < 0.10),
        rng.choice(["Y", "N"], size=n_samples, p=[0.45, 0.55]),
        rng.choice(["Y", "N"], size=n_samples, p=[0.06, 0.94]),
    )

    # Underlying risk logit combining DTI, interest rate, grade, home ownership, and prior default
    grade_risk = np.array([{"A": -1.1, "B": -0.5, "C": 0.1, "D": 0.8, "E": 1.3, "F": 1.7, "G": 2.1}[g] for g in loan_grade])
    rent_risk = np.where(home_ownership == "RENT", 0.55, 0.0)
    prior_risk = np.where(default_on_file == "Y", 0.65, 0.0)
    logit = (
        -2.65
        + 4.4 * loan_pct_inc
        + 0.08 * (int_rate - 11.0)
        + grade_risk
        + rent_risk
        + prior_risk
        - 0.04 * np.minimum(emp_len, 15)
        + rng.normal(0, 0.35, n_samples)
    )
    prob = 1.0 / (1.0 + np.exp(-logit))
    loan_status = (rng.random(n_samples) < prob).astype(int)

    # Inject realistic missingness in emp_length (~2.8%) and int_rate (~8.5%)
    emp_len_series = emp_len.astype(object)
    int_rate_series = int_rate.astype(object)
    emp_mask = rng.random(n_samples) < 0.028
    rate_mask = rng.random(n_samples) < 0.085
    emp_len_series[emp_mask] = np.nan
    int_rate_series[rate_mask] = np.nan

    df = pd.DataFrame(
        {
            "person_age": age.astype(int),
            "person_income": income.astype(int),
            "person_home_ownership": home_ownership,
            "person_emp_length": emp_len_series,
            "loan_intent": loan_intent,
            "loan_grade": loan_grade,
            "loan_amnt": loan_amnt.astype(int),
            "loan_int_rate": int_rate_series,
            "loan_percent_income": loan_pct_inc,
            "cb_person_default_on_file": default_on_file,
            "cb_person_cred_hist_length": cred_hist.astype(int),
            "loan_status": loan_status,
        }
    )
    df.to_csv(path, index=False)
    return path
