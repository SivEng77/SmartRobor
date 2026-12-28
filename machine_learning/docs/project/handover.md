# SmartRobor AI — Agent Handover Guide (V6.5 → V6.6)

**Last updated:** 2026-12-24  
**Repository root:** `D:\AI-Research`  
**Previous development:** OpenAI Codex (V1 through V6.5)  
**Current upgrade target:** V6.6 — Recommendation Accuracy, Data Intelligence, and AI Quality Optimization  
**Scope guardrail:** Do NOT rebuild from scratch. Do NOT replace functioning V1–V6.5 components. Do NOT implement Laravel. Do NOT start V7.

---

## 1. Environment & Runtime Topology

- **OS:** Windows (PowerShell 5.1)
- **Python venv:** `D:\AI-Research\.venv\Scripts\python.exe` (Python 3.12.10)
- **Registered Jupyter kernel:** `smartrobor-ai-research`
- **Hardware verified:** Intel Core i7-10870H (8C/16T), 15.84 GB RAM, NVIDIA GeForce GTX 1660 Ti (6,144 MiB VRAM)
- **Local Ollama:** Running on `http://127.0.0.1:11434` with `qwen3:4b` (`Q4_K_M`, 2.50 GB on disk, ~3.18 GB resident). Do NOT download large models without user approval.
- **Active ports (do not kill unrelated services):**
  - `127.0.0.1:8000` — Existing V5.1 instance (leave untouched)
  - `127.0.0.1:8167` — Existing V6.5 instance (preserve untouched)
  - `127.0.0.1:8168` — Target port for V6.6 verification and live dashboard
  - `127.0.0.1:11434` — Local Ollama server

---

## 2. Version Architecture (V1 → V6.6)

| Version | Core Modules | API Prefix | Dashboard / UI | Notebooks | Key Purpose |
|---|---|---|---|---|---|
| **V1** | `src/recommendation_engine.py`, `models/*.pkl` | `/`, `/health`, `/categories`, `/provinces`, `/recommend` | Legacy | `01`–`13` | Initial baseline exploration & 5 legacy routes (do NOT rerun notebooks 01–13 in place) |
| **V2** | `src/financial_engine.py`, `src/geographic_engine.py`, `src/risk_engine.py`, `src/explanation_engine.py`, `src/recommendation_engine_v2.py` | `/api/v2/*` | `web/index.html`, `web/js/app.js` | `14`–`24` | Decimal USD/KHR finance, BallTree UTM geospatial, XAI, nested CV |
| **V3** | `src/recommendation_engine_v3.py`, `api/v3.py`, `api/locations.py` | `/api/v3/*` | Dataset & Location Intelligence | `25`–`36` | World Bank panel, Economic Census 2022, MoC + OSM integration |
| **V4** | `src/directory.py`, `src/recommendation_engine_v4.py`, `api/v4.py` | `/api/v4/*` | Directory & match review (`web/js/directory.js`) | `37`–`48` | Bilingual SQLite FTS5 directory (30,874 MoC + 18,134 OSM), 166 match candidates |
| **V5 / V5.1** | `src/v5/*`, `api/v5.py` | `/api/v5/*` | AI Assistant (`web/js/v5.js`) | `49`–`65` | Local Ollama + E5-small (`models/v5/e5`) + Qdrant + BM25 RAG + 17-section reports |
| **V6** | `src/v6/{engine,advisor,memory}.py`, `api/v6.py`, `config/v6.json` | `/api/v6/*` | Profile, Simulator, Risks (`web/js/v6.js`) | `66`–`80` | Typed user profiles, opt-in SQLite session memory, 12-month simulation |
| **V6.5** | `src/v6_5/{data,planning,survey,knowledge,bench}.py`, `api/v65.py`, `config/v65.json` | `/api/v6_5/*` | Data Management Lab (`web/index65.html`, `web/js/v65.js`) | `81`–`95` | 73-file dataset audit, ISBS 1,448 monetary interviews, 115-category taxonomy, seasonal sim, Qwen3 benchmark |
| **V6.6** | `src/v6_6/*`, `api/v66.py`, `config/v66.json` | `/api/v6_6/*` | Redesigned Fintech UI (`web/index66.html`, `web/js/v66.js`, `web/css/v66.css`) | `96`–`105` | Multi-factor scoring, count bug fix, strict 422 financial validation, hierarchical MoC classification, Khmer NLU/LLM/RAG upgrades, System Status diagnostics |

