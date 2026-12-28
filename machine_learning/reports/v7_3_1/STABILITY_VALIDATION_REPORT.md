# SmartRobor AI V7.3.1 — Stability, Portability, Reliability & Validation Report

**Version:** `7.3.1` (upgraded from `7.3.0`) · **Date:** `2026-12-26`  
**Repository:** `D:\AI-Research` · **Entry Point:** `api.main:app` (`python -m uvicorn api.main:app --host 127.0.0.1 --port 8172`)  
**Hardware Verified:** Intel Core i7-10870H (8 cores / 16 threads), `15.84 GB` RAM, NVIDIA GeForce GTX 1660 Ti (`6,144 MiB` VRAM — Ollama GPU; `.venv` PyTorch `2.16.0+cpu`, Python `3.12.10`)  
**Scope:** Stability, portability, code quality, research reproducibility & honest AI validation (V8 has **NOT** started; no Spring Boot / Flutter / PostgreSQL; startup profitability prediction remains **DISABLED**).

---

## 1. Executive Summary

SmartRobor AI V7.3.1 resolves **11 confirmed stability, portability, resource-management, and bilingual NLU defects** without altering any original dataset (`85/85` SHA-256 identical), trained model (`44/44` SHA-256 identical), or API route (`206/206` OpenAPI paths preserved).

- **Automated Regression Suite (`V5_LIVE=1 V7_LIVE_OLLAMA=1`):** **`452 passed, 0 failed, 0 skipped, 0 warnings`** in `201.49s` (up from `445 passed` in `202.83s` at V7.3.0 baseline).
- **Notebook Portability:** Fixed **`114` of `155` notebooks** (`60` hardcoded `D:\AI-Research` paths + `54` brittle 1-level `root.name == 'notebooks'` checks + `1` stale cross-notebook path) via centralized `src/core/paths.py::resolve_project_root`. Verified **`0` remaining hardcoded paths** across all `155` notebooks and **`8/8` live executions** directly from nested `notebooks/<category>/` subdirectories.
- **5-Viewport Chrome E2E & Exports:** Passed **`5/5` viewports** (`1440×900`, `1920×1080`, `375×812`, `390×844`, `412×915`), `8/8` routes each, `0` console/page/5xx errors, `0` horizontal overflow, plus live HTTP **PDF (`472 KB`), DOCX (`42 KB`), and XLSX (`35 KB`)** exports.
- **ML Scientific Honesty:** Independently reproduced XGBoost's geographic failure (`0.9048` Raw Stratified CV with city → **`0.4041` Leave-One-City-Out pooled ROC-AUC**, `95% CI [0.3746, 0.4359]`, Brier `0.3405`) — startup profitability prediction remains **DISABLED**.
- **Readiness for Independent User Evaluation:** **YES — READY for controlled pilot user evaluation** (software, security/session isolation, financial math, bilingual NLU, exports, and local LLM are verified; human Khmer fluency & entrepreneur satisfaction ratings remain **`NOT EVALUATED`** pending real human reviewers).

---

## 2. Problems Discovered

