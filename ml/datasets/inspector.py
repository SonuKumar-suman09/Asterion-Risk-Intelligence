"""CSV schema detection, semantic mapping suggestions, and dataset validation."""

from __future__ import annotations

import io
from typing import Any

import numpy as np
import pandas as pd

from ml.datasets.profiles import (
    DATASET_PROFILES,
    DatasetProfile,
    get_dataset_profile,
)

GENERIC_LEAKAGE_HINTS = {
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
    "last_fico_range_high",
    "last_fico_range_low",
    "settlement_amount",
    "settlement_date",
}


def _infer_dtype(series: pd.Series) -> str:
    if pd.api.types.is_numeric_dtype(series):
        return "numeric"
    parsed = pd.to_numeric(series.dropna().head(50), errors="coerce")
    if len(series.dropna()) > 0 and parsed.notna().mean() > 0.9:
        return "numeric"
    return "categorical"


def _normalize_col(name: str) -> str:
    return name.strip().lower().replace(" ", "_").replace("-", "_")


def detect_profile_and_mappings(df: pd.DataFrame) -> dict[str, Any]:
    """Inspect columns and suggest best-matching dataset profile and semantic mappings."""
    incoming_cols = [str(c).strip() for c in df.columns]
    norm_to_raw = {_normalize_col(c): c for c in incoming_cols}

    best_profile = DATASET_PROFILES["custom_tabular"]
    best_score = -1.0
    best_mapping: dict[str, str] = {}

    for pid, profile in DATASET_PROFILES.items():
        if pid == "custom_tabular":
            continue
        expected = profile.all_required_features + (
            [profile.target_column] if profile.target_column else []
        )
        if not expected:
            continue

        matched: dict[str, str] = {}
        for canonical in expected:
            norm_can = _normalize_col(canonical)
            if canonical in incoming_cols:
                matched[canonical] = canonical
            elif norm_can in norm_to_raw:
                matched[canonical] = norm_to_raw[norm_can]
            else:
                for alias in profile.column_aliases.get(canonical, []):
                    norm_alias = _normalize_col(alias)
                    if alias in incoming_cols:
                        matched[canonical] = alias
                        break
                    if norm_alias in norm_to_raw:
                        matched[canonical] = norm_to_raw[norm_alias]
                        break

        score = len(matched) / len(expected)
        if score > best_score:
            best_score = score
            best_profile = profile
            best_mapping = matched

    if best_score < 0.35:
        best_profile = DATASET_PROFILES["custom_tabular"]
        best_mapping = {}

    # Build per-column suggestions (incoming_column -> suggested_canonical)
    reverse_map = {raw: canonical for canonical, raw in best_mapping.items()}
    suggestions: list[dict[str, Any]] = []
    leakage_warnings: list[str] = []

    profile_leakage = set(best_profile.leakage_columns) | GENERIC_LEAKAGE_HINTS
    for col in incoming_cols:
        norm_col = _normalize_col(col)
        is_leakage = col in profile_leakage or norm_col in profile_leakage
        if is_leakage:
            leakage_warnings.append(col)

        suggested = reverse_map.get(col)
        confidence = "exact" if suggested == col else ("alias" if suggested else "unmapped")
        suggestions.append(
            {
                "incoming_column": col,
                "inferred_dtype": _infer_dtype(df[col]),
                "missing_count": int(df[col].isna().sum()),
                "unique_count": int(df[col].nunique(dropna=True)),
                "suggested_field": suggested,
                "confidence": confidence,
                "is_potential_leakage": is_leakage,
            }
        )

    target_guess = best_mapping.get(best_profile.target_column or "", None)
    if target_guess is None:
        for cand in ("loan_status", "TARGET", "default.payment.next.month", "default", "target"):
            if cand in incoming_cols:
                target_guess = cand
                break

    return {
        "detected_profile_id": best_profile.profile_id,
        "detected_profile_name": best_profile.display_name,
        "match_ratio": round(float(max(best_score, 0.0)), 4),
        "suggested_target_column": target_guess,
        "suggested_mapping": best_mapping,
        "columns": suggestions,
        "leakage_warnings": leakage_warnings,
    }


def inspect_csv_bytes(raw_bytes: bytes) -> dict[str, Any]:
    """Parse CSV bytes and return schema detection, mapping suggestions, and preview."""
    if not raw_bytes:
        raise ValueError("Uploaded CSV file is empty.")
    df = pd.read_csv(io.BytesIO(raw_bytes))
    df.columns = [str(c).strip() for c in df.columns]
    if df.empty:
        raise ValueError("Uploaded CSV contains headers but zero rows.")

    detection = detect_profile_and_mappings(df)
    preview = df.head(5).astype(object).where(pd.notna(df.head(5)), None).to_dict(orient="records")
    return {
        "row_count": int(len(df)),
        "column_count": int(len(df.columns)),
        "duplicate_count": int(df.duplicated().sum()),
        "preview_rows": preview,
        **detection,
    }


