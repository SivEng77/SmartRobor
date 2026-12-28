# SmartRobor AI V7.2 — Final Implementation & Verification Report

**Completion Date:** 2026-12-24  
**Version:** `7.2.0` (`engine: 7.2`)  
**Live Service URL:** `http://127.0.0.1:8171/ui` (`http://127.0.0.1:8171/docs`)  
**Preserved Previous Services:** V7.1 (`8170`), V7.0 (`8169`), V6.6 (`8168`), V6.5 (`8167`), V5.1 (`8000`), Ollama (`11434`)  
**Pre-Upgrade Backup:** `backups/pre-v7_2/`  
**V8 Status:** **NOT STARTED** (No Spring Boot, Flutter, or PostgreSQL integration performed).

---

## 1. Summary of 15 Confirmed Bugs Discovered & Fixed

Every confirmed bug was reproduced first, documented in `reports/v7_2/confirmed_bugs.md`, fixed at its root cause (`reports/v7_2/bugs_fixed.md`), and verified with automated regression tests in `tests/test_v72.py`:
- **BUG-01 (Critical):** Missing currency on budget silently returned 0 recs under `"combined_filter_constraints"` → explicit `CURRENCY_CLARIFICATION_REQUIRED` & bilingual USD/KHR prompt.
- **BUG-02 (Critical):** Khmer emergency reserve (`"ទុកលុយ ១០០០ ដុល្លារសម្រាប់បន្ទាន់"`) overwrote `investment_budget` → cleanly updates `emergency_reserve`.
- **BUG-03 (High):** Khmer count (`"សូមណែនាំតែ ៣ មុខបានហើយ"`) returned `None` → cleanly extracts `requested_count=3` (Top 1/2/3/5/10).
- **BUG-04 (Critical):** Negated skill (`"ខ្ញុំអត់ចេះធ្វើម្ហូបទេ"`) inverted into positive `skills=['cooking']` → populates `lacked_skills=['cooking']` and excludes `restaurant`/`fast_food`.
- **BUG-05 (Critical):** Monthly income goal (`"ចង់បានចំណូល ៥០០ ដុល្លារក្នុងមួយខែ"`) overwrote `investment_budget` → sets `expected_monthly_income=500`.
- **BUG-06 (High):** Ordinal compare (`"ប្រៀបធៀបមុខរបរទី១ និងទី៣"`) lost `[1, 3]` → compares actual ranked #1 and #3.
- **BUG-07 (Critical):** Khmer scale word (`"២ លានរៀល"`) dropped numeric value → parses `2,000,000 KHR`.
- **BUG-08 (High):** Business plan request (`"ជួយធ្វើផែនការអាជីវកម្មឱ្យខ្ញុំមួយ"`) misclassified as `recommend` → routes to `create_business_plan` with structured handoff.
- **BUG-09 (High):** RAG prompt-injection & `<think>` leakage → added `sanitize_retrieved_text()` & unconditional `<think>` stripping.
- **BUG-10 (Medium):** Missing `car_repair` business plan archetype → added dedicated `car_repair` workflow, OBD-II QC & validation questions.
- **BUG-11 (Medium):** Missing optional equipment depreciation & loan interest rate → added `depreciation_years` (non-cash) & `annual_interest_rate_pct` (cash) separating accounting `net_profit` from cash flow.
- **BUG-12 (Medium):** Section cache key lacked tenant/version scope → scoped strictly by `owner_id`, `project_id`, and `project_version`.
- **BUG-13 (Medium):** Empty follow-up turns overwrote `state["last"]` → preserved `state["last_nonempty"]` with clean invalidation on location/currency switch.
- **BUG-14 (High):** Diagnosed exact root cause of ISBS LOCO collapse across 6 algorithms (`LogisticRegression`, `DecisionTree`, `RandomForest`, `XGBoost`, `LightGBM`, `CatBoost`): severe city base-rate shift (`City 3 = 8.8%` vs `City 4 = 95.5%`), `278` exact duplicates (`18.35%`), and post-launch features → profitability prediction remains **DISABLED**.
- **BUG-15 (High — Caught Live During Regression Testing):** `expand_exclusions()` substring match `"food" in "fast_food"` accidentally wiped out `cafe` and `bar` whenever `fast_food` was excluded → fixed by exact-catalog short-circuit before sector expansion.

---

## 2. Empirical Verification Highlights

- **Dataset Intelligence (`reports/v7_2/dataset_usage_matrix.csv`):** All **84 files** under `datasets/` audited; added GPS-free MoC discovery endpoint `GET /api/v7_2/moc/discover` (`has_gps=False`, zero invented coordinates).
- **ML Evaluation (`reports/v7_2/ml_evaluation.md`):** All 26 serialized artifacts audited; 6-model deduplicated ISBS LOCO pooled AUC `0.3072–0.4411` confirms profitability prediction stays **DISABLED**; valid MoC Activity Sector Classification (5-Fold GroupKFold by `activity_code`, zero leakage) achieved **RandomForest `92.20%` Acc / `0.9189` Weighted-F1** and **LightGBM `91.08%` Acc / `0.9092` Weighted-F1**.
- **10-Turn Khmer Conversation:** Improved from **3/10 (30%)** in V7.1 → **10/10 (100%)** in V7.2 with zero cross-session bleed.
- **1,000-Profile Synthetic Invariant Audit:** **0 / 1,000** budget, reserve, count, or duplicate violations across all 25 Cambodian jurisdictions.
- **Measured Latency (`reports/v7_2/performance_results.csv`):** `/api/v7_2/recommend` P50 `9.33 ms` (P95 `10.47 ms`), Hybrid RAG warm P50 `5.13 ms` (P95 `26.57 ms`), Ollama `qwen3:4b` warm P50 `4,090.27 ms` (`2,815 MiB` VRAM), tenant-scoped section cache hit P50 `0.02 ms`.
- **Browser Testing (`reports/v7_2/browser_results.json`):** Desktop (`1440×900`) & Mobile (`390×844`) passed **11/11 routes** & **8/8 workflows** (`save_reload`, `pdf`, `docx`, `xlsx`, `chat_km`, `cur_clar`, `err_422`, `lang_switch`), **0 console/page errors, 0 API 5xx, 0 horizontal overflow**.
- **Research Notebooks:** Notebooks **`131`–`140`** executed cleanly via `smartrobor-ai-research` kernel (**140 total notebooks preserved**) + 10 300-DPI figures (`figure_131.png`–`figure_140.png`).

---

## 3. Honesty Statement

Automated tests and 1,000-profile synthetic sweeps do **not** guarantee the system is bug-free. Known edge gaps and remaining limitations are documented transparently in `reports/v7_2/remaining_bugs.md` and `reports/v7_2/remaining_limitations.md`.