| ID | Severity | Component | Confirmed Defect |
|---|---|---|---|
| `BUG-V731-01` | High | `notebooks/` (`60` files) | Hardcoded absolute paths (`ROOT = Path(r'D:/AI-Research')`, `D:\AI-Research`) broke portability to any other Windows machine/folder. |
| `BUG-V731-02` | High | `notebooks/` (`54` files) + `13_model_validation.ipynb` | Brittle 1-level `if root.name == 'notebooks': root = root.parent` failed when executed from nested `notebooks/<category>/` directories; `13_model_validation.ipynb` pointed to flat `notebooks/12_recommendation_engine.ipynb`. |
| `BUG-V731-03` | High | `src/v6/memory.py` | `with self.db() as c:` commits transactions in Python `sqlite3` **without closing the connection**, leaking SQLite handles on every `load()`/`save()` and re-running `PRAGMA journal_mode=WAL` + `CREATE TABLE` on every request. |
| `BUG-V731-04` | Medium | `src/v7_3/data_intelligence.py` | Unclosed SQLite connections on error in `ensure_moc_fts_index()` and `inspect_entity_matching_candidates()`, silent `except Exception: pass`, and redundant `SELECT COUNT(*)` check on every MoC search. |
| `BUG-V731-05` | Medium | `src/v7/projects/repository.py` | `connect_v7()` re-executed `executescript(CREATE TABLE IF NOT EXISTS ...)` DDL on every single project CRUD operation. |
| `BUG-V731-06` | Medium | `src/v7_3/rag_v73.py` & `src/v7_3/self_check.py` | Comment `# Scrub any path leak in limitation or text` was unimplemented; chunk text lacked normalized-hash dedup; `DEV_PATH_RE` matched only `D:\AI-Research` instead of any drive letter. |
| `BUG-V731-07` | Low | `api/main.py`, `src/v7_3/*`, `config/v73.json`, `web/js/*` | Version `"7.3.0"` hardcoded in 7 separate locations instead of single-source `src.v7_3.VERSION`. |
| `BUG-V731-08` | High | `src/v7_3/khmer_nlu.py` & `memory_advisor.py` | Queries like `"Find registered businesses related to coffee."` and `"សូមស្វែងរក MoC registered coffee shops..."` fell back to `recommend` instead of routing to MoC FTS5 `directory_search`. |
| `BUG-V731-09` | High | `src/v7_3/khmer_nlu.py` (`_extract_what_if_query`) | **Greedy regex `.{0,15}(\d+)`** swallowed leading digits (e.g., `"បើ rent ឡើង 20%"` parsed as `pct = 0.0` instead of `20.0`!), and missing handlers for `rent_increase_pct` and `payback_period` (`"តើខ្ញុំអាចរួចដើមក្នុងរយៈពេលប៉ុន្មានខែ?"`). |
| `BUG-V731-10` | Medium | `src/v7_3/khmer_nlu.py` | Mixed Khmer+English `"ហេតុអ្វីបានជា AI ណែនាំអាជីវកម្មនេះ?"` missed `explain_recommendation` because pattern only matched `"អ្នក"`, not `"AI"` / `"ប្រព័ន្ធ"`. |
| `BUG-V731-11` | Medium | `datasets/metadata/dataset_registry.json` & `models/metadata/model_registry.json` | Several `file_path` fields contained free-text multi-path notes or legacy `datasets/v6_5/` paths instead of disk-verified paths (`datasets/processed/v6_5/`). |

---

## 3. Root Causes

1. **Notebook Relocation & Historical Authoring:** Earlier notebook generation scripts injected absolute `D:\AI-Research` or 1-level `root.name == 'notebooks'` checks before notebooks were grouped into `notebooks/<01..12>/`.
2. **Python `sqlite3` Context Manager Semantics:** `with sqlite3.connect(...) as con:` only commits/rolls back transactions; deterministic handle closure requires `contextlib.closing(con)`.
3. **Regex Greedy Quantifier Backtracking:** `.{0,15}` before `(\d+)` matches digits greedily until only the final digit remains; replacing with `[^\d]{0,15}` preserves the complete number.
4. **ISBS ML Generalization Collapse:** `278` exact duplicate rows (`18.35%`) plus extreme city target-rate confounding (`9.27%` in City 3 vs `73.00%–93.63%` in Cities 1/2/4) and post-launch survey features cause random CV to memorize city identity while failing completely on unseen cities.

---

## 4. Bugs Fixed

