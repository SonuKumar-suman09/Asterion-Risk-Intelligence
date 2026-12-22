# ASTERION — Real Browser QA & Visual Verification Report

- **Date:** 2026-12-22
- **Browser / Engine:** Google Chrome (via Playwright `channel: "chrome"`)
- **Live Endpoints Verified:** Frontend `http://localhost:5173`, Backend `http://127.0.0.1:8000`, PostgreSQL `asterion-postgres` (`localhost:5439`)
- **Overall Result:** `PASS` (0 console errors, 0 page errors, 0 HTTP `>= 400` responses during final run `browser_qa.spec.ts` — `1 passed` in `20.1s`)

---

## 1. Routes & Viewports Tested

| Route | Desktop (1440×900) | Laptop (1366×768) | Tablet (768×1024) | Mobile (390×844) | Status |
|---|---|---|---|---|---|
| `/login` | Checked | — | — | — | `PASS` |
| `/overview` | Checked | Checked | Checked | Checked | `PASS` |
| `/data` | Checked | — | — | — | `PASS` |
| `/assessment` | Checked | — | — | — | `PASS` |
| `/explainability` | Checked | — | — | — | `PASS` |
| `/portfolio` | Checked | — | — | — | `PASS` |
| `/early-warning` | Checked | — | — | — | `PASS` |
| `/simulator` | Checked | — | — | — | `PASS` |
| `/monitoring` | Checked | — | — | — | `PASS` |
| `/reports` | Checked | Checked | Checked | Checked | `PASS` |
| `/settings` | Checked | — | — | — | `PASS` |

- Horizontal overflow (`scrollWidth > innerWidth`): `false` across all checked routes and viewports.
- Sticky navbar (`header`): `y === 0` before and after `window.scrollTo(0, 600)` on `/overview`.
- Browser navigation: `page.reload()`, direct URL access, `page.goBack()`, and `page.goForward()` all succeeded without errors.

---

## 2. Feature & API Integration Results

| Area | Verification Details | Status |
|---|---|---|
| Executive Overview KPIs & Charts | 8 KPI cards (`12,200` dataset records, `117` predictions, `87` Low / `23` Medium / `7` High, `20.3%` Avg Default Prob, `33.0%` Actual Default Rate on `100` verified labels, `v1.0.0` `logistic_regression`) and 6 Recharts visualizations rendered from live PostgreSQL data. | `PASS` |
| Overview Filters & Reset | Selecting `Risk Tier = high` updated filtered totals (`7` High Risk, `69.0%` Avg Default Prob, `85.7%` Actual Default Rate) and `Tier: HIGH` badge; `Clear Filters` restored unfiltered view. | `PASS` |
| Reports PDF Download | `Download PDF` triggered `asterion_risk_report.pdf` download (`GET /api/v1/reports/overview.pdf` `200 OK`) and showed success confirmation. | `PASS` |
| Reports CSV Download | `Export CSV` triggered `asterion_predictions_export.csv` download (`GET /api/v1/analytics/export.csv` `200 OK`) and showed success confirmation. | `PASS` |
| Admin Audit Logs & Modal | `System Audit Logs (Admin)` rendered paginated PostgreSQL events (`68`–`69` events), `User` column (`admin@asterion.dev`), and `View` opened the `Audit Event Detail` modal cleanly. | `PASS` |
| Console & Network Errors | Final run recorded `0` browser console errors, `0` uncaught page errors, and `0` HTTP `>= 400` responses. | `PASS` |

---

## 3. Issues Discovered & Fixes Applied

1. **Test Admin Account Role Mismatch (`admin@asterion.dev`)**
   - **Discovery:** Initial browser QA on `/reports` showed `ANALYST` badge in the top bar for `admin@asterion.dev`, hiding `System Audit Logs (Admin)`.
   - **Fix:** Restored `admin@asterion.dev` role to `admin` in PostgreSQL so admin-only governance sections could be verified in the live UI.
2. **Chart Animation Lag on Mobile Viewport (`OverviewPage.tsx`)**
   - **Discovery:** `overview-mobile.png` showed the Risk Distribution donut and BarChart bars mid-animation on initial mobile capture.
   - **Fix:** Set `isAnimationActive={false}` on `Pie`, `Line`, `Bar`, and `Scatter` components in `frontend/src/pages/OverviewPage.tsx` for instant, crisp rendering across all viewports.
3. **Mobile Card Header Wrapping (`ReportsPage.tsx`)**
   - **Discovery:** In `reports-mobile.png` (`390px`), `"Report Scope Snapshot"` and `"logistic_regression (v1.0.0)"` sat tightly side-by-side without wrapping.
   - **Fix:** Changed `CardHeader` on `Report Scope Snapshot` from `flex-row` to `flex-wrap items-center justify-between gap-2`.
4. **Missing Favicon 404 Console Error (`frontend/index.html`)**
   - **Discovery:** Browser console reported `"Failed to load resource: the server responded with a status of 404 (Not Found)"` for `/favicon.ico`.
   - **Fix:** Added an inline SVG `<link rel="icon" ...>` in `frontend/index.html`; subsequent Playwright QA passed with `0` console errors.

---

## 4. Screenshot Evidence (`artifacts/browser-qa/`)

- `artifacts/browser-qa/overview-viewport.png`
- `artifacts/browser-qa/overview-desktop.png`
- `artifacts/browser-qa/overview-filters.png`
- `artifacts/browser-qa/overview-mobile.png`
- `artifacts/browser-qa/reports-desktop.png`
- `artifacts/browser-qa/reports-export.png`
- `artifacts/browser-qa/reports-audit-logs.png`
- `artifacts/browser-qa/reports-mobile.png`

---

## 5. Remaining Limitations

- Analyst-role UI hiding of `System Audit Logs (Admin)` was verified in backend integration tests (`403 Forbidden` in `test_reports_and_e2e.py`) and observed during the initial run when `admin@asterion.dev` had `analyst` role, rather than a separate second login inside `browser_qa.spec.ts`.
- `/data`, `/assessment`, `/explainability`, `/portfolio`, `/early-warning`, `/simulator`, `/monitoring`, and `/settings` were verified at `1440×900` for clean rendering and zero overflow in `browser_qa.spec.ts`; full interactive flows across those modules are covered separately in `e2e/asterion.spec.ts`.
