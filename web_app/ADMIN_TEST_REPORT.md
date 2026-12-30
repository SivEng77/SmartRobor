# SmartRobor Admin Dashboard — Test & Visual QA Report

Date: 2026-12-29

## 1. Automated Verification Results

### Frontend (`web_app/`)
- **ESLint (`npm run lint`)**: **PASSED** — 0 errors, 0 warnings.
- **Unit Tests (`npm run test`)**: **PASSED** — 4/4 tests passed (`src/test/admin.test.js`).
- **Production Build (`npm run build`)**: **PASSED** — built cleanly with Vite 8.4.1 in 719 ms (`dist/index.html`, `dist/assets/*.css`, `dist/assets/*.js`).
- **Headless Chrome CDP E2E Functional & Visual Audit (28 checks)**: **PASSED — 28/28 checks passed**, 0 uncaught runtime exceptions, 0 broken images, 0 horizontal overflow on both `1672 × 941` and `390 × 844`:
  - All 10 pages rendered cleanly with matching headings, `Demo data` badge, `brokenImgs=0`, `overflow=false`.
  - Mobile `390 × 844`: `scrollW=390`, `innerW=390`, mobile menu drawer toggle visible.
  - Dashboard date range picker refreshed KPIs (`2,400 -> 2,136` on `Nov 3 – 30, 2026`).
  - Sidebar collapse/expand, Global Search (`Cmd/Ctrl+K`) modal, Users search + Add modal validation, Business Projects detail drawer, AI Business Ideas master-detail switching, Provider Stores rejection-reason validation + approval KPI update (`Pending 12 -> 11`, `Approved 108 -> 109`), Marketplace publish KPI update (`Pending 40 -> 39`, `Published 1,480 -> 1,481`), Quotations read-only monitoring drawer, Market Benchmarks `min > max` validation, AI Reports viewer (`Estimated` vs `Actual`), Settings Khmer ↔ English i18n switch & Change Password modal validation.
  - **Live Mode strict isolation**: unauthenticated `/admin/dashboard` redirects to `/admin/login`, `Demo data` badge is removed, failed API login displays real error message and never falls back to demo data.

### Backend (`backend/`)
- **Spring Boot Security & Unit Suite (`mvnw.cmd test -Dtest=AdminWebSecurityTest,Feature01WebSecurityTest,AuthServiceTest,JwtServiceTest`)**: **PASSED** — **29/29 tests passed**, 0 failures, 0 errors:
  - `AdminWebSecurityTest`: 5/5 passed (401 unauthenticated, 403 for ENTREPRENEUR & PROVIDER, 401 for SUSPENDED ADMIN, 200 for active ADMIN on dashboard/users/store-review, 400 validation errors on invalid benchmark payload).
  - `Feature01WebSecurityTest`: 8/8 passed (confirms existing entrepreneur & mobile API security contracts are completely preserved).
  - `AuthServiceTest`: 10/10 passed.
  - `JwtServiceTest`: 6/6 passed.

*Note*: `backend/pom.xml` Surefire `<argLine>` was updated to quote `"-javaagent:${net.bytebuddy:byte-buddy-agent:jar}"` so Maven tests run reliably on Windows paths containing spaces.

## 2. Visual QA Inspection (Headless Chrome)

All 10 pages were rendered in headless Google Chrome at the primary reference viewport (`1672 × 941`) and mobile viewport (`390 × 844`), captured as PNG screenshots, and visually compared against the 10 supplied UI reference images:

| Page | Viewport | Visual Match | Defects Found & Fixed |
|------|----------|--------------|-----------------------|
| 01 Admin Dashboard | `1672 × 941` | High match | Initial capture caught Recharts mid-animation clipping; fixed by disabling entry animation (`isAnimationActive={false}`), aligning Y-axis ticks (`600–1,600` and `0–400`), and tightening card spacing so all 4 Recent Projects rows fit above the fold. Re-captured & verified. |
| 02 Users | `1672 × 941` | High match | Verified KPI cards (`2,400 / 2,100 / 288 / 12`), masked phones, Active/Suspended pills, `+ Add user` CTA, pagination `1..400`. |
| 03 Business Projects | `1672 × 941` | High match | Verified KPI cards (`340 / 260 / 160 / 100`), soft blue icons, USD budgets, status badges, pagination `1..144`. |
| 04 AI Business Ideas | `1672 × 941` | High match | Verified KPI cards (`2,160 / 720 / 486 / 3.0`), master-detail split, active row blue left accent bar, `Selected by owner` badge, Assumptions / Risks / Checklist + labeled AI Estimate block. |
| 05 Provider Stores | `1672 × 941` | High match | Verified KPI cards (`128 / 12 / 108 / 8`), blue `Review` buttons for Pending vs outlined `View` buttons for Approved/Rejected. |
| 06 Marketplace | `1672 × 941` | High match | Verified KPI cards (`1,540 / 40 / 1,480 / 20`) with trailing cart icons, inline SVG thumbnails (zero broken images), store chips, unit price formatting. |
| 07 Quotations | `1672 × 941` | High match | Verified KPI cards (`360 / 48 / 72 / 180`), all 5 status badge styles (`Offered`, `Pending`, `Accepted`, `Declined`, `Expired`). |
| 08 Market Benchmarks | `1672 × 941` | High match | Verified KPI cards (`240 / 208 / 32 / 18`), type badges (`Market price` / `Regulatory fee`), green verified date pills, solid blue `Edit` buttons, `+ Add benchmark` CTA. |
| 09 AI Reports | `1672 × 941` | High match | Verified KPI cards (`980 / 620 / 360 / 480`) with trailing icons, `Plan` / `Monthly` badges, version numbers, `View report` buttons. |
| 10 Settings | `1672 × 941` | High match | Verified 2-column layout (`Profile details`, `Account`, `Security`), segmented `English / Khmer` toggle, locked `Admin` role, `• Active` badge, masked password & `Change password` button. |
| Mobile Dashboard | `390 × 844` | Verified | Initial capture showed slight horizontal overflow on mobile flex column; fixed with `min-w-0 overflow-x-clip` in `AdminLayout.jsx` and compact mobile `TopNavbar` spacing. Re-captured & verified. |

## 3. Known Limitations & Notes

- Docker CLI inside the automated sandbox could not access the host Docker Desktop config file (`Access is denied`), so `docker compose` commands were validated by inspecting `compose.yaml`, `web_app/Dockerfile`, and `web_app/nginx.conf` (all preserved intact) while lint, unit tests, build, Maven tests, and live Chrome visual QA were executed directly on the host workspace.
- Full PostgreSQL/Testcontainers integration tests require Docker daemon access from the user's terminal (`cd backend && .\mvnw.cmd test`).
