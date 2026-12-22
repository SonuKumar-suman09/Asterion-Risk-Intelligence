# ASTERION – Production Readiness Checklist

## Verified Controls
- **ML Correctness**: Validation-only champion selection, train-only preprocessing, SHA-256 artifact checksums, zero silent fallback, ECE + reliability curves, and label-gated live performance metrics.
- **Security**: Analyst-default public signup, explicit admin bootstrap, RBAC on admin routes, user-level isolation across datasets/predictions/explanations/scenarios/alerts, auth rate limiting, production JWT secret & docs guards, and CSV formula sanitization.
- **Storage & Migrations**: `StorageBackend` (`local` + `S3ObjectStorageBackend`) and 4 sequential Alembic migrations (`0001`–`0004`).
- **Automated Tests**: Pytest (backend + ML), Vitest (frontend unit/routing), `tsc -b && vite build`, and Playwright real-Chrome E2E across all 13 routes and 3 viewports.

## Pre-Production Deployment Checklist (Operator Actions)
1. Set `ENVIRONMENT=production` and a cryptographically random `JWT_SECRET_KEY` (>= 32 bytes).
2. Configure managed PostgreSQL (`DATABASE_URL`) and run `alembic upgrade head`.
3. Configure `STORAGE_BACKEND=s3` + `S3_BUCKET` (and add `boto3` to `backend/requirements.txt`) for multi-instance durable CSV storage.
4. Provision initial Admin via `INITIAL_ADMIN_EMAIL` / `INITIAL_ADMIN_PASSWORD` environment variables.
5. Set `CORS_ORIGINS` to the exact production Vercel domain.
