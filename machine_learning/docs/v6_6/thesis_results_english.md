# SmartRobor AI V6.6 — Thesis Research Results (English)

**Title:** Recommendation Accuracy, Data Intelligence, and AI Quality Optimization for Cambodian Business Screening  
**Release:** SmartRobor AI V6.6 (24 December 2026)  
**Target Discipline:** Business Information Technology & Fintech (Cambodia)

---

## 1. Executive Summary

SmartRobor AI V6.6 resolves critical engineering, analytical, and data-coverage limitations discovered during V6.5 handover while maintaining strict scientific transparency. Across **375 automated tests (0 failed, 0 skipped, 0 warnings)**, **24 Chrome browser checks (1440px & 390px)**, **525 synthetic evaluation profiles**, and **10 newly executed research notebooks (`96`–`105`)**, V6.6 delivers measurable gains across six research axes without fabricating data or enabling unsupported profitability predictions.

## 2. Quantitative Before-vs-After Results

| Research Dimension | V6.5 Baseline | V6.6 Release | Evidence |
|---|---|---|---|
| Recommendation explanation vs card alignment | Truncated at 2 (`rows[:2]`) | **100% aligned** (Top 1/2/3/5/10, EN & KH) | `test_v66.py`, Notebook 96 |
| Battambang `$5k/$1k` Top-3 scores | 19.25 / 18.50 / 5.50 (surplus collapse) | **67.82 / 67.02 / 59.37** (multi-factor + 38% coverage + LOW conf.) | Notebook 97 |
| Weight perturbation stability (n=150 held-out) | N/A | **96.0%–98.0% Top-1 stability** | `reports/v6_6/weight_sensitivity.csv` |
| Reserve > budget validation (`$5,001 > $5,000`) | HTTP 200 empty list | **HTTP 422 bilingual validation error** | Notebook 99 |
| MoC activity record coverage (deterministic) | 15.74% (18,884 / 120,009) | **78.97% (94,776 / 120,009)** | `reports/v6_6/classification_coverage.csv` |
| MoC distinct code coverage (deterministic) | 7.15% (72 / 1,007) | **73.58% (741 / 1,007)** | Notebook 98 |
| Pending human review staging (never auto-promoted) | 0 | **265 codes (25,197 records)** | `src/v6_6/classification.py` |
| Financial simulation coverage | 12 simulated templates | **12 simulated + all 115 categories via user builder** | Notebook 100 |
| Local `qwen3:4b` Khmer canonical province accuracy | 9.0% (V6.5) | **80.0%** (100% English) | `reports/v6_6/llm_benchmark_v66.csv` |
| Local `qwen3:4b` tool selection accuracy | 35.0% KM / 54.0% EN | **50.0% KM / 90.0% EN** | Notebook 102 |
| ML artifact transparency | Mixed / undocumented | **1 live E5 / 19 research-only / 6 disabled** | `reports/v6_6/model_usage_matrix.csv` |
| Automated test suite | 352 passed, 1 skipped, 1 warning | **375 passed, 0 skipped, 0 warnings** | `reports/v6_6/suite.xml` |

## 3. Scientific Findings & Guardrails

1. **Geographic generalization failure re-confirmed:** Leakage-free 5-fold stratified CV achieved 0.8306 ROC-AUC with city features, dropping to **0.1535 pooled Leave-One-City-Out ROC-AUC** (and 0.5482 random / 0.2140 LOCO without city). Startup profitability prediction remains strictly disabled.
2. **Financial data separation:** The 1,448 ISBS 2024 monetary interviews document existing-firm operating cash flows across four cities with unverified cross-city scale differences and zero startup capital fields. They are strictly separated from the 12 simulated templates and user-defined assumptions.
3. **Directory integrity:** The 30,874 MoC registrations (no GPS) and 18,134 OSM mapped features remain separate layers with zero fabricated coordinates or fictional distances.
