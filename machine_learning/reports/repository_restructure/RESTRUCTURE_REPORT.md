# SmartRobor AI — Consolidated Repository Restructuring Report

**Date:** `2026-12-26`  
**Repository:** `D:\AI-Research`  
**Application Version:** `7.3.0` (unchanged — repository restructuring & research organization only; no V7.4 / V8 created)  
**Python Environment:** `D:\AI-Research\.venv\Scripts\python.exe` (`Python 3.12.10`, Windows 11)  
**Entry Point:** `api.main:app` (`python -m uvicorn api.main:app --host 127.0.0.1 --port 8172`)

---

## 1. Executive Summary

The SmartRobor AI repository was reorganized into a clean, thesis-ready research layout **without creating a new AI version, without deleting original datasets/models/notebooks, without retraining models, and without breaking backward compatibility**.

| Verification Gate | Before Restructure | After Restructure | Status |
|---|---|---|---|
| **Automated Test Suite (`V5_LIVE=1 V7_LIVE_OLLAMA=1`)** | `445 passed`, `0 failed`, `0 skipped` (`229.03s`) | `445 passed`, `0 failed`, `0 skipped` (`223.35s`) | **PASS (100% Parity)** |
| **OpenAPI Contract (`api.main:app`)** | `206` paths (`v7.3.0`) | `206` paths (`v7.3.0`), `0` added, `0` removed, byte-equal paths & semantic schema parity | **PASS (100% Compatible)** |
| **SHA-256 Integrity (`datasets/`, `models/`, `notebooks/`)** | `284` files hashed (`checksums_before.csv`) | **`284 / 284` exact SHA-256 matches** (`85` datasets + `44` models + `155` notebooks) | **PASS (100% Intact)** |
| **Domain Facade Packages (`src/<domain>/`)** | Versioned `src/v2`–`src/v7_3` only | **11 / 11** responsibility-based facade packages (`79` verified exports) | **PASS** |
| **Research Notebooks (`01`–`155`)** | Flat `notebooks/` (`155` files) | Organized into **12 numbered research categories** (`notebooks/README.md`) + live kernel execution verified | **PASS** |
| **Chrome Desktop & Mobile E2E (`1440×900`, `390×844`)** | V7.3 baseline | `2/2` viewports, `8/8` routes each, `0` console/page/5xx errors, fresh cookie & Khmer session isolation verified | **PASS** |
| **Live Local Ollama (`qwen3:4b`)** | Online (`127.0.0.1:11434`) | Online (`provider=ollama`, `model=qwen3:4b`, `generation_mode=llm`) | **PASS** |
| **Startup Profitability Prediction** | Disabled (failed LOCO validation) | **Remains DISABLED** | **PRESERVED** |

Supporting verification files in this folder:
- [tree_before.txt](tree_before.txt) · [tree_after.txt](tree_after.txt)
- [checksums_before.csv](checksums_before.csv) · [checksum_verification.json](checksum_verification.json) · [duplicates_before.json](duplicates_before.json)
- [openapi_before.json](openapi_before.json) · [openapi_after.json](openapi_after.json) · [baseline_env.json](baseline_env.json)
- [baseline_pytest.xml](baseline_pytest.xml) · [after_pytest.xml](after_pytest.xml)
- [notebook_migration_inventory.csv](notebook_migration_inventory.csv) · [archived_files_inventory.csv](archived_files_inventory.csv)
- [qa_checks_after.json](qa_checks_after.json) · [browser_after.json](browser_after.json)

---

## 2. Before and After Folder Trees

Full directory snapshots are preserved in [tree_before.txt](tree_before.txt) and [tree_after.txt](tree_after.txt).

