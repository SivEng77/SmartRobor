# SmartRobor V8.0 — Integration & Regression Test Report

> **Date:** 2026-12-30  
> **Workspace:** `D:\Thesis-AUB\SmartRobor` (branch `chore/docker-setup`, uncommitted working tree)  
> **Environment:** Windows 11, Java 21.0.12.1 LTS, Spring Boot 4.2.0, Python 3.12.10, Docker 29.10.2, PostGIS 16-3.4 (`postgis/postgis:16-3.4`)

---

## 1. Executive Test Matrix (Mocked vs. Live Integration Clearly Separated)

| Suite | Type | Passed | Failed | Skipped | Blocked | Notes |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| **Spring Boot Baseline (pre-V8.0)** | Unit + Security + PostGIS Testcontainers (mocked FastAPI) | 231 | 0 | 0 | 0 | Recorded before V8.0 changes (after quoting Surefire `-javaagent` in `backend/pom.xml`) |
| **Spring Boot Full Suite (post-V8.0)** | Unit + Contract + Security + PostGIS Testcontainers (mocked FastAPI) | **246** | **0** | **1** | **0** | `231` preserved + `15` new V8.0 tests (`V8FastApiAiClientContractTest`: 7, `V8AiWebSecurityTest`: 4, `V8AiIntegrationTest`: 4); `1` opt-in live E2E test skipped in offline mode |
| **Live Spring Boot → Docker FastAPI → PostGIS E2E** (`V8LiveFastApiEndToEndTest -Dsmartrobor.live.ai=true`) | **LIVE** HTTP + **LIVE** Docker `ai-service` (`:8172`) + **LIVE** PostGIS 16-3.4 | **1** | **0** | **0** | **0** | Covered 15 real API calls in one end-to-end flow including Khmer/English recommendations, financials, what-if, risk, market, 25 provinces, MoC search, chat memory, NLU, RAG, 17-section V7 plan, SWOT, BMC, and binary DOCX/XLSX/JSON exports |
| **ML Runtime Assets & Readiness** (`tests/test_runtime_assets_and_readiness.py`) | Python FastAPI runtime tests | **7** | **0** | **0** | **0** | Improved from baseline `3 passed / 4 failed` after fixing `resolve_dataset_path` external override fallback |
| **ML Research Regressions** (`test_v75.py`, `test_v751.py`, `test_v76.py`, `test_v762.py`) | Python AI/NLP/RAG regression suite | **50** | **4** | **1** | **0** | All 50 functional AI/NLU/financial/RAG tests passed; 4 failures are research-only checks for excluded `backups/pre-v7_*/backup_manifest.json` (3) and exact `221` non-V7.7 route count (now `223` due to additive `/live` + `/ready`); 1 live Ollama test skipped (Ollama offline) |
| **Docker Health & Non-Destructive PostGIS V2 Upgrade** | **LIVE** Docker Compose verification | **PASS** | **0** | **0** | **0** | `smartrobor-postgis-1` healthy (`22` tables verified, existing volume preserved), `smartrobor-ai-service-1` healthy (`/ready` `200 OK`, `/health` `healthy`), `smartrobor-web_app-1` healthy |
| **Live Ollama (`qwen3:4b`)** | Optional local GPU LLM | 0 | 0 | 0 | **1** | Blocked only because local Ollama daemon on `127.0.0.1:11434` was offline during run; FastAPI verified clean deterministic fallback (`generation_mode: "deterministic_fallback"`) |

---

## 2. Detailed Coverage Breakdown (Phase 7 Categories)

