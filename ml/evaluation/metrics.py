"""Classification, ranking, calibration, and composite selection metrics."""

from __future__ import annotations

from typing import Any

import numpy as np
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


def select_champion_model(
    candidates: list[dict[str, Any]],
) -> dict[str, Any]:
    """Select the best model using ROC-AUC, PR-AUC, and F1 (never accuracy alone).

    Composite score: 0.45 * roc_auc + 0.35 * pr_auc + 0.20 * f1_score,
    breaking ties by lower brier_score (better probability calibration).
    """
    if not candidates:
        raise ValueError("No candidate models provided for selection.")

    def _score(entry: dict[str, Any]) -> tuple[float, float]:
        m = entry["test_metrics"]
        composite = (
            0.45 * m["roc_auc"] + 0.35 * m["pr_auc"] + 0.20 * m["f1_score"]
        )
        return (composite, -m["brier_score"])

    return max(candidates, key=_score)