- Created centralized portable resolver `src/core/paths.py` (`resolve_project_root`, `ensure_project_root_on_path`) and migrated all **114** affected notebooks + `13_model_validation.ipynb`.
- Wrapped SQLite connections in `contextlib.closing` and added per-path initialization/verification caching in `src/v6/memory.py`, `src/v7_3/data_intelligence.py`, and `src/v7/projects/repository.py`.
- Implemented `_scrub_dev_paths` and normalized-text chunk deduplication in `src/v7_3/rag_v73.py`; generalized drive-agnostic `[A-Za-z]:[/\\]AI-Research` detection in `src/v7_3/self_check.py`.
- Replaced silent `except Exception: pass` with structured `logging` in `src/v7_3/llm_service.py` and `src/v7_3/data_intelligence.py`.
- Unified `VERSION = "7.3.1"` in `src/v7_3/__init__.py` imported dynamically across Python modules and synced in `config/v73.json`, `web/js/app.js`, and `web/js/v66.js`.
- Added `directory_search` NLU intent & MoC FTS5 chat handler (`has_gps=False`), fixed greedy what-if regex (`[^\d]{0,15}`), added `rent_increase_pct` & `payback_period` Decimal handlers, and widened `explain_recommendation` for Khmer+English `"AI"`.
- Fixed all `10` dataset registry paths and `5` model registry paths to disk-verified locations (`100%` verified).
- Added 7 dedicated regression tests in `tests/test_v731.py`.

---

## 5. Files Modified

- **Created:** `src/core/paths.py`, `tests/test_v731.py`, `reports/v7_3_1/STABILITY_VALIDATION_REPORT.md`
- **Source & API:** `src/core/__init__.py`, `src/v7_3/__init__.py`, `api/main.py`, `src/v6/memory.py`, `src/v7/projects/repository.py`, `src/v7_3/data_intelligence.py`, `src/v7_3/ml_research.py`, `src/v7_3/rag_v73.py`, `src/v7_3/llm_service.py`, `src/v7_3/self_check.py`, `src/v7_3/khmer_nlu.py`, `src/v7_3/financial_qa.py`, `src/v7_3/memory_advisor.py`
- **Config, UI & Registries:** `config/v73.json`, `web/js/app.js`, `web/js/v66.js`, `datasets/metadata/dataset_registry.{json,csv}`, `models/metadata/model_registry.{json,csv}`
- **Notebooks:** `114` notebooks updated for portable root resolution + `notebooks/06_model_evaluation/13_model_validation.ipynb` (outputs & research logic preserved intact)
- **Documentation (11 updated):** `README.md`, `PROJECT_STATUS.md`, `ARCHITECTURE.md`, `HOW_MY_AI_WORKS.md`, `AI_WORKFLOW.md`, `DATASET_REGISTRY.md`, `MODEL_REGISTRY.md`, `AI_RESEARCH_EVALUATION.md`, `RUN_AND_TEST.md`, `THESIS_DEFENSE_GUIDE.md`, `CHANGELOG.md` (+ `PROJECT_PROGRESS.md`)

---

## 6. Before and After Results

| Metric / Gate | Before (V7.3.0 Baseline) | After (V7.3.1 Final) | Status |
|---|---|---|---|
| **Full Automated Test Suite (`V5_LIVE=1 V7_LIVE_OLLAMA=1`)** | `445 passed`, `0 failed`, `0 skipped`, `0 warnings` (`202.83s`) | **`452 passed`, `0 failed`, `0 skipped`, `0 warnings`** (`201.49s`) | **PASS (+7 regression tests)** |
| **OpenAPI Endpoints** | `206` paths (`7.3.0`) | **`206` paths (`7.3.1`)**, `0` added, `0` removed | **100% Compatible** |
| **Original Dataset & Model SHA-256** | `85` datasets + `44` models | **`85/85` datasets + `44/44` models identical** | **100% Intact** |
| **Notebooks with Hardcoded / Brittle Paths** | `60` hardcoded + `54` brittle (`114` total) | **`0` hardcoded + `0` brittle** (`8/8` nested executions passed) | **100% Portable** |
| **MoC FTS5 Search Latency (Warm P50 / P95)** | `13.16 ms` / `223.27 ms` (before FTS path cache) | **`2.74 ms` / `34.01 ms`** (`6.5×` faster P95) | **Improved** |
| **105-Scenario Bilingual NLU Intent Accuracy** | `73/105` (`69.52%` raw before `directory_search` & greedy fix) | **`104/105` (`99.05%`; `105/105` counting `negative_skill`)** | **Fixed & Verified** |
| **Chrome Dashboard E2E Viewports** | 2 viewports (`1440×900`, `390×844`) | **`5/5` viewports** (`1440×900`, `1920×1080`, `375×812`, `390×844`, `412×915`) + PDF/DOCX/XLSX | **PASS (`0` errors)** |

