# SmartRobor AI — V7.1 Pre-Upgrade Existing System Audit

**Audit Date:** 2026-12-24  
**Baseline Version:** V7.0.0 (`127.0.0.1:8169`)  
**Target Version:** V7.1.0 (`127.0.0.1:8170`)  
**Backup Location:** `backups/pre-v7_1/`

---

## 1. Runtime & Environment Verification

- **Python Environment:** `D:\AI-Research\.venv\Scripts\python.exe` (Python 3.12.10)
- **Hardware:** Intel Core i7-10870H (8C/16T), 15.84 GB RAM (5.29 GB free at audit), NVIDIA GeForce GTX 1660 Ti (6,144 MiB VRAM)
- **Local LLM Engine:** Ollama listening on `127.0.0.1:11434` with `qwen3:4b` (`Q4_K_M`, 2.50 GB disk; 0 MiB VRAM when idle because default keep-alive unloaded it).
- **Office Calculation & Document Engines Installed (No Software Installed):**
  - Microsoft Excel COM: **AVAILABLE (Version 16.0)** — enables genuine Excel formula recalculation testing.
  - Microsoft Word COM: **AVAILABLE (Version 16.0)** — enables genuine DOCX rendering verification.
  - LibreOffice: **NOT AVAILABLE** (not needed since native Microsoft Office 16.0 is available).
- **Active Ports Preserved Untouched:** `8000` (V5.1), `8167` (V6.5), `8168` (V6.6), `8169` (V7.0.0), `11434` (Ollama). Port `8170` verified free for V7.1.

---

## 2. Baseline Automated Test Suite

- **Command:** `V5_LIVE=0 V7_LIVE_OLLAMA=0 pytest -q`
- **Result:** **389 passed, 1 skipped** (`tests/test_v7.py::test_real_ollama_live_business_plan_generation`, opt-in live test), **0 failed, 0 warnings** in **76.42s**.

---

## 3. Independent Verification of All 7 Reported V7 Issues

| # | Reported Issue | Independently Verified Result | V7.1 Resolution Plan |
|---|---|---|---|
| 1 | Excel Stress Testing contains zero formulas | **CONFIRMED:** `outputs/smartrobor-v7/coffee_shop_financial_projection.xlsx` → `Stress Testing` had **0 formulas** (all static Python floats). | Phase 2–3: Replace with 100% live Excel formulas + monthly M0..M12 cash schedule across all 9 stress scenarios; verify via Excel 16.0 COM. |
| 2 | Excel Scenario Comparison contains only 5 formulas | **CONFIRMED:** `Scenario Comparison` had **5 formulas** (Base row only; Conservative and Optimistic were static Python floats). Total baseline formulas = 240. | Phase 2–3: Make Conservative, Base, and Optimistic 100% formula-driven including ROI, Payback, Runway, and Peak Shortage; verify via Excel 16.0 COM. |
| 3 | Live Ollama test can pass with zero LLM sections | **CONFIRMED:** `tests/test_v7.py:409` asserted `attr["llm_sections"] + attr["deterministic_sections"] == 17`, which passes even when `llm_sections == 0`. | Phase 5: Require `llm_sections >= 1`, `provider == "ollama"`, `model == "qwen3:4b"`, valid content, and zero invented currency numbers on live runs; split 10 distinct offline/live test cases. |
| 4 | Slow live Ollama generation (~124s with overhead) | **CONFIRMED:** V7 called Ollama sequentially without `keep_alive`, compact prompts, section caching, or background job progress reporting. | Phase 6: Add `keep_alive: "15m"`, compact prompt templates, evidence deduplication, SHA-256 section caching, async background jobs with real event-driven progress stages & cancellation, and benchmark sequential vs parallel on GTX 1660 Ti. |
| 5 | 103 of 115 categories lack startup cost templates | **CONFIRMED:** 12 categories have `SIMULATED` templates; 103 have `UNAVAILABLE` templates; 0 have independently verified templates. | Phase 8 & 10: Keep honest provenance labels (`USER_PROVIDED`, `SIMULATED`, `UNAVAILABLE`), never invent costs, expand interactive user-assumption guidance and domain personalization across 10 business types. |
| 6 | 313 of 525 synthetic profiles returned empty recommendations | **CONFIRMED:** Breakdown from `reports/v6_6/before_after_comparison.csv`: 143 zero available capital, 81 `ONLINE` business type, 66 `< $2,430` available, 20 `< $3,230` rent, 3 user exclusions. | Phase 10: Classify every empty-result reason cleanly and return structured alternatives tagged `FINANCIALLY_ELIGIBLE`, `DISCOVERY_ONLY`, `USER_ASSUMPTIONS_REQUIRED`, `INSUFFICIENT_BUDGET`, `INSUFFICIENT_EVIDENCE` without bypassing hard budget/reserve gates. |
| 7 | Khmer export rendering needs independent verification | **CONFIRMED:** V7 PDFs used embedded Noto Sans Khmer via Chromium HarfBuzz, but need full page-by-page image rendering + visual inspection and Word COM verification. | Phase 9: Upgrade PDF/DOCX layout + add SWOT PNG export, render every PDF page to PNG and inspect visually, plus render DOCX via Microsoft Word 16.0 COM. |

---

## 4. Feature Operational Status Matrix (Baseline V7)

| Component | Baseline Status | Notes |
|---|---|---|
| V1–V6.6 APIs & Datasets | **Operational** | Preserved untouched; profitability prediction remains **Disabled**. |
| V7 Project CRUD & Isolation | **Operational** | HMAC-signed `X-V7-Token` + SQLite (`V7_PROJECTS_DB`). |
| V7 Deterministic Financial Engine | **Operational** | Exact Decimal arithmetic; adding `rent_plus_10pct` for full 9-case stress parity. |
| V7 Excel Export (`xlsx_export.py`) | **Degraded (Partially Static)** | Stress Testing = 0 formulas; Scenario Comparison = 5 formulas. |
| V7 Live Ollama Integration | **Degraded (Slow + Weak Assertion)** | Needs strict live assertions, caching, keep-alive, and background jobs. |
| Startup Profitability Prediction | **Disabled** | Intentionally disabled (LOCO ROC-AUC 0.1535). Never enabled. |
| Verified Field Startup Cost Templates | **Unavailable (0/115)** | 12 simulated templates only; 103 require user assumptions. |