def _evaluate_target_series(
    series: pd.Series, profile: DatasetProfile
) -> dict[str, Any]:
    """Inspect target labels against profile definitions without silent coercion."""
    non_null = series.dropna().astype(str).str.strip()
    lower = non_null.str.lower()
    pos_set = {lbl.lower() for lbl in profile.positive_labels}
    neg_set = {lbl.lower() for lbl in profile.negative_labels}
    excl_set = {lbl.lower() for lbl in profile.excluded_target_labels}

    pos_count = int(lower.isin(pos_set).sum())
    neg_count = int(lower.isin(neg_set).sum())
    excl_count = int(lower.isin(excl_set).sum())
    unknown_labels = sorted(
        {
            raw
            for raw, low in zip(non_null, lower)
            if low not in pos_set and low not in neg_set and low not in excl_set
        }
    )

    matured_total = pos_count + neg_count
    default_rate = round(pos_count / matured_total, 4) if matured_total > 0 else None

    return {
        "total_non_null": int(len(non_null)),
        "positive_count": pos_count,
        "negative_count": neg_count,
        "excluded_ambiguous_count": excl_count,
        "unknown_labels": unknown_labels[:20],
        "matured_default_rate": default_rate,
    }


def confirm_and_validate_dataset(
    df: pd.DataFrame,
    *,
    profile_id: str,
    column_mapping: dict[str, str] | None = None,
    target_column: str | None = None,
) -> dict[str, Any]:
    """Validate mapped dataset against profile requirements and compute EDA metrics."""
    profile = get_dataset_profile(profile_id)
    incoming_cols = [str(c).strip() for c in df.columns]
    mapping = dict(column_mapping or {})

    # Fill identity mappings when canonical names already exist in incoming_cols
    for req in profile.all_required_features:
        if req not in mapping and req in incoming_cols:
            mapping[req] = req

    missing_required = [
        req
        for req in profile.all_required_features
        if req not in mapping or mapping[req] not in incoming_cols
    ]

    effective_target = target_column or mapping.get(profile.target_column or "")
    if effective_target is None and profile.target_column in incoming_cols:
        effective_target = profile.target_column

    target_summary: dict[str, Any] | None = None
    if effective_target and effective_target in incoming_cols:
        target_summary = _evaluate_target_series(df[effective_target], profile)

    # Numeric & categorical distributions from actual dataset columns
    numeric_cols = [
        c for c in incoming_cols if pd.api.types.is_numeric_dtype(df[c]) and c not in profile.identifier_columns
    ]
    categorical_cols = [
        c for c in incoming_cols if not pd.api.types.is_numeric_dtype(df[c]) and c not in profile.identifier_columns
    ]

    numeric_stats: dict[str, Any] = {}
    for col in numeric_cols[:12]:
        s = pd.to_numeric(df[col], errors="coerce").dropna()
        if len(s) == 0:
            continue
        q1, q3 = float(s.quantile(0.25)), float(s.quantile(0.75))
        iqr = q3 - q1
        outliers = int(((s < q1 - 1.5 * iqr) | (s > q3 + 1.5 * iqr)).sum()) if iqr > 0 else 0
        numeric_stats[col] = {
            "mean": round(float(s.mean()), 4),
            "std": round(float(s.std()), 4) if len(s) > 1 else 0.0,
            "min": round(float(s.min()), 4),
            "median": round(float(s.median()), 4),
            "max": round(float(s.max()), 4),
            "iqr_outlier_count": outliers,
        }

    categorical_stats: dict[str, list[dict[str, Any]]] = {}
    for col in categorical_cols[:8]:
        vc = df[col].fillna("Missing").astype(str).value_counts().head(8)
        categorical_stats[col] = [
            {"category": str(k), "count": int(v)} for k, v in vc.items()
        ]

    leakage_detected = [
        c for c in incoming_cols
        if c in set(profile.leakage_columns) | GENERIC_LEAKAGE_HINTS
    ]

    return {
        "profile_id": profile.profile_id,
        "profile_name": profile.display_name,
        "source_name": profile.source_name,
        "license_info": profile.license_info,
        "missing_required_fields": missing_required,
        "is_compatible_with_profile": len(missing_required) == 0,
        "resolved_mapping": mapping,
        "target_column": effective_target,
        "target_summary": target_summary,
        "leakage_warnings": leakage_detected,
        "duplicate_count": int(df.duplicated().sum()),
        "numeric_stats": numeric_stats,
        "categorical_stats": categorical_stats,
    }
