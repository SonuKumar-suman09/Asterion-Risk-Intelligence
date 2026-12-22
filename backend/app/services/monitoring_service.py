"""Model monitoring service: PSI drift, verified-outcome metrics, and fairness."""

from __future__ import annotations

import json
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    brier_score_loss,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.entities import MonitoringSnapshot, Prediction, User
from app.services.model_registry import REPO_ROOT, list_registered_models

DEFAULT_REFERENCE_STATS_PATH = REPO_ROOT / "ml" / "artifacts" / "reference_stats.json"


def compute_psi(
    expected_props: list[float] | np.ndarray,
    actual_props: list[float] | np.ndarray,
    eps: float = 1e-6,
) -> float:
    """Compute Population Stability Index between reference and current proportions."""
    exp = np.clip(np.asarray(expected_props, dtype=float), eps, None)
    act = np.clip(np.asarray(actual_props, dtype=float), eps, None)
    exp = exp / exp.sum()
    act = act / act.sum()
    psi = np.sum((act - exp) * np.log(act / exp))
    return round(float(psi), 4)


def _classify_psi(psi: float) -> str:
    if psi < 0.10:
        return "stable"
    if psi < 0.25:
        return "moderate_shift"
    return "significant_drift"


def _load_reference_stats(
    ref_path: Path = DEFAULT_REFERENCE_STATS_PATH,
) -> dict[str, Any]:
    if not ref_path.exists():
        return {"row_count": 0, "numeric_bins": {}, "categorical_freqs": {}}
    return json.loads(ref_path.read_text(encoding="utf-8"))  # type: ignore[no-any-return]


def _get_user_predictions(db: Session, user: User) -> list[Prediction]:
    stmt = select(Prediction).order_by(Prediction.created_at.desc())
    if user.role != "admin":
        stmt = stmt.where(Prediction.user_id == user.id)
    return list(db.scalars(stmt).all())


