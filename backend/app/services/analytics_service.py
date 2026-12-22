"""Analytics aggregation service computing real metrics from PostgreSQL records."""

from __future__ import annotations

import csv
import io
from collections import defaultdict
from datetime import date, datetime, time, timezone
from typing import Any
from uuid import UUID

import numpy as np
import pandas as pd
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.entities import Prediction, User
from app.services.model_registry import get_active_model


def _query_filtered_predictions(
    db: Session,
    *,
    user: User,
    date_from: date | None = None,
    date_to: date | None = None,
    risk_category: str | None = None,
    dataset_id: UUID | None = None,
) -> list[Prediction]:
    stmt = select(Prediction).order_by(Prediction.created_at.desc())
    if user.role != "admin":
        stmt = stmt.where(Prediction.user_id == user.id)
    if date_from is not None:
        start_dt = datetime.combine(date_from, time.min, tzinfo=timezone.utc)
        stmt = stmt.where(Prediction.created_at >= start_dt)
    if date_to is not None:
        end_dt = datetime.combine(date_to, time.max, tzinfo=timezone.utc)
        stmt = stmt.where(Prediction.created_at <= end_dt)
    if risk_category:
        stmt = stmt.where(Prediction.risk_category == risk_category)
    if dataset_id is not None:
        stmt = stmt.where(Prediction.dataset_id == dataset_id)
    return list(db.scalars(stmt).all())


def _build_risk_distribution(preds: list[Prediction]) -> list[dict[str, Any]]:
    total = len(preds)
    counts = {"low": 0, "medium": 0, "high": 0}
    for p in preds:
        if p.risk_category in counts:
            counts[p.risk_category] += 1
    return [
        {
            "category": cat,
            "count": counts[cat],
            "percentage": round((counts[cat] / total) * 100, 2) if total else 0.0,
        }
        for cat in ("low", "medium", "high")
    ]


def _build_monthly_trends(preds: list[Prediction]) -> list[dict[str, Any]]:
    buckets: dict[str, list[Prediction]] = defaultdict(list)
    for p in preds:
        month_key = p.created_at.strftime("%Y-%m")
        buckets[month_key].append(p)

    trends: list[dict[str, Any]] = []
    for month in sorted(buckets.keys()):
        items = buckets[month]
        avg_prob = sum(i.default_probability for i in items) / len(items)
        high_cnt = sum(1 for i in items if i.risk_category == "high")
        trends.append(
            {
                "month": month,
                "count": len(items),
                "avg_probability": round(avg_prob, 4),
                "high_risk_count": high_cnt,
            }
        )
    return trends


def compute_overview_analytics(
    db: Session,
    *,
    user: User,
    date_from: date | None = None,
    date_to: date | None = None,
    risk_category: str | None = None,
) -> dict[str, Any]:
    """Compute Executive Dashboard KPIs and charts strictly from DB records."""
    preds = _query_filtered_predictions(
        db,
        user=user,
        date_from=date_from,
        date_to=date_to,
        risk_category=risk_category,
    )

    total = len(preds)
    high_cnt = sum(1 for p in preds if p.risk_category == "high")
    med_cnt = sum(1 for p in preds if p.risk_category == "medium")
    low_cnt = sum(1 for p in preds if p.risk_category == "low")

    avg_prob = (
        round(sum(p.default_probability for p in preds) / total, 4)
        if total > 0
        else None
    )

    verified = [p for p in preds if p.actual_default is not None]
    verified_count = len(verified)
    verified_rate = (
        round(sum(1 for p in verified if p.actual_default) / verified_count, 4)
        if verified_count > 0
        else None
    )

    active_mv = get_active_model(db)
    active_model_summary: dict[str, Any] | None = None
    if active_mv is not None:
        test_metric = next(
            (m for m in active_mv.metrics if m.split == "test"),
            active_mv.metrics[0] if active_mv.metrics else None,
        )
        active_model_summary = {
            "model_name": active_mv.model_name,
            "version": active_mv.version,
            "roc_auc": test_metric.roc_auc if test_metric else None,
            "pr_auc": test_metric.pr_auc if test_metric else None,
            "f1_score": test_metric.f1_score if test_metric else None,
            "brier_score": test_metric.brier_score if test_metric else None,
        }

    recent = [
        {
            "id": p.id,
            "default_probability": p.default_probability,
            "risk_category": p.risk_category,
            "actual_default": p.actual_default,
            "loan_amnt": p.input_features.get("loan_amnt"),
            "person_income": p.input_features.get("person_income"),
            "loan_grade": p.input_features.get("loan_grade"),
            "created_at": p.created_at,
        }
        for p in preds[:10]
    ]

    return {
        "total_applications": total,
        "high_risk_count": high_cnt,
        "medium_risk_count": med_cnt,
        "low_risk_count": low_cnt,
        "avg_predicted_default_probability": avg_prob,
        "verified_outcome_count": verified_count,
        "verified_default_rate": verified_rate,
        "risk_distribution": _build_risk_distribution(preds),
        "monthly_trends": _build_monthly_trends(preds),
        "active_model": active_model_summary,
        "recent_predictions": recent,
    }


def _build_histogram(values: list[float], bins: int = 6) -> list[dict[str, Any]]:
    if not values:
        return []
    arr = np.asarray(values, dtype=float)
    if np.all(arr == arr[0]):
        return [{"label": f"{arr[0]:,.0f}", "count": int(len(arr))}]
    counts, edges = np.histogram(arr, bins=bins)
    return [
        {
            "label": f"{edges[i]:,.0f}–{edges[i + 1]:,.0f}",
            "count": int(counts[i]),
        }
        for i in range(len(counts))
    ]


