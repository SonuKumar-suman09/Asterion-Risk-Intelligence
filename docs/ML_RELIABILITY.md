# ASTERION – ML Reliability & Artifact Integrity

## 1. Training / Inference Consistency
- Both training (`ml/training/train_models.py`) and inference (`backend/app/services/prediction_service.py`, `backend/app/services/scenario_service.py`) execute the exact serialized `Pipeline` (`FeatureEngineer` + `ColumnTransformer` + calibrated classifier).
- `REQUIRED_FEATURE_ORDER` enforces deterministic column ordering at inference.

## 2. Strict Model Version Integrity
- Every `ModelVersion` records `artifact_path`, `version`, and `artifact_sha256` (stored in `feature_schema["artifact_sha256"]`).
- `load_model_bundle()` in `backend/app/services/prediction_service.py`:
  1. Verifies `artifact_path` exists on disk (raises `503` — **no silent fallback** to `active_model.joblib`).
  2. Verifies SHA-256 checksum matches `artifact_sha256` (raises `503` on mismatch).
  3. Verifies `bundle["model_name"]` and `bundle["version"]` match the `ModelVersion` row (raises `503` on mismatch).
- Verified by `backend/tests/test_model_integrity.py`.

## 3. Probability Calibration & Reliability
- Both `sigmoid` (Platt scaling) and `isotonic` calibrators are fit on `X_val, y_val` and compared by validation Brier score (`_calibrate_on_validation`).
- `compute_calibration_report()` (`ml/evaluation/metrics.py`) computes `brier_score`, `log_loss`, Expected Calibration Error (`_compute_ece`), and 8-bin reliability curves for uncalibrated vs. sigmoid vs. isotonic.

## 4. Anomaly Detection Reliability
- `run_isolation_forest_scan()` (`backend/app/services/anomaly_service.py`) fits `IsolationForest(contamination=..., random_state=42)` on imputed/scaled numeric features, maps `-decision_function` to documented severity tiers (`critical >= 0.15`, `high >= 0.08`, `medium >= 0.02`, `low < 0.02`), and explicitly avoids classifying anomalies as fraud or default.
