# Project Structure Audit & Safe Cleanup Proposal (រចនាសម្ព័ន្ធគម្រោង និងសំណើរៀបចំសម្អាតដោយសុវត្ថិភាព)

**Audit Date:** 2026-12-26 · **Version:** SmartRobor AI V7.3 (`7.3.0`) · **Backup:** `backups/pre-v7_3_maintainability/`

---

## 1. Complete Folder Classification & Measured Disk Sizes

Every top-level folder in `D:\AI-Research` was inspected and measured directly (nothing was deleted):

| Folder | Measured Size | Files | Classification | Runtime Role on `uvicorn api.main:app --port 8172` |
|---|---:|---:|---|---|
| `api/` | `0.32 MB` | 32 | **Active runtime** | FastAPI app (`main.py`), V7.3 router (`v73.py`), dashboard static server (`dashboard.py`), and preserved V1–V7.2 routers |
| `src/v7_3/` | *(in `src/`)* | 11 | **Active runtime** | Core V7.3 AI engine (NLU, concepts, memory advisor, 15-factor ranking, catalog, FTS5 MoC, RAG, LLM, self-check, what-if, ML inventory) |
| `src/` (total) | `2.00 MB` | 150 | **Active + Shared runtime dependencies** | **74** files inside `src/` are actively imported by `api/main.py` (`src/v7_3` reuses `src/v7`, `src/v6_6`, `src/v6_5`, `src/v6`, `src/v5`, `src/financial_engine.py`, `src/directory.py`) |
| `config/` | `0.01 MB` | 9 | **Active runtime** | JSON weights & settings (`v73.json`, `v71.json`, `v66.json`, `v65.json`, `v6.json`, etc.) |
| `web/` | `0.80 MB` | 31 | **Active runtime** | HTML/CSS/JS testing dashboard (`index73.html`, `js/app.js`, `js/v66.js`, `js/v7.js`, legacy `index65/66/7/71.html`) |
| `datasets/` | `468.31 MB` | 85 | **Active datasets + Research datasets** | Active SQLite/CSV (`datasets/v4/directory.sqlite`, `datasets/v3/economic_census_2022.csv`, `datasets/v5/`, `datasets/v6_5/`); plus raw/historical research files (`datasets/raw/`, `datasets/v2/`) |
| `models/` | `2,855.28 MB` | 44 | **Active models + Research-only models** | Active: `models/v5/ollama/` (`~2.5 GB` Qwen3 4B) & `models/v5/e5/` (`~470 MB` E5-small); Research-only/Disabled: `models/v2/`, `models/v4/`, root `*.pkl` |
| `.workbook/` | `404.03 MB` | 175 | **Active runtime (CRITICAL — DO NOT DELETE!)** | Contains portable **Ollama binary** (`.workbook/v5/local/ollama.exe`), V7.3 FTS5 MoC search index (`.workbook/v7_3/moc_fts.sqlite`), local session DB, and V7 projects DB |
| `tests/` | `1.00 MB` | 45 | **Testing artifacts (Active)** | 445+ automated pytest tests covering V1–V7.3 |
| `notebooks/` | `7.36 MB` | 155 | **Research experiments** | All 155 executed thesis notebooks (`01`–`155`). Never overwrite or delete. |
| `reports/` | `27.62 MB` | 449 | **Generated outputs & thesis evidence** | Versioned audit tables, metrics CSVs, and 300-DPI figures (`reports/v2/` through `reports/v7_3/`) |
| `docs/` | `2.41 MB` | 130 | **Documentation** | Versioned API contracts, OpenAPI specs, architecture & installation guides |
| `scripts/` | `0.99 MB` | 112 | **Research & verification scripts** | Benchmark runners (`v73_benchmarks.py`), Chrome Playwright E2E (`v73_browser.py`), notebook builders, historical V1–V7.2 scripts |
| `outputs/` | `4.31 MB` | 19 | **Generated outputs** | Demonstration exported business plans (PDF, DOCX, XLSX, PNG) from V7/V7.1 |
| `backups/` | `39.28 MB` | 1,751 | **Backups** | Recoverable snapshots (`original`, `pre-v4`, `pre-v6_6`, `pre-v7`, `pre-v7_1`, `pre-v7_2`, `pre-v7_3`, `pre-v7_3_maintainability`) |
| `.venv/` | `2,276.13 MB` | 61,591 | **Active runtime (Python environment)** | Python 3.12.10 virtual environment with FastAPI, PyTorch, Transformers, Scikit-learn, XGBoost, LightGBM, CatBoost, Playwright |
| `.vscode/` | `0.00 MB` | 1 | **Active IDE config** | Python interpreter & Jupyter notebook root settings |
| `.pytest_cache/`, `.ruff_cache/` | `0.04 MB` | 29 | **Temporary files (regenerable caches)** | Pytest and Ruff caches |
| `catboost_info/` | `0.02 MB` | 4 | **Temporary files (ML training log)** | Auto-generated CatBoost training log directory |
| `.baseline-v4-temp/`, `.test-v4-1/`, `.test-v4-2/`, `.v6-base-01/`, `.v6-final-a/b/c/`, `.v6-test-a/c/` | `0.19 MB` | 3 | **Temporary files (leftover test scratch dirs)** | Empty/scratch folders left by older V4/V6 runs (0 runtime references) |
| Root `*.log` & `notebook-kernel-verification.csv` | `0.08 MB` | 11 | **Testing artifacts / historical logs** | Older V6 run logs (`baseline-v6.log`, `v6-tests.log`, etc.) |