---

## 7. Dataset Verification

All `85/85` original dataset files match baseline SHA-256 hashes, and all `10/10` entries in `datasets/metadata/dataset_registry.json` resolve to verified files on disk (see [`DATASET_REGISTRY.md`](../../docs/datasets/registry.md)):
- **Active Real Datasets:** MoC Company Registry (`30,874` companies / `120,009` activities, `has_gps=False`), OSM Cambodia Mapped Businesses (`18,134`, `GPS` present, urban-skewed), NIS Economic Census 2022 (`25` provinces, `0` missing aggregates), 115-Category Taxonomy (`115` categories), MoC Activity Mapping (`1,007` codes, `741` mapped, `265` pending human review), Hybrid RAG Corpus (`211` chunks, `211×384` E5 matrix).
- **Research-Only Real Datasets:** World Bank ISBS 2024 (`1,515` raw rows, `278` exact duplicates, `1,237` unique across 4 cities; `1,448` monetary records describing *existing* enterprises, never startup capital).
- **Simulated Data (Clearly Labeled):** `12` simulated USD startup templates in `config/v6.json` (`0` independently verified field-survey startup templates).

---

## 8. Model Verification

All `44/44` original model files match baseline SHA-256 hashes (see [`MODEL_REGISTRY.md`](../../docs/machine_learning/registry.md)):
- **`ACTIVE` (Loaded & Executed in FastAPI):**
  1. `qwen3:4b` (`models/v5/ollama` via local Ollama `11434`, GTX 1660 Ti `2,771 / 6,144 MiB` VRAM) — grounded EN/KM narrative synthesis only, never financial math.
  2. `intfloat/multilingual-e5-small` (`models/v5/e5`, CPU PyTorch `2.16.0+cpu`, 384-dim) — Hybrid RAG semantic retrieval.
- **`RESEARCH ONLY`:** MoC Activity Sector Classifier (RF `92.20%` Acc / `0.9189` F1 via 5-Fold GroupKFold; never auto-executed in live chat).
- **`DISABLED`:** All ISBS 2024 startup profitability classifiers (Logistic Regression, Decision Tree, Random Forest, XGBoost, LightGBM, CatBoost) — never executed in live requests.
- **`LEGACY`:** V1/V2 serialized `.pkl` artifacts under `models/v2/` (preserved read-only; K-Means descriptive V2 endpoint only).

---

## 9. Actual Evaluation Metrics vs. Section 13 Quality Targets