### Before (Flat & Cluttered Root)
```text
D:\AI-Research\
├── .v6-base-01/                       # Legacy scratch dir in root
├── catboost_info/                     # Auto-generated training logs in root
├── baseline-v6*.log, v6-*.log (×10)   # 10 loose historical log files in root
├── notebook-kernel-verification.csv   # Loose verification CSV in root
├── api/                               # FastAPI routers (v2..v73)
├── src/                               # Only versioned folders (v2, v3, v4, v5, v6, v6_5, v6_6, v7, v7_1, v7_2, v7_3)
├── datasets/                          # v2..v5 + raw/processed/templates (no taxonomy or unified registry)
├── models/                            # Flat .pkl + v2/v4/v5 (no active/experimental/legacy separation)
├── notebooks/                         # 155 notebooks in a single flat folder
├── docs/                              # 52 flat markdown docs + v5..v7_1 folders
├── reports/, scripts/, tests/, web/, config/, backups/, outputs/
```

### After (Professional Research & Engineering Structure)
```text
D:\AI-Research\
├── README.md                          # Updated entry point linking all registries & guides
├── START_HERE.md                      # Beginner bilingual (KM+EN) orientation
├── ARCHITECTURE.md                    # System architecture & responsibility map
├── PROJECT_STATUS.md                  # Honest status, metrics & limitations
├── DATASET_REGISTRY.md                # Unified Cambodian & synthetic dataset registry
├── MODEL_REGISTRY.md                  # Unified 26-artifact ML/AI model registry
├── CHANGELOG.md                       # Complete V1 → V7.3.0 history
├── HOW_MY_AI_WORKS.md · AI_WORKFLOW.md · RUN_AND_TEST.md · THESIS_DEFENSE_GUIDE.md
├── SmartRobor-Development.code-workspace · SmartRobor-Research.code-workspace
├── api/                               # FastAPI entry point (main.py) & 206 backward-compatible endpoints
├── src/
│   ├── core/                          # Version & configuration facade
│   ├── data/                          # Dataset loading, catalog & MoC FTS5 facade
│   ├── ml/                            # ML registry & audit facade (profitability stays DISABLED)
│   ├── recommendation/                # 15-factor explainable recommendation facade
│   ├── financial/                     # Deterministic Decimal financial engine & Q&A facade
│   ├── geographic/                    # 25-province & geospatial analysis facade
│   ├── business_directory/            # MoC 30,874 + OSM/POI entity resolution facade
│   ├── llm/                           # Local Ollama Qwen3 4B health & concurrency facade
│   ├── rag/                           # Hybrid Qdrant + BM25 + E5 RAG facade
│   ├── assistant/                     # Khmer/EN NLU, session memory & self-checker facade
│   ├── business_planning/             # 17-section plan, BMC, SWOT & PDF/DOCX/XLSX exports facade
│   └── v2/ .. v7_3/                   # Preserved versioned implementations (zero import breakage)
├── datasets/
│   ├── raw/{moc_cambodia,world_bank,openstreetmap,economic_census,mef_cambodia,other_sources}/
│   ├── interim/ · processed/ · training/ · validation/ · testing/ · reference/ · synthetic/ · templates/
│   ├── metadata/{dataset_registry.json,dataset_registry.csv}
│   └── v2/ .. v5/                     # Original data preserved in-place (85/85 SHA-256 identical)
├── models/
│   ├── active/ · experimental/ · legacy/ · metadata/{model_registry.json,model_registry.csv}
│   └── v2/ · v4/ · v5/{ollama,e5}/ · *.pkl  # Original weights preserved in-place (44/44 SHA-256 identical)
├── notebooks/
│   ├── README.md                      # Complete 155-notebook index & thesis reading order
│   ├── 01_data_collection/            # 12 notebooks
│   ├── 02_data_preparation/           # 10 notebooks
│   ├── 03_exploratory_analysis/       # 11 notebooks
│   ├── 04_feature_engineering/        # 7 notebooks
│   ├── 05_model_training/             # 14 notebooks
│   ├── 06_model_evaluation/           # 15 notebooks
│   ├── 07_geospatial_analysis/        # 12 notebooks
│   ├── 08_financial_analysis/         # 16 notebooks
│   ├── 09_recommendation_system/      # 17 notebooks
│   ├── 10_llm_and_rag/                # 14 notebooks
│   ├── 11_system_evaluation/          # 15 notebooks
│   └── 12_thesis_results/             # 12 notebooks (total: 155/155 SHA-256 identical)
├── docs/                              # 10 domain hubs (architecture, getting_started, api, datasets, ...) + v5..v7_1
├── config/                            # YAML/JSON weights & runtime configs
├── web/                               # HTML/CSS/JS research & testing dashboard
├── tests/                             # Complete 445-test suite (pytest)
├── scripts/                           # Operational, verification & browser E2E scripts
├── reports/                           # Historical V2..V7.3 reports + repository_restructure/
├── artifacts/                         # Standardized artifact directory with README.md
├── archive/                           # Recoverable legacy_scratch_2026-12-26/ + ARCHIVE_MANIFEST.csv
└── backups/                           # Recoverable pre-restructure-20261226/ + historical snapshots
```

