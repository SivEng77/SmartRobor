# SmartRobor AI V7.7.0 — Rollback Instructions to V7.6.2

Backup location: `D:\AI-Research\backups\pre-v7_7\` (verified via `backup_manifest.json`).

## Steps to Restore V7.6.2 Cleanly
1. Stop any running uvicorn instance on ports 8171/8172.
2. Restore backed-up directories from `backups/pre-v7_7/`:
   - `api/` (removes `api/v77.py` and V7.7 mount lines from `api/main.py` & `api/dashboard.py`)
   - `src/v7_6/` (restores pre-V7.7 `entity_extractor.py`)
   - `web/` (removes `evaluation.html`, `evaluation_admin.html`, `eval_v77.css`, `eval_portal.js`, `eval_admin.js`)
   - `tests/` and root `*.md` documentation
3. Optionally archive `src/v7_7/`, `config/v77.json`, `.workbook/v7_7/`, `docs/thesis/human_evaluation/`, and `reports/v7_7/` without touching `datasets/`, `models/`, `notebooks/`, or `reports/v7_6_2/`.
4. Re-run `.\.venv\Scripts\python.exe -m pytest -q` to confirm baseline V7.6.2 passes.