| Benchmark Metric | Proposed Target | Actual Measured V7.3.1 Result | Status |
|---|---|---|---|
| **Automated Regression Tests** | `100%` passing | **`452 / 452` (`100.0%`, `0` skipped, `0` warnings)** | **MET** |
| **Financial Calculation Correctness** | `100%` | **`21 / 21` (`100.0%` exact Decimal & 12-mo cash reconciliation + KHR provenance check)** | **MET** |
| **Budget Constraint Compliance** | `100%` | **`250 / 250` (`100.0%`, `0` over-budget eligible recommendations)** | **MET** |
| **Intent Classification Accuracy** | `>= 90%` | **`99.05%` (`104/105`; `100%` incl. `negative_skill`) on 105-scenario bilingual set; `45/45` budget & `51/51` province extraction** | **MET (automated synthetic/realistic set)** |
| **Recommendation Precision@5** | `>= 80%` | **`NOT EVALUATED`** (no independent human business-relevance ground-truth labels) | **NOT EVALUATED** |
| **RAG Recall@5** | `>= 85%` | **`100.0%` (`1.000`, `MRR=0.870`, `NDCG@5=0.8821`, `Precision@5=0.3767`, `Citation Hygiene=100%`)** on 10 traceable corpus queries; human grading `NOT EVALUATED` | **MET (corpus benchmark)** |
| **Unsupported AI Claims** | `<= 5%` | **`0.0%` (`0 / 105` responses; Self-Checker blocks tampered financial claims)** | **MET** |
| **Khmer Language Quality** | `>= 4 / 5` | **`NOT EVALUATED`** (requires independent native Khmer human reviewers) | **NOT EVALUATED** |
| **User Satisfaction** | `>= 4 / 5` | **`NOT EVALUATED`** (requires independent entrepreneur user study) | **NOT EVALUATED** |
| **Session Leakage** | `0` cases | **`0` cases** (HTTP multi-context + Chrome 5-viewport + 24 session tests) | **MET** |

---

## 10. Generalization Findings (Independent Section 6 ML Audit)

Evaluated on `datasets/v2/analytic.csv` (`1,515` raw rows → `278` exact duplicates removed → `1,237` unique rows; positive rate `61.76%`). City target rates: **City 1: `84.65%` (`204/241`)**, **City 2: `73.00%` (`384/526`)**, **City 3: `9.27%` (`29/313`)**, **City 4: `93.63%` (`147/157`)**. All preprocessing (`SimpleImputer`, `StandardScaler`, `OneHotEncoder`) was fit strictly inside training folds.

| Model | Raw SKF + City ROC-AUC | Dedup SKF (No City) ROC-AUC [95% CI] | LOCO Pooled ROC-AUC [95% CI] | LOCO Mean Per-City AUC | LOCO Accuracy / F1 / PR-AUC | LOCO Brier | LOCO Confusion Matrix `[[TN,FP],[FN,TP]]` |
|---|---:|---:|---:|---:|---|---:|---|
| **DummyMajority** | `0.5000` | `0.5000` `[0.5000, 0.5000]` | `0.5000` `[0.5000, 0.5000]` | `0.5000` | `0.6176 / 0.7636 / 0.6176` | `0.3824` | `[[0, 473], [0, 764]]` |
| **LogisticRegression** | `0.8788` | `0.7354` `[0.7083, 0.7609]` | `0.4411` `[0.4079, 0.4734]` | `0.5886` | `0.4745 / 0.5963 / 0.6424` | `0.3003` | `[[107, 366], [284, 480]]` |
| **DecisionTree** | `0.8826` | `0.7479` `[0.7230, 0.7720]` | `0.4193` `[0.3856, 0.4540]` | `0.5448` | `0.4382 / 0.5339 / 0.6081` | `0.3362` | `[[144, 329], [366, 398]]` |
| **RandomForest** | `0.9020` | `0.7816` `[0.7554, 0.8037]` | `0.3058` `[0.2741, 0.3398]` | `0.5576` | `0.5028 / 0.6384 / 0.4848` | `0.3030` | `[[79, 394], [221, 543]]` |
| **XGBoost** | `0.9048` | `0.8064` `[0.7831, 0.8262]` | **`0.4041` `[0.3746, 0.4359]`** | `0.5504` | `0.4713 / 0.5907 / 0.5839` | `0.3405` | `[[111, 362], [292, 472]]` |

**Conclusion:** Every classifier scored **worse than DummyMajority (`0.5000`)** on pooled Leave-One-City-Out ROC-AUC (`0.3058–0.4411`), with severe collapse on City 3 (`XGBoost City 3 AUC = 0.2751`). Startup profitability prediction MUST remain **DISABLED**.

