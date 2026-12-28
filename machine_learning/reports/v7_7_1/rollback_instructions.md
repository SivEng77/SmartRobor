# SmartRobor AI V7.7.1 — Rollback Instructions to V7.7.0

Recoverable backup: `D:\AI-Research\backups\pre-v7_7_1\` (`backup_manifest.json`).

1. Stop any running uvicorn instance on port `8172`.
2. Restore `api/`, `src/v7_7/`, `config/v77.json`, `web/`, `tests/test_v77.py`, `docs/thesis/human_evaluation/`, and root `*.md` from `backups/pre-v7_7_1/`.
3. Archive `tests/test_v771.py` and `reports/v7_7_1/` without modifying `datasets/`, `models/`, `notebooks/`, or `reports/v7_7/`.
4. Run `.\.venv\Scripts\python.exe -m pytest -q` to verify baseline V7.7.0 (`535 passed`).
