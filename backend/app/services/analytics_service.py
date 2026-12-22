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
from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.models.entities import Dataset, ModelVersion, Prediction, User
from app.services.model_registry import get_active_model


def _prediction_filter_conditions(
    *,
    user: User,
    date_from: date | None = None,
    date_to: date | None = None,
    risk_category: str | None = None,
    loan_intent: str | None = None,
    home_ownership: str | None = None,
    dataset_id: UUID | None = None,
) -> list[Any]:
    conditions: list[Any] = []
    if user.role != "admin":
        conditions.append(Prediction.user_id == user.id)
    if date_from is not None:
        start_dt = datetime.combine(date_from, time.min, tzinfo=timezone.utc)
        conditions.append(Prediction.created_at >= start_dt)
    if date_to is not None:
        end_dt = datetime.combine(date_to, time.max, tzinfo=timezone.utc)
        conditions.append(Prediction.created_at <= end_dt)
    if risk_category:
        conditions.append(Prediction.risk_category == risk_category)
    if loan_intent:
        conditions.append(
            Prediction.input_features["loan_intent"].as_string() == loan_intent
        )
    if home_ownership:
        conditions.append(
            Prediction.input_features["person_home_ownership"].as_string()
            == home_ownership
        )
    if dataset_id is not None:
        conditions.append(Prediction.dataset_id == dataset_id)
    return conditions


def _query_filtered_predictions(
    db: Session,
    *,
    user: User,
    date_from: date | None = None,
    date_to: date | None = None,
    risk_category: str | None = None,
    loan_intent: str | None = None,
    home_ownership: str | None = None,
    dataset_id: UUID | None = None,
) -> list[Prediction]:
    conditions = _prediction_filter_conditions(
        user=user,
        date_from=date_from,
        date_to=date_to,
        risk_category=risk_category,
        loan_intent=loan_intent,
        home_ownership=home_ownership,
        dataset_id=dataset_id,
    )
    stmt = (
        select(Prediction)
        .where(*conditions)
        .order_by(Prediction.created_at.desc(), Prediction.id.desc())
    )
    return list(db.scalars(stmt).all())


def _build_risk_distribution_from_counts(
    low_cnt: int, med_cnt: int, high_cnt: int
) -> list[dict[str, Any]]:
    total = low_cnt + med_cnt + high_cnt
    counts = {"low": low_cnt, "medium": med_cnt, "high": high_cnt}
    return [
        {
            "category": cat,
            "count": counts[cat],
            "percentage": round((counts[cat] / total) * 100, 2) if total else 0.0,
        }
        for cat in ("low", "medium", "high")
    ]


def _build_risk_distribution(preds: list[Prediction]) -> list[dict[str, Any]]:
    counts = {"low": 0, "medium": 0, "high": 0}
    for p in preds:
        if p.risk_category in counts:
            counts[p.risk_category] += 1
    return _build_risk_distribution_from_counts(
        counts["low"], counts["medium"], counts["high"]
    )


def _iter_calendar_months(start_ym: str, end_ym: str) -> list[str]:
    sy, sm = (int(x) for x in start_ym.split("-"))
    ey, em = (int(x) for x in end_ym.split("-"))
    months: list[str] = []
    y, m = sy, sm
    while (y, m) <= (ey, em):
        months.append(f"{y:04d}-{m:02d}")
        m += 1
        if m > 12:
            m = 1
            y += 1
    return months


def _build_monthly_trends_from_rows(
    rows: list[tuple[datetime, float, str]]
) -> list[dict[str, Any]]:
    if not rows:
        return []
    buckets: dict[str, list[tuple[float, str]]] = defaultdict(list)
    for created_at, prob, risk_cat in rows:
        if created_at.tzinfo is not None:
            dt_utc = created_at.astimezone(timezone.utc)
        else:
            dt_utc = created_at
        buckets[dt_utc.strftime("%Y-%m")].append((float(prob), risk_cat))

    sorted_keys = sorted(buckets.keys())
    if len(sorted_keys) >= 2:
        month_keys = _iter_calendar_months(sorted_keys[0], sorted_keys[-1])[-12:]
    else:
        month_keys = sorted_keys

    trends: list[dict[str, Any]] = []
    for month in month_keys:
        items = buckets.get(month, [])
        if items:
            avg_prob = sum(p for p, _ in items) / len(items)
            high_cnt = sum(1 for _, rc in items if rc == "high")
            trends.append(
                {
                    "month": month,
                    "count": len(items),
                    "avg_probability": round(avg_prob, 4),
                    "high_risk_count": high_cnt,
                }
            )
        else:
            trends.append(
                {
                    "month": month,
                    "count": 0,
                    "avg_probability": 0.0,
                    "high_risk_count": 0,
                }
            )
    return trends