1. **Existing Backend Tests:** `231 / 231` passed (`AuthServiceTest`, `BusinessProjectServiceTest`, `Feature01PlanningIntegrationTest`, `Feature01WebSecurityTest`, `ProjectConcurrencyIntegrationTest`, `AiBusinessIdeaIntegrationTest`, `AiBusinessIdeaWebSecurityTest`, `AiIdeaGenerationIntegrationTest`, `RestFastApiAiClientTest`, `FastApiV75ResponseValidatorTest`, `CorsWebSecurityTest`, `JwtServiceTest`, `IsolatedTestDatabaseValidatorTest`, `BackendApplicationTests`).
2. **AI Contract Tests (`V8FastApiAiClientContractTest`, 7 passed):**
   - `chatV76` forwards per-conversation `Cookie: sr6=<64-hex>` and enforces `profitability_prediction_enabled == false`.
   - Upstream response claiming `profitability_prediction_enabled: true` is rejected with `502 BadGatewayException`.
   - FastAPI `422` validation errors translate cleanly to `400 BadRequestException`.
   - Binary `DOCX` export preserves filename/MIME type; missing Playwright `PDF` export maps `503` cleanly to `ServiceUnavailableException`.
   - Unsupported export format rejected with `400`.
   - Disabled AI flag (`app.ai.enabled=false`) fails closed with `503`.
   - MoC search query parameter forwarding preserves `gps_fabricated: false`.
3. **Authentication, Security & Validation Tests (`V8AiWebSecurityTest`, 4 passed):**
   - Unauthenticated requests to all V8 endpoints return `401 Unauthorized`.
   - `SUSPENDED` accounts are blocked even with a structurally valid JWT.
   - Negative `investmentBudget`, blank chat messages, and out-of-range `availableHoursPerWeek` fail Bean Validation with `400 Bad Request` and structured `fieldErrors`.
   - Binary export response sets `Content-Disposition: attachment` and `Cache-Control: no-store`; downstream unavailability maps to `503`.
4. **Database Integration, User Isolation, Invalid Budgets & Khmer/English Tests (`V8AiIntegrationTest`, 4 passed on real PostGIS 16-3.4):**
   - Hibernate `ddl-auto=validate` validates all **22** tables (14 V1 + 8 V2) on startup (`BackendApplicationTests`).
   - Emergency reserve exceeding investment budget rejected with `400 Bad Request` on both profile and financial simulation endpoints.
   - `X-Request-Key` idempotency prevents duplicate recommendation runs and duplicate chat turns without re-invoking FastAPI.
   - Cross-user isolation verified with `403 Forbidden` across recommendations, financial simulations, conversations (`GET`, `POST /messages`, `DELETE`), and business plan exports.
   - Khmer (`km`) and English (`en`) chat turns persist cleanly in PostgreSQL with server-side `sr6` session tokens omitted from API JSON responses.
   - Consumer feedback persists with `feedbackScope = "APP_USER_FEEDBACK"`.
5. **AI Timeout & Unavailable-Service Tests (`RestFastApiAiClientTest` + `V8FastApiAiClientContractTest`):**
   - Connect timeout, read timeout, connection refused, HTTP `503`, and malformed JSON verified to return `503 Service Unavailable` or `502 Bad Gateway` with zero mock substitution.
6. **Real End-to-End API Test (`V8LiveFastApiEndToEndTest`, 1 comprehensive test passed in 56.35s):**
   - Verified live Spring Boot → live Docker `smartrobor-ai-service-1` (`:8172`) → live PostGIS 16-3.4 persistence across health, diagnostics, recommendations, financial scenarios, what-if, risk assessment, market analysis, 25 provinces, MoC search, Khmer multi-turn chat, NLU, RAG (`rrf_filtered`), 17-section V7 business plan, SWOT, Business Model Canvas, and binary `DOCX`, `XLSX`, and `JSON` exports.

---

## 3. Verification Commands

```powershell
# 1. Full deterministic Spring Boot suite (unit + security + contract + PostGIS Testcontainers)
cd backend
.\mvnw.cmd test

# 2. Live Spring Boot -> Docker FastAPI -> PostGIS E2E test (requires ai-service running on :8172)
.\mvnw.cmd test '-Dtest=V8LiveFastApiEndToEndTest' '-Dsmartrobor.live.ai=true'

# 3. ML runtime asset & readiness regression tests
cd ..\machine_learning
& "D:\AI-Research\.venv\Scripts\python.exe" -m pytest -v tests/test_runtime_assets_and_readiness.py
```
