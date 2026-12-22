# ASTERION – ML Decision Defense (20-Question Reference)

Every answer below is grounded strictly in the implemented ASTERION codebase and observed test-set metrics (`v1.0.0`, 12,000-row `credit_risk_v1` dataset, 70/15/15 stratified split).

---

## 1. Why did you select Logistic Regression, Random Forest and XGBoost?
- **Conceptual Explanation**: Credit default prediction requires balancing linear interpretability (baseline regulatory benchmark) with non-linear interaction capture (tree ensembles).
- **ASTERION Implementation**: `ml/training/train_models.py` (`run_training_pipeline`) trains `LogisticRegression(class_weight="balanced")`, `RandomForestClassifier(class_weight="balanced_subsample")`, and `XGBClassifier(scale_pos_weight=neg/pos)`.
- **Limitations**: Neural/deep tabular models are NOT IMPLEMENTED; benchmarked on 12,000 synthetic/schema-matched rows rather than proprietary bureau data.
- **Follow-up**: *When would you prefer Logistic Regression over XGBoost?* When linear additivity holds and regulatory explainability/calibration outperforms tree variance.

## 2. Why was one model selected as champion?
- **Conceptual Explanation**: Selection must balance ranking discrimination (`ROC-AUC`), minority-class precision-recall (`PR-AUC`), and thresholded balance (`F1`), with calibration (`Brier`) as tie-breaker.
- **ASTERION Implementation**: `ml/evaluation/metrics.py` (`select_champion_model`) computes `0.45 * val_roc_auc + 0.35 * val_pr_auc + 0.20 * val_f1_score` strictly on `validation_metrics`.
- **Observed Evidence**: `logistic_regression` (`v1.0.0`) won and achieved holdout test `ROC-AUC=0.8116`, `PR-AUC=0.5443`, `F1=0.4745`, `Brier=0.1196`.
- **Follow-up**: *Why didn't XGBoost win?* On this dataset with engineered interaction `debt_service_stress`, regularized linear log-odds generalized better on the validation split.

## 3. How did you prevent data leakage?
- **Conceptual Explanation**: Preprocessing statistics (medians, means, stds, one-hot categories) and duplicate removal must never observe validation or test folds.
- **ASTERION Implementation**:
  - `ml/preprocessing/dataset_loader.py` (`clean_credit_risk_dataframe`) removes exact duplicates before splitting.
  - `ml/preprocessing/pipeline.py` (`stratified_train_val_test_split`, `build_preprocessor`) fits `SimpleImputer`, `StandardScaler`, and `OneHotEncoder` inside `Pipeline` strictly on `X_train`.
  - `ml/training/train_models.py` fits calibrators on `X_val, y_val` and selects champion via `validation_metrics`, keeping `X_test, y_test` untouched until final evaluation.
- **Proof**: `backend/tests/test_ml_selection.py` and `backend/tests/test_ml_preprocessing.py`.

## 4. Why is ROC-AUC not sufficient?
- **Conceptual Explanation**: Credit default datasets are class-imbalanced (~22% default). ROC-AUC can look optimistic because true negatives dominate FPR; it also ignores probability calibration.
- **ASTERION Implementation**: Evaluates `pr_auc`, `f1_score`, `log_loss`, `brier_score`, `ece`, and `confusion_matrix` in `ml/evaluation/metrics.py` (`compute_classification_metrics`).

## 5. What is the difference between ROC-AUC and PR-AUC?
- **Conceptual Explanation**: ROC-AUC plots TPR vs. FPR (insensitive to class prevalence); PR-AUC plots Precision vs. Recall (focused on positive/default class quality).
- **ASTERION Evidence**: `logistic_regression` `ROC-AUC=0.8116` vs. `PR-AUC=0.5443` (baseline random PR-AUC equals positive prevalence ~0.22).

## 6. Why did you use probability calibration?
- **Conceptual Explanation**: Class-weighted models (`class_weight="balanced"`) and boosted trees distort raw predicted probabilities away from true empirical default frequencies.
- **ASTERION Implementation**: `ml/training/train_models.py` (`_calibrate_on_validation`) fits both Platt scaling (`sigmoid`) and `isotonic` `CalibratedClassifierCV` on `X_val, y_val`, selecting the lowest validation Brier score.

## 7. How do you know predicted probabilities are reliable?
- **ASTERION Implementation**: `ml/evaluation/metrics.py` (`compute_calibration_report`) computes `brier_score`, `log_loss`, Expected Calibration Error (`_compute_ece`), and 8-bin reliability curves, visualized in `frontend/src/pages/ModelMonitoringPage.tsx`.
- **Limitations**: Calibration can drift if incoming population base rates shift.

## 8. How are risk thresholds determined?
- **ASTERION Implementation**:
  - Default UI tiers in `backend/app/services/prediction_service.py` (`categorize_risk`): `low < 0.25`, `medium [0.25, 0.55)`, `high >= 0.55`.
  - Cost-sensitive threshold optimization in `backend/app/services/monitoring_service.py` (`compute_cost_optimization`) sweeps `0.10..0.90` against configurable FP/FN INR (`₹`) costs on verified outcomes.
- **Limitation**: Threshold optimization requires `>= 5` verified outcome labels.