def _build_monthly_trends(preds: list[Prediction]) -> list[dict[str, Any]]:
    return _build_monthly_trends_from_rows(
        [(p.created_at, p.default_probability, p.risk_category) for p in preds]
    )


def _build_probability_histogram(probs: list[float]) -> list[dict[str, Any]]:
    if not probs:
        return []
    bins = [
        ("0–20%", 0.0, 0.2),
        ("20–40%", 0.2, 0.4),
        ("40–60%", 0.4, 0.6),
        ("60–80%", 0.6, 0.8),
        ("80–100%", 0.8, 1.01),
    ]
    counts = {label: 0 for label, _, _ in bins}
    for p in probs:
        for label, lo, hi in bins:
            if lo <= p < hi:
                counts[label] += 1
                break
    return [{"label": label, "count": counts[label]} for label, _, _ in bins]


def _build_feature_breakdown_from_rows(
    rows: list[tuple[datetime, float, str, dict[str, Any]]], feature_key: str
) -> list[dict[str, Any]]:
    groups: dict[str, list[float]] = defaultdict(list)
    for _, prob, _, features in rows:
        val = str((features or {}).get(feature_key, "Unknown"))
        groups[val].append(float(prob))
    return [
        {
            "category": cat,
            "count": len(probs),
            "avg_probability": round(sum(probs) / len(probs), 4),
        }
        for cat, probs in sorted(groups.items(), key=lambda kv: len(kv[1]), reverse=True)
    ]


