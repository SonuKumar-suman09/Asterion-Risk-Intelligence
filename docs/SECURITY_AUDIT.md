# ASTERION – Security Audit Report

## Scope & Controls Verified
1. **Authentication & RBAC (`backend/app/api/auth.py`, `backend/app/core/security.py`, `backend/app/core/bootstrap.py`)**:
   - `bcrypt` (12 rounds) password hashing; plain-text passwords are never stored or returned.
   - `HS256` JWT tokens with `iat`/`exp` claims (`ACCESS_TOKEN_EXPIRE_MINUTES=60`).
   - Public `POST /api/v1/auth/register` **always** assigns `analyst`. Initial Admin provisioning is explicit via `INITIAL_ADMIN_EMAIL` / `INITIAL_ADMIN_PASSWORD` (`ensure_admin_user`).
   - Inactive users (`is_active=False`) are rejected in `get_current_user` and `login_user`.
   - Sliding-window rate limiting (`backend/app/core/rate_limit.py`) enforces `30 req / 60s` per IP on `/auth/login` and `/auth/register`.
2. **Broken Access Control / IDOR Prevention**:
   - `datasets`, `predictions`, `prediction_explanations`, `scenarios`, and `alerts` (`created_by` via Alembic `0004`) enforce user-level isolation (`admin` sees all; `analyst` sees only own records).
   - Admin-only routes (`/auth/users`, `/auth/users/{id}/role`, `/models/sync`, `/models/{id}/activate`, `/audit-logs`) enforce `require_admin` (`403` for analysts).
3. **Database & Input Security**:
   - Parameterized SQLAlchemy 2.0 ORM queries (tested against SQL injection strings in `test_reports_and_e2e.py`).
   - CSV formula injection (`=`, `+`, `-`, `@`, `\t`, `\r`) neutralized in `export_predictions_csv()`.
4. **File Upload Security (`backend/app/services/dataset_service.py`, `backend/app/services/storage.py`)**:
   - `.csv` extension, MIME allowlist, UTF-8 decode, max size (`25 MB`), required `credit_risk_v1` schema check, `LocalStorageBackend` path-traversal protection (`target.parent != self.root`).
5. **Production Hardening (`backend/app/main.py`)**:
   - Startup raises `RuntimeError` if `ENVIRONMENT=production` with default `JWT_SECRET_KEY`.
   - `/docs` and `/redoc` are disabled (`None`) when `ENVIRONMENT=production`.
   - Global exception handler logs only exception class + path (no PII, tokens, or stack traces in HTTP responses).

## Remaining Security Considerations
- Rate limiting uses in-memory storage (per-process); multi-worker production deployments should back rate limiting with Redis (`NOT IMPLEMENTED`).
- Automated dependency CVE scanning (`pip-audit` / `npm audit` in CI) is recommended before production release.