## 9. What happens when the model encounters unseen categories?
- **ASTERION Implementation**:
  - API schemas (`CreditApplicationInput` in `backend/app/schemas/prediction.py`) strictly validate allowed categories (`Literal[...]`) and reject invalid single inputs with `422`.
  - Inside `ml/preprocessing/pipeline.py`, `OneHotEncoder(handle_unknown="ignore", sparse_output=False)` encodes unseen batch categories as all-zeros without crashing.

## 10. How does SHAP explain individual predictions?
- **ASTERION Implementation**: `backend/app/services/shap_service.py` (`get_or_compute_local_explanation`) loads the exact `ModelVersion` bundle referenced by `prediction.model_version_id`, transforms features via its fitted `preprocessor`, and runs `shap.LinearExplainer` (for Logistic Regression) or `shap.TreeExplainer` (for RF/XGBoost), persisting `base_value`, `top_risk_increasing`, and `top_risk_decreasing`.
- **Proof**: `backend/tests/test_explanations.py` verifies `base_value + sum(shap_values)` matches `classifier.decision_function(X_t)` within `1e-3`.

## 11. What are the limitations of SHAP?
- **Limitations**: SHAP measures statistical feature attributions under the model's conditioning assumptions, **not causal relationships**. Linear/tree SHAP on scaled/one-hot features explains the transformed model margin, not counterfactual real-world interventions.

## 12. How do you monitor data drift?
- **ASTERION Implementation**: `backend/app/services/monitoring_service.py` (`compute_feature_drift`) computes per-feature Population Stability Index (`compute_psi`) comparing live inference inputs against `ml/artifacts/reference_stats.json`, plus `prediction_drift_psi` against validation score bins, and persists history in `monitoring_snapshots` (`POST /api/v1/monitoring/snapshots`).
- **Thresholds**: `< 0.10` stable, `0.10–0.25` moderate shift, `>= 0.25` significant drift; warns when `sample_size < 30`.

## 13. What is the difference between data drift and concept drift?
- **Data drift**: Shifts in input feature distributions $P(X)$ (measured by feature PSI).
- **Prediction drift**: Shifts in model output score distribution $P(\hat{y})$ (measured by `prediction_drift_psi`).
- **Concept drift**: Changes in $P(Y \mid X)$ (the relationship between features and actual defaults). Detecting concept drift / performance degradation **requires verified actual outcomes $Y$** (`live_performance` in `monitoring_service.py` remains `None` until `>= 5` verified `actual_default` labels exist).

## 14. How do you evaluate fairness?
- **ASTERION Implementation**: `compute_monitoring_overview()` evaluates non-protected lending attributes (`person_home_ownership`, `loan_intent`) for `count`, `avg_predicted_probability`, `high_risk_rate`, `verified_default_rate`, `tpr` (Equal Opportunity), `fpr`, `fnr`, `low_sample_warning` (`n < 10`), `demographic_parity_gap`, and `equal_opportunity_gap`.
- **Limitations**: Protected demographic attributes (race, gender, religion) are not collected; proxy bias may still exist, and fairness metrics do not certify legal compliance.

## 15. How do you prevent model version mismatches?
- **ASTERION Implementation**: Every `Prediction` stores `model_version_id`. `load_model_bundle()` in `backend/app/services/prediction_service.py` verifies file existence, SHA-256 checksum (`artifact_sha256`), and exact `bundle["model_name"] == model_version.model_name` & `bundle["version"] == model_version.version`, raising `503` with **zero silent fallback**.

## 16. How do you ensure batch predictions use the correct model?
- **ASTERION Implementation**: `predict_dataset_batch()` calls `_get_active_model_or_503(db)` and `load_model_bundle(active_model)` once, scoring the batch with that exact verified bundle and storing `model_version_id` on every persisted `Prediction` row.

## 17. What happens if an artifact becomes corrupted?
- **ASTERION Implementation**: `load_model_bundle()` computes `hashlib.sha256(artifact_path.read_bytes()).hexdigest()` and compares it to `artifact_sha256`. On mismatch, it raises `HTTP 503` (`"Model artifact checksum mismatch"`). Verified by `backend/tests/test_model_integrity.py`.

## 18. How would you detect model performance degradation?
- **ASTERION Implementation**: Analysts/integrations record verified outcomes via `PATCH /api/v1/predictions/{id}/outcome` (or batch `loan_status`). Once `>= 5` verified outcomes exist, `compute_monitoring_overview()` computes live `roc_auc`, `pr_auc`, `f1_score`, `precision_score`, `recall_score`, and `brier_score`.

## 19. How would you retrain and validate a new model?
- **Workflow**: Run `python -m ml.training.train_models` with a new `version` (e.g. `v1.1.0`) on updated data -> verify validation-only champion selection & untouched test metrics in `registry_manifest.json` -> Admin calls `POST /api/v1/models/sync` -> Admin activates via `POST /api/v1/models/{id}/activate` (audit-logged).
- **Not Implemented**: Automated scheduled CI/CD retraining triggers (`NOT IMPLEMENTED`).

## 20. Why should ASTERION not automatically make final lending decisions?
- **Explanation**: Statistical default probabilities are estimates subject to calibration error, concept drift, unobserved macroeconomic shocks, and proxy bias. Underwriting requires human judgment, affordability verification, and regulatory compliance checks. All UI outputs explicitly state they are model estimates, not lending decisions.