def _build_category_breakdown(
    preds: list[Prediction], feature_key: str
) -> list[dict[str, Any]]:
    groups: dict[str, list[float]] = defaultdict(list)
    for p in preds:
        val = str(p.input_features.get(feature_key, "Unknown"))
        groups[val].append(p.default_probability)

    return [
        {
            "category": cat,
            "count": len(probs),
            "avg_probability": round(sum(probs) / len(probs), 4),
        }
        for cat, probs in sorted(groups.items(), key=lambda kv: len(kv[1]), reverse=True)
    ]


def compute_portfolio_analytics(
    db: Session,
    *,
    user: User,
    date_from: date | None = None,
    date_to: date | None = None,
    risk_category: str | None = None,
    dataset_id: UUID | None = None,
) -> dict[str, Any]:
    """Compute Portfolio Analytics distributions, segments, and correlations."""
    preds = _query_filtered_predictions(
        db,
        user=user,
        date_from=date_from,
        date_to=date_to,
        risk_category=risk_category,
        dataset_id=dataset_id,
    )

    incomes = [
        float(p.input_features["person_income"])
        for p in preds
        if p.input_features.get("person_income") is not None
    ]
    loan_amnts = [
        float(p.input_features["loan_amnt"])
        for p in preds
        if p.input_features.get("loan_amnt") is not None
    ]
    int_rates = [
        float(p.input_features["loan_int_rate"])
        for p in preds
        if p.input_features.get("loan_int_rate") is not None
    ]

    default_groups: dict[str, list[float]] = defaultdict(list)
    for p in preds:
        label = (
            "Verified Default"
            if p.actual_default is True
            else ("Verified Non-Default" if p.actual_default is False else "Unverified")
        )
        default_groups[label].append(p.default_probability)
    default_dist = [
        {
            "category": k,
            "count": len(v),
            "avg_probability": round(sum(v) / len(v), 4),
        }
        for k, v in default_groups.items()
    ]

    # Correlation matrix across core numeric fields + predicted probability
    corr_entries: list[dict[str, Any]] = []
    if len(preds) >= 3:
        rows = []
        for p in preds:
            f = p.input_features
            rows.append(
                {
                    "person_age": f.get("person_age"),
                    "person_income": f.get("person_income"),
                    "loan_amnt": f.get("loan_amnt"),
                    "loan_int_rate": f.get("loan_int_rate"),
                    "loan_percent_income": f.get("loan_percent_income"),
                    "default_probability": p.default_probability,
                }
            )
        corr_df = pd.DataFrame(rows).apply(pd.to_numeric, errors="coerce").corr()
        corr_df = corr_df.fillna(0.0).round(3)
        for col in corr_df.columns:
            corr_entries.append(
                {
                    "feature": str(col),
                    "correlations": {
                        str(k): float(v) for k, v in corr_df[col].to_dict().items()
                    },
                }
            )

    return {
        "total_records": len(preds),
        "risk_distribution": _build_risk_distribution(preds),
        "default_distribution": default_dist,
        "income_distribution": _build_histogram(incomes),
        "loan_amount_distribution": _build_histogram(loan_amnts),
        "interest_rate_distribution": _build_histogram(int_rates),
        "home_ownership_analysis": _build_category_breakdown(
            preds, "person_home_ownership"
        ),
        "loan_intent_analysis": _build_category_breakdown(preds, "loan_intent"),
        "loan_grade_analysis": _build_category_breakdown(preds, "loan_grade"),
        "correlation_matrix": corr_entries,
        "monthly_trends": _build_monthly_trends(preds),
    }


def _sanitize_csv_cell(value: Any) -> Any:
    """Neutralize spreadsheet formula injection (=, +, -, @, tab, CR)."""
    if isinstance(value, str) and value and value[0] in ("=", "+", "-", "@", "\t", "\r"):
        return f"'{value}"
    return value


def export_predictions_csv(
    db: Session,
    *,
    user: User,
    date_from: date | None = None,
    date_to: date | None = None,
    risk_category: str | None = None,
    dataset_id: UUID | None = None,
) -> str:
    """Serialize filtered predictions to a CSV string for download."""
    preds = _query_filtered_predictions(
        db,
        user=user,
        date_from=date_from,
        date_to=date_to,
        risk_category=risk_category,
        dataset_id=dataset_id,
    )
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        [
            "prediction_id",
            "created_at",
            "default_probability",
            "risk_category",
            "actual_default",
            "person_age",
            "person_income",
            "person_home_ownership",
            "loan_intent",
            "loan_grade",
            "loan_amnt",
            "loan_int_rate",
        ]
    )
    for p in preds:
        f = p.input_features
        writer.writerow(
            [
                _sanitize_csv_cell(str(p.id)),
                _sanitize_csv_cell(p.created_at.isoformat()),
                p.default_probability,
                _sanitize_csv_cell(p.risk_category),
                p.actual_default if p.actual_default is not None else "",
                f.get("person_age", ""),
                f.get("person_income", ""),
                _sanitize_csv_cell(f.get("person_home_ownership", "")),
                _sanitize_csv_cell(f.get("loan_intent", "")),
                _sanitize_csv_cell(f.get("loan_grade", "")),
                f.get("loan_amnt", ""),
                f.get("loan_int_rate", ""),
            ]
        )
    return buf.getvalue()
