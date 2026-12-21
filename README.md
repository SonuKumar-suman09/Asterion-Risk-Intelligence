# ASTERION – Risk Intelligence Platform

An enterprise-style financial risk intelligence SaaS platform for credit default prediction, explainable AI (SHAP), portfolio analytics, anomaly detection, what-if scenario simulation, and ML model monitoring.

> **Disclaimer**: ASTERION is an independent educational and portfolio project inspired by real-world financial analytics workflows. It is not affiliated with Equifax or any credit bureau and does not use proprietary bureau data or systems.

## Tech Stack

- **Frontend**: React, TypeScript, Vite, Tailwind CSS, Recharts, TanStack Query, React Router, React Hook Form, Zod
- **Backend**: Python, FastAPI, Pydantic, SQLAlchemy, Alembic, JWT Authentication
- **ML Pipeline**: Pandas, NumPy, Scikit-learn, XGBoost, SHAP, Imbalanced-learn, Joblib
- **Database**: PostgreSQL
- **Testing**: Pytest, Vitest, React Testing Library

## Project Structure

```text
asterion/
├── frontend/          # React + TypeScript + Vite SPA
├── backend/           # FastAPI REST API + services + tests
├── ml/                # Offline EDA, preprocessing, training, evaluation, artifacts
├── docs/              # Architecture, API specs, model card
├── docker-compose.yml # Local PostgreSQL service
└── README.md
```

## Quick Start (Phase 1)

### 1. Database (Docker)
```bash
docker compose up -d postgres
```

### 2. Backend
```bash
cd backend
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

### 3. Frontend
```bash
cd frontend
npm install
npm run dev
```

## Development Roadmap

ASTERION is being built incrementally across 13 phases:
- [x] Architecture & Database Design
- [ ] Phase 1: Project Setup, Design System & Frontend Skeleton
- [ ] Phase 2: PostgreSQL, Migrations & Authentication
- [ ] Phase 3: Data Management & Quality Reports
- [ ] Phases 4–6: ML EDA, Training (LogReg, RF, XGBoost) & Model Registry
- [ ] Phases 7–13: Prediction APIs, SHAP Explainability, Portfolio Analytics, Early Warning, Scenario Simulator, Monitoring, Reports & Deployment