def compute_monitoring_overview(
    db: Session,
    *,
    user: User,
    ref_path: Path = DEFAULT_REFERENCE_STATS_PATH,
) -> dict[str, Any]:
    """Build monitoring overview with strict separation of drift vs. verified performance."""
    ref_stats = _load_reference_stats(ref_path)
    models = list_registered_models(db)
    preds = _get_user_predictions(db, user)

    # Prediction score distribution in 5 probability buckets
    bin_edges = [0.0, 0.2, 0.4, 0.6, 0.8, 1.0001]
    bin_labels = ["0–20%", "20–40%", "40–60%", "60–80%", "80–100%"]
    probs = [p.default_probability for p in preds]
    if probs:
        counts, _ = np.histogram(probs, bins=bin_edges)
        score_dist = [
            {"bin_label": bin_labels[i], "count": int(counts[i])}
            for i in range(len(bin_labels))
        ]
    else:
        score_dist = [{"bin_label": lbl, "count": 0} for lbl in bin_labels]

    # Live performance ONLY when verified actual_default labels exist
    verified = [p for p in preds if p.actual_default is not None]
    verified_count = len(verified)
    live_perf: dict[str, Any] | None = None
    if verified_count == 0:
        live_status = "No verified outcome labels available yet."
    elif verified_count < 5:
        live_status = (
            f"Only {verified_count} verified label(s) recorded; minimum 5 required "
            "for live performance evaluation."
        )
    else:
        y_true = np.asarray([int(bool(p.actual_default)) for p in verified])
        y_prob = np.asarray([p.default_probability for p in verified])
        y_pred = (y_prob >= 0.5).astype(int)
        has_both_classes = len(np.unique(y_true)) == 2
        live_perf = {
            "verified_count": verified_count,
            "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
            "precision_score": round(
                float(precision_score(y_true, y_pred, zero_division=0)), 4
            ),
            "recall_score": round(
                float(recall_score(y_true, y_pred, zero_division=0)), 4
            ),
            "f1_score": round(float(f1_score(y_true, y_pred, zero_division=0)), 4),
            "roc_auc": (
                round(float(roc_auc_score(y_true, y_prob)), 4)
                if has_both_classes
                else None
            ),
            "pr_auc": (
                round(float(average_precision_score(y_true, y_prob)), 4)
                if has_both_classes
                else None
            ),
            "brier_score": round(float(brier_score_loss(y_true, y_prob)), 4),
        }
        live_status = "Computed from verified outcome labels."

    # Responsible fairness evaluation across non-protected lending attributes
    fairness_rows: list[dict[str, Any]] = []
    fairness_summary: dict[str, Any] = {}
    for attr in ("person_home_ownership", "loan_intent"):
        groups: dict[str, list[Prediction]] = defaultdict(list)
        for p in preds:
            val = str(p.input_features.get(attr, "Unknown"))
            groups[val].append(p)
        high_rates: list[float] = []
        tpr_vals: list[float] = []
        for grp, items in sorted(groups.items(), key=lambda kv: len(kv[1]), reverse=True):
            n = len(items)
            avg_p = sum(i.default_probability for i in items) / n
            high_rate = sum(1 for i in items if i.risk_category == "high") / n
            ver = [i for i in items if i.actual_default is not None]
            ver_rate = (
                round(sum(1 for i in ver if i.actual_default) / len(ver), 4)
                if ver
                else None
            )
            tpr_val: float | None = None
            fpr_val: float | None = None
            fnr_val: float | None = None
            if ver:
                positives = [i for i in ver if i.actual_default is True]
                negatives = [i for i in ver if i.actual_default is False]
                if positives:
                    tp = sum(1 for i in positives if i.default_probability >= 0.5)
                    fn = len(positives) - tp
                    tpr_val = round(tp / len(positives), 4)
                    fnr_val = round(fn / len(positives), 4)
                    tpr_vals.append(tpr_val)
                if negatives:
                    fp = sum(1 for i in negatives if i.default_probability >= 0.5)
                    fpr_val = round(fp / len(negatives), 4)

            if n >= 5:
                high_rates.append(high_rate)

            fairness_rows.append(
                {
                    "attribute": attr,
                    "group": grp,
                    "count": n,
                    "low_sample_warning": n < 10,
                    "avg_predicted_probability": round(avg_p, 4),
                    "high_risk_rate": round(high_rate, 4),
                    "verified_default_rate": ver_rate,
                    "tpr": tpr_val,
                    "fpr": fpr_val,
                    "fnr": fnr_val,
                }
            )
        fairness_summary[attr] = {
            "demographic_parity_gap": (
                round(max(high_rates) - min(high_rates), 4)
                if len(high_rates) >= 2
                else None
            ),
            "equal_opportunity_gap": (
                round(max(tpr_vals) - min(tpr_vals), 4)
                if len(tpr_vals) >= 2
                else None
            ),
        }

    return {
        "monitoring_timestamp": datetime.now(timezone.utc),
        "reference_row_count": int(ref_stats.get("row_count", 0)),
        "registered_models": models,
        "prediction_volume_total": len(preds),
        "prediction_distribution": score_dist,
        "verified_outcome_count": verified_count,
        "live_performance_status": live_status,
        "live_performance": live_perf,
        "fairness_evaluation": fairness_rows,
        "fairness_summary": fairness_summary,
    }


