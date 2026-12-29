"""Dataset profile definitions for supported credit-risk data sources."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class DatasetProfile:
    """Explicit schema, target semantics, and leakage rules for a credit-risk dataset."""

    profile_id: str
    display_name: str
    source_name: str
    source_url: str
    license_info: str
    version: str
    numeric_features: list[str]
    categorical_features: list[str]
    optional_features: list[str] = field(default_factory=list)
    identifier_columns: list[str] = field(default_factory=list)
    leakage_columns: list[str] = field(default_factory=list)
    target_column: str | None = None
    positive_labels: tuple[str, ...] = ("1", "true", "yes", "charged off", "default")
    negative_labels: tuple[str, ...] = ("0", "false", "no", "fully paid")
    excluded_target_labels: tuple[str, ...] = ()
    column_aliases: dict[str, list[str]] = field(default_factory=dict)
    known_limitations: str = ""

    @property
    def all_required_features(self) -> list[str]:
        return self.numeric_features + self.categorical_features

    def to_dict(self) -> dict[str, Any]:
        return {
            "profile_id": self.profile_id,
            "display_name": self.display_name,
            "source_name": self.source_name,
            "source_url": self.source_url,
            "license_info": self.license_info,
            "version": self.version,
            "numeric_features": self.numeric_features,
            "categorical_features": self.categorical_features,
            "optional_features": self.optional_features,
            "identifier_columns": self.identifier_columns,
            "leakage_columns": self.leakage_columns,
            "target_column": self.target_column,
            "positive_labels": list(self.positive_labels),
            "negative_labels": list(self.negative_labels),
            "excluded_target_labels": list(self.excluded_target_labels),
            "known_limitations": self.known_limitations,
        }


CREDIT_RISK_V1_PROFILE = DatasetProfile(
    profile_id="credit_risk_v1",
    display_name="Asterion Benchmark Credit Risk (credit_risk_v1)",
    source_name="Asterion Benchmark / Kaggle Credit Risk Schema",
    source_url="local://ml/data/sample_credit_risk.csv",
    license_info="Educational / Portfolio Benchmark",
    version="1.0.0",
    numeric_features=[
        "person_age",
        "person_income",
        "person_emp_length",
        "loan_amnt",
        "loan_int_rate",
        "loan_percent_income",
        "cb_person_cred_hist_length",
    ],
    categorical_features=[
        "person_home_ownership",
        "loan_intent",
        "loan_grade",
        "cb_person_default_on_file",
    ],
    target_column="loan_status",
    positive_labels=("1", "1.0", "true", "default"),
    negative_labels=("0", "0.0", "false", "non-default"),
    column_aliases={
        "person_age": ["age", "applicant_age"],
        "person_income": ["annual_inc", "annual_income", "income"],
        "person_home_ownership": ["home_ownership"],
        "person_emp_length": ["emp_length", "employment_length"],
        "loan_intent": ["purpose", "loan_purpose"],
        "loan_grade": ["grade"],
        "loan_amnt": ["loan_amount", "amount"],
        "loan_int_rate": ["int_rate", "interest_rate"],
        "loan_percent_income": ["dti_ratio", "loan_to_income"],
        "cb_person_default_on_file": ["prior_default", "default_on_file"],
        "cb_person_cred_hist_length": ["cred_hist_length", "credit_history_years"],
        "loan_status": ["default", "target", "loan_outcome"],
    },
    known_limitations="Benchmark schema; bundled 120-row sample is for workflow demonstration.",
)


LENDING_CLUB_PROFILE = DatasetProfile(
    profile_id="lending_club",
    display_name="LendingClub Loan Data",
    source_name="Kaggle LendingClub Loan Data (wordsforthewise/lending-club)",
    source_url="https://www.kaggle.com/datasets/wordsforthewise/lending-club",
    license_info="CC0: Public Domain (Kaggle)",
    version="1.0.0",
    numeric_features=[
        "loan_amnt",
        "int_rate",
        "installment",
        "annual_inc",
        "dti",
        "fico_range_low",
        "open_acc",
        "revol_bal",
        "revol_util",
        "total_acc",
    ],
    categorical_features=[
        "term",
        "grade",
        "emp_length",
        "home_ownership",
        "verification_status",
        "purpose",
    ],
    optional_features=["issue_d", "addr_state", "sub_grade", "pub_rec"],
    identifier_columns=["id", "member_id", "url"],
    # Post-origination repayment columns unavailable at loan application time
    leakage_columns=[
        "total_pymnt",
        "total_pymnt_inv",
        "total_rec_prncp",
        "total_rec_int",
        "total_rec_late_fee",
        "recoveries",
        "collection_recovery_fee",
        "last_pymnt_d",
        "last_pymnt_amnt",
        "next_pymnt_d",
        "out_prncp",
        "out_prncp_inv",
        "funded_amnt",
        "funded_amnt_inv",
        "last_fico_range_high",
        "last_fico_range_low",
    ],
    target_column="loan_status",
    positive_labels=(
        "charged off",
        "default",
        "does not meet the credit policy. status:charged off",
        "1",
    ),
    negative_labels=(
        "fully paid",
        "does not meet the credit policy. status:fully paid",
        "0",
    ),
    # Current and in-flight loans have incomplete outcome windows and must be excluded
    excluded_target_labels=(
        "current",
        "in grace period",
        "late (16-30 days)",
        "late (31-120 days)",
        "issued",
    ),
    column_aliases={
        "loan_amnt": ["loan_amount"],
        "int_rate": ["interest_rate", "loan_int_rate"],
        "annual_inc": ["annual_income", "person_income"],
        "home_ownership": ["person_home_ownership"],
        "emp_length": ["person_emp_length"],
        "purpose": ["loan_intent"],
        "grade": ["loan_grade"],
        "loan_status": ["loan_outcome", "status"],
    },
    known_limitations=(
        "Only matured loans (Fully Paid / Charged Off) are valid supervised targets; "
        "Current and Late loans are excluded from outcome evaluation, and post-origination "
        "payment columns are flagged as target leakage."
    ),
)


UCI_CREDIT_CARD_PROFILE = DatasetProfile(
    profile_id="uci_credit_card",
    display_name="UCI Default of Credit Card Clients",
    source_name="UCI Machine Learning Repository (Dataset ID 350)",
    source_url="https://archive.ics.uci.edu/dataset/350/default+of+credit+card+clients",
    license_info="CC BY 4.0 (UCI ML Repository)",
    version="1.0.0",
    numeric_features=[
        "LIMIT_BAL",
        "AGE",
        "BILL_AMT1",
        "BILL_AMT2",
        "BILL_AMT3",
        "BILL_AMT4",
        "BILL_AMT5",
        "BILL_AMT6",
        "PAY_AMT1",
        "PAY_AMT2",
        "PAY_AMT3",
        "PAY_AMT4",
        "PAY_AMT5",
        "PAY_AMT6",
    ],
    categorical_features=[
        "SEX",
        "EDUCATION",
        "MARRIAGE",
        "PAY_0",
        "PAY_2",
        "PAY_3",
        "PAY_4",
        "PAY_5",
        "PAY_6",
    ],
    identifier_columns=["ID"],
    target_column="default.payment.next.month",
    positive_labels=("1", "1.0", "yes", "default"),
    negative_labels=("0", "0.0", "no", "non-default"),
    column_aliases={
        "PAY_0": ["PAY_1"],
        "default.payment.next.month": [
            "default payment next month",
            "default_payment_next_month",
            "Y",
            "default",
        ],
    },
    known_limitations=(
        "Taiwan credit-card billing & repayment panel (Apr–Sep 2005); currency is NT$ "
        "and feature semantics are distinct from installment loan datasets."
    ),
)


HOME_CREDIT_PROFILE = DatasetProfile(
    profile_id="home_credit_default",
    display_name="Home Credit Default Risk",
    source_name="Kaggle Home Credit Default Risk",
    source_url="https://www.kaggle.com/competitions/home-credit-default-risk/data",
    license_info="Kaggle Competition Data Terms",
    version="1.0.0",
    numeric_features=[
        "AMT_INCOME_TOTAL",
        "AMT_CREDIT",
        "AMT_ANNUITY",
        "AMT_GOODS_PRICE",
        "DAYS_BIRTH",
        "DAYS_EMPLOYED",
        "EXT_SOURCE_1",
        "EXT_SOURCE_2",
        "EXT_SOURCE_3",
    ],
    categorical_features=[
        "NAME_CONTRACT_TYPE",
        "CODE_GENDER",
        "FLAG_OWN_CAR",
        "FLAG_OWN_REALTY",
        "NAME_INCOME_TYPE",
        "NAME_EDUCATION_TYPE",
        "NAME_HOUSING_TYPE",
    ],
    optional_features=[
        "BUREAU_CREDIT_COUNT",
        "BUREAU_ACTIVE_COUNT",
        "BUREAU_DEBT_SUM",
        "BUREAU_OVERDUE_SUM",
        "PREV_APP_COUNT",
        "PREV_APPROVED_COUNT",
        "PREV_REFUSED_COUNT",
        "PREV_AMT_CREDIT_MEAN",
    ],
    identifier_columns=["SK_ID_CURR", "SK_ID_BUREAU", "SK_ID_PREV"],
    target_column="TARGET",
    positive_labels=("1", "1.0"),
    negative_labels=("0", "0.0"),
    column_aliases={
        "AMT_INCOME_TOTAL": ["annual_income"],
        "AMT_CREDIT": ["loan_amount"],
        "TARGET": ["loan_status", "default"],
    },
    known_limitations=(
        "Relational multi-table schema; auxiliary bureau and previous_application records "
        "must be filtered to DAYS_CREDIT <= 0 / DAYS_DECISION <= 0 before aggregation."
    ),
)


CUSTOM_TABULAR_PROFILE = DatasetProfile(
    profile_id="custom_tabular",
    display_name="Custom Mapped Credit Dataset",
    source_name="User Uploaded CSV",
    source_url="user://upload",
    license_info="User Provided",
    version="1.0.0",
    numeric_features=[],
    categorical_features=[],
    target_column=None,
    known_limitations="User-defined schema; requires explicit target and feature confirmation.",
)


DATASET_PROFILES: dict[str, DatasetProfile] = {
    p.profile_id: p
    for p in (
        CREDIT_RISK_V1_PROFILE,
        LENDING_CLUB_PROFILE,
        UCI_CREDIT_CARD_PROFILE,
        HOME_CREDIT_PROFILE,
        CUSTOM_TABULAR_PROFILE,
    )
}


def get_dataset_profile(profile_id: str) -> DatasetProfile:
    """Return a registered DatasetProfile or raise KeyError."""
    if profile_id not in DATASET_PROFILES:
        raise KeyError(f"Unknown dataset profile: {profile_id}")
    return DATASET_PROFILES[profile_id]


def list_dataset_profiles() -> list[DatasetProfile]:
    """Return all registered dataset profiles."""
    return list(DATASET_PROFILES.values())
