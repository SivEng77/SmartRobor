# SmartRobor AI

**V7.7.2** · Business planning and financial feasibility research for Cambodian entrepreneurs

SmartRobor recommends business ideas, estimates startup costs and cash flow, and answers questions in Khmer and English. The evaluation portal collects feedback on these recommendations. Profitability prediction is disabled.

[Start here](docs/getting_started/start_here.md) · [Documentation](docs/README.md) · [Research status](docs/project/status.md) · [Release notes](docs/project/release_notes.md)

---

## Runtime, Environment & Docker Setup (Backend Integration)

### 1. Environment Configuration (`machine_learning/.env` & Optional `.env.research`)

Runtime configuration is centralized in [`src/core/settings.py`](src/core/settings.py) and split cleanly between application runtime ([`.env.example`](.env.example)) and optional academic research/evaluation ([`.env.research.example`](.env.research.example)).

1. **Create your local `.env` once (never commit `.env` or `.env.research`):**
   - **Windows PowerShell:**
     ```powershell
     Copy-Item machine_learning\.env.example machine_learning\.env
     ```
   - **macOS / Linux:**
     ```bash
     cp machine_learning/.env.example machine_learning/.env
     ```
   - **Optional research/evaluation mode:** Only when running V7.7 thesis evaluation or local research benchmarks, copy `.env.research.example` to `.env.research` and set `ENABLE_RESEARCH_MODE=true`. By default (`ENABLE_RESEARCH_MODE=false`), `.env.research` is not loaded and all normal AI endpoints run without it.
2. **Automatic Loading & Precedence:**
   - FastAPI (`api/main.py`) automatically loads `machine_learning/.env` regardless of the current working directory.
   - **Precedence rule:** OS and Docker Compose `environment:` variables **always override** values in `.env` and `.env.research`.
   - Keep Spring Boot / PostgreSQL secrets (`DB_PASSWORD`, `JWT_SECRET`, `AI_SERVICE_ENABLED`) strictly in `backend/.env` — never copy them into `machine_learning/.env`.
   - Both `.env` and `.env.research` are excluded from Git (`.gitignore`) and Docker images (`.dockerignore`).

#### Required & Optional Environment Variables

| File & Section | Variable | Default | Required | Notes |
| --- | --- | --- | --- | --- |
| `.env` · **01. Application** | `APP_ENV`, `ENABLE_RESEARCH_MODE` | `development`, `false` | Optional | Set `ENABLE_RESEARCH_MODE=true` only to opt in to `.env.research` |
| `.env` · **02. FastAPI** | `AI_SERVICE_HOST`, `AI_SERVICE_PORT` | `127.0.0.1`, `8172` | Optional | Docker overrides host to `0.0.0.0` |
| `.env` · **03. Security** | `SMARTROBOR_TOKEN`, `SMARTROBOR_REVIEW_TOKEN`, `V6_GATEWAY_SECRET`, `SMARTROBOR_V7_SESSION_SECRET` | *(empty)* | Optional | Leave empty locally to fail closed on privileged/gateway routes |
| `.env` · **04. Ollama & LLM** | `LLM_PROVIDER`, `LLM_TEMPERATURE`, `OLLAMA_BASE_URL`, `OLLAMA_MODEL`, `V71_OLLAMA_KEEP_ALIVE`, `GEMINI_API_KEY` | `ollama`, `0.2`, `http://127.0.0.1:11434`, `qwen3:4b`, `15m`, *(empty)* | Optional | Docker overrides `OLLAMA_BASE_URL` to `http://host.docker.internal:11434` |
| `.env` · **05. RAG** | `ENABLE_RAG`, `V5_RATE_LIMIT` | `true`, `120` | Optional | Validated boolean (`true`/`false`) and positive integer |
| `.env` · **06. Paths** | `SMARTROBOR_ROOT`, `SMARTROBOR_DATASETS_DIR`, `SMARTROBOR_MODELS_DIR`, `V6_DB`, `V7_PROJECTS_DB` | *(empty)*, `.workbook/...` | `DATASETS_DIR` in Docker | Docker sets `SMARTROBOR_DATASETS_DIR=/data/datasets` |
| `.env` · **07. Performance** | `LLM_TIMEOUT_SECONDS`, `V71_LLM_TIMEOUT_SECONDS`, `V71_JOB_MAX_WORKERS`, `OMP_NUM_THREADS` | `60`, `30`, `2`, `2` | Optional | Validated numeric ranges |
| `.env` · **08. Logging** | `LOG_LEVEL` | `INFO` | Optional | Validated level (`DEBUG`..`CRITICAL`) |
| `.env.research` · **Research & Eval** | `SMARTROBOR_RESEARCH_TOKEN`, `SMARTROBOR_EVAL_DB_PATH`, `SMARTROBOR_EVAL_ADMIN_TOKEN`, `SMARTROBOR_EVAL_SESSION_TTL_HOURS`, `SMARTROBOR_RESEARCHER_*`, `V65_*`, `V7_LIVE_OLLAMA` | *(optional / fail-closed)* | Optional | Loaded ONLY when `ENABLE_RESEARCH_MODE=true`; keep personal metadata out of `.env.research.example` |