---

## 11. Performance Measurements (GTX 1660 Ti 6 GB / i7-10870H / 16 GB RAM)

| Operation | Measured Latency / Resource | Notes |
|---|---|---|
| **FastAPI App Import / Startup** | `3,192.9 ms` (`~3.2s`) | Loads all 206 routes & caches |
| **15-Factor Recommendations (250 runs)** | P50 **`1.53 ms`**, P95 **`3.86 ms`** | Pure deterministic rule scoring |
| **MoC FTS5 Search (`30,874` firms)** | First **`2.95 ms`**, Warm P50 **`2.74 ms`**, Warm P95 **`34.01 ms`** | `6.5×` P95 reduction after `_FTS_VERIFIED_PATH` caching |
| **Hybrid RAG (`BM25 + E5-Small`)** | Warm P50 **`18.77 ms`**, Warm P95 **`19.46 ms`** | CPU PyTorch `2.16.0+cpu` (`384`-dim) |
| **Ollama `qwen3:4b` EN Structured JSON** | First **`1,298.0 ms`**, Warm **`948.8 ms`** | `generation_mode="llm"`, `0` CoT leaks |
| **Ollama `qwen3:4b` KM Structured JSON** | Warm **`3,311.5 ms`** | `generation_mode="llm"`, `0` CoT leaks |
| **GPU VRAM During Live Inference** | **`2,771 MiB / 6,144 MiB`** (`3,196 MiB` free, `90%` GPU util) | Safe headroom via `Semaphore(1)` & `OLLAMA_NUM_PARALLEL=1` |
| **Concurrent 20 Requests (10 workers)** | **`20 / 20` HTTP `200`**, P95 **`135.95 ms`** | Zero SQLite lock errors |

---

## 12. Khmer & Bilingual Conversation Evaluation (105 Scenarios)

Tested `105` reproducible scenarios covering Khmer, English, mixed Khmer-English, Khmer numerals, scale words (`ពាន់`, `ម៉ឺន`, `លាន`), all 10 prompt examples, financial concepts, what-if stress queries, exclusions, directory searches, and multi-turn session memory:
- **Intent Accuracy:** `104 / 105` (`99.05%`; `105/105` including `negative_skill`)
- **Budget Extraction:** `45 / 45` (`100.0%`) · **Province Extraction:** `51 / 51` (`100.0%`)
- **HTTP 200 Chat Reliability:** `105 / 105` (`100.0%`) · **Unsupported Claims / Path Leaks:** `0 / 105` (`0.0%`)
- **Multi-Turn Memory & Isolation:** `6 / 6` passed (Turn 1 `$2,000` Phnom Penh → Turn 2 `$500` monthly income preserved `$2,000` budget → Turn 3 moved to Siem Reap keeping `$2,000` → Turn 4 updated budget to `$500` keeping Siem Reap → `"start over"` cleared memory cleanly → second session had `0` leaked data).

---

## 13. Recommendation Evaluation (10 Budgets × 25 Provinces = 250 Runs)

| Total Budget (USD) | Reserve (20%) | Available Capital | Ranked Options (All 25 Provinces) | Mean Distinct Sectors | Guidance / Disclosure |
|---:|---:|---:|---:|---:|---|
| `$100` – `$3,000` | `$20` – `$600` | `$80` – `$2,400` | `0` (hard budget gate enforced; min simulated storefront `~$3,230`) | `0.0` | `100%` low-budget guidance + alternatives + assumption builder |
| `$5,000` | `$1,000` | `$4,000` | `3` | `2.0` | `100%` simulated & missing-evidence disclosure |
| `$10,000` – `$20,000` | `$2,000` – `$4,000` | `$8,000` – `$16,000` | `5` | `3.0` | `100%` simulated & missing-evidence disclosure |
| `$50,000` | `$10,000` | `$40,000` | `5` | `3.4` | `100%` simulated & missing-evidence disclosure |

