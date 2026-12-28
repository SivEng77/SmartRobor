# SmartRobor AI V7 — Business Plan Methodology

## 1. End-to-End 8-Step Planning Workflow

Users enter V7 through three supported paths—including users who received zero built-in physical recommendations due to low capital, zero reserve surplus, or online-only business models (never bypassing hard eligibility rules):
1. **From AI Recommendation** (one-click *Create Business Plan* on any V6.6 recommendation card)
2. **From 115 Business Categories** (taxonomy spanning 62 mapped OSM tags + 53 MoC activity groups)
3. **Custom Business Idea** (any user-defined venture with user-entered financial assumptions)

Optional wizard fields can be skipped cleanly; incomplete projects produce explicitly labeled **Preliminary Business Plans** (`is_preliminary: true`) with transparent lists of missing information rather than fabricated values.

## 2. Seventeen Structured JSON Sections

Every plan stores all 17 standard sections (`cover_page`, `executive_summary`, `business_description`, `problem_solution`, `market_analysis`, `customer_analysis`, `competitor_analysis`, `swot_analysis`, `business_model_canvas`, `marketing_strategy`, `operational_plan`, `organization_management`, `financial_plan`, `risk_management`, `implementation_roadmap`, `conclusion`, `references_assumptions`) as structured JSON containing:
- `title`, `title_en`, `title_km`, `language`
- `narrative` (prose text, editable manually or via AI commands)
- `structured` (deterministic evidence tables, financial summaries, SWOT/BMC/roadmap payloads)
- `edited_manually` (protects user-authored content from silent overwrite during regeneration)
- `provider`, `model`, `generation_mode` (`llm` vs `deterministic_fallback`), `fallback_reason`, `latency_ms`

## 3. Financial Cascade & Version Integrity

When a user modifies startup budget, premises, or financial assumptions via the AI Plan Editor or `PATCH /api/v7/projects/{id}`:
1. Strict Pydantic validation runs (HTTP 422 on invalid reserve/margins).
2. The deterministic Decimal engine recalculates all 12-month scenarios and stress tests.
3. Dependent sections (`executive_summary`, `financial_plan`, `risk_management`, `conclusion`) refresh while any manually edited non-financial sections are preserved and flagged if review is advised.
4. Every mutation appends an immutable snapshot to `project_versions`, enabling version listing and exact point-in-time restoration.
