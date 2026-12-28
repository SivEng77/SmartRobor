# SmartRobor AI V7 — Flutter Mobile Integration Guide (V8 Ready)

## 1. Recommended Screen Flow

1. **Recommendation Card -> "Create Business Plan"** passes `{creation_source: "recommendation", business_category, province, investment_budget, emergency_reserve}` into the 8-step Flutter Business Plan Wizard.
2. **8-Step Wizard** saves drafts incrementally via `POST /api/v7/projects` and `PATCH /api/v7/projects/{id}` (sending `expected_version` to prevent stale overwrites across devices).
3. **Project Dashboard** displays KPIs from `GET /api/v7/projects/{id}` (`completeness`, `financial.capital_summary`, `roadmap.progress_pct`).
4. **Interactive Modules:**
   - 17-Section Reader & AI Editor (`POST /api/v7/projects/{id}/edit-with-ai`)
   - Mobile-stacked 9-block Business Model Canvas (`GET/PUT /api/v7/projects/{id}/canvas`)
   - 4-Quadrant SWOT Tabs (`GET/PUT /api/v7/projects/{id}/swot`)
   - 12-Month Cash Flow Charts (`POST /api/v7/projects/{id}/financial-projection`)
   - 30/60/90-Day Checklist (`GET/PATCH /api/v7/projects/{id}/roadmap/{task_id}`)
   - Share/Download Exports (`POST /api/v7/projects/{id}/export/{pdf|docx|xlsx|canvas|json}`)

## 2. Dart Model Alignment

- Treat all monetary fields as `double` or `Decimal` package values (`currency` always `"USD"` or `"KHR"`).
- Always render Khmer typography with **Noto Sans Khmer** (`google_fonts` or bundled `.ttf`/`.woff2`).
- Display `evidence_status` badges (`SIMULATED`, `USER_PROVIDED`, `OBSERVED_EVIDENCE`, `AI_HYPOTHESIS`) prominently and never label suitability or projections as profit guarantees.