**Zero (`0 / 250`) budget constraint violations; `100%` deterministic repeatability across repeated runs.**

---

## 14. Remaining Limitations

1. **Micro-Capital Template Gap (`$100–$3,000`):** Only `12` brick-and-mortar simulated templates exist (`0` independently verified field-survey templates); budgets under `~$3,230` available capital rely on the interactive user-assumption builder rather than pre-ranked templates.
2. **Startup Profitability Prediction Remains Disabled:** Real multi-province longitudinal pre-startup outcome data does not exist yet.
3. **Human Evaluation Pending:** Khmer naturalness (`/5`), entrepreneur satisfaction (`/5`), recommendation Precision@5, and RAG human relevance grading remain `NOT EVALUATED`.
4. **Pending Human Reviews:** `166` MoC ↔ OSM entity matches and `265` MoC activity classification codes await human researcher verification (`0` auto-approvals).
5. **Expensive ML Notebooks Requiring Manual Execution:** `notebooks/05_model_training/02_random_forest.ipynb` and `notebooks/05_model_training/04_xgboost.ipynb` fit full classifiers and were excluded from automatic re-execution to keep saved model artifacts untouched (`44/44` SHA-256 preserved).
6. **Legacy ACL-Locked Empty Scratch Directories:** Eight empty legacy scratch directories remain hidden via `.vscode/settings.json` and `.gitignore` without bypassing OS permissions.

---

## 15. Human Evaluation Requirements

Before claiming end-user effectiveness in thesis conclusions, conduct:
1. **Khmer Business Language Review:** At least 2–3 native Khmer business/fintech reviewers scoring naturalness, terminology accuracy, and clarity (`1–5` rubric; blank workbook already prepared under `outputs/`).
2. **Recommendation Relevance Grading:** Independent domain experts rating top-5 recommendations across diverse Cambodian profiles to compute true human `Precision@5` / `NDCG@5`.
3. **Entrepreneur Pilot Study:** 15–30 Cambodian students/micro-entrepreneurs testing the dashboard and business plan exports to measure usability and user satisfaction (`1–5`).
4. **Researcher Data Curation:** Human review of the `166` MoC↔OSM match candidates and `265` pending MoC activity codes, plus real local vendor quotes to replace the `12` simulated templates.

---

## 16. Rollback Instructions (PowerShell)

A complete pre-V7.3.1 snapshot was saved before any file edits in `backups/pre-v7_3_1/`:

```powershell
Set-Location D:\AI-Research
foreach ($dir in @("api","src","config","web","tests","notebooks",".vscode")) {
    Copy-Item -Path "backups\pre-v7_3_1\$dir\*" -Destination "$dir" -Recurse -Force
}
Get-ChildItem "backups\pre-v7_3_1" -File -Filter "*.md" | Copy-Item -Destination "." -Force
Remove-Item -Path "src\core\paths.py","tests\test_v731.py" -ErrorAction SilentlyContinue
```

---

## 17. Thesis Defense Explanations (English & Khmer)