---

## 3. Complete File Migration Inventory

1. **155 Research Notebooks Relocated (100% SHA-256 Preserved):**  
   Every single move (`original_path` → `new_path`, category, size, SHA-256) is logged in [notebook_migration_inventory.csv](notebook_migration_inventory.csv). Live execution from the new subdirectories using the `smartrobor-ai-research` Jupyter kernel was verified on `notebooks/12_thesis_results/155_v73_final_research_results.ipynb` and `notebooks/08_financial_analysis/151_financial_intelligence.ipynb`.
2. **11 Domain Facade Packages Created under `src/`:**  
   `src/core`, `src/data`, `src/ml`, `src/recommendation`, `src/financial`, `src/geographic`, `src/business_directory`, `src/llm`, `src/rag`, `src/assistant`, `src/business_planning`. All 11 imported cleanly with 0 missing exports (`79` verified symbols total in [qa_checks_after.json](qa_checks_after.json)). Existing `src/v2`–`src/v7_3` modules remain in place so every existing test, notebook, and endpoint continues working unmodified.
3. **13 Obsolete Root Scratch Items Archived (Recoverable):**  
   Moved to `archive/legacy_scratch_2026-12-26/` and cataloged in [archived_files_inventory.csv](archived_files_inventory.csv) and [archive/ARCHIVE_MANIFEST.csv](../../archive/ARCHIVE_MANIFEST.csv).
4. **Taxonomy & Registry Scaffolding Created (Non-Destructive):**
   - `datasets/`: `raw/{moc_cambodia,world_bank,openstreetmap,economic_census,mef_cambodia,other_sources}`, `interim`, `training`, `validation`, `testing`, `reference`, `synthetic`, `metadata/{dataset_registry.json,dataset_registry.csv}`.
   - `models/`: `active`, `experimental`, `legacy`, `metadata/{model_registry.json,model_registry.csv}`.
   - `docs/`: 10 topical hubs (`architecture`, `getting_started`, `api`, `datasets`, `machine_learning`, `recommendation`, `financial`, `llm_rag`, `testing`, `thesis`).
   - Root documentation: `ARCHITECTURE.md`, `PROJECT_STATUS.md`, `DATASET_REGISTRY.md`, `MODEL_REGISTRY.md`, `CHANGELOG.md`, `README.md` (updated top navigation).
   - IDE/Git config: `.gitignore` and `.vscode/settings.json` updated (`.venv/Scripts/python.exe` and `jupyter.notebookFileRoot` preserved).

---

## 4. Active Component Inventory

