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