---

## 3. Target Production Architecture

```
Flutter Mobile Application -> Spring Boot Backend -> FastAPI AI Microservice (this repo)
                                       |
                              PostgreSQL / PostGIS
```

- All `/api/v6_6/*` routes expose strict Pydantic v2 JSON contracts, standard HTTP 422 validation errors, OpenAPI schemas, and zero Laravel coupling.
- Local SQLite (`datasets/v4/directory.sqlite`, `.workbook/v65/private.sqlite`) remains the local research persistence layer behind clean interfaces.

---

## 4. Non-Negotiable Scientific & Engineering Invariants

1. **Profitability prediction remains DISABLED** — Random-split AUC (~0.84–0.92) collapses on geographic holdouts (pooled LOCO AUC 0.246 with city, 0.200 without). Never enable startup profit prediction.
2. **Deterministic finance only** — All monetary math uses `Decimal`. LLMs never compute or alter numbers.
3. **Separate registered (MoC) vs mapped (OSM) records** — Never fabricate GPS coordinates for the 30,874 MoC records or compute distances from registration addresses. Never sum MoC + OSM into a single competitor count.
4. **Honest provenance & evidence tags** — Distinguish `OBSERVED`, `VERIFIED`, `USER_PROVIDED`, `DERIVED`, `SIMULATED`, `UNVERIFIED`, and `UNAVAILABLE`. Currently 12 startup templates are `SIMULATED` and 103 taxonomy categories have `UNAVAILABLE` startup templates.
5. **No fake LLM attribution** — Every chat/assistant response must report actual `provider`, `model`, and `generation_mode` (`llm` vs `deterministic_fallback`).
6. **Backward compatibility** — All V1–V6.5 endpoints, datasets, notebooks (`01`–`95`), and tests remain intact. Pre-V6.6 snapshot is stored in `backups/pre-v6_6/`.

---

## 5. Key Verified Bugs & Fixes in V6.6

1. **Recommendation count bug (`src/v6/advisor.py:364`)** — Hardcoded `for r in rows[:2]` caused chat prose to describe only 2 businesses even when 3+ cards were returned, and `Choice.top_n` excluded `1` and `2`. Fixed across `src/v6/advisor.py`, `src/v6_5/planning.py`, and `src/v6_6/`.
2. **Budget-surplus-dominated scoring (`src/v6/engine.py:398–423`)** — Four of eight weight keys (`market`, `time`, `location`, `competition`) were never populated (remained `None`), causing `suitability_score` to collapse to `100 * spare / available` (e.g., 19.25 / 18.50 / 5.50 for Battambang $5,000/$1,000). Replaced in V6.6 with a transparent multi-factor engine separating hard eligibility, suitability, evidence coverage, data confidence, and risk.
3. **Reserve > budget silent HTTP 200 (`src/v6/engine.py:376`)** — Returned HTTP 200 with `recommendations: []` instead of HTTP 422 validation error. Fixed in V6.6 financial validation layer.
4. **101,125 unclassified MoC activity rows** — V6.5 only mapped 10 three-digit prefixes (72 of 1,007 codes). V6.6 introduces a hierarchical ISIC/CSIC + normalized Khmer/English rule + semantic-candidate pipeline with researcher review workflow.
5. **Baseline test warning (`tests/test_collection.py:13`)** — `pd.read_excel(...)` emitted `Pandas4Warning`; `test_v5_live.py` was skipped when `V5_LIVE` was unset.

---

## 6. Handover Status & Continuation Log