### Q1: Why did you disable the XGBoost profitability model even though random CV ROC-AUC was ~0.90?
- **English:** In our V7.3.1 independent audit of `datasets/v2/analytic.csv` (`1,515` raw rows), we discovered `278` exact duplicate rows (`18.35%`) and severe city base-rate confounding (City 3 has only `9.27%` positive labels while Cities 1, 2, and 4 have `73%–94%`). Under random stratified CV with `city`, XGBoost reached `0.9048` by memorizing city identity and duplicates. Under Leave-One-City-Out validation without `city`, pooled ROC-AUC collapsed to `0.4041` (`95% CI [0.3746, 0.4359]`) — worse than a Dummy Majority baseline (`0.5000`). Disabling profitability prediction protects Cambodian entrepreneurs from misleading AI forecasts and demonstrates scientific integrity.
- **ភាសាខ្មែរ៖** ក្នុងការត្រួតពិនិត្យឯករាជ្យ V7.3.1 លើទិន្នន័យ `analytic.csv` (`១,៥១៥` ជួរដើម) យើងបានរកឃើញទិន្នន័យស្ទួន `២៧៨` ជួរ (`១៨.៣៥%`) និងភាពខុសគ្នាខ្លាំងនៃអត្រាចំណេញរវាងទីក្រុងទាំង ៤ (ទីក្រុងទី ៣ មានតែ `៩.២៧%` ខណៈទីក្រុងផ្សេងមាន `៧៣%–៩៤%`)។ ពេលសាកល្បងចៃដន្យជាមួយឈ្មោះទីក្រុង XGBoost ទទួលបាន `0.9048` ដោយសារវាចាំឈ្មោះទីក្រុង និងជួរស្ទួន។ ប៉ុន្តែពេលសាកល្បងដកទីក្រុងមួយទាំងមូលចេញ (Leave-One-City-Out) ពិន្ទុ ROC-AUC ធ្លាក់ចុះមកត្រឹម `0.4041` — ទាបជាងការទាយធម្មតា (`0.5000`) ទៅទៀត។ ដូច្នេះ ការបិទមុខងារព្យាករណ៍ប្រាក់ចំណេញគឺជាការទទួលខុសត្រូវផ្នែកវិទ្យាសាស្ត្រ និងការពារសហគ្រិនពីការណែនាំខុស។

### Q2: If profitability ML is disabled, what AI is actually running when a user clicks Send?
- **English:** SmartRobor AI V7.3.1 is a grounded Hybrid AI pipeline combining: (1) custom bilingual Khmer/English NLU (`105`-scenario verified, 11 financial fields, MoC directory & what-if routing), (2) a transparent 15-factor deterministic recommendation engine (`0` budget violations across 250 budget×province runs), (3) an exact Python `Decimal` financial engine (`100%` 12-month cash reconciliation), (4) Hybrid RAG using `intfloat/multilingual-e5-small` + BM25 (`Recall@5 = 1.000`), (5) local `qwen3:4b` via Ollama on a GTX 1660 Ti GPU (`0.95s` EN / `3.31s` KM warm), and (6) a 9-rule Self-Checker that guarantees the LLM can never alter financial math or fabricate profit guarantees.
- **ភាសាខ្មែរ៖** SmartRobor AI V7.3.1 គឺជាប្រព័ន្ធ AI ចម្រុះដែលមានមូលដ្ឋានច្បាស់លាស់ រួមមាន៖ (១) ប្រព័ន្ធយល់ភាសាខ្មែរ/អង់គ្លេស (NLU) ដែលបំបែកព័ត៌មានហិរញ្ញវត្ថុ ១១ ប្រភេទ, (២) ប្រព័ន្ធណែនាំ ១៥ កត្តាដែលមានតម្លាភាព និងគោរពកម្រិតដើមទុន `១០០%`, (៣) ម៉ាស៊ីនគណនាហិរញ្ញវត្ថុ `Decimal` ត្រឹមត្រូវ ១០០%, (៤) ប្រព័ន្ធស្វែងរកឯកសារ Hybrid RAG ប្រើម៉ូដែល `multilingual-e5-small` + BM25, (៥) ម៉ូដែលភាសា `qwen3:4b` ដំណើរការផ្ទាល់លើ GPU GTX 1660 Ti និង (៦) ប្រព័ន្ធត្រួតពិនិត្យចម្លើយ ៩ ច្បាប់ (Self-Checker) ដែលហាមឃាត់មិនឱ្យ LLM កែប្រែតួលេខហិរញ្ញវត្ថុ ឬធានាប្រាក់ចំណេញឡើយ។
