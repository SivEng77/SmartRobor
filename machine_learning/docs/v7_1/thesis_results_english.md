# SmartRobor AI V7.1 — Thesis Research Results (English)

## Abstract

SmartRobor AI V7.1 addresses seven empirically audited engineering and scientific weaknesses in V7.0 across financial spreadsheet recalculation, live local LLM attribution, GPU-aware inference latency, Khmer business terminology quality, business-plan personalization, recommendation empty-result handling, and production API readiness for Cambodia's Business Information Technology and Fintech thesis platform.

## 1. Key Quantitative Results (V7.0 → V7.1)

| Research Dimension | V7.0 Baseline | V7.1 Verified Result | Verification Method |
|---|---:|---:|---|
| Live Excel Formulas (13 Sheets) | 240 (`Stress=0`, `Scen=5`) | **658** (`Stress=234`, `Scen=78`) | `openpyxl` audit (`excel_formula_audit.csv`) |
| Real Excel Recalculation Suites | Unverified in Excel | **12 / 12 passed** (`372/372` checks, `0.0000` max diff, `0` errors) | Microsoft Excel 16.0 COM `CalculateFullRebuild()` |
| Live Ollama EN 17-Section Plan | Weak test (`0` LLM could pass) | **5 / 5 real `qwen3:4b`** (`38.4s` live → `1.75s` cached, `22.0×`) | Strict live pytest + `llm_verification.csv` |
| Live Ollama KM 17-Section Plan | English CoT leak (`0/5` raw) | **5 / 5 real `qwen3:4b`** via structured JSON (`32.5s` live → `1.61s` cached, `20.2×`) | Strict live pytest + Khmer script guardrails |
| Sequential vs Parallel GPU (`c=1` vs `c=2`) | Unbenchmarked | `8,085.1 ms` vs `8,081.4 ms` (`0.05%` diff on GTX 1660 Ti 6 GB) | Live hardware benchmark (`performance_results.csv`) |
| 525-Profile Empty Recommendations | 375/525 dead-end empties | **0/525 unhandled** (`150` eligible, `265` insufficient budget + targets, `110` user assumptions; **0 hard-gate bypasses**) | `before_after_comparison.csv` |
| Business Plan Archetype Personalization | Generic fallback prose | **10 / 10 distinct domain workflows** + 4-part epistemic framing | `test_v71_domain_personalization_across_10_archetypes` |
| Explainable Plan Quality Score | Not available | **10 configurable criteria** (`94.7/100` on complete demo plan, `0` hardcoded) | `config/v71.json` + `/api/v7_1/projects/{id}/quality-score` |
| Responsive Browser Verification | 2 viewports (21 checks) | **5 viewports** (`1440×900` .. `360×800`), **40 / 40 passed**, `0` errors, `0` overflow | Chrome Playwright (`browser_results.json`) |
| Export Visual & Office Verification | Basic inspection | All 8 EN + 8 KM PDF pages visually inspected; Word 16.0 COM verified 6-page EN & KM DOCX; 2× DPI BMC & SWOT PNG | `pymupdf` visual inspection + Word 16.0 COM |

## 2. Scientific Integrity Boundaries Maintained

- **Profitability prediction remains DISABLED** (geographic holdout LOCO ROC-AUC `0.1535`).
- **Zero fabricated financial costs:** 12 templates remain explicitly labeled `SIMULATED`; 103 taxonomy categories remain `UNAVAILABLE` and route through user-provided financial assumptions.
- **Zero fabricated human evaluation scores:** Both `v7_human_evaluation_workbook.xlsx` and `v7_1_khmer_human_evaluation_form.xlsx` remain blank templates awaiting independent Cambodian entrepreneur/faculty review.
