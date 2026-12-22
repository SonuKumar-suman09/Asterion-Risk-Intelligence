"""Classification, ranking, calibration, and composite selection metrics."""

from __future__ import annotations

from typing import Any

import numpy as np
from sklearn.calibration import calibration_curve
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    brier_score_loss,
    confusion_matrix,
    f1_score,
    log_loss,
    precision_score,
    recall_score,
    roc_auc_score,
)


def compute_classification_metrics(
    y_true: np.ndarray,
    y_prob: np.ndarray,
    threshold: float = 0.5,
) -> dict[str, Any]:
    """Compute full evaluation suite including discrimination and calibration metrics."""
    y_true_arr = np.asarray(y_true, dtype=int)
    y_prob_arr = np.clip(np.asarray(y_prob, dtype=float), 1e-7, 1.0 - 1e-7)
    y_pred = (y_prob_arr >= threshold).astype(int)

    tn, fp, fn, tp = confusion_matrix(y_true_arr, y_pred, labels=[0, 1]).ravel()

    return {
        "accuracy": round(float(accuracy_score(y_true_arr, y_pred)), 4),
        "precision_score": round(
            float(precision_score(y_true_arr, y_pred, zero_division=0)), 4
        ),
        "recall_score": round(
            float(recall_score(y_true_arr, y_pred, zero_division=0)), 4
        ),
        "f1_score": round(
            float(f1_score(y_true_arr, y_pred, zero_division=0)), 4
        ),
        "roc_auc": round(float(roc_auc_score(y_true_arr, y_prob_arr)), 4),
        "pr_auc": round(float(average_precision_score(y_true_arr, y_prob_arr)), 4),
        "log_loss": round(float(log_loss(y_true_arr, y_prob_arr)), 4),
        "brier_score": round(float(brier_score_loss(y_true_arr, y_prob_arr)), 4),
        "confusion_matrix": {
            "tn": int(tn),
            "fp": int(fp),
            "fn": int(fn),
            "tp": int(tp),
        },
    }


def _curve_points(
    y_true: np.ndarray, y_prob: np.ndarray, n_bins: int = 8
) -> list[dict[str, float]]:
    prob_clipped = np.clip(np.asarray(y_prob, dtype=float), 1e-7, 1.0 - 1e-7)
    frac_pos, mean_pred = calibration_curve(
        y_true, prob_clipped, n_bins=n_bins, strategy="uniform"
    )
    return [
        {
            "mean_predicted": round(float(mp), 4),
            "fraction_positive": round(float(fp), 4),
        }
        for mp, fp in zip(mean_pred, frac_pos)
    ]


def _compute_ece(
    y_true: np.ndarray, y_prob: np.ndarray, n_bins: int = 8
) -> float:
    """Compute Expected Calibration Error (weighted |acc - conf| across uniform bins)."""
    prob_clipped = np.clip(np.asarray(y_prob, dtype=float), 1e-7, 1.0 - 1e-7)
    edges = np.linspace(0.0, 1.0, n_bins + 1)
    total = len(y_true)
    if total == 0:
        return 0.0
    ece = 0.0
    for i in range(n_bins):
        if i == n_bins - 1:
            mask = (prob_clipped >= edges[i]) & (prob_clipped <= edges[i + 1])
        else:
            mask = (prob_clipped >= edges[i]) & (prob_clipped < edges[i + 1])
        cnt = int(mask.sum())
        if cnt > 0:
            acc = float(y_true[mask].mean())
            conf = float(prob_clipped[mask].mean())
            ece += (cnt / total) * abs(acc - conf)
    return round(float(ece), 4)


def compute_calibration_report(
    *,
    y_true: np.ndarray,
    uncalibrated_probs: np.ndarray,
    sigmoid_probs: np.ndarray,
    isotonic_probs: np.ndarray,
    selected_method: str,
    n_bins: int = 8,
) -> dict[str, Any]:
    """Compare uncalibrated, Platt scaling (sigmoid), and isotonic calibration."""
    y_arr = np.asarray(y_true, dtype=int)
    variants = {
        "uncalibrated": np.clip(np.asarray(uncalibrated_probs, dtype=float), 1e-7, 1.0 - 1e-7),
        "sigmoid": np.clip(np.asarray(sigmoid_probs, dtype=float), 1e-7, 1.0 - 1e-7),
        "isotonic": np.clip(np.asarray(isotonic_probs, dtype=float), 1e-7, 1.0 - 1e-7),
    }

    summary: dict[str, Any] = {
        "selected_method": selected_method,
        "methods": {},
    }
    for name, probs in variants.items():
        summary["methods"][name] = {
            "brier_score": round(float(brier_score_loss(y_arr, probs)), 4),
            "log_loss": round(float(log_loss(y_arr, probs)), 4),
            "ece": _compute_ece(y_arr, probs, n_bins=n_bins),
            "curve": _curve_points(y_arr, probs, n_bins=n_bins),
        }
    return summary


def select_champion_model(
    candidates: list[dict[str, Any]],
) -> dict[str, Any]:
    """Select the best model strictly using validation metrics (never test data).

    Composite score: 0.45 * val_roc_auc + 0.35 * val_pr_auc + 0.20 * val_f1_score,
    breaking ties by lower validation brier_score (better probability calibration).
    """
    if not candidates:
        raise ValueError("No candidate models provided for selection.")

    def _score(entry: dict[str, Any]) -> tuple[float, float]:
        m = entry["validation_metrics"]
        composite = (
            0.45 * m["roc_auc"] + 0.35 * m["pr_auc"] + 0.20 * m["f1_score"]
        )
        return (composite, -m["brier_score"])

    return max(candidates, key=_score)
