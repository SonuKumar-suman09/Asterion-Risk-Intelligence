"""Relational aggregation adapter for Home Credit Default Risk tables."""

from __future__ import annotations

import pandas as pd


def aggregate_home_credit_tables(
    application_df: pd.DataFrame,
    *,
    bureau_df: pd.DataFrame | None = None,
    previous_app_df: pd.DataFrame | None = None,
) -> pd.DataFrame:
    """Aggregate auxiliary Home Credit tables onto `SK_ID_CURR` without temporal leakage.

    Temporal guards:
    - `bureau_df`: keeps only records with `DAYS_CREDIT <= 0` (historical relative to
      current application date).
    - `previous_app_df`: keeps only records with `DAYS_DECISION <= 0` (decided on or
      before current application date).
    """
    result = application_df.copy()
    if "SK_ID_CURR" not in result.columns:
        raise ValueError("application_df must contain identifier column 'SK_ID_CURR'.")

    if bureau_df is not None and len(bureau_df) > 0:
        if "SK_ID_CURR" not in bureau_df.columns:
            raise ValueError("bureau_df must contain 'SK_ID_CURR'.")
        b = bureau_df.copy()
        if "DAYS_CREDIT" in b.columns:
            b = b[pd.to_numeric(b["DAYS_CREDIT"], errors="coerce") <= 0]

        agg_spec: dict[str, tuple[str, str]] = {
            "BUREAU_CREDIT_COUNT": ("SK_ID_CURR", "count"),
        }
        if "CREDIT_ACTIVE" in b.columns:
            b["_is_active"] = (b["CREDIT_ACTIVE"].astype(str) == "Active").astype(int)
            agg_spec["BUREAU_ACTIVE_COUNT"] = ("_is_active", "sum")
        if "AMT_CREDIT_SUM_DEBT" in b.columns:
            b["AMT_CREDIT_SUM_DEBT"] = pd.to_numeric(
                b["AMT_CREDIT_SUM_DEBT"], errors="coerce"
            ).fillna(0.0)
            agg_spec["BUREAU_DEBT_SUM"] = ("AMT_CREDIT_SUM_DEBT", "sum")
        if "AMT_CREDIT_SUM_OVERDUE" in b.columns:
            b["AMT_CREDIT_SUM_OVERDUE"] = pd.to_numeric(
                b["AMT_CREDIT_SUM_OVERDUE"], errors="coerce"
            ).fillna(0.0)
            agg_spec["BUREAU_OVERDUE_SUM"] = ("AMT_CREDIT_SUM_OVERDUE", "sum")

        b_agg = b.groupby("SK_ID_CURR", as_index=False).agg(**agg_spec)
        result = result.merge(b_agg, on="SK_ID_CURR", how="left")

    if previous_app_df is not None and len(previous_app_df) > 0:
        if "SK_ID_CURR" not in previous_app_df.columns:
            raise ValueError("previous_app_df must contain 'SK_ID_CURR'.")
        p = previous_app_df.copy()
        if "DAYS_DECISION" in p.columns:
            p = p[pd.to_numeric(p["DAYS_DECISION"], errors="coerce") <= 0]

        p_agg_spec: dict[str, tuple[str, str]] = {
            "PREV_APP_COUNT": ("SK_ID_CURR", "count"),
        }
        if "NAME_CONTRACT_STATUS" in p.columns:
            status_str = p["NAME_CONTRACT_STATUS"].astype(str)
            p["_is_approved"] = (status_str == "Approved").astype(int)
            p["_is_refused"] = (status_str == "Refused").astype(int)
            p_agg_spec["PREV_APPROVED_COUNT"] = ("_is_approved", "sum")
            p_agg_spec["PREV_REFUSED_COUNT"] = ("_is_refused", "sum")
        if "AMT_CREDIT" in p.columns:
            p["AMT_CREDIT"] = pd.to_numeric(p["AMT_CREDIT"], errors="coerce")
            p_agg_spec["PREV_AMT_CREDIT_MEAN"] = ("AMT_CREDIT", "mean")

        p_agg = p.groupby("SK_ID_CURR", as_index=False).agg(**p_agg_spec)
        result = result.merge(p_agg, on="SK_ID_CURR", how="left")

    return result
