# ASTERION – Model Evaluation Report (`v1.0.0`)

## Dataset & Split
- **Schema**: `credit_risk_v1` (`11` input features + `5` deterministic engineered features + `loan_status` target).
- **Dataset**: 12,000-row benchmark credit risk dataset (`ml/data/credit_risk_dataset.csv`).
- **Split**: Stratified **70% Train / 15% Validation / 15% Test** (`stratified_train_val_test_split`).

## Champion Selection Rule
- Models are tuned via 5-fold `StratifiedKFold` (`scoring="roc_auc"`) on `X_train`.
- Champion selection (`select_champion_model` in `ml/evaluation/metrics.py`) uses **validation-set** composite score:
  `0.45 * val_roc_auc + 0.35 * val_pr_auc + 0.20 * val_f1_score` (tie-broken by lower validation `brier_score`).

## Holdout Test-Set Results (`v1.0.0`)
| Model | ROC-AUC | PR-AUC | F1 | Brier Score | Status |
|---|---|---|---|---|---|
| `logistic_regression` | **0.8116** | **0.5443** | 0.4745 | **0.1196** | **Active Champion** |
| `xgboost` | 0.8039 | 0.5260 | **0.4917** | 0.1231 | Standby |
| `random_forest` | 0.7997 | 0.5183 | 0.4635 | 0.1233 | Standby |

## Business Cost Optimization
- `POST /api/v1/monitoring/cost-optimization` sweeps thresholds `0.10..0.90` against configurable hypothetical False-Positive and False-Negative costs (`₹`) on verified outcomes (`>= 5` labels required), outputting Precision, Recall, F1, and expected classification cost.
