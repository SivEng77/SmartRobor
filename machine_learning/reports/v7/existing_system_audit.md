# SmartRobor AI — Pre-V7 Existing System Audit

**Audit Date:** 2026-12-24  
**Baseline Version:** V6.6.0 (`http://127.0.0.1:8168/ui`)  
**Backup Location:** `backups/pre-v7/`  
**Target Version:** V7 — AI Business Plan Generator and Intelligent Business Planning System (Port `8169`)

---

## 1. Reusable V1–V6.6 Components Verified

| Component | Location | Reuse Strategy in V7 |
|---|---|---|
| Multi-Factor Scoring | `src/v6_6/scoring.py`, `config/v66.json` | Powers "Create Project from AI Recommendation" & suitability screening |
| Deterministic Financial Engine | `src/financial_engine.py`, `src/v6_6/finance.py` | Extended in `src/v7/financial/` for multi-product revenue, 12-month cash flow reconciliation, scenarios & stress tests |
| Geographic & Census Engine | `src/geographic_engine.py`, `datasets/processed/economic_census_clean.csv` | Powers 25-province context & radius analysis (500m–10km where GPS exists) |
| Bilingual Business Directory | `datasets/v4/directory.sqlite` (30,874 MoC + 18,134 OSM, 120,009 activities) | Powers Market, Competitor, and Supplier Discovery (MoC & OSM strictly separate) |
| Activity Classification | `src/v6_6/classification.py`, `datasets/processed/v6_6/activity_mapping_v66.csv` | Provides CSIC/ISIC sector context across 1,007 codes |
| Hybrid RAG Pipeline | `src/v6_6/rag.py`, `src/v5/knowledge.py`, `models/v5/e5` | Grounds business plan sections with thresholded citations |
| Local LLM (`qwen3:4b`) | `src/v6_6/llm.py` (`127.0.0.1:11434`) | Generates optional bilingual prose with strict numeric-integrity guard & honest deterministic fallback |
| Khmer NLU & Advisor | `src/v6_6/khmer_nlu.py`, `src/v6_6/advisor.py` | Reused for AI Plan Editor command parsing & Khmer numeral handling |
| Legacy Report Export | `src/v5/reports.py` | Inspires 17-section structure; replaced for V7 by structured JSON sections + Chrome/HarfBuzz Khmer PDF + DOCX + formula-driven XLSX + Canvas PNG |
| Auth & Session Isolation | `src/v6/memory.py`, `src/v6_5/survey.py` | Upgraded in V7 to server-signed HttpOnly session / bearer identity isolation (never trusting client-supplied user IDs) |
| Fintech Web Dashboard | `web/index66.html`, `web/css/v66.css`, `web/js/v66.js` | Upgraded to `web/index7.html`, `web/css/v7.css`, `web/js/v7.js` adding `BUSINESS PLANNING` section while preserving all V1–V6.6 views |

---

## 2. Investigation of Five Previously Observed Issues

1. **Live Ollama test deterministic fallback:** Verified `qwen3:4b` is online on `127.0.0.1:11434`, and `src/v6_6/llm.py` intentionally falls back to deterministic templates if Ollama is offline, times out, or violates numeric/artifact constraints. In V7, every generated plan section records `provider`, `model`, `generation_mode` (`llm` vs `deterministic_fallback`), and `fallback_reason` explicitly, and real Ollama tests are separated from deterministic/mocked tests.
2. **Synthetic evaluation test writing into processed datasets:** Confirmed `tests/test_v66.py::test_synthetic_500_profiles_zero_budget_or_reserve_violations` called `generate_synthetic_profiles()` writing directly into `datasets/processed/v6_6/synthetic_profiles_v66.jsonl`. **Fixed immediately** by adding an `out_path` parameter and passing pytest `tmp_path` so automated tests never touch research dataset directories.
3. **313 of 525 synthetic profiles returned no ranked recommendations:** Audited `reports/v6_6/before_after_comparison.csv` against `synthetic_profiles_v66.jsonl`:
   - `143` profiles had `$0` available capital (budget = `$0` or reserve = 100%)
   - `81` profiles requested `business_type == "ONLINE"` (all 12 built-in templates are physical-only)
   - `66` profiles had available capital `< $2,430` (below lowest own-premises physical template)
   - `20` profiles had available capital `< $3,230` with rented premises
   - `3` profiles excluded the only affordable categories
   - **Action in V7:** Hard eligibility rules remain strictly enforced (never bypassed), while users without eligible built-in templates are guided directly into **V7 User-Assumption Business Planning** (custom idea or any of the 115 taxonomy categories) where they enter their own startup & operating costs.
4. **Limited pre-built financial coverage (12 simulated / 103 missing):** All 115 categories + custom business ideas are now first-class citizens in the V7 Business Plan Wizard and Financial Engine via editable `USER_PROVIDED` assumption models.
5. **Low evidence coverage on minimal profiles:** V7 Step 8 Review and Project Dashboard explicitly display completed fields, missing fields, evidence coverage %, and unsupported-assumption flags before generation.
