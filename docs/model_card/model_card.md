# ASTERION Credit Default Model Card

## Model Overview
- **Purpose**: Estimate probability of loan default (`loan_status = 1`) for educational and portfolio risk intelligence workflows.
- **Candidates Trained**: Logistic Regression (`class_weight="balanced"`), Random Forest (`class_weight="balanced_subsample"`), XGBoost (`scale_pos_weight`).
- **Active Champion (`v1.0.0`)**: `logistic_regression` selected strictly on **validation-set** composite score (`0.45 * val_ROC-AUC + 0.35 * val_PR-AUC + 0.20 * val_F1`, tie-broken by lower validation Brier score)—never test data.
- **Calibration**: Both Platt scaling (`sigmoid`) and `isotonic` calibration are fit on the held-out 15% validation split and selected by validation Brier score before final evaluation on the untouched 15% test split.

## Dataset & Features (`credit_risk_v1`)
- **Attribution**: Structured after the public Kaggle Credit Risk Dataset schema (`11` applicant/loan features + `loan_status` target). When no external CSV is supplied, `ml/preprocessing/dataset_loader.py` generates a reproducible 12,000-row benchmark dataset.
- **Engineered Features**: `loan_to_income_ratio`, `income_per_emp_year`, `credit_history_to_age_ratio`, `high_interest_flag` (all row-wise deterministic, zero cross-row leakage).
- **Preprocessing**: Median numeric imputation + `StandardScaler`; mode categorical imputation + `OneHotEncoder(handle_unknown="ignore")`, fit strictly on the 70% training split.

## Observed Test Set Metrics (`v1.0.0`, 15% Holdout)
| Model | ROC-AUC | PR-AUC | F1 | Brier Score |
|---|---|---|---|---|
| `logistic_regression` (Active) | 0.8136 | 0.5697 | 0.4583 | 0.1182 |
| `random_forest` | 0.8008 | 0.5462 | 0.4579 | 0.1226 |
| `xgboost` | 0.7987 | 0.5324 | 0.4151 | 0.1231 |

## Limitations & Responsible Use
- **Non-Causal**: SHAP attributions reflect statistical associations learned by the model, not causal relationships.
- **Probability vs. Outcome**: Predicted probabilities are model estimates, not guaranteed financial outcomes.
- **Scope & Positioning**: ASTERION is an independent financial risk analytics project built for educational and portfolio purposes, using public benchmark schemas rather than proprietary third-party data.
- **Fairness**: Fairness monitoring tracks disparate risk-tier rates across non-protected lending attributes (`person_home_ownership`, `loan_intent`).
