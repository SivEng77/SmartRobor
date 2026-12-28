# Quick Start, Run & Testing Guide — SmartRobor AI V7.7.2 (មគ្គុទ្ទេសក៍ដំណើរការ និងសាកល្បង)

All commands run in **Windows PowerShell 5.1** from `D:\AI-Research` (`VERSION = 7.7.2`, `QUESTIONNAIRE_VERSION = V7.7.2-Q3`, `247` OpenAPI path keys preserved, all `169` notebooks portable via `src/core/paths.py`). Future Spring Boot integration reference: [`docs/integration/SMARTROBOR_AI_API_REFERENCE.md`](../integration/SMARTROBOR_AI_API_REFERENCE.md).

Run the automated suite with `.\.venv\Scripts\python.exe -m pytest -q`. Tests use `.workbook/pytest-tmp/` unless you set `PYTEST_DEBUG_TEMPROOT` or pass `--basetemp`. This avoids access errors in the shared Windows temporary directory. The workbook recalculation test requires a Windows desktop session with Microsoft Excel installed.

### Quick V7.7.2 Research-Integrity Evaluation, E2E & Verification Commands
```powershell
# Configure researcher admin token (fail-closed if unset; min 8 chars) — see .env.example
Set-Location D:\AI-Research
$env:SMARTROBOR_EVAL_ADMIN_TOKEN = "ReplaceWithStrongResearcherSecret"

# Start FastAPI server (port 8172)
# Participant Portal (14 screens, zero preselected ratings, 5-state missing-data UX): http://127.0.0.1:8172/evaluation
# Researcher Dashboard (7 tabs + multi-filters + bilingual empty state):              http://127.0.0.1:8172/evaluation/admin
.\.venv\Scripts\python.exe -m uvicorn api.main:app --host 127.0.0.1 --port 8172

# Run V7.7.0 + V7.7.1 + V7.7.2 regression tests (isolated tmp SQLite, keeps default DB in TEST mode with REAL = 0)
.\.venv\Scripts\python.exe -m pytest tests/test_v77.py tests/test_v771.py tests/test_v772.py -v

# Run full 5-viewport Chrome E2E workflow + screenshots + 12 consolidated reports/v7_7_2/
.\.venv\Scripts\python.exe scripts/v7_7_2_research_validation/run_e2e_and_generate_reports.py

# Regenerate OpenAPI integration reference & thesis/pilot docs
.\.venv\Scripts\python.exe scripts/v7_7_2_research_validation/generate_study_docs.py

# Run complete automated suite including live Ollama qwen3:4b tests (592 passed)
$env:V5_LIVE="1"; $env:V7_LIVE_OLLAMA="1"; .\.venv\Scripts\python.exe -m pytest -q
```

---

## 1. Start Local Ollama (`qwen3:4b` on Port `11434`)
*(Because Ollama is stored as a portable binary inside `.workbook\v5\local\ollama.exe`, do NOT type bare `ollama serve`.)*

```powershell
Set-Location D:\AI-Research
$env:OLLAMA_MODELS = "$PWD\models\v5\ollama"
$env:OLLAMA_NO_CLOUD = "1"
$env:OLLAMA_HOST = "127.0.0.1:11434"
$env:OLLAMA_NUM_PARALLEL = "1"
.\.workbook\v5\local\ollama.exe serve
```

**Check if Ollama is running & `qwen3:4b` is installed:**
```powershell
Invoke-RestMethod http://127.0.0.1:11434/api/tags | ConvertTo-Json -Depth 4
```

---

## 2. Start SmartRobor AI V7.3 FastAPI Server (Port `8172`)

Open a **second PowerShell window**:
```powershell
Set-Location D:\AI-Research
$env:LLM_PROVIDER = "ollama"
$env:OLLAMA_MODEL = "qwen3:4b"
.\.venv\Scripts\python.exe -m uvicorn api.main:app --host 127.0.0.1 --port 8172
```