def compute_feature_drift(
    db: Session,
    *,
    user: User,
    ref_path: Path = DEFAULT_REFERENCE_STATS_PATH,
) -> dict[str, Any]:
    """Compute PSI and feature distribution shifts against training reference stats."""
    ref_stats = _load_reference_stats(ref_path)
    preds = _get_user_predictions(db, user)
    now = datetime.now(timezone.utc)

    if not preds or not ref_stats.get("numeric_bins"):
        return {
            "monitoring_timestamp": now,
            "reference_dataset_version": "credit_risk_v1",
            "reference_row_count": int(ref_stats.get("row_count", 0)),
            "current_sample_count": len(preds),
            "sample_size_warning": (
                "Insufficient inference records (< 30) for reliable PSI estimation."
                if len(preds) < 30
                else None
            ),
            "overall_psi": None,
            "overall_status": "Insufficient inference records to compute drift.",
            "features": [],
        }

    df = pd.DataFrame([p.input_features for p in preds])
    features_out: list[dict[str, Any]] = []

    for col, spec in ref_stats.get("numeric_bins", {}).items():
        if col not in df.columns:
            continue
        series = pd.to_numeric(df[col], errors="coerce").dropna()
        if len(series) == 0:
            continue
        edges = np.asarray(spec["edges"], dtype=float)
        # Widen outer edges slightly so out-of-range inference values fall into end bins
        edges[0] = min(edges[0], float(series.min()) - 1e-6)
        edges[-1] = max(edges[-1], float(series.max()) + 1e-6)
        counts, _ = np.histogram(series, bins=edges)
        act_props = counts / max(counts.sum(), 1)
        psi_val = compute_psi(spec["proportions"], act_props)
        features_out.append(
            {
                "feature": col,
                "feature_type": "numeric",
                "psi": psi_val,
                "status": _classify_psi(psi_val),
                "reference_summary": f"mean={spec['mean']}",
                "current_summary": f"mean={round(float(series.mean()), 2)}",
            }
        )

    for col, ref_freqs in ref_stats.get("categorical_freqs", {}).items():
        if col not in df.columns:
            continue
        vc = df[col].astype(str).value_counts(normalize=True)
        categories = sorted(set(ref_freqs.keys()) | set(vc.index))
        exp_props = [float(ref_freqs.get(c, 0.0)) for c in categories]
        act_props = [float(vc.get(c, 0.0)) for c in categories]
        psi_val = compute_psi(exp_props, act_props)
        top_ref = max(ref_freqs.items(), key=lambda kv: kv[1])[0] if ref_freqs else "—"
        top_cur = str(vc.index[0]) if len(vc) > 0 else "—"
        features_out.append(
            {
                "feature": col,
                "feature_type": "categorical",
                "psi": psi_val,
                "status": _classify_psi(psi_val),
                "reference_summary": f"top={top_ref}",
                "current_summary": f"top={top_cur}",
            }
        )

    features_out.sort(key=lambda x: x["psi"], reverse=True)
    overall_psi = (
        round(sum(f["psi"] for f in features_out) / len(features_out), 4)
        if features_out
        else None
    )
    overall_status = (
        _classify_psi(overall_psi) if overall_psi is not None else "unavailable"
    )

    # Prediction Drift PSI (output probability distribution vs validation reference)
    pred_drift_psi: float | None = None
    pred_drift_status = "unavailable"
    ref_score_bins = ref_stats.get("prediction_score_bins")
    if ref_score_bins and preds:
        score_edges = [0.0, 0.2, 0.4, 0.6, 0.8, 1.0001]
        cur_probs = [p.default_probability for p in preds]
        cur_counts, _ = np.histogram(cur_probs, bins=score_edges)
        cur_props = cur_counts / max(cur_counts.sum(), 1)
        pred_drift_psi = compute_psi(ref_score_bins, cur_props)
        pred_drift_status = _classify_psi(pred_drift_psi)

    return {
        "monitoring_timestamp": now,
        "reference_dataset_version": "credit_risk_v1",
        "reference_row_count": int(ref_stats.get("row_count", 0)),
        "current_sample_count": len(preds),
        "sample_size_warning": (
            f"Current inference sample ({len(preds)} records) is below 30; "
            "PSI estimates may be noisy."
            if len(preds) < 30
            else None
        ),
        "overall_psi": overall_psi,
        "overall_status": overall_status,
        "prediction_drift_psi": pred_drift_psi,
        "prediction_drift_status": pred_drift_status,
        "features": features_out,
    }


