# ASTERION System Architecture

## Overview
ASTERION is a modular financial risk intelligence platform separating:
1. **Frontend SPA (`frontend/`)**: React, TypeScript, Vite, Tailwind CSS, TanStack Query, React Hook Form + Zod, and Recharts.
2. **REST API (`backend/`)**: FastAPI, Pydantic v2, SQLAlchemy 2.0, Alembic, JWT (`HS256`), and `bcrypt` password hashing.
3. **Offline ML Pipeline (`ml/`)**: Scikit-learn `ColumnTransformer` preprocessing, 5-fold stratified CV, Logistic Regression, Random Forest, XGBoost, sigmoid probability calibration, and `joblib` artifact serialization.
4. **Database (`PostgreSQL`)**: Normalized 10-table schema (`users`, `datasets`, `dataset_columns`, `model_versions`, `model_metrics`, `predictions`, `prediction_explanations`, `scenarios`, `alerts`, `audit_logs`).

## Security & Governance Controls
- **Authentication**: `bcrypt` (12 rounds) password hashing; `HS256` JWT access tokens with configurable expiry.
- **Authorization (RBAC)**: `analyst` and `admin` roles; dataset/prediction/scenario/explanation isolation per user unless `admin`.
- **File Upload Safety**: `.csv` extension, MIME type, UTF-8, size limit (`MAX_UPLOAD_MB`), and required schema checks; uploaded files are never executed.
- **SQL Injection Protection**: Parameterized SQLAlchemy ORM queries across all endpoints.
- **Safe Logging & Error Handling**: Global exception handler returns generic 500 JSON without leaking stack traces or customer PII.

## Multi-Dataset Profiles & Acquisition
Asterion supports dataset-aware onboarding (`POST /api/v1/datasets/inspect`, `GET /api/v1/datasets/profiles`), profile-specific training (`ml/training/train_profile.py`), and schema-checked batch scoring:

1. **Asterion Benchmark (`credit_risk_v1`)** — Bundled 120-row sample (`ml/data/sample_credit_risk.csv`) for workflow verification.
2. **LendingClub Loan Data (`lending_club`)** — Kaggle (`wordsforthewise/lending-club`, CC0). Maps matured outcomes (`Fully Paid -> 0`, `Charged Off -> 1`), excludes `Current`/`Late` loans from supervised targets, and flags post-origination repayment columns (`total_pymnt`, `recoveries`, `out_prncp`, etc.) as leakage.
3. **UCI Default of Credit Card Clients (`uci_credit_card`)** — UCI ML Repository (ID 350, CC BY 4.0). Preserves original Taiwanese credit-card panel semantics (`LIMIT_BAL`, `PAY_0..PAY_6`, `BILL_AMT1..6`, `PAY_AMT1..6`, `default.payment.next.month`).
4. **Home Credit Default Risk (`home_credit_default`)** — Kaggle competition data. Relational aggregation (`ml/datasets/home_credit.py`) joins `bureau` and `previous_application` on `SK_ID_CURR` with temporal guards (`DAYS_CREDIT <= 0`, `DAYS_DECISION <= 0`).

Raw external datasets are not committed to Git; download them from their respective official sources and onboard via Data Management or `train_models_for_profile()`.