- **V7.0.0 Complete & Verified (2026-12-24):**
  - Backup: `backups/pre-v7/` (and `backups/pre-v6_6/`)
  - Pytest (`V5_LIVE=1`, `V7_LIVE_OLLAMA=1`): **390 passed, 0 failed, 0 skipped, 0 warnings**
  - Chrome Playwright V7 (1440px & 390px): **21 / 21 passed, 0 errors, 0 horizontal overflow**
  - Research Notebooks: `106`–`120` executed cleanly with `smartrobor-ai-research` kernel (120 total notebooks preserved & executed) + 15 300-DPI figures (`reports/v7/figure_106.png`–`figure_120.png`)
  - V7 API: 37 endpoints under `/api/v7/*`, exported to `docs/v7/openapi.json` and `docs/SmartRobor.postman_collection.json`
  - Demonstration Exports (`outputs/smartrobor-v7/`): EN & KM A4 PDF (HarfBuzz Khmer shaping visually verified), EN & KM DOCX, 13-sheet 240-formula XLSX, 2800×1440 BMC PNG
  - Blank Human Evaluation Workbooks: `reports/v7/v7_human_evaluation_workbook.xlsx` & `v7_human_evaluation_form.html`
  - Live Ports Preserved: `8169` (V7), `8168` (V6.6), `8167` (V6.5), `8000` (V5.1), `11434` (Ollama `qwen3:4b`)
- **V7.1.0 Complete & Verified (2026-12-24):**
  - Backup: `backups/pre-v7_1/` (preserving `backups/pre-v7/` and `backups/pre-v6_6/`)
  - Pytest (`V5_LIVE=1`, `V7_LIVE_OLLAMA=1`): **401 passed, 0 failed, 0 skipped, 0 warnings** (`reports/v7_1/test_results.json`)
  - Real Microsoft Excel 16.0 COM Recalculation: **12 / 12 suites passed (372 / 372 checks, `0.0000` max diff, 0 formula errors)** across **658 live formulas** (`Stress Testing = 234`, `Scenario Comparison = 78`)
  - Live Ollama `qwen3:4b`: **5/5 EN (`38.4s → 1.75s` cached, `22.0×`)** and **5/5 KM (`32.5s → 1.61s` cached, `20.2×`, Structured JSON Schema eliminating English CoT leak)**
  - Chrome Playwright V7.1 (5 viewports: `1440×900`, `1366×768`, `768×1024`, `390×844`, `360×800`): **40 / 40 passed, 0 console/page/API errors, 0 overflow**
  - Research Notebooks: **`121`–`130`** executed cleanly via `smartrobor-ai-research` kernel (**130 total notebooks**) + 10 300-DPI figures (`reports/v7_1/figure_121.png`–`figure_130.png`)
  - V7.1 API: `/api/v7_1/*` mounted in `api/main.py` (`api/v71.py`) with async 7-stage background jobs, cancellation, quality score, recommendation alternatives, Khmer glossary, SWOT PNG, telemetry; OpenAPI at `docs/v7_1/openapi.json`; Postman updated (`17` folders)
  - Demonstration Exports (`outputs/smartrobor-v7_1/`): EN & KM A4 PDF (all 8+8 pages visually inspected via `pymupdf`), EN & KM DOCX (verified via Microsoft Word 16.0 COM), 13-sheet 658-formula XLSX, 2× DPI BMC PNG & SWOT PNG
  - Blank Human Evaluation Forms: `reports/v7/v7_human_evaluation_workbook.xlsx` & `reports/v7_1/v7_1_khmer_human_evaluation_form.xlsx` (zero fabricated ratings)
  - Live Ports Preserved: **`8170` (V7.1)**, `8169` (V7.0), `8168` (V6.6), `8167` (V6.5), `8000` (V5.1), `11434` (Ollama `qwen3:4b`)
