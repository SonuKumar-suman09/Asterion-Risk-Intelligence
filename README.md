# ASTERION – Risk Intelligence Platform

An enterprise-style financial risk intelligence SaaS platform for credit default prediction, explainable AI (SHAP), portfolio analytics, anomaly detection (Isolation Forest), what-if scenario simulation, and ML model monitoring.

> **Disclaimer**: ASTERION is an independent educational and portfolio project inspired by real-world financial analytics workflows. It is not affiliated with Equifax or any credit bureau and does not use proprietary bureau data or systems.

## Tech Stack

- **Frontend**: React 18, TypeScript, Vite, Tailwind CSS, Recharts, TanStack Query, React Router, React Hook Form, Zod
- **Backend**: Python, FastAPI, Pydantic v2, SQLAlchemy 2.0, Alembic, JWT (`HS256`) + `bcrypt`, ReportLab (PDF)
- **Machine Learning**: Pandas, NumPy, Scikit-learn, XGBoost, SHAP, Imbalanced-learn, Joblib
- **Database**: PostgreSQL 16
- **Testing**: Pytest, Vitest, React Testing Library

## Architecture & Documentation

- [System Architecture](docs/architecture/system_architecture.md)
- [REST API Reference](docs/api/api_reference.md)
- [ML Model Card](docs/model_card/model_card.md)

## Quick Start

### 1. Start PostgreSQL & Backend via Docker Compose
```bash
cp .env.example .env
docker compose up -d postgres
```

### 2. Run Migrations & Train Models
```bash
cd backend
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
alembic upgrade head
cd ..
backend\.venv\Scripts\python.exe -m ml.training.train_models
```

### 3. Start Backend API
```bash
cd backend
..\backend\.venv\Scripts\uvicorn app.main:app --reload --port 8000
```
API docs available at `http://localhost:8000/docs`.

### 4. Start Frontend SPA
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173`.

## Running Automated Tests

```bash
# Backend + ML integration tests
cd backend && .\.venv\Scripts\python.exe -m pytest -v

# Frontend unit & routing tests
cd frontend && npm test && npm run build
```

## Deployment

- **Frontend (Vercel)**: Import `frontend/` with `frontend/vercel.json` and set `VITE_API_BASE_URL` to your deployed backend `/api/v1` URL.
- **Backend & PostgreSQL (Render)**: Use the root `render.yaml` Blueprint (`backend/Dockerfile` + managed PostgreSQL).

## Dataset Attribution & Limitations

- Structured around the public Kaggle Credit Risk Dataset schema (`credit_risk_v1`: 11 applicant/loan features + `loan_status`).
- Predicted default probabilities and SHAP explanations are statistical model estimates, not causal relationships or guaranteed financial outcomes.
- Live performance metrics in Model Monitoring require verified `actual_default` outcome labels and are never fabricated when labels are absent.