---

## 2. Why Older `src/` Folders Are NOT Unused (ហេតុអ្វីមិនត្រូវលុបកូដកំណែចាស់?)

Do **not** assume `src/v5`, `src/v6`, `src/v6_5`, `src/v6_6`, or `src/v7` are dead code! V7.3 builds cleanly on top of them:
- `src/v7_3/memory_advisor.py` uses `src/v6/memory.py` (`sr6` session cookie & SQLite WAL) and `src/v6_6/advisor.py` (`patch_profile_v66`).
- `src/v7_3/recommendations.py` builds on `src/v7_1/recommendations.py` → `src/v6_6/scoring.py` → `src/v6/engine.py`.
- `src/v7_3/financial_qa.py` reuses `src/v7/financial/engine.py` (exact 12-month Decimal reconciliation).
- `src/v7_3/rag_v73.py` wraps `src/v6_6/rag.py` → `src/v5/knowledge.py` (`multilingual-e5-small` + BM25).
- `src/v7_3/data_intelligence.py` reads `datasets/v4/directory.sqlite` via `src/v7_2/datasets_audit.py`.

---

## 3. Phase 7 — Safe, Reversible Cleanup Proposal (សំណើរៀបចំសម្អាតដោយសុវត្ថិភាព)

**Policy:** Zero files were permanently deleted. Today, all clutter is cleanly hidden via [`SmartRobor-Development.code-workspace`](../../SmartRobor-Development.code-workspace) and [`SmartRobor-Research.code-workspace`](../../SmartRobor-Research.code-workspace). If you later choose to archive leftover scratch folders, follow this exact risk-assessed table:

| Current Path | Proposed Action / Path | Reason | Runtime Dependencies | Risk Level | Safe to Archive? | Rollback Procedure |
|---|---|---|---|---|---|---|
| `.baseline-v4-temp`, `.test-v4-1`, `.test-v4-2`, `.v6-final-a/b/c`, `.v6-test-a/c` | Hidden in VS Code now; optional move to `backups/archived_scratch/` | Empty (`0` files) leftover scratch folders from old V4/V6 test runs | None | **Very Low** | **Yes** | Move folders back to `D:\AI-Research\` |
| `.v6-base-01` (`0.19 MB`, 3 files) | Hidden in VS Code now; optional move to `backups/archived_scratch/.v6-base-01` | Old V6 test SQLite scratch snapshot | None | **Very Low** | **Yes** | Move back from `backups/archived_scratch/` |
| `baseline-v6*.log`, `browser-v6.log`, `delivery-v6.log`, `eval-v6.log`, `models-v6.log`, `notebook-v6.log`, `v6-focus.log`, `v6-tests.log` | Hidden in VS Code now; optional move to `reports/v6/logs/` | Clutters root folder with 10 old V6 log files | None | **Very Low** | **Yes** | Move `*.log` back to root |
| `.pytest_cache`, `.ruff_cache`, `catboost_info` | Keep hidden via `.code-workspace` (auto-regenerated by tools) | Standard tool caches | Regenerated automatically | **Very Low** | **Yes (hide only)** | Re-run pytest / ruff |
| `.workbook/` (`404 MB`) | **KEEP IN PLACE** | Contains portable `ollama.exe`, `moc_fts.sqlite`, `projects.sqlite`, `smartrobor-v6.sqlite` | **CRITICAL runtime dependency** | **HIGH** | **NO — DO NOT MOVE** | N/A |
| `datasets/`, `models/`, `notebooks/`, `api/`, `src/`, `web/`, `config/` | **KEEP IN PLACE** | Active runtime + all 155 thesis notebooks + real datasets & models | **CRITICAL** | **HIGH** | **NO — DO NOT MOVE** | Restore from `backups/pre-v7_3_maintainability/` |