- **V7.2.0 Complete & Verified (2026-12-24):**
  - Backup: `backups/pre-v7_2/`
  - Confirmed Bugs Fixed: **15 / 15** (`BUG-01`..`BUG-15`, including live-caught `expand_exclusions` substring bug `"food" in "fast_food"`) — documented honestly with remaining edge gaps in `reports/v7_2/remaining_bugs.md`
  - 10-Turn Khmer Conversation Benchmark: **3/10 (30%) → 10/10 (100%)** with strict cross-session & tenant/version cache isolation
  - Dataset & ML Audit: All **84 dataset files** (`reports/v7_2/dataset_usage_matrix.csv`) & **26 ML artifacts** (`reports/v7_2/model_usage_matrix.csv`) audited; 6-model LOCO diagnosis confirms profitability prediction stays **DISABLED**; MoC Activity Classification (5-Fold GroupKFold) achieved **RandomForest `92.20%` Acc / `0.9189` Weighted-F1**
  - Pytest (`V5_LIVE=1`, `V7_LIVE_OLLAMA=1`): **410 passed, 0 failed, 0 skipped, 0 warnings** (`reports/v7_2/test_results.json`), including **1,000 synthetic profiles** across all 25 provinces (`0` violations)
  - Chrome Playwright E2E (`1440×900` & `390×844`): **11/11 routes & 8/8 workflows passed, 0 console/page/5xx errors, 0 overflow**
  - Research Notebooks: **`131`–`140`** executed cleanly via `smartrobor-ai-research` kernel (**140 total notebooks preserved**) + 10 300-DPI figures (`reports/v7_2/figure_131.png`–`figure_140.png`)
  - Live Ports Preserved: **`8171` (V7.2)**, `8170` (V7.1), `8169` (V7.0), `8168` (V6.6), `8167` (V6.5), `8000` (V5.1), `11434` (Ollama `qwen3:4b`)
- **V7.3.0 Complete & Verified (2026-12-25):**
  - Backup: `backups/pre-v7_3/`
  - Confirmed Bugs Fixed: **V7.2 BUG-16..BUG-22** (HTTP `sr6` cookie propagation, cross-event-loop `asyncio.Lock` deadlock, SQLite WAL concurrency, `encoder()` thread lock, `v66_profile_extras`, `new_conversation`/`forget_finances` cleanup, MoC category filter, Pydantic error formatting) + **9 V7.3 bugs (`V73-BUG-01..09`)**
  - Local Ollama `qwen3:4b`: Running live on `127.0.0.1:11434` via `.workbook/v5/local/ollama.exe` (`models/v5/ollama`, `3,006/6,144 MiB` GTX 1660 Ti VRAM); Structured JSON Schema verified EN (`1.22s`) & KM (`3.99s`) with zero CoT leak
  - Pytest (`V5_LIVE=1`, `V7_LIVE_OLLAMA=1`): **444 passed, 0 failed, 0 skipped, 0 warnings** (`reports/v7_3/test_results.json`), including **2,000 synthetic profiles** across all 25 provinces (`0` violations) and **520 synthetic bilingual NLU utterances** (`Intent 100%`, `Entity 100%`, `Slot F1 100%`)
  - Concurrency & Performance (`127.0.0.1:8172`): MoC search Warm P95 `519.13 ms → 8.22 ms` (`63.2×` via `.workbook/v7_3/moc_fts.sqlite`); 1/2/5/10/20/50 concurrent HTTP users passed with **`0` errors & `0` session leaks** (`21.59 req/s` at 50 users)
  - Real Chrome Playwright E2E (`127.0.0.1:8172`): Fresh contexts + desktop (`1440×900`) & mobile (`390×844`) **100% passed, `0` console/page/5xx errors, `0` overflow**
  - Research Notebooks: **`141`–`155`** executed cleanly via `smartrobor-ai-research` kernel (**155 total notebooks preserved**) + 15 300-DPI figures (`reports/v7_3/figure_141.png`–`figure_155.png`)
  - Live Ports Active: **`8172` (V7.3)**, **`8171` (V7.2 untouched)**, **`11434` (Ollama `qwen3:4b`)**
  - **Next future step (V8 — NOT started):** Spring Boot + PostgreSQL production gateway migration, Flutter mobile app integration, consented field cost collection, and independent human evaluation scoring. Do NOT start V8 without explicit user instruction.
