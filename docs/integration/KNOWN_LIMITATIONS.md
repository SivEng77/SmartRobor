# SmartRobor V8.0 — Known Limitations & Research Integrity Disclosures

---

## 1. Scientific & Research Integrity Boundaries (Mandatory)

| Area | Current Status | Requirement for All Clients & Services |
| --- | --- | --- |
| **Startup Profitability ML Prediction** | **DISABLED** (`profitability_prediction_enabled: false`) | Never display suitability scores as profit probabilities. Enforced in FastAPI, `RestFastApiAiClient`, `FastApiV75ResponseValidator`, and PostgreSQL `CHECK` constraints. |
| **Financial Feasibility Estimates** | **SIMULATED / ILLUSTRATIVE** (`simulatedEstimate: true`) | All startup costs, break-even calculations, and cash-flow projections are simulated Cambodian estimates unless backed by verified user quotes or fresh `market_benchmarks`. Always show the returned `disclaimer`. |
| **Emergency Reserve Protection** | **HARD CONSTRAINT** | `emergencyReserve` must never exceed `investmentBudget`, and available startup capital (`investmentBudget - emergencyReserve`) is enforced server-side. |
| **Cambodian Data Sources (MoC vs. OSM vs. Census)** | **STRICTLY SEPARATED** | MoC registered companies (`30,874`) have **no GPS coordinates** (`gps_fabricated: false`) and unverified operating status. OSM mapped businesses (`18,134`) reflect mapping coverage, not guaranteed demand. Never sum MoC and OSM into a single competitor total. |
| **Independent Human Evaluation (V7.7)** | **NOT AUTHORIZED FOR REAL FIELDWORK** (`REAL N = 0`) | Consumer app feedback (`ai_user_feedback`, `feedback_scope = 'APP_USER_FEEDBACK'`) is strictly isolated from the academic V7.7 evaluation database (`.workbook/v7_7/evaluation.sqlite`) and `/api/v7_7/*` endpoints. |

---

## 2. Lean Docker Container Limitations (`machine_learning/Dockerfile`)

The production-style `ai-service` Docker image installs lean runtime dependencies from `requirements-service.txt` and excludes heavy offline ML/browser packages:

| Feature | Lean Docker (`ai-service`) | Native Host Full Research `.venv` (`requirements.txt`) |
| --- | --- | --- |
| V7.5 Recommendations, Financial Scenarios, What-If, Risk, Market, Action Plan | **Supported** | **Supported** |
| V7.6 Bilingual Chat, NLU, BM25/RRF Hybrid RAG (lexical fallback) | **Supported** | **Supported (with dense E5 embeddings)** |
| V4/V7.3 Business Directory & MoC FTS5 Search | **Supported** | **Supported** |
| V7 17-Section Business Plan, SWOT, BMC | **Supported** | **Supported** |
| Document Exports: `JSON`, `DOCX`, `XLSX` | **Supported** | **Supported** |
| Document Exports: `PDF`, `Canvas PNG/PDF`, `SWOT PNG` | **Returns HTTP `503`** (Playwright/Chromium excluded from slim image) | **Supported** |
| Dense E5 Vector Embeddings & Qdrant (`sentence_transformers`, `torch`, `qdrant_client`) | **Unavailable** (degrades cleanly to BM25 lexical retrieval) | **Supported** |
| Local Ollama (`qwen3:4b`) | **Offline unless host Ollama is running & reachable** (falls back cleanly to deterministic grounded responses) | **Supported when Ollama is running** |

---

## 3. Operational & Scope Notes

1. **Cold-start FTS5 sidecar build in Docker:** On the very first request to `GET /api/v7_3/data/moc/search` or `POST /api/v7_5/market/analyze` after recreating a fresh `ai-service` container, FastAPI builds `.workbook/v7_3/moc_fts.sqlite` from the mounted read-only `datasets/v4/directory.sqlite` (~30–49s once over Windows VirtioFS); all subsequent calls are warm (~15–150 ms). Persisting `/app/.workbook` on a named Docker volume eliminates cold rebuilds across container restarts.
2. **V7 FastAPI export state:** FastAPI V7 binary exports (`docx`, `xlsx`, `json`) rely on the FastAPI V7 project stored in `/app/.workbook/v7/projects.sqlite` keyed by `fastapi_v7_project_id` + `fastapi_v7_token`. If `/app/.workbook` is recreated without a persistent volume, previously stored JSON plans in PostgreSQL remain readable (`GET /api/v1/ai/plans/{id}`), while re-exporting requires re-generating or re-syncing the V7 project.
3. **SSE Streaming Chat:** Synchronous turn-based `POST /api/v1/ai/conversations/{id}/messages` is implemented in V8.0; Server-Sent Events (SSE) streaming proxy is deferred to V8.1 if required by Flutter/React.
4. **Research-only ML tests:** 4 legacy regression tests in `machine_learning/tests/` assert `backups/pre-v7_*/backup_manifest.json` (excluded from SmartRobor Git) or exact `221` non-V7.7 route count (now `223` due to additive `/live` and `/ready` probes). All 50 functional V7.5/V7.6/runtime tests pass.
5. **Production Readiness Statement:** V8.0 backend integration is verified at the unit, contract, security, PostGIS integration, and local Docker E2E level, but **is not claimed production-ready** until TLS termination, production secret management, persistent `.workbook` volume/external object storage, rate limiting, load testing, and frontend (Flutter/React) V8.1 integration are completed.
