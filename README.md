<div align="center">

# ASTERION
### Risk Intelligence & Predictive Analytics Platform

Credit default prediction, SHAP explainability, portfolio analytics, and model monitoring built with React, FastAPI, PostgreSQL, and Scikit-learn.

> **Project Note:** ASTERION is an independent credit risk intelligence and predictive analytics platform developed for educational, research and portfolio demonstration purposes.

[![React](https://img.shields.io/badge/React-18-38BDF8?style=flat-square&logo=react&logoColor=white)](https://react.dev/)
[![TypeScript](https://img.shields.io/badge/TypeScript-5-3178C6?style=flat-square&logo=typescript&logoColor=white)](https://www.typescriptlang.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?style=flat-square&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-336791?style=flat-square&logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![Scikit-Learn](https://img.shields.io/badge/Scikit--learn-ML-F7931E?style=flat-square&logo=scikitlearn&logoColor=white)](https://scikit-learn.org/)
[![Playwright](https://img.shields.io/badge/Playwright-E2E-2EAD33?style=flat-square&logo=playwright&logoColor=white)](https://playwright.dev/)

**[Live App](https://asterion-risk-intelligence.vercel.app)** · **[API Health](https://asterion-api-s8op.onrender.com/health)** · **[Contributing](CONTRIBUTING.md)** · **[Model Card](docs/model_card/model_card.md)**

<br />

![Asterion Overview Dashboard](docs/screenshots/overview.png)

</div>

---

## Introduction

Asterion is a full-stack credit risk analytics platform built to connect offline machine learning workflows with an interactive web application.

Predicting whether a borrower may default is only part of credit risk analysis. Analysts also need to inspect data quality before scoring, understand which features drove a score, compare portfolio segments, test what-if changes, and track whether incoming data drifts from training distributions. Asterion brings those workflows together in one PostgreSQL-backed system where every metric, chart, and report comes from stored database records and serialized model artifacts.

---

## Features

### Dashboard
Portfolio KPIs, risk tier counts, average estimated default probability, verified default rate (when outcome labels exist), monthly trends, and interactive cross-filtering across risk tier, loan purpose, home ownership, and date range.

### Data Management
CSV upload with file type/size checks, `credit_risk_v1` schema validation, missing-value and duplicate detection, column profiling, paginated row preview, and an idempotent 120-row sample dataset loader.

### Credit Assessment
Single-applicant and batch dataset scoring in INR (`₹`) using the active calibrated model, assigning `low`, `medium`, or `high` risk categories and supporting verified outcome updates.

### Explainable AI
Global mean `|SHAP|` feature importance and local SHAP waterfall contributions tied to the exact model version and input features used for each prediction, presented with non-causal attribution notices.

### Portfolio Analytics
Histograms for income (`₹`), loan amount (`₹`), and interest rate, alongside loan grade segmentation, numeric feature correlation matrix, and dataset filtering.

### Early Warning
Multivariate anomaly detection using `IsolationForest`, documented severity rules, and an analyst alert review/dismiss workflow.

### Scenario Simulator
Side-by-side baseline versus modified applicant comparison running through the active preprocessing and model pipeline, with saved scenario history.

### Model Monitoring
Model registry comparison, calibration curves (Brier score and ECE), Population Stability Index (PSI) for feature and prediction drift, historical drift snapshots, INR cost-threshold analysis, and group fairness metrics.

### Reports
Filtered multi-page PDF executive summaries generated with ReportLab, formula-safe CSV exports, and administrator-only audit logs with search, filtering, and pagination.

---

## Application Preview

| Data Management | Credit Assessment |
| :---: | :---: |
| ![Data Management](docs/screenshots/data-management.png) | ![Credit Assessment](docs/screenshots/credit-assessment.png) |
| **Explainable AI (SHAP)** | **Portfolio Analytics** |
| ![Explainable AI](docs/screenshots/explainable-ai.png) | ![Portfolio Analytics](docs/screenshots/portfolio-analytics.png) |
| **Scenario Simulator** | **Model Monitoring** |
| ![Scenario Simulator](docs/screenshots/scenario-simulator.png) | ![Model Monitoring](docs/screenshots/model-monitoring.png) |
| **Reports & Governance** | |
| ![Reports & Governance](docs/screenshots/reports-governance.png) | |

---

## How It Works

```mermaid
flowchart LR
    U[User] --> F[React Frontend]
    F -->|Bearer JWT| API[FastAPI Backend]
    API --> AUTH[Auth & RBAC]
    API --> DATA[Dataset Ingestion]
    API --> PRED[Prediction Service]
    API --> SHAP[SHAP Explainability]
    API --> MON[Monitoring & Analytics]
    API --> REP[PDF / CSV / Audit Logs]

    DATA --> DB[(PostgreSQL)]
    PRED --> DB
    SHAP --> DB
    MON --> DB
    REP --> DB

    ML[Offline ML Pipeline] --> PRE[Train-Only Preprocessing]
    PRE --> TRAIN[CV Training & Calibration]
    TRAIN --> REG[Model Registry & Joblib Artifacts]
    REG -->|SHA-256 Verified| PRED
    REG --> SHAP
```

1. **Offline ML Pipeline (`ml/`)** trains, tunes, calibrates, and serializes candidate models along with `registry_manifest.json` and SHA-256 checksums.
2. **FastAPI Backend (`backend/`)** validates uploads and requests with Pydantic, enforces JWT + role permissions, loads verified model bundles for inference and SHAP, and stores all records in PostgreSQL.
3. **React Frontend (`frontend/`)** fetches live data via TanStack Query and renders interactive Recharts visualizations, tables, and exports.

---

## Machine Learning

Asterion trains three classification models (`logistic_regression`, `random_forest`, and `xgboost`) using a stratified 70% train / 15% validation / 15% test split:

- **Preprocessing & Feature Engineering:** Median/mode imputation, numerical scaling, one-hot encoding, and engineered ratios (`loan_to_income_ratio`, `income_per_emp_year`, `credit_history_to_age_ratio`, `high_interest_flag`) fitted strictly on training data to prevent leakage.
- **Model Selection & Calibration:** Five-fold stratified cross-validation for tuning, validation-set probability calibration, and champion selection using validation ROC-AUC, PR-AUC, F1, and Brier Score rather than accuracy alone.
- **Evaluation Metrics:** Final metrics are recorded on the untouched test split:

| Model | ROC-AUC | PR-AUC | F1 Score | Brier Score | Status |
| :--- | :---: | :---: | :---: | :---: | :--- |
| `logistic_regression` | 0.8105 | 0.5412 | 0.4741 | 0.1200 | Active Champion |
| `xgboost` | 0.8039 | 0.5260 | 0.4917 | 0.1231 | Standby |
| `random_forest` | 0.7997 | 0.5183 | 0.4635 | 0.1233 | Standby |

*(Observed values from [registry_manifest.json](ml/artifacts/registry_manifest.json).)*

---

## Technology Stack

| Layer | Technologies |
| :--- | :--- |
| **Frontend** | React 18, TypeScript, Vite, Tailwind CSS, Recharts, TanStack Query |
| **Backend** | Python 3.12+, FastAPI, Pydantic v2, SQLAlchemy 2.0, Alembic, ReportLab |
| **Machine Learning** | Scikit-learn, XGBoost, SHAP, Pandas, NumPy, Joblib |
| **Database** | PostgreSQL 16 |
| **Testing** | Pytest, Vitest, React Testing Library, Playwright |
| **Deployment** | Docker, Render, Vercel |

---

## Getting Started

### 1. Clone the repository
```bash
git clone https://github.com/SonuKumar-suman09/Asterion-Risk-Intelligence.git
cd Asterion-Risk-Intelligence
```

### 2. Configure environment variables
Copy `.env.example` to `.env` and set `DATABASE_URL`, `JWT_SECRET_KEY`, and `CORS_ORIGINS` (never commit `.env` files).

### 3. Start PostgreSQL
```bash
docker compose up -d postgres
```

### 4. Install backend dependencies, migrate, and train models
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
alembic upgrade head
cd ..
backend\.venv\Scripts\python.exe -m ml.training.train_models
```

### 5. Start FastAPI
```powershell
cd backend
.\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000
```

### 6. Install frontend dependencies and start Vite
In a second terminal:
```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173` in your browser (Swagger UI is at `http://127.0.0.1:8000/docs`).

---

## Project Structure

```text
Asterion-Risk-Intelligence/
├── backend/
│   ├── alembic/              # Database schema migrations (0001 to 0004)
│   ├── app/
│   │   ├── api/              # FastAPI route handlers
│   │   ├── core/             # Config, DB, security, rate limiter, bootstrap
│   │   ├── models/           # SQLAlchemy ORM models
│   │   ├── schemas/          # Pydantic request/response schemas
│   │   └── services/         # ML inference, SHAP, analytics, monitoring, PDF/CSV
│   ├── tests/                # Pytest unit and integration tests
│   └── requirements.txt
├── frontend/
│   ├── e2e/                  # Playwright Chrome E2E specs
│   ├── src/
│   │   ├── components/       # UI primitives, tooltips, protected route
│   │   ├── context/          # AuthContext
│   │   ├── layouts/          # Sidebar and sticky navbar layout
│   │   ├── pages/            # Application modules and auth pages
│   │   ├── services/         # Typed API client modules
│   │   └── types/            # TypeScript interfaces
│   └── package.json
├── ml/
│   ├── artifacts/            # Manifest, reference stats, serialized bundles
│   ├── data/                 # Bundled 120-row sample CSV
│   ├── evaluation/           # Metrics, ECE, calibration, champion selection
│   ├── notebooks/            # EDA notebook
│   ├── preprocessing/        # Leakage-safe preprocessing and splitting
│   └── training/             # Training, CV tuning, and calibration scripts
├── docs/                     # Architecture, API reference, model card, QA & audits
├── CONTRIBUTING.md
├── docker-compose.yml
└── render.yaml
```

---

## API and Testing

Interactive OpenAPI documentation is available at `http://127.0.0.1:8000/docs` in development (disabled when `ENVIRONMENT=production`). See [REST API Reference](docs/api/api_reference.md) for endpoint details.

```bash
# Backend tests (23 tests)
cd backend && .\.venv\Scripts\pytest.exe -v

# Frontend tests (4 tests) and production build
cd frontend && npm test && npm run build

# Playwright end-to-end tests in Chrome (requires running backend & frontend)
cd frontend && npm run test:e2e
```

---

## Security and Limitations

- **Authentication & Authorization:** Passwords are hashed with `bcrypt`, sessions use signed JWTs, public registration always assigns `analyst`, and admin endpoints (`/audit-logs`, role updates) enforce `require_admin` on the backend.
- **Validation & Isolation:** Uploaded CSVs are validated for type, size, encoding, and required headers; SQLAlchemy uses parameterized queries; CSV exports neutralize formula prefixes; and analysts only see their own datasets, predictions, and alerts.
- **Model Limitations:** Predicted probabilities are statistical estimates, not guaranteed financial outcomes. SHAP values reflect feature attributions for the model, not causal relationships. Outcome-based monitoring requires verified actual default labels.

---

## Developer Notes and Future Work

- Move the auth sliding-window rate limiter from per-process memory to Redis for multi-worker deployments.
- Add `boto3` to `backend/requirements.txt` and integration tests for `S3ObjectStorageBackend`.
- Add automated `pip-audit` and `npm audit` checks in CI.
- Add PostgreSQL row-level triggers to enforce database-level append-only immutability on `audit_logs`.

Additional engineering docs: [System Architecture](docs/architecture/system_architecture.md) · [Model Card](docs/model_card/model_card.md) · [Security Audit](docs/SECURITY_AUDIT.md) · [ML Decision Defense](docs/ML_DECISION_DEFENSE.md) · [Browser QA Report](docs/BROWSER_QA_REPORT.md)

---

## Author

**Sonu Kumar Suman**  
B.Tech — Computer Science and Engineering (Data Science)  
GitHub: [SonuKumar-suman09](https://github.com/SonuKumar-suman09) · Portfolio: [sonu123.vercel.app](https://sonu123.vercel.app)