def capture_monitoring_snapshot(
    db: Session,
    *,
    user: User,
    ref_path: Path = DEFAULT_REFERENCE_STATS_PATH,
) -> MonitoringSnapshot:
    """Persist a historical snapshot separating data drift from verified performance."""
    drift = compute_feature_drift(db, user=user, ref_path=ref_path)
    overview = compute_monitoring_overview(db, user=user, ref_path=ref_path)
    live_perf = overview.get("live_performance")

    snap = MonitoringSnapshot(
        created_by=user.id,
        reference_dataset_version=drift["reference_dataset_version"],
        reference_row_count=drift["reference_row_count"],
        current_sample_count=drift["current_sample_count"],
        overall_psi=drift["overall_psi"],
        overall_status=drift["overall_status"],
        verified_outcome_count=overview["verified_outcome_count"],
        verified_roc_auc=live_perf["roc_auc"] if live_perf else None,
        feature_psi_summary={
            f["feature"]: f["psi"] for f in drift["features"][:10]
        },
    )
    db.add(snap)
    db.commit()
    db.refresh(snap)
    return snap


def list_monitoring_snapshots(
    db: Session, *, limit: int = 30
) -> list[MonitoringSnapshot]:
    """Return historical monitoring snapshots ordered newest first."""
    stmt = (
        select(MonitoringSnapshot)
        .order_by(MonitoringSnapshot.recorded_at.desc())
        .limit(limit)
    )
    return list(db.scalars(stmt).all())


def compute_cost_optimization(
    db: Session,
    *,
    user: User,
    cost_fp_inr: float,
    cost_fn_inr: float,
) -> dict[str, Any]:
    """Sweep decision thresholds on verified predictions to minimize expected INR cost."""
    preds = _get_user_predictions(db, user)
    verified = [p for p in preds if p.actual_default is not None]

    if len(verified) < 5:
        return {
            "available": False,
            "message": (
                f"Only {len(verified)} verified outcome(s) available; minimum 5 "
                "verified predictions are required for threshold cost analysis."
            ),
            "verified_sample_count": len(verified),
            "cost_fp_inr": cost_fp_inr,
            "cost_fn_inr": cost_fn_inr,
            "optimal_threshold": None,
            "min_expected_total_cost_inr": None,
            "thresholds": [],
        }

    y_true = np.asarray([int(bool(p.actual_default)) for p in verified])
    y_prob = np.asarray([p.default_probability for p in verified])
    n = len(y_true)

    points: list[dict[str, Any]] = []
    for step in range(10, 95, 5):
        thresh = round(step / 100.0, 2)
        y_pred = (y_prob >= thresh).astype(int)
        _tn, fp, fn, _tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
        total_cost = round(float(fp * cost_fp_inr + fn * cost_fn_inr), 2)
        points.append(
            {
                "threshold": thresh,
                "precision": round(
                    float(precision_score(y_true, y_pred, zero_division=0)), 4
                ),
                "recall": round(
                    float(recall_score(y_true, y_pred, zero_division=0)), 4
                ),
                "f1_score": round(
                    float(f1_score(y_true, y_pred, zero_division=0)), 4
                ),
                "false_positives": int(fp),
                "false_negatives": int(fn),
                "expected_total_cost_inr": total_cost,
                "expected_cost_per_app_inr": round(total_cost / n, 2),
            }
        )

    best = min(points, key=lambda pt: pt["expected_total_cost_inr"])
    return {
        "available": True,
        "message": "Cost-sensitive threshold sweep computed from verified outcomes.",
        "verified_sample_count": n,
        "cost_fp_inr": cost_fp_inr,
        "cost_fn_inr": cost_fn_inr,
        "optimal_threshold": best["threshold"],
        "min_expected_total_cost_inr": best["expected_total_cost_inr"],
        "thresholds": points,
    }
