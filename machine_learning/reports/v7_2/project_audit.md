# SmartRobor AI V7.2 — Complete Project Audit (V1 – V7.1)

**Audit Date:** 2026-12-24  
**Scope:** Full inspection of V1–V7.1 codebase (`src/`, `api/`, `web/`, `config/`, `tests/`), all 130 notebooks, all 84 files under `datasets/`, all 26 serialized ML artifacts under `models/`, Ollama `qwen3:4b`, Hybrid RAG, and live services.  
**Pre-Upgrade Backup:** `backups/pre-v7_2/`  
**Live Services Preserved Untouched:** V5.1 (`8000`), V6.5 (`8167`), V6.6 (`8168`), V7.0 (`8169`), V7.1 (`8170`), Ollama (`11434`). Target V7.2 port `8171` verified free.

---

## 1. Audited Inventory

- **Source & API Layers:** V1 (`/recommend`), V2 (`/api/v2/*`), V3 (`/api/v3/*`), V4 (`/api/v4/*`), V5 (`/api/v5/*`), V6 (`/api/v6/*`), V6.5 (`/api/v6_5/*`), V6.6 (`/api/v6_6/*`), V7 (`/api/v7/*`), V7.1 (`/api/v7_1/*`).
- **Datasets (`datasets/`):** **84 files** total (35 CSV, 6 SQLite, 9 Stata `.dta`, 17 PDF, 5 JSON, 3 XLSX, 3 TXT, 2 GZ, 1 PBF, 1 NPY, 1 JSONL, 1 misc). Key live databases: `datasets/v4/directory.sqlite` (49,008 businesses: 30,874 MoC + 18,134 OSM; 120,009 activities; 166 match candidates), `datasets/raw/economic_census_2022.sqlite` (25 provinces), `datasets/v5/index-v1/qdrant/` (211 knowledge chunks).
- **ML Artifacts (`models/`):** **26 artifacts** total — **1 active in live requests** (`models/v5/e5/model.safetensors`, `intfloat/multilingual-e5-small`), **6 disabled legacy V1 classifiers**, **19 research-only V4 models** (profitability classifiers, growth models, UTM grid clustering, TF-IDF activity retrieval).
- **Notebooks:** `01`–`130` (130 notebooks preserved intact).
- **Baseline Tests:** `401 passed, 0 failed, 0 skipped, 0 warnings` prior to V7.2 bug-hunting probes.

---

## 2. Executive Summary of Audit Findings

Despite 401 passing V7.1 tests, active adversarial probing uncovered **14 genuine, reproducible bugs and reliability gaps**:
- **7 Critical/High Khmer NLU & multi-turn conversation bugs** (reserve overwriting budget, target monthly income overwriting budget, negative skill `"អត់ចេះធ្វើម្ហូបទេ"` inverted into positive `skills=["cooking"]`, Khmer scale word `"២ លានរៀល"` dropping `2,000,000`, `"៣ មុខ"` count ignored, ordinal compare `"ទី១ និងទី៣"` losing indices `[1, 3]`, and business-plan request misclassified as `recommend`).
- **1 Critical silent-zero currency bug** (`ProfileV66` omitting `currency` silently returned `0` recommendations under `"combined_filter_constraints"` instead of requesting currency clarification).
- **1 High RAG/LLM prompt-injection gap** (no sanitization of embedded adversarial instructions inside retrieved chunks).
- **1 High ML geographic validation root cause diagnosed** (`datasets/v2/analytic.csv` has extreme per-city label-rate shift — City 3 = `8.76%` vs City 4 = `95.45%` — plus `278` exact duplicate rows (`18.35%`) and retrospective post-launch features).
- **4 Medium engineering/coverage gaps** (missing `car_repair` business plan archetype, missing optional loan interest & depreciation accounting fields, missing tenant `owner_id`/`project_version` isolation in section cache key, and incomplete MoC GPS-free discovery helper).

Every confirmed issue is cataloged with exact reproduction steps in `reports/v7_2/confirmed_bugs.md`.