### 2. Runtime Versions & Dependencies

- **Python:** `3.12` (`python:3.12-slim` in [`Dockerfile`](Dockerfile)).
- **Lean Runtime Requirements:** [`requirements-service.txt`](requirements-service.txt) pins FastAPI (`0.168.4`), `python-dotenv` (`1.2.4`), Uvicorn (`0.58.0`), Pydantic (`2.14.4`), NumPy, Pandas, SciPy, scikit-learn, Shapely, PyProj, and document/BM25 utilities without heavy notebook/training wheels (XGBoost, LightGBM, CatBoost, Playwright, Matplotlib, Sentence-Transformers).
- **Full Research/Training Requirements:** [`requirements.txt`](requirements.txt) (and [`requirements-v5.txt`](requirements-v5.txt)) are required only when running offline research scripts, GBDT audits, or local embedding/PDF export tasks.

### 3. Native Local Startup — Windows PowerShell & macOS/Linux (Port `8172`)

From `machine_learning/`:

- **Windows PowerShell (setup once + run):**
  ```powershell
  Copy-Item .env.example .env   # if .env does not exist yet
  python -m venv .venv
  .\.venv\Scripts\python.exe -m pip install -r requirements-service.txt
  # Option 1 — helper script (defaults to 127.0.0.1:8172)
  .\run.ps1 -Task serve
  # Option 2 — direct uvicorn (automatically loads machine_learning/.env)
  .\.venv\Scripts\python.exe -m uvicorn api.main:app --host 127.0.0.1 --port 8172
  ```
- **macOS / Linux:**
  ```bash
  cp .env.example .env          # if .env does not exist yet
  python3.12 -m venv .venv
  .venv/bin/python -m pip install -r requirements-service.txt
  .venv/bin/python -m uvicorn api.main:app --host 127.0.0.1 --port 8172
  ```
- If you store the external ML dataset bundle outside `machine_learning/datasets/`, set `SMARTROBOR_DATASETS_DIR` in `.env` or your shell environment before launching `uvicorn`.
- If a **Dockerized Spring Boot backend on Linux** needs to call a host-run FastAPI server via `host.docker.internal:8172`, pass `-BindHost 0.0.0.0` (or `AI_SERVICE_HOST=0.0.0.0`) on a trusted local network only.