Open in Chrome:
- **AI Business Assistant:** `http://127.0.0.1:8172/ui#assistant66`
- **V7.3 AI Diagnostics:** `http://127.0.0.1:8172/ui#status66`
- **15-Factor Recommendations:** `http://127.0.0.1:8172/ui#recommend66`
- **Business Plan Projects (V7/V7.1):** `http://127.0.0.1:8172/ui#projects7`
- **Interactive API Docs (Swagger):** `http://127.0.0.1:8172/docs`

---

## 3. Check System Health (FastAPI + Ollama Separately)

```powershell
Invoke-RestMethod http://127.0.0.1:8172/api/v7_3/health | ConvertTo-Json
Invoke-RestMethod http://127.0.0.1:8172/api/v7_3/llm/health | ConvertTo-Json
```

---

## 4. Test the AI from PowerShell (Khmer Chat & Concept Question)

```powershell
$session = New-Object Microsoft.PowerShell.Commands.WebRequestSession

# Turn 1: Budget + Reserve + Province + Top 3 in Khmer
$body1 = @{ message = "ខ្ញុំមានលុយ ៥០០០ ដុល្លារ នៅបាត់ដំបង ចង់ទុក ១០០០ ដុល្លារសម្រាប់បន្ទាន់ សូមណែនាំអាជីវកម្មចំនួន ៣"; use_llm = $false } | ConvertTo-Json
(Invoke-RestMethod -Uri http://127.0.0.1:8172/api/v7_3/chat -Method Post -ContentType "application/json; charset=utf-8" -Body ([Text.Encoding]::UTF8.GetBytes($body1)) -WebSession $session).answer

# Turn 2: Ask a financial concept question (preserves profile, explains break-even!)
$body2 = @{ message = "តើចំណុចរួចដើមមានន័យដូចម្តេច?"; use_llm = $false } | ConvertTo-Json
(Invoke-RestMethod -Uri http://127.0.0.1:8172/api/v7_3/chat -Method Post -ContentType "application/json; charset=utf-8" -Body ([Text.Encoding]::UTF8.GetBytes($body2)) -WebSession $session).answer
```

---

## 5. Run Automated Tests (Pytest)

**Fast V7.3 + Session Regression Tests (~35 seconds):**
```powershell
Set-Location D:\AI-Research
.\.venv\Scripts\python.exe -m pytest tests/test_v73.py tests/test_v72_sessions.py -v
```

**Full Offline Automated Suite (when Ollama is stopped):**
```powershell
Set-Location D:\AI-Research
Remove-Item Env:V5_LIVE -ErrorAction SilentlyContinue
$env:V7_LIVE_OLLAMA = "0"
.\.venv\Scripts\python.exe -m pytest -q
```

**Full Suite WITH Live Ollama (`qwen3:4b` running on port `11434`):**
```powershell
Set-Location D:\AI-Research
$env:V5_LIVE = "1"
$env:V7_LIVE_OLLAMA = "1"
.\.venv\Scripts\python.exe -m pytest -q
```

---

## 6. Run Benchmarks, Chrome Browser Tests & Research Notebooks

```powershell
# Performance + 1-to-50 user concurrency benchmark (server on 8172 must be running)
.\.venv\Scripts\python.exe scripts\v7_3_performance\run_benchmarks.py http://127.0.0.1:8172

# Real Chrome Playwright E2E test (desktop + mobile + fresh contexts)
.\.venv\Scripts\python.exe scripts\v7_3_performance\verify_browser_workflows.py http://127.0.0.1:8172 reports/v7_3/browser_results.json

# Open JupyterLab in the Research workspace to view notebooks 01–155
.\.venv\Scripts\python.exe -m jupyter lab notebooks
```

---

## 7. Switch Between VS Code Workspaces

- **Coding & Debugging:** `File → Open Workspace from File...` → `SmartRobor-Development.code-workspace`
- **Thesis & Notebooks:** `File → Open Workspace from File...` → `SmartRobor-Research.code-workspace`
