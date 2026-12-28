# Installation and reproduction

The checked environment uses Windows Python 3.12.10. Use the existing .venv. On a fresh local copy with the same private input files, create it once with `py -3.12 -m venv .venv` and install via `.\.venv\Scripts\python.exe -m pip install -r requirements.txt`. The full dependency list follows the existing Windows environment. requirements-service.txt covers the API only. Original datasets are required and never downloaded. Only load trusted original pickle files. The HTTP service does not load them.

From D:\AI-Research, run these tasks in order or use all. The launcher archives previous research artifacts before regeneration. Stop a separate running service before refreshing files to clear cached data.

```powershell
.\run.ps1 prepare
.\run.ps1 train
.\run.ps1 baseline
.\run.ps1 tests
.\run.ps1 evaluate
.\run.ps1 reports
.\run.ps1 smoke
.\run.ps1 serve
```

If scripts are restricted, invoke each trusted task with `powershell -NoProfile -ExecutionPolicy Bypass -File .\run.ps1 tests` replacing tests with the task. No persistent policy change is needed. Run tests with the service token unset. Set SMARTROBOR_TOKEN in the service process for private integration. Environment files are examples and are not implicitly loaded by the launcher.

Prepare audits and clusters the preserved POI extract. Train rebuilds the analytic table, cross-validation and metadata. Baseline refits clones of preserved pipelines. Evaluate benchmarks the service and exports contracts. Reports renders figures and executes notebook analyses in order. Smoke starts and stops a loopback worker. A new data release needs a new dataset_version and manual review of written interpretations. Never include private backups in a container build. Optional Compose requires a token and a local Docker engine.