| Responsibility | Domain Facade | Active Runtime Implementation | Role in FastAPI (`api.main:app`) |
|---|---|---|---|
| **HTTP API & Entry** | — | `api/main.py`, `api/v73.py` (+ `v2`–`v72`) | Serves `206` endpoints & `/ui` dashboard |
| **Core & Version** | `src.core` | `src/v7_3/versioning.py`, `config/v73.json` | Single source of truth (`7.3.0`) |
| **Khmer/EN NLU & Memory** | `src.assistant` | `src/v7_3/khmer_nlu.py`, `src/v7_3/memory_advisor.py`, `src/v7_3/self_check.py`, `src/v6/memory.py` | 11-field financial NLU, multi-turn `sr6` HMAC cookie sessions, 9-rule self-checker |
| **Recommendations** | `src.recommendation` | `src/v7_3/recommendations.py`, `src/v6_6/scoring.py` | 15-factor explainable scoring + sector diversity + hard budget gate |
| **Financial Engine** | `src.financial` | `src/v7_3/financial_qa.py`, `src/v7/financial/engine.py`, `src/v6_6/validation.py` | Deterministic `Decimal` calculations, HTTP `422` validation, 10 business-model calculators |
| **MoC & Business Directory** | `src.business_directory` | `src/v7_3/data_intelligence.py`, `src/v6_6/activity_classifier.py` | Fast FTS5 search over `30,874` MoC companies (`has_gps=False`), `166` pending OSM matches |
| **Geographic Intelligence** | `src.geographic` | `src/v4/locations.py`, `src/v4/map_intelligence.py` | 25 Cambodian jurisdictions, district/commune hierarchy, OSM/POI spatial context |
| **Local LLM Service** | `src.llm` | `src/v7_3/llm_service.py`, `models/v5/ollama/` | Local Ollama `qwen3:4b` (GTX 1660 Ti 6GB, `OLLAMA_NUM_PARALLEL=1`) + truthful fallback |
| **Hybrid RAG** | `src.rag` | `src/v7_3/rag_v73.py`, `src/v5/rag.py`, `models/v5/e5/` | Multilingual-E5-small (`384-d`) + BM25 + Qdrant with developer-path scrubbing |
| **Business Plan & Exports** | `src.business_planning` | `src/v7/planning/generator.py`, `src/v7/exports/{pdf,docx,xlsx,json}_export.py` | 17-section plan, 9-block BMC, SWOT, 658-formula Excel, A4 PDF, DOCX |
| **ML Governance** | `src.ml` | `src/v7_2/ml_audit.py` | Model inventory & diagnostics (**startup profitability prediction DISABLED**) |

---

## 5. Dataset Inventory Summary

Full metadata is maintained in [DATASET_REGISTRY.md](../../docs/datasets/registry.md) and [datasets/metadata/dataset_registry.csv](../../datasets/metadata/dataset_registry.csv).
- **85 / 85** original files under `datasets/` passed SHA-256 integrity verification (`0` modified, `0` deleted).
- **Key Real Cambodian Sources:**
  - Ministry of Commerce Cambodia (`30,874` company records, `120,009` activity records; `78.97%` deterministic activity coverage; `has_gps=False` preserved).
  - OpenStreetMap & Cambodia POI (`18,134` mapped operating business records across 25 jurisdictions; kept strictly separate from MoC registered addresses).
  - Economic Census 2022, NIS/MEF ISBS 2024, and World Bank Enterprise Survey (`1,448` interviews with monetary variables — describe existing enterprises, never conflated with startup costs).
- **Simulated & Evaluation Data (Clearly Labeled):**
  - `12` simulated startup financial templates (`0` independently verified startup templates; `103` remaining categories use the interactive user-assumption builder).
  - `520`-utterance bilingual NLU evaluation benchmark and `2,000` synthetic recommendation profiles explicitly labeled `SYNTHETIC_EVALUATION`.

---

## 6. Model Inventory Summary