def compute_overview_analytics(
    db: Session,
    *,
    user: User,
    date_from: date | None = None,
    date_to: date | None = None,
    risk_category: str | None = None,
    loan_intent: str | None = None,
    home_ownership: str | None = None,
    page: int = 1,
    page_size: int = 10,
) -> dict[str, Any]:
    """Compute Executive Dashboard KPIs and BI charts strictly from DB records."""
    conditions = _prediction_filter_conditions(
        user=user,
        date_from=date_from,
        date_to=date_to,
        risk_category=risk_category,
        loan_intent=loan_intent,
        home_ownership=home_ownership,
    )

    agg_row = db.execute(
        select(
            func.count(Prediction.id),
            func.coalesce(
                func.sum(case((Prediction.risk_category == "high", 1), else_=0)), 0
            ),
            func.coalesce(
                func.sum(case((Prediction.risk_category == "medium", 1), else_=0)), 0
            ),
            func.coalesce(
                func.sum(case((Prediction.risk_category == "low", 1), else_=0)), 0
            ),
            func.avg(Prediction.default_probability),
            func.coalesce(
                func.sum(case((Prediction.actual_default.is_not(None), 1), else_=0)), 0
            ),
            func.coalesce(
                func.sum(case((Prediction.actual_default.is_(True), 1), else_=0)), 0
            ),
        ).where(*conditions)
    ).one()

    total = int(agg_row[0] or 0)
    high_cnt = int(agg_row[1] or 0)
    med_cnt = int(agg_row[2] or 0)
    low_cnt = int(agg_row[3] or 0)
    avg_prob = round(float(agg_row[4]), 4) if total > 0 and agg_row[4] is not None else None
    verified_count = int(agg_row[5] or 0)
    verified_defaults = int(agg_row[6] or 0)
    verified_rate = (
        round(verified_defaults / verified_count, 4) if verified_count > 0 else None
    )

    ds_stmt = select(func.coalesce(func.sum(Dataset.row_count), 0))
    if user.role != "admin":
        ds_stmt = ds_stmt.where(Dataset.uploaded_by == user.id)
    total_dataset_applications = int(db.scalar(ds_stmt) or 0)

    detail_rows: list[tuple[datetime, float, str, dict[str, Any]]] = [
        (r[0], float(r[1]), r[2], r[3] or {})
        for r in db.execute(
            select(
                Prediction.created_at,
                Prediction.default_probability,
                Prediction.risk_category,
                Prediction.input_features,
            )
            .where(*conditions)
            .order_by(Prediction.created_at.desc())
        ).all()
    ]

    # Distinct filter options from user's accessible predictions
    base_cond = [] if user.role == "admin" else [Prediction.user_id == user.id]
    feature_samples = db.scalars(
        select(Prediction.input_features).where(*base_cond).limit(2000)
    ).all()
    avail_intents = sorted(
        {
            str(f["loan_intent"])
            for f in feature_samples
            if f and f.get("loan_intent")
        }
    )
    avail_ownership = sorted(
        {
            str(f["person_home_ownership"])
            for f in feature_samples
            if f and f.get("person_home_ownership")
        }
    )

    scatter_points: list[dict[str, Any]] = []
    for _, prob, risk_cat, features in detail_rows[:150]:
        inc = features.get("person_income")
        loan = features.get("loan_amnt")
        if inc is not None and loan is not None:
            scatter_points.append(
                {
                    "person_income": float(inc),
                    "loan_amnt": float(loan),
                    "default_probability": round(prob, 4),
                    "risk_category": risk_cat,
                    "loan_grade": features.get("loan_grade"),
                }
            )

    active_mv = get_active_model(db)
    active_model_summary: dict[str, Any] | None = None
    if active_mv is not None:
        test_metric = next(
            (m for m in active_mv.metrics if m.split == "test"),
            active_mv.metrics[0] if active_mv.metrics else None,
        )
        eval_dataset_name: str | None = "credit_risk_v1"
        if active_mv.dataset_id is not None:
            ds_name = db.scalar(
                select(Dataset.name).where(Dataset.id == active_mv.dataset_id)
            )
            if ds_name:
                eval_dataset_name = ds_name
        cal_report = active_mv.calibration_report or {}
        active_model_summary = {
            "model_name": active_mv.model_name,
            "version": active_mv.version,
            "roc_auc": test_metric.roc_auc if test_metric else None,
            "pr_auc": test_metric.pr_auc if test_metric else None,
            "f1_score": test_metric.f1_score if test_metric else None,
            "brier_score": test_metric.brier_score if test_metric else None,
            "ece": cal_report.get("ece"),
            "evaluation_split": test_metric.split if test_metric else None,
            "evaluated_at": active_mv.trained_at,
            "evaluation_dataset": eval_dataset_name,
        }

    offset = (page - 1) * page_size
    recent_rows = list(
        db.scalars(
            select(Prediction)
            .where(*conditions)
            .order_by(Prediction.created_at.desc(), Prediction.id.desc())
            .offset(offset)
            .limit(page_size)
        ).all()
    )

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
        for p in recent_rows
    ]

    return {
        "total_applications": total,
        "total_dataset_applications": total_dataset_applications,
        "high_risk_count": high_cnt,
        "medium_risk_count": med_cnt,
        "low_risk_count": low_cnt,
        "avg_predicted_default_probability": avg_prob,
        "verified_outcome_count": verified_count,
        "verified_default_rate": verified_rate,
        "risk_distribution": _build_risk_distribution_from_counts(
            low_cnt, med_cnt, high_cnt
        ),
        "monthly_trends": _build_monthly_trends_from_rows(
            [(r[0], r[1], r[2]) for r in detail_rows]
        ),
        "probability_distribution": _build_probability_histogram(
            [r[1] for r in detail_rows]
        ),
        "loan_purpose_analysis": _build_feature_breakdown_from_rows(
            detail_rows, "loan_intent"
        ),
        "home_ownership_analysis": _build_feature_breakdown_from_rows(
            detail_rows, "person_home_ownership"
        ),
        "income_vs_loan_scatter": scatter_points,
        "available_loan_intents": avail_intents,
        "available_home_ownerships": avail_ownership,
        "active_model": active_model_summary,
        "recent_predictions": recent,
        "recent_total": total,
        "recent_page": page,
        "recent_page_size": page_size,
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
    loan_intent: str | None = None,
    home_ownership: str | None = None,
    dataset_id: UUID | None = None,
) -> str:
    """Serialize filtered predictions with model metadata to a CSV string."""
    conditions = _prediction_filter_conditions(
        user=user,
        date_from=date_from,
        date_to=date_to,
        risk_category=risk_category,
        loan_intent=loan_intent,
        home_ownership=home_ownership,
        dataset_id=dataset_id,
    )
    rows = db.execute(
        select(Prediction, ModelVersion.model_name, ModelVersion.version)
        .outerjoin(ModelVersion, Prediction.model_version_id == ModelVersion.id)
        .where(*conditions)
        .order_by(Prediction.created_at.desc(), Prediction.id.desc())
    ).all()

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        [
            "prediction_id",
            "created_at",
            "model_name",
            "model_version",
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
    for p, model_name, model_version in rows:
        f = p.input_features
        writer.writerow(
            [
                _sanitize_csv_cell(str(p.id)),
                _sanitize_csv_cell(p.created_at.isoformat()),
                _sanitize_csv_cell(model_name or ""),
                _sanitize_csv_cell(model_version or ""),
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
