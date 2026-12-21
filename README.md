# ASTERION – Risk Intelligence & Predictive Analytics Platform

<p align="center">
  <strong>Enterprise-style Financial Risk Intelligence, Credit Default Prediction, Explainable AI (SHAP), Anomaly Detection &amp; Model Monitoring</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Frontend-React%2018%20%2B%20TypeScript%20%2B%20Vite-38BDF8?style=flat-square" alt="Frontend" />
  <img src="https://img.shields.io/badge/Backend-FastAPI%20%2B%20SQLAlchemy%202.0-14B8A6?style=flat-square" alt="Backend" />
  <img src="https://img.shields.io/badge/ML-Scikit--Learn%20%2B%20XGBoost%20%2B%20SHAP-10B981?style=flat-square" alt="ML" />
  <img src="https://img.shields.io/badge/Database-PostgreSQL%2016-336791?style=flat-square" alt="Database" />
  <img src="https://img.shields.io/badge/Testing-Pytest%20%2B%20Vitest%20%2B%20Playwright-F59E0B?style=flat-square" alt="Testing" />
</p>

> **Disclaimer**: ASTERION is an independent educational and portfolio financial risk analytics platform. It is not affiliated with Equifax or any credit bureau and does not use proprietary bureau data or systems.

---

## Project Workflow & System Architecture

```mermaid
flowchart LR
    subgraph Client["Frontend SPA (React + TypeScript + Tailwind)"]
        UI["10 Enterprise Modules\n(Overview, Data, Assessment, SHAP,\nPortfolio, Early Warning, Simulator,\nMonitoring, Reports, Settings)"]
    end

    subgraph API["FastAPI REST Backend (/api/v1)"]
        Auth["JWT Auth & RBAC\n(Admin / Analyst)"]
        Ingest["CSV Schema Validator\n& Quality Engine"]
        Infer["Single & Batch\nInference Service"]
        SHAP["SHAP Local & Global\nExplainability"]
        Analytics["Portfolio & Overview\nAggregations + CSV/PDF"]
        Anomaly["Isolation Forest\nEarly Warning"]
        Monitor["PSI Drift & Fairness\nMonitoring"]
    end

    subgraph ML["Offline ML Pipeline (ml/)"]
        Data["credit_risk_v1 CSV"] --> Prep["Leakage-Safe\nColumnTransformer\n(Train-only fit)"]
        Prep --> Train["5-Fold Stratified CV\nLogReg / RF / XGBoost"]
        Train --> Cal["Validation Probability\nCalibration"]
        Cal --> Reg["Joblib Artifacts +\nregistry_manifest.json"]
    end

    DB[("PostgreSQL 16\n10 Normalized Tables")]

    UI -->|"Bearer JWT"| API
    Auth --> DB
    Ingest --> DB
    Infer -->|"Loads active_model.joblib"| Reg
    Infer --> DB
    SHAP -->|"Matches exact ModelVersion"| Reg
    SHAP --> DB
    Analytics --> DB
    Anomaly --> DB
    Monitor --> DB
```

---

## Core Modules

| # | Module | Key Capabilities |
|---|---|---|
| 1 | **Authentication & RBAC** | `bcrypt` password hashing, `HS256` JWT tokens, `Admin` & `Analyst` roles, profile management, audit logging |
| 2 | **Executive Overview** | Live PostgreSQL KPIs, monthly trends, risk distribution, active model summary, date/risk filters, CSV export |
| 3 | **Data Management** | CSV upload validation, `credit_risk_v1` schema mapping, missing/duplicate/outlier quality reports, paginated preview |
| 4 | **Credit Assessment** | Single-applicant & batch dataset scoring in **INR (`₹`)**, calibrated default probabilities, verified outcome recording |
| 5 | **Explainable AI (SHAP)** | Global mean `\|SHAP\|` feature importance & local SHAP waterfall contributions (with non-causal attribution notice) |
| 6 | **Portfolio Analytics** | Income (`₹`), loan amount (`₹`), interest rate histograms, loan grade segmentation, numeric correlation matrix |
| 7 | **Early Warning System** | `IsolationForest` multivariate anomaly detection, documented severity rules, analyst review/dismiss workflow |
| 8 | **What-If Scenario Simulator** | Side-by-side baseline vs. modified scenario comparison using the exact active production pipeline |
| 9 | **Model Monitoring** | Model registry comparison, Population Stability Index (**PSI**) drift, verified-outcome metrics, fairness evaluation |
| 10 | **Reports & Governance** | Live Executive **PDF** risk report (`ReportLab`), CSV export, Admin user management & immutable audit trail |

---

## ML Pipeline & Observed Test Metrics (`v1.0.0`)

Trained on a stratified **70% / 15% / 15%** (train / validation / test) split with leakage-safe `ColumnTransformer` preprocessing, domain feature engineering (`loan_to_income_ratio`, `income_per_emp_year`, `credit_history_to_age_ratio`, `high_interest_flag`, `debt_service_stress`), 5-fold stratified CV, and validation probability calibration:

| Model | ROC-AUC | PR-AUC | F1 Score | Brier Score | Status |
|---|---|---|---|---|---|
| **`logistic_regression`** | **0.8141** | **0.5698** | **0.4545** | **0.1181** | **Active Champion** |
| `xgboost` | 0.8021 | 0.5393 | 0.4229 | 0.1225 | Standby |
| `random_forest` | 0.7984 | 0.5389 | 0.4283 | 0.1233 | Standby |

> Champion selection uses composite ranking strictly on **validation-set** metrics (`0.45 * ROC-AUC + 0.35 * PR-AUC + 0.20 * F1`, tie-broken by lower Brier score) before evaluating on the untouched test set—never accuracy alone and never test-set selection.

---

## Documentation

- [System Architecture](docs/architecture/system_architecture.md)
- [REST API Reference](docs/api/api_reference.md)
- [ML Model Card](docs/model_card/model_card.md)

---

## Quick Start

### 1. Start PostgreSQL
```bash
cp .env.example .env
docker compose up -d postgres
```

### 2. Backend Setup, Migrations & ML Training
```bash
cd backend
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
alembic upgrade head
cd ..
backend\.venv\Scripts\python.exe -m ml.training.train_models
```

### 3. Run API & Frontend
```bash
# Terminal 1: FastAPI (http://127.0.0.1:8000/docs)
cd backend && .\.venv\Scripts\uvicorn app.main:app --reload --port 8000

# Terminal 2: React SPA (http://localhost:5173)
cd frontend && npm install && npm run dev
```

---

## Automated Testing

```bash
# Backend & ML integration suite (15 tests)
cd backend && .\.venv\Scripts\python.exe -m pytest -v

# Frontend unit & routing tests (2 tests) + production build
cd frontend && npm test && npm run build

# End-to-End real Google Chrome walkthrough across all 10 modules
cd frontend && npm run test:e2e
```

---

## Deployment

- **Frontend (Vercel)**: Deploy `frontend/` with [frontend/vercel.json](frontend/vercel.json) and set `VITE_API_BASE_URL` to your backend `/api/v1` URL.
- **Backend & PostgreSQL (Render)**: Use [render.yaml](render.yaml) (`backend/Dockerfile` + managed PostgreSQL).

---

## Dataset Attribution & Limitations

- Structured around the public Kaggle Credit Risk Dataset schema (`credit_risk_v1`: 11 applicant/loan features + `loan_status`).
- Predicted default probabilities and SHAP explanations are statistical model estimates, not causal relationships or guaranteed financial outcomes.
- Live performance metrics in Model Monitoring require verified `actual_default` outcome labels and are never fabricated when labels are absent.