Full metadata is maintained in [MODEL_REGISTRY.md](../../docs/machine_learning/registry.md) and [models/metadata/model_registry.csv](../../models/metadata/model_registry.csv).
- **44 / 44** original files under `models/` passed SHA-256 integrity verification (`0` modified, `0` deleted).
- **Active in FastAPI Runtime (2):**
  1. `qwen3:4b` (Pretrained LLM via local Ollama, `models/v5/ollama/`, GTX 1660 Ti 6GB VRAM) — narrative explanation, Khmer/EN structured generation, with deterministic fallback when offline.
  2. `intfloat/multilingual-e5-small` (Pretrained 384-d embedding model, `models/v5/e5/`) — hybrid RAG semantic retrieval.
- **Research-Only / Benchmarked (Valid Target):**
  - MoC Activity Classifier (`92.20%` accuracy / `0.9189` weighted-F1 via 5-Fold GroupKFold) and TF-IDF/clustering artifacts.
- **Intentionally DISABLED (Not Used in Production):**
  - All startup profitability prediction classifiers (Logistic Regression, Decision Tree, Random Forest, Extra Trees, XGBoost, LightGBM/CatBoost) remain **DISABLED** because ISBS 2024 monetary/geographic confounding failed Leave-One-City-Out (LOCO) validation.

---

## 7. Archived Files Inventory

See [archived_files_inventory.csv](archived_files_inventory.csv) and [archive/ARCHIVE_MANIFEST.csv](../../archive/ARCHIVE_MANIFEST.csv):
- **13 items safely archived** into `archive/legacy_scratch_2026-12-26/` (`.v6-base-01`, `catboost_info`, 10 historical `*-v6*.log` files, `notebook-kernel-verification.csv`). **Zero files were permanently deleted.**
- **8 empty legacy scratch directories** (`.baseline-v4-temp`, `.test-v4-1`, `.test-v4-2`, `.v6-final-a`, `.v6-final-b`, `.v6-final-c`, `.v6-test-a`, `.v6-test-c`) have restricted Windows ACLs (`WinError 5: Access is denied`). No ACL bypass was attempted; they are cleanly hidden via `.vscode/settings.json`, both `.code-workspace` files, and `.gitignore`.

---

## 8. Before and After Verification Results

### Automated Test Suite (`pytest`)
| Run | Command Flags | Passed | Failed | Skipped | Errors | Duration | Report |
|---|---|---:|---:|---:|---:|---:|---|
| **Before Restructure** | `V5_LIVE=1 V7_LIVE_OLLAMA=1` | **445** | 0 | 0 | 0 | `229.03s` | [baseline_pytest.xml](baseline_pytest.xml) |
| **After Restructure** | `V5_LIVE=1 V7_LIVE_OLLAMA=1` | **445** | 0 | 0 | 0 | `223.35s` | [after_pytest.xml](after_pytest.xml) |

### Live Functional, Browser & Integrity Checks (After Restructure)
- **Domain Facade Imports:** `11 / 11` packages (`79` exports) imported cleanly ([qa_checks_after.json](qa_checks_after.json)).
- **SHA-256 Checksums:** `284 / 284` matched (`85/85` datasets, `44/44` models, `155/155` relocated notebooks) ([checksum_verification.json](checksum_verification.json)).
- **Live Endpoints Verified (`TestClient`):**
  - `GET /api/v7_3/llm/health` → `200` (`ollama`, `qwen3:4b`, `online`, `generation_mode=llm`).
  - `POST /api/v7_3/recommend` (`$5,000` budget, `$1,000` reserve, Battambang, `top_n=3`) → `200`, `3` recommendations all `<= $4,000`.
  - `POST /api/v7_3/recommend` (`reserve > budget`) → `422` validation error.
  - `POST /api/v7_3/chat` Khmer Turn 1 + Turn 2 (`"តើចំណុចរួចដើមមានន័យដូចម្តេច?"`) → `200`, answers break-even definition without repeating stale budget, zero cross-session leakage.
  - `GET /api/v7_3/data/moc/search` → `200`, `20` results in `61.65 ms` (cold FTS5 query).
  - `GET /api/v4/locations/provinces` → `200`, `25` Cambodian jurisdictions.
  - `GET /ui` → `200` (contains V7.3 UI shell).
