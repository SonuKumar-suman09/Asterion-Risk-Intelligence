"""Unit tests verifying champion selection uses validation metrics, never test data."""

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from ml.evaluation.metrics import select_champion_model  # noqa: E402


def test_champion_selection_ignores_test_metrics_and_uses_validation() -> None:
    """Even if candidate B has higher test_metrics, candidate A must win via validation_metrics."""
    cand_a = {
        "model_name": "model_a",
        "validation_metrics": {
            "roc_auc": 0.85,
            "pr_auc": 0.62,
            "f1_score": 0.55,
            "brier_score": 0.11,
        },
        "test_metrics": {
            "roc_auc": 0.70,
            "pr_auc": 0.40,
            "f1_score": 0.35,
            "brier_score": 0.20,
        },
    }
    cand_b = {
        "model_name": "model_b",
        "validation_metrics": {
            "roc_auc": 0.78,
            "pr_auc": 0.50,
            "f1_score": 0.45,
            "brier_score": 0.14,
        },
        "test_metrics": {
            "roc_auc": 0.99,
            "pr_auc": 0.99,
            "f1_score": 0.99,
            "brier_score": 0.01,
        },
    }

    winner = select_champion_model([cand_a, cand_b])
    assert winner["model_name"] == "model_a"