Open the [assistant](http://127.0.0.1:8172/ui#assistant66), [participant portal](http://127.0.0.1:8172/evaluation), or [API explorer](http://127.0.0.1:8172/docs). See the [run guide](docs/getting_started/run_and_test.md) for Ollama and researcher access. Keep evaluation in TEST mode for demonstrations.

### 4. Docker Startup (Standalone or Root Stack)

`machine_learning/Dockerfile` builds cleanly from Git-tracked runtime files (non-root UID `10001`, port `8172`, `SMARTROBOR_DATASETS_DIR=/data/datasets`) and **never embeds `.env` or private ML datasets into images**. Both root [`compose.yaml`](../compose.yaml) and standalone [`machine_learning/compose.yaml`](compose.yaml) load `machine_learning/.env` via `env_file` (optional when absent) and apply container overrides (`AI_SERVICE_HOST=0.0.0.0`, `SMARTROBOR_DATASETS_DIR=/data/datasets`, `OLLAMA_BASE_URL=http://host.docker.internal:11434`).

- **With the Full SmartRobor Stack (from repository root — recommended):**
  - Windows PowerShell:
    ```powershell
    $env:ML_DATASETS_DIR="C:\path\to\smartrobor-ml-datasets"
    docker compose -f compose.yaml -f compose.ai.yaml up -d --build
    ```
  - macOS / Linux:
    ```bash
    ML_DATASETS_DIR=/path/to/smartrobor-ml-datasets docker compose -f compose.yaml -f compose.ai.yaml up -d --build
    ```
  [`compose.ai.yaml`](../compose.ai.yaml) starts `ai-service` and automatically configures Spring Boot `backend` to call `http://ai-service:8172` over internal Docker DNS.
- **Standalone FastAPI Container (from `machine_learning/`):**
  ```powershell
  $env:ML_DATASETS_DIR="C:\path\to\smartrobor-ml-datasets"
  docker compose up -d --build
  ```

### 4. Runtime Dataset Manifest & Provisioning

Large and team-managed datasets are excluded by [`machine_learning/.gitignore`](.gitignore) and provisioned externally via read-only volume mounts (`ML_DATASETS_DIR` -> `/data/datasets:ro`) or native `SMARTROBOR_DATASETS_DIR`.

| Artifact (relative path) | Required For | Source | Provisioning Method |
| --- | --- | --- | --- |
| `datasets/processed/business_market_analysis_simulated.csv` | `POST /api/v7_5/recommend`, catalog & benchmark engine | Team ML dataset bundle | External `:ro` mount (`ML_DATASETS_DIR`) or `SMARTROBOR_DATASETS_DIR` |
| `datasets/processed/economic_census_clean.csv` | `POST /api/v7_5/recommend`, provincial census baselines | Team ML dataset bundle | External `:ro` mount (`ML_DATASETS_DIR`) or `SMARTROBOR_DATASETS_DIR` |
| `datasets/processed/poi_clean.csv` | `POST /api/v7_5/recommend`, OSM spatial competitor density | Team ML dataset bundle | External `:ro` mount (`ML_DATASETS_DIR`) or `SMARTROBOR_DATASETS_DIR` |
| `datasets/raw/economic_census_2022.sqlite` | `POST /api/v7_5/recommend`, Economic Census 2022 SQL queries | Team ML dataset bundle | External `:ro` mount (`ML_DATASETS_DIR`), opened read-only |
| `datasets/v4/directory.sqlite` | `POST /api/v7_5/recommend`, MoC business directory intelligence | Team ML dataset bundle | External `:ro` mount (`ML_DATASETS_DIR`), opened read-only |
| `datasets/processed/v6_5/taxonomy.json` | `POST /api/v7_5/recommend`, bilingual opportunity taxonomy | Team ML dataset bundle | External `:ro` mount (`ML_DATASETS_DIR`) or `SMARTROBOR_DATASETS_DIR` |
| `datasets/v2/grid.csv` | Legacy `/api/v2/*` spatial endpoints only (optional) | Team ML dataset bundle | Optional external dataset |
| `datasets/v5/index-v1/records.json`, `datasets/processed/v6_5/vectors.npy`, `models/v5/e5/model.safetensors` | Optional RAG vector retrieval (`include_rag_evidence=true`) | Team ML dataset / model bundle | Optional external mount; service degrades gracefully when absent |
| `datasets/v3/points.csv`, `datasets/v5/questions.json`, `config/*.json`, `reports/v2..v4/*.csv` | Startup metadata & tracked evaluation fixtures | Git-tracked in this repository | Copied into the Docker image automatically |

**Preparation & Mounting Rules:**
- Obtain the authorized dataset directory from the SmartRobor ML team (`processed/`, `raw/`, `v4/`).
- Set `ML_DATASETS_DIR` to either the folder containing `processed/`, `raw/`, `v4/` directly or its parent folder containing `datasets/`.
- **Do not create 0-byte or synthetic placeholder files:** [`src/core/runtime_assets.py`](src/core/runtime_assets.py) checks `st_size > 0` and rejects empty files.

### 5. Liveness, Health, Readiness & Missing-Artifact Behavior

| Endpoint | Datasets Provisioned | Datasets Missing / Empty | Purpose |
| --- | --- | --- | --- |
| `GET /live` | `200 OK` (`{"status":"alive"}`) | `200 OK` (`{"status":"alive"}`) | Process liveness only |
| `GET /health` | `200 OK` (`status: "healthy"`, `ready: true`) | `200 OK` (`status: "degraded"`, `engine: "datasets_missing"`, `ready: false`) | Diagnostics & Spring Boot `/api/v1/ai/health` |
| `GET /ready` | `200 OK` (`ready: true`) | `503 Service Unavailable` (`ready: false`, relative `missing_artifacts`) | Docker `HEALTHCHECK` readiness gate (zero inference cost) |
| `POST /api/v7_5/recommend` | `200 OK` (real V7.5 recommendations) | `503 Service Unavailable` (fail-closed; no raw host paths or fake data) | Spring Boot idea generation endpoint |
| `POST /api/v7_5/profile/validate` | `200 OK` / `422` on invalid input | `200 OK` / `422` on invalid input | Static Pydantic V7.5 profile schema check |

### 6. V7.5 Recommendation Request Example (Synthetic)

Matches `RecommendRequestV75` / `UserProfileV75` (`api/v75.py`, `src/v7_5/profiling.py`) and Spring Boot's `FastApiRecommendRequest`:

```bash
curl -X POST http://127.0.0.1:8172/api/v7_5/recommend \
  -H "Content-Type: application/json" \
  -d '{
    "profile": {
      "province": "Phnom Penh",
      "latitude": 11.5564,
      "longitude": 104.9282,
      "preferred_language": "en",
      "investment_budget": 2500.0,
      "emergency_reserve": 500.0,
      "currency": "USD",
      "premises": "rent",
      "work_commitment": "full_time",
      "available_hours_per_week": 45.0,
      "risk_tolerance": "moderate",
      "skills": ["barista", "customer service"],
      "goals": ["stable monthly income"],
      "business_modes": ["physical", "online"]
    },
    "top_n": 3,
    "include_rag_evidence": false
  }'
```

### 7. Spring Boot Integration Configuration

- **Native backend + Native FastAPI:** `AI_SERVICE_URL=http://127.0.0.1:8172` (default in `backend/.env.example`).
- **Docker backend + Host FastAPI:** Root [`compose.yaml`](../compose.yaml) sets `AI_SERVICE_URL=http://host.docker.internal:8172`.
- **Docker backend + Docker FastAPI:** Root [`compose.ai.yaml`](../compose.ai.yaml) sets `AI_SERVICE_URL=http://ai-service:8172`.
- **Disable AI integration:** Set `AI_SERVICE_ENABLED=false` in `backend/.env`.

---

## Find Your Research Work

| Task | Start here |
| --- | --- |
| Develop the application | [Development workspace](SmartRobor-Development.code-workspace) · [API](api/) · [Python modules](src/) · [Web interface](web/) |
| Understand the system | [Architecture](docs/architecture/overview.md) · [AI workflow](docs/architecture/ai_workflow.md) · [API reference](docs/integration/SMARTROBOR_AI_API_REFERENCE.md) |
| Run an experiment | [Research workspace](SmartRobor-Research.code-workspace) · [Scripts](scripts/README.md) · [Notebook index](notebooks/README.md) |
| Check the evidence | [Dataset registry](docs/datasets/registry.md) · [Model registry](docs/machine_learning/registry.md) · [Reports](reports/) |
| Prepare for evaluation | [Pilot readiness](reports/v7_7_2/FINAL_PILOT_READINESS_REPORT.md) · [Study materials](docs/thesis/human_evaluation/) |

---

## Testing

- **Runtime asset, readiness & V7.5 contract regression tests (works on clean Git checkouts without external datasets):**
  ```powershell
  .\.venv\Scripts\python.exe -m pytest -v tests/test_runtime_assets_and_readiness.py
  ```
- **Full research test suite (requires external ML datasets and full `requirements.txt`):**
  ```powershell
  .\.venv\Scripts\python.exe -m pytest -q
  ```
- **API smoke script:**
  ```powershell
  .\run.ps1 -Task smoke
  ```

The workbook recalculation test uses desktop Excel. Live Ollama tests are opt-in. The [testing guide](docs/getting_started/run_and_test.md) includes the commands for both.

Keep `.workbook/` intact during research runs. It contains the local evaluation database and runtime files alongside temporary artifacts.

---

## Troubleshooting

| Symptom | Cause | Resolution |
| --- | --- | --- |
| `ai-service` Docker container stays `unhealthy` | `GET /ready` returned `503` because one or more of the 6 required datasets are missing from `/data/datasets` | Check `curl.exe -s http://127.0.0.1:8172/health` to inspect `missing_artifacts`, then mount the team dataset folder via `ML_DATASETS_DIR`. |
| `POST /api/v7_5/recommend` returns `503` | External ML datasets are not provisioned or are 0-byte placeholders | Provision the real team dataset bundle via `ML_DATASETS_DIR` / `SMARTROBOR_DATASETS_DIR`. |
| `POST /api/v7_5/recommend` returns `422` | Strict Pydantic schema validation rejected field name/value | Check `province` (25 official Cambodia jurisdictions), `top_n` (`1,2,3,5,10`), `risk_tolerance` (`low/moderate/high`), `business_modes` (`online/physical/home_based/mobile`), and coordinates (`lat 9.5..15.0`, `lon 102.0..108.0`). |
| `PermissionError` or read-only SQLite failure | Attempted write on `:ro` volume mount | SQLite dataset readers use `open_sqlite_readonly()` (`mode=ro&immutable=1`); ensure runtime cache `.workbook/` stays writable inside `/app/.workbook`. |
| `ModuleNotFoundError: No module named 'catboost'` during offline audit | Research GBDT library called from lean runtime image | Install [`requirements.txt`](requirements.txt) in a local research `.venv` when running offline ML training/audit scripts. |
| `ValueError: OLLAMA_BASE_URL must be an http:// URL...` | Unsupported host/scheme configured for Ollama | Use `http://127.0.0.1:11434` locally or `http://host.docker.internal:11434` in Docker (external non-loopback hosts are blocked for SSRF safety). |
| Docker `ai-service` reports Ollama offline (`http://host.docker.internal:11434/api/`) | Host Ollama daemon is stopped or bound only to `127.0.0.1` | FastAPI stays healthy in deterministic fallback mode; to enable host Ollama from Docker, bind Ollama to `0.0.0.0:11434` (`OLLAMA_HOST=0.0.0.0`) on a trusted local network. |
| Settings in `.env` appear ignored inside Docker | Docker Compose `environment:` intentionally takes precedence over `env_file` | Override via Compose env vars (e.g., `DOCKER_OLLAMA_BASE_URL`, `ML_DATASETS_DIR`) rather than editing container overrides in `.env`. |