- **Real Chrome Playwright E2E (`127.0.0.1:8173`, [browser_after.json](browser_after.json)):**
  - Fresh `sr6` cookie, Khmer multi-turn memory, reload + What-If persistence, two-context isolation: **ALL PASSED**.
  - `desktop_1440x900`: `8/8` routes passed, diagnostics OK, streaming & edit OK, `0` console/page/5xx errors, `0` horizontal overflow.
  - `mobile_390x844`: `8/8` routes passed, diagnostics OK, streaming & edit OK, `0` console/page/5xx errors, `0` horizontal overflow.
- **Notebook Execution from New Locations:** `155_v73_final_research_results.ipynb` (`12_thesis_results/`) and `151_financial_intelligence.ipynb` (`08_financial_analysis/`) executed cleanly with the `smartrobor-ai-research` kernel.

---

## 9. API Compatibility Results

- **Before (`openapi_before.json`):** `206` paths, `info.version = "7.3.0"`
- **After (`openapi_after.json`):** `206` paths, `info.version = "7.3.0"`
- **Added paths:** `0` · **Removed paths:** `0` · **Modified paths:** `0` (`all_paths_byte_equal = true`)
- **Schema comparison:** `semantic_openapi_equal = true` (the only raw JSON difference across runs was Python `set` hash order in `enum: ["en", "km"]` vs `["km", "en"]`).

---

## 10. Remaining Limitations

1. **Financial Template Coverage:** Only `12` of `115` business categories have simulated startup templates (`0` independently verified field-survey startup cost templates). The remaining `103` categories rely on the interactive user-assumption builder.
2. **Profitability Prediction Disabled:** Startup profitability classifiers remain intentionally disabled pending real startup outcome data without geographic confounding.
3. **MoC/OSM Entity Matching:** `166` candidate entity matches remain pending manual human review (`0` auto-approvals).
4. **Historical Version Coexistence:** `src/v2`–`src/v7_3` and `datasets/v2`–`datasets/v5` are retained at their original paths behind the new `src/<domain>/` facades and registries specifically to guarantee 100% backward compatibility with all `206` API endpoints and `445` tests.
5. **ACL-Locked Empty Legacy Folders:** Eight empty pre-existing scratch folders (`.baseline-v4-temp`, `.test-v4-*`, `.v6-final-*`, `.v6-test-*`) require Windows Administrator/owner permission to delete externally if desired; they do not affect runtime or tests and are hidden from VS Code and Git.

---

## 11. Rollback Instructions (PowerShell)

Every change made during this restructuring is 100% reversible:

```powershell
Set-Location D:\AI-Research

# 1. Restore all 155 notebooks back to flat notebooks/
Import-Csv "reports\repository_restructure\notebook_migration_inventory.csv" | ForEach-Object {
    if (Test-Path $_.new_path) { Move-Item -Path $_.new_path -Destination $_.original_path -Force }
}

# 2. Restore the 13 archived scratch items back to the repository root
Import-Csv "archive\ARCHIVE_MANIFEST.csv" | Where-Object { $_.status -eq "ARCHIVED" } | ForEach-Object {
    if (Test-Path $_.archived_path) { Move-Item -Path $_.archived_path -Destination $_.original_path -Force }
}

# 3. Restore api/, src/, config/, web/, tests/, .vscode/, and root docs from backup snapshot
# (Inspect backups\pre-restructure-20261226\ first before copying over modified files)
Copy-Item "backups\pre-restructure-20261226\README.md" "README.md" -Force
Copy-Item "backups\pre-restructure-20261226\.vscode\settings.json" ".vscode\settings.json" -Force
```
