# ASTERION REST API Reference (`/api/v1`)

Interactive OpenAPI documentation is served at `/docs` (Swagger UI) and `/redoc` (ReDoc).

## Health
- `GET /health` — Service status, version, and environment.

## Authentication (`/api/v1/auth`)
- `POST /register` — Register user (first user is `admin`, subsequent are `analyst`).
- `POST /login` — Issue JWT access token.
- `POST /logout` — Record logout in audit logs.
- `GET /me` / `PATCH /me` — Read or update current user profile/password.
- `GET /users` / `PATCH /users/{id}/role` — Admin-only user management.

## Datasets (`/api/v1/datasets`)
- `GET /schema` — Documented `credit_risk_v1` schema specification.
- `POST /upload` — Upload & validate CSV and generate data quality report.
- `GET /` — List accessible datasets.
- `GET /{id}` — Dataset quality report, column profiles, and paginated row preview.
- `DELETE /{id}` — Delete dataset record and stored CSV.

## Model Registry (`/api/v1/models`)
- `GET /` — List registered model versions and test evaluation metrics.
- `GET /active` — Get active production model version.
- `POST /sync` (Admin) — Sync `ml/artifacts/registry_manifest.json` into PostgreSQL.
- `POST /{id}/activate` (Admin) — Activate a specific model version.

## Predictions (`/api/v1/predictions`)
- `POST /single` — Score a single validated applicant.
- `POST /batch` — Batch-score an uploaded dataset.
- `GET /` — Filterable prediction history (`risk_category`, `dataset_id`, `limit`, `offset`).
- `GET /{id}` — Retrieve single prediction.
- `PATCH /{id}/outcome` — Record verified `actual_default` outcome (`true`/`false`).

## Explainability (`/api/v1/explanations`)
- `GET /global/importance` — Global mean `|SHAP|` feature importance.
- `GET /{prediction_id}` — Local SHAP waterfall contributions aligned with exact prediction model.

## Analytics (`/api/v1/analytics`)
- `GET /overview` — Executive KPIs, monthly trends, risk distribution, active model summary.
- `GET /portfolio` — Histograms, loan grade/intent/home-ownership breakdowns, correlation matrix.
- `GET /export.csv` — Downloadable CSV export of filtered predictions.

## Early Warning (`/api/v1/alerts`)
- `POST /scan` — Run Isolation Forest multivariate anomaly scan.
- `GET /` — Filterable alert queue (`severity`, `status`).
- `PATCH /{id}/review` — Mark alert `reviewed` or `dismissed` with notes.

## Scenario Simulator (`/api/v1/scenarios`)
- `POST /` — Simulate baseline vs. modified features using active pipeline and save.
- `GET /` — List saved scenarios.

## Model Monitoring (`/api/v1/monitoring`)
- `GET /overview` — Prediction volumes, score distribution, verified-outcome metrics, and fairness evaluation.
- `GET /drift` — Feature-level Population Stability Index (PSI) against training reference.

## Reports & Governance (`/api/v1`)
- `GET /reports/overview` — Executive JSON summary.
- `GET /reports/overview.pdf` — Downloadable PDF Executive Risk Report.
- `GET /audit-logs` (Admin) — Immutable activity and security audit trail.
