# SmartRobor V8.0 — Backend Integration Architecture

> **Scope:** Spring Boot 4.2.0 (Java 21) + FastAPI AI Microservice (`machine_learning/`, V7.7.2) + PostgreSQL 16 / PostGIS 3.4  
> **Research Reference:** `D:\AI-Research` (preserved read-only, untouched)  
> **Application Workspace:** `D:\Thesis-AUB\SmartRobor`

---

## 1. System Architecture

```mermaid
flowchart LR
    subgraph Clients["SmartRobor Clients (Future V8.1 Wiring)"]
        FL["Flutter Mobile App<br/>(mobile_app/)"]
        RC["React Web / Admin App<br/>(web_app/)"]
    end

    subgraph Core["Spring Boot Core Backend (backend/, :8080)"]
        SEC["JWT Auth & RBAC<br/>SecurityConfig + JwtAuthenticationFilter"]
        CTRL["V8.0 AI REST Controllers<br/>/api/v1/ai/** + /api/v1/projects/**"]
        SVC["V8.0 Services & Validators<br/>Ownership + Idempotency + Scientific Invariants"]
        HTTP["RestFastApiAiClient<br/>Fast Client (10s) + Long Client (45s)"]
    end

    subgraph Data["PostgreSQL 16 + PostGIS 3.4 (:5433 -> :5432)"]
        V1["14 Core V1 Tables<br/>users, business_projects, ai_business_ideas, ..."]
        V2["8 Additive V2 AI Tables<br/>user_business_profiles, ai_recommendation_runs,<br/>ai_financial_simulations, ai_risk_assessments,<br/>ai_conversations, ai_chat_messages,<br/>ai_business_plans, ai_user_feedback"]
    end

    subgraph AI["FastAPI AI Microservice (machine_learning/, :8172)"]
        API["FastAPI V2/V4/V7/V7.1/V7.3/V7.5/V7.6"]
        ASSETS["Externalized Read-Only Datasets<br/>SMARTROBOR_DATASETS_DIR (/data/datasets:ro)"]
        RAG["BM25 + Optional E5/Qdrant RAG"]
        LLM["Optional Local Ollama (qwen3:4b)<br/>Deterministic Fallback when Offline"]
    end

    FL -->|Bearer JWT| SEC
    RC -->|Bearer JWT| SEC
    SEC --> CTRL --> SVC
    SVC -->|JPA + Hibernate validate| V1
    SVC -->|JPA + Hibernate validate| V2
    SVC --> HTTP
    HTTP -->|Internal HTTP / Docker DNS ai-service:8172| API
    API --> ASSETS
    API --> RAG
    API -.->|Optional use_llm=true| LLM
```

---

## 2. Repository Audit Summary (Phase 1)

Before writing V8.0 integration code, `D:\Thesis-AUB\SmartRobor\machine_learning` was compared byte-for-byte (SHA-256) against `D:\AI-Research` (read-only):

- **Core parity:** `1,519` core files matched `D:\AI-Research` V7.7.2 identically; `28` files were already upgraded on `chore/docker-setup` for Docker reproducibility and externalized datasets, and `2` runtime-asset files were added (`src/core/runtime_assets.py`, `tests/test_runtime_assets_and_readiness.py`).
- **Preservation:** No existing team commits, Git branches (`main`, `develop`, `staging`, `admin-dashboard`, `feat/planning-monitoring`, `machine-learning`, `chore/docker-setup`), Docker volumes (`smartrobor_smartrobor_postgis_data`), or `D:\AI-Research` files were overwritten or deleted.
- **Integration Bugs Discovered & Fixed in V8.0:**
  1. `backend/pom.xml`: Quoted Surefire `-javaagent` path so Windows user home directories containing spaces no longer crash JVM forks.
  2. `machine_learning/src/core/runtime_assets.py`: Restricted repo-directory fallback under `SMARTROBOR_DATASETS_DIR` strictly to the two Git-tracked fixtures (`datasets/v3/points.csv`, `datasets/v5/questions.json`), ensuring fail-closed readiness behavior even when local datasets exist alongside external overrides.
  3. `machine_learning/src/core/__init__.py`: Resolved `ROOT` directly via `resolve_project_root()` to eliminate a circular import with `src/directory.py`.
  4. `machine_learning/src/v5/knowledge.py`: Routed `datasets/v5/index-v1/records.json` through `resolve_dataset_path()` so `/api/v7_6/rag/search` and `/api/v7_6/diagnostics` work cleanly in Docker with `/data/datasets:ro`.
  5. `machine_learning/src/v7_3/data_intelligence.py`: Routed `inspect_entity_matching_candidates()` through `open_sqlite_readonly()`.
  6. `machine_learning/src/v7/market/intelligence.py`: Optimized provincial MoC sampling and activity aggregation queries (reducing Docker VirtioFS runtime from ~41.6s to sub-second).
  7. `machine_learning/api/v7.py` & `api/v71.py`: Converted missing optional Playwright/Chromium `RuntimeError` into HTTP `503 Service Unavailable` instead of HTTP `500`.

