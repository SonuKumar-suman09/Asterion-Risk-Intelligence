# ASTERION – Data Leakage Audit

## Leakage Controls Verified
1. **Duplicate Removal Before Splitting**: `clean_credit_risk_dataframe()` (`ml/preprocessing/dataset_loader.py`) drops exact duplicate rows prior to `stratified_train_val_test_split()` so identical records cannot span train and test folds.
2. **Train-Only Preprocessing Fit**: `build_preprocessor()` (`ml/preprocessing/pipeline.py`) wraps `FeatureEngineer`, `SimpleImputer(strategy="median" / "most_frequent")`, `StandardScaler`, and `OneHotEncoder` inside a `scikit-learn` `Pipeline` fit strictly on `X_train`.
3. **Stateless Row-Wise Feature Engineering**: `FeatureEngineer` (`ml/preprocessing/features.py`) computes `loan_to_income_ratio`, `income_per_emp_year`, `credit_history_to_age_ratio`, `high_interest_flag`, and `debt_service_stress` strictly per row without cross-row aggregations or target access.
4. **Validation-Only Calibration & Model Selection**: Both `CalibratedClassifierCV` fitting and `select_champion_model()` operate strictly on `(X_val, y_val)`—`X_test, y_test` is evaluated only once after selection is finalized.

## Automated Proof
- `backend/tests/test_ml_preprocessing.py`: Verifies duplicate removal, outlier nullification, stratified split balance, and zero-NaN transform outputs.
- `backend/tests/test_ml_selection.py`: Verifies `select_champion_model()` ignores `test_metrics` and selects strictly by `validation_metrics`.
