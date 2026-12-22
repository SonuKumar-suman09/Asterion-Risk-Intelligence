"""Train, tune, calibrate, evaluate, and serialize credit risk models."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sklearn.calibration import CalibratedClassifierCV
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GridSearchCV, StratifiedKFold
from sklearn.pipeline import Pipeline
from xgboost import XGBClassifier

try:
    from sklearn.frozen import FrozenEstimator
except ImportError:  # pragma: no cover
    FrozenEstimator = None  # type: ignore[assignment]

from ml.evaluation.metrics import (
    compute_calibration_report,
    compute_classification_metrics,
    select_champion_model,
)
from ml.preprocessing import (
    CATEGORICAL_FEATURES,
    NUMERIC_FEATURES,
    build_preprocessor,
    clean_credit_risk_dataframe,
    ensure_benchmark_dataset,
    get_feature_names,
    load_credit_risk_csv,
    stratified_train_val_test_split,
)


def _calibrate_on_validation(
    fitted_pipeline: Pipeline,
    X_val: pd.DataFrame,
    y_val: pd.Series,
    method: str = "sigmoid",
) -> CalibratedClassifierCV:
    """Calibrate predicted probabilities on the held-out validation fold."""
    if FrozenEstimator is not None:
        calibrator = CalibratedClassifierCV(
            estimator=FrozenEstimator(fitted_pipeline),
            method=method,
        )
    else:  # pragma: no cover
        calibrator = CalibratedClassifierCV(
            estimator=fitted_pipeline,
            method=method,
            cv="prefit",
        )
    calibrator.fit(X_val, y_val)
    return calibrator


def _compute_reference_stats(X_train: pd.DataFrame) -> dict[str, Any]:
    """Capture training feature distributions for Phase 12 PSI drift monitoring."""
    numeric_bins: dict[str, Any] = {}
    for col in NUMERIC_FEATURES:
        series = pd.to_numeric(X_train[col], errors="coerce").dropna()
        if len(series) == 0:
            continue
        quantiles = np.unique(np.quantile(series, np.linspace(0, 1, 11)))
        if len(quantiles) < 2:
            continue
        counts, edges = np.histogram(series, bins=quantiles)
        proportions = (counts / max(counts.sum(), 1)).round(6).tolist()
        numeric_bins[col] = {
            "edges": [round(float(e), 4) for e in edges],
            "proportions": proportions,
            "mean": round(float(series.mean()), 4),
            "std": round(float(series.std()), 4),
        }

    categorical_freqs: dict[str, dict[str, float]] = {}
    for col in CATEGORICAL_FEATURES:
        vc = X_train[col].astype(str).value_counts(normalize=True).round(6)
        categorical_freqs[col] = {str(k): float(v) for k, v in vc.items()}

    return {
        "row_count": int(len(X_train)),
        "numeric_bins": numeric_bins,
        "categorical_freqs": categorical_freqs,
    }


def run_training_pipeline(
    *,
    dataset_path: str | Path = Path("ml/data/credit_risk_dataset.csv"),
    artifacts_dir: str | Path = Path("ml/artifacts"),
    version: str = "v1.0.0",
    cv_splits: int = 5,
    random_state: int = 42,
) -> dict[str, Any]:
    """Run end-to-end training, CV tuning, calibration, evaluation, and serialization."""
    csv_path = ensure_benchmark_dataset(dataset_path)
    raw_df = load_credit_risk_csv(csv_path)
    clean_df, clean_report = clean_credit_risk_dataframe(raw_df)

    X_train, X_val, X_test, y_train, y_val, y_test = (
        stratified_train_val_test_split(
            clean_df, val_size=0.15, test_size=0.15, random_state=random_state
        )
    )

    pos_count = int((y_train == 1).sum())
    neg_count = int((y_train == 0).sum())
    scale_pos_weight = round(neg_count / max(pos_count, 1), 3)

    cv = StratifiedKFold(
        n_splits=cv_splits, shuffle=True, random_state=random_state
    )

    model_specs: list[dict[str, Any]] = [
        {
            "model_name": "logistic_regression",
            "estimator": LogisticRegression(
                class_weight="balanced",
                max_iter=1500,
                random_state=random_state,
            ),
            "param_grid": {
                "classifier__C": [0.1, 0.5, 1.0, 5.0],
            },
        },
        {
            "model_name": "random_forest",
            "estimator": RandomForestClassifier(
                class_weight="balanced_subsample",
                random_state=random_state,
                n_jobs=1,
            ),
            "param_grid": {
                "classifier__n_estimators": [200, 300],
                "classifier__max_depth": [10, 14],
                "classifier__min_samples_leaf": [3, 5],
            },
        },
        {
            "model_name": "xgboost",
            "estimator": XGBClassifier(
                scale_pos_weight=scale_pos_weight,
                eval_metric="logloss",
                subsample=0.85,
                colsample_bytree=0.85,
                random_state=random_state,
                n_jobs=1,
            ),
            "param_grid": {
                "classifier__n_estimators": [200, 300],
                "classifier__max_depth": [3, 4],
                "classifier__learning_rate": [0.03, 0.06],
            },
        },
    ]

    artifacts_path = Path(artifacts_dir)
    artifacts_path.mkdir(parents=True, exist_ok=True)

    ref_stats = _compute_reference_stats(X_train)
    ref_stats_path = artifacts_path / "reference_stats.json"
    ref_stats_path.write_text(json.dumps(ref_stats, indent=2), encoding="utf-8")

    trained_entries: list[dict[str, Any]] = []
    trained_at = datetime.now(timezone.utc).isoformat()

    for spec in model_specs:
        model_name = spec["model_name"]
        pipeline = Pipeline(
            steps=[
                ("preprocessor", build_preprocessor()),
                ("classifier", spec["estimator"]),
            ]
        )

        search = GridSearchCV(
            estimator=pipeline,
            param_grid=spec["param_grid"],
            scoring="roc_auc",
            cv=cv,
            n_jobs=1 if model_name == "xgboost" else -1,
            refit=True,
        )
        search.fit(X_train, y_train)

        best_pipeline: Pipeline = search.best_estimator_
        sigmoid_cal = _calibrate_on_validation(
            best_pipeline, X_val, y_val, method="sigmoid"
        )
        isotonic_cal = _calibrate_on_validation(
            best_pipeline, X_val, y_val, method="isotonic"
        )

        # Select calibration method strictly on validation Brier score (zero test leakage)
        from sklearn.metrics import brier_score_loss

        val_brier_sig = brier_score_loss(
            y_val, sigmoid_cal.predict_proba(X_val)[:, 1]
        )
        val_brier_iso = brier_score_loss(
            y_val, isotonic_cal.predict_proba(X_val)[:, 1]
        )
        if val_brier_iso < val_brier_sig:
            selected_method = "isotonic"
            calibrated_model = isotonic_cal
        else:
            selected_method = "sigmoid"
            calibrated_model = sigmoid_cal

        val_probs = calibrated_model.predict_proba(X_val)[:, 1]
        validation_metrics = compute_classification_metrics(
            y_val.to_numpy(), val_probs
        )

        feature_names = get_feature_names(
            best_pipeline.named_steps["preprocessor"]
        )

        artifact_file = artifacts_path / f"{model_name}_{version}.joblib"
        bundle = {
            "model_name": model_name,
            "version": version,
            "calibrated_model": calibrated_model,
            "base_pipeline": best_pipeline,
            "feature_names": feature_names,
            "trained_at": trained_at,
        }
        joblib.dump(bundle, artifact_file)
        artifact_sha256 = hashlib.sha256(artifact_file.read_bytes()).hexdigest()

        trained_entries.append(
            {
                "model_name": model_name,
                "version": version,
                "artifact_path": str(artifact_file),
                "artifact_sha256": artifact_sha256,
                "hyperparameters": {
                    k.replace("classifier__", ""): v
                    for k, v in search.best_params_.items()
                },
                "cv_roc_auc": round(float(search.best_score_), 4),
                "validation_metrics": validation_metrics,
                "feature_schema": {
                    "raw_numeric": NUMERIC_FEATURES,
                    "raw_categorical": CATEGORICAL_FEATURES,
                    "transformed_features": feature_names,
                },
                "trained_at": trained_at,
                "is_active": False,
                "_calibrated_model": calibrated_model,
                "_base_pipeline": best_pipeline,
                "_sigmoid_cal": sigmoid_cal,
                "_isotonic_cal": isotonic_cal,
                "_selected_method": selected_method,
            }
        )

    # Select champion strictly on validation metrics (never test data)
    champion = select_champion_model(trained_entries)
    champion["is_active"] = True

    # Evaluate on untouched test set after champion selection is finalized
    for entry in trained_entries:
        cal_model = entry.pop("_calibrated_model")
        base_pipe = entry.pop("_base_pipeline")
        sig_cal = entry.pop("_sigmoid_cal")
        iso_cal = entry.pop("_isotonic_cal")
        sel_method = entry.pop("_selected_method")

        uncal_test_probs = base_pipe.predict_proba(X_test)[:, 1]
        sig_test_probs = sig_cal.predict_proba(X_test)[:, 1]
        iso_test_probs = iso_cal.predict_proba(X_test)[:, 1]
        test_probs = cal_model.predict_proba(X_test)[:, 1]

        entry["test_metrics"] = compute_classification_metrics(
            y_test.to_numpy(), test_probs
        )
        entry["calibration_report"] = compute_calibration_report(
            y_true=y_test.to_numpy(),
            uncalibrated_probs=uncal_test_probs,
            sigmoid_probs=sig_test_probs,
            isotonic_probs=iso_test_probs,
            selected_method=sel_method,
        )

    active_bundle = joblib.load(champion["artifact_path"])
    joblib.dump(active_bundle, artifacts_path / "active_model.joblib")

    # Record champion's validation score distribution for Prediction Drift PSI
    val_score_edges = [0.0, 0.2, 0.4, 0.6, 0.8, 1.0001]
    val_scores = active_bundle["calibrated_model"].predict_proba(X_val)[:, 1]
    score_counts, _ = np.histogram(val_scores, bins=val_score_edges)
    ref_stats["prediction_score_bins"] = (
        score_counts / max(score_counts.sum(), 1)
    ).round(6).tolist()
    ref_stats_path.write_text(json.dumps(ref_stats, indent=2), encoding="utf-8")

    manifest = {
        "dataset_path": str(csv_path),
        "cleaning_report": clean_report,
        "split_sizes": {
            "train": int(len(X_train)),
            "validation": int(len(X_val)),
            "test": int(len(X_test)),
        },
        "class_balance_train": {
            "non_default": neg_count,
            "default": pos_count,
            "scale_pos_weight": scale_pos_weight,
        },
        "reference_stats_path": str(ref_stats_path),
        "selection_split": "validation",
        "champion_model": champion["model_name"],
        "models": trained_entries,
    }

    manifest_path = artifacts_path / "registry_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest


if __name__ == "__main__":
    result = run_training_pipeline()
    print(
        f"Training complete. Champion: {result['champion_model']} | "
        f"Manifest saved to ml/artifacts/registry_manifest.json"
    )
    for entry in result["models"]:
        m = entry["test_metrics"]
        print(
            f"  - {entry['model_name']} ({entry['version']}): "
            f"ROC-AUC={m['roc_auc']}, PR-AUC={m['pr_auc']}, F1={m['f1_score']}, "
            f"Brier={m['brier_score']}, Active={entry['is_active']}"
        )