---

## 3. Spring Boot Module Layout

| Package | Responsibility |
| --- | --- |
| `com.smartrobor.backend.ai.config` | `AiServiceProperties`, `AiClientConfig` (`aiServiceRestClient` 10s read timeout, `aiLongRunningRestClient` 45s read timeout) |
| `com.smartrobor.backend.ai.client` | `FastApiAiClient`, `RestFastApiAiClient` (strict snake_case contracts, HTTP status translation, scientific invariant enforcement) |
| `com.smartrobor.backend.ai.model` | 8 JPA entities mapped to PostgreSQL V2 tables (`ddl-auto=validate`) |
| `com.smartrobor.backend.ai.repository` | 8 Spring Data JPA repositories with owner-scoped and idempotent lookup queries |
| `com.smartrobor.backend.ai.service` | `AiDecisionSupportService`, `AiMarketDirectoryService`, `AiAssistantService`, `AiBusinessPlanService` |
| `com.smartrobor.backend.ai.controller` | `AiHealthController`, `AiDecisionSupportController`, `AiMarketDirectoryController`, `AiAssistantController`, `AiBusinessPlanController` |
| `com.smartrobor.backend.planning.idea` | Preserved SP1-05 project-scoped AI idea generation (`POST /api/v1/projects/{projectId}/ideas/generate`) |

---

## 4. Security & Reliability Guarantees

- **Authentication:** Every `/api/v1/ai/**` endpoint requires a valid Spring Boot Bearer JWT (`SecurityConfig.anyRequest().authenticated()`), with live account status verification (`SUSPENDED` accounts rejected).
- **Ownership & Cross-User Isolation:**
  - Profiles, recommendation runs, financial simulations, risk assessments, conversations, chat messages, business plans, and feedback are strictly scoped to `AuthenticatedUser.id()`.
  - Accessing another user's saved AI resource returns `403 Forbidden`.
  - Linking a `projectId` verifies `business_projects.entrepreneur_id == userId` in both Java (`OwnedProjectLoader`) and PostgreSQL (`fn_enforce_v8_ai_ownership()` trigger).
- **Server-Side FastAPI Session Isolation:**
  - Each `ai_conversations` record generates a 64-hex `fastapi_session_token` sent server-side as `Cookie: sr6=<token>` to FastAPI `/api/v7_6/chat` and **never exposed** in any REST response.
  - Each `ai_business_plans` record stores a server-minted `X-V7-Token` and FastAPI V7 project ID strictly server-side for SWOT/Canvas updates and binary exports.
- **Idempotency:** Optional `requestKey` (body or `X-Request-Key` header) prevents duplicate DB writes and redundant FastAPI calls on retries for recommendations, financial simulations, chat turns, and business plan generation.
- **Zero Mock Fallback & Fail-Closed:** If FastAPI is disabled, unreachable, timed out, or missing datasets (`503`), Spring Boot returns `503 Service Unavailable` — never synthetic/mock recommendations.
- **Research Integrity Invariants:**
  - `profitability_prediction_enabled` is enforced as `false` in Java (`RestFastApiAiClient`, `FastApiV75ResponseValidator`) AND in PostgreSQL `CHECK` constraints.
  - Financial outputs are explicitly marked `simulatedEstimate = true` with mandatory disclaimers.
  - Consumer app feedback (`ai_user_feedback`) is permanently tagged `feedback_scope = 'APP_USER_FEEDBACK'` and kept strictly separate from the independent V7.7 thesis human evaluation study (`/api/v7_7/*`).
