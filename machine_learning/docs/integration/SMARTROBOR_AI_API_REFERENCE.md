# SmartRobor AI — Future Integration API Reference (V7.7.2)

> **Auto-generated from live FastAPI OpenAPI specification (`api.main:app`)**  
> **Application Version:** `7.7.2`  
> **Questionnaire Version:** `V7.7.2-Q3`  
> **Total OpenAPI Path Keys:** `247` (`258` HTTP operations)  
> **Scope Notice:** This document prepares the existing FastAPI AI microservice contract for future **Spring Boot** backend and **Flutter** mobile integration. **No Spring Boot, Flutter, or PostgreSQL code has been implemented in V7.7.2.**

---

## 1. Integration Architecture Boundary (FastAPI AI Microservice)

When integrating SmartRobor AI into the future production stack (`Flutter Mobile App -> Spring Boot Core Backend + PostgreSQL -> FastAPI AI Microservice`):

1. **Spring Boot owns:** User accounts, JWT/OAuth2 authentication, billing/subscriptions, persistent PostgreSQL business profiles, rate limiting, and audit logs.
2. **FastAPI AI Microservice owns:** Stateless/session-scoped Khmer & English NLU (`src/v7_6/`), deterministic financial calculations (`Decimal`), 52-opportunity personalized recommendation ranking (`src/v7_5/`), hybrid RAG retrieval (`E5-small + Qdrant + BM25`), local LLM explanation synthesis (`Ollama qwen3:4b` with deterministic fallback), and document exports (`PDF/DOCX/XLSX`).
3. **Hard Scientific Invariants (MUST be preserved by Spring Boot & Flutter clients):**
   - **Startup profitability ML prediction is DISABLED** (`profitability_prediction_enabled: false`). Clients must never display recommendation scores as profit probabilities.
   - **Financial figures are simulated Cambodian estimates** unless verified field surveys are added later. Always surface the returned disclaimer banner.
   - **Hard budget affordability** (`available_capital = investment_budget - emergency_reserve`) is enforced server-side; clients must not override eligibility rules.

---

## 2. Authentication, Headers, Timeouts & Error Contract

| Concern | Current FastAPI Behavior | Recommended Spring Boot Client Policy |
|---|---|---|
| **Session Memory Cookie** | `sr6` HttpOnly cookie managed automatically via middleware (`src/v6/memory.py`) | Persist or proxy per-user session ID / stateless profile payload from PostgreSQL |
| **Evaluation Admin Auth** | `X-Researcher-Token: <SMARTROBOR_EVAL_ADMIN_TOKEN>` (HTTP `401` if invalid/missing) | Never expose researcher admin endpoints to public Flutter clients |
| **Participant Eval Auth** | `session_id` + private `resume_token` (`RSM-*`) verified via salted SHA-256 | Pass in POST JSON body only — never in query strings or URLs |
| **Deterministic Endpoints Timeout** | Typical latency `15–250 ms` | Connect timeout `3s`, Read timeout `10s` |
| **Live Ollama LLM Endpoints (`use_llm=true`)** | Local GTX 1660 Ti (`qwen3:4b`): `4–25s`; falls back cleanly if Ollama offline | Connect timeout `3s`, Read timeout `45s`, fallback flag checked (`generation_mode`) |
| **Standard Error Codes** | `400` Bad Request, `401` Unauthorized, `403` Forbidden, `404` Not Found, `409` Draft Conflict, `410` Session Expired, `422` Validation Error, `500` Internal Error | Parse FastAPI JSON `{"detail": "..."}` and map to typed Spring Boot error DTOs |

### Example Request / Response — Conversational AI Advisor (`POST /api/v7_6/chat`)

```json
// Request
{
  "message": "ខ្ញុំមានដើមទុន ៣០០០ ដុល្លារ ចង់ទុកបម្រុង ៥០០ ដុល្លារ នៅភ្នំពេញ សូមណែនាំអាជីវកម្ម ៣",
  "language": "km",
  "use_llm": false,
  "top_n": 3
}
```

```json
// Key Response Fields
{
  "version": "7.6.2",
  "language": "km",
  "intent": "business_recommendation",
  "generation_mode": "deterministic",
  "profitability_prediction_enabled": false,
  "recommendations": [
    {
      "business_id": "mobile_coffee_cart",
      "name_en": "Mobile Coffee Cart",
      "required_capital_usd": 1200,
      "evidence_quality": "simulated_template"
    }
  ],
  "memory_summary": {
    "layer_2_confirmed_profile": {
      "investment_budget": 3000.0,
      "emergency_reserve": 500.0,
      "available_capital": 2500.0,
      "currency": "USD",
      "province": "Phnom Penh"
    }
  }
}
```

---

## 3. Endpoint Inventory by Integration Category (247 Paths)

### 3.1 Production-Candidate AI Microservice Endpoints (44 operations)
*Primary endpoints recommended for Spring Boot backend integration.*

| Method | Path | Request Schema | Responses | Summary |
|---|---|---|---|---|
| `GET` | `/api/v7/projects` | `None` | `200, 422` | List Projects V7 |
| `POST` | `/api/v7/projects` | `ProjectCreateV7` | `201, 422` | Create Project V7 |
| `POST` | `/api/v7/projects/compare` | `ProjectCompareRequestV7` | `200, 422` | Compare Projects V7 |
| `GET` | `/api/v7/projects/{project_id}` | `None` | `200, 422` | Get Project V7 |
| `PATCH` | `/api/v7/projects/{project_id}` | `ProjectPatchV7` | `200, 422` | Patch Project V7 |
| `DELETE` | `/api/v7/projects/{project_id}` | `None` | `200, 422` | Delete Project V7 |
| `POST` | `/api/v7/projects/{project_id}/archive` | `None` | `200, 422` | Archive Project V7 |
| `GET` | `/api/v7/projects/{project_id}/canvas` | `None` | `200, 422` | Get Canvas V7 |
| `PUT` | `/api/v7/projects/{project_id}/canvas` | `CanvasUpdateV7` | `200, 422` | Put Canvas V7 |
| `POST` | `/api/v7/projects/{project_id}/canvas/regenerate/{block_key}` | `None` | `200, 422` | Regenerate Canvas Block V7 |
| `POST` | `/api/v7/projects/{project_id}/duplicate` | `None` | `201, 422` | Duplicate Project V7 |
| `POST` | `/api/v7/projects/{project_id}/edit-with-ai` | `EditWithAIRequestV7` | `200, 422` | Edit With Ai V7 |
| `GET` | `/api/v7/projects/{project_id}/evaluate` | `None` | `200, 422` | Evaluate Project V7 |
| `POST` | `/api/v7/projects/{project_id}/export/canvas` | `object` | `200, 422` | Export Canvas V7 |
| `POST` | `/api/v7/projects/{project_id}/export/docx` | `object` | `200, 422` | Export Docx V7 |
| `POST` | `/api/v7/projects/{project_id}/export/json` | `None` | `200, 422` | Export Json V7 |
| `POST` | `/api/v7/projects/{project_id}/export/pdf` | `object` | `200, 422` | Export Pdf V7 |
| `POST` | `/api/v7/projects/{project_id}/export/xlsx` | `None` | `200, 422` | Export Xlsx V7 |
| `POST` | `/api/v7/projects/{project_id}/financial-projection` | `object` | `200, 422` | Financial Projection V7 |
| `POST` | `/api/v7/projects/{project_id}/generate` | `object` | `200, 422` | Generate Plan V7 |
| `POST` | `/api/v7/projects/{project_id}/generate-section` | `GenerateSectionRequestV7` | `200, 422` | Generate Section V7 |
| `GET` | `/api/v7/projects/{project_id}/market` | `None` | `200, 422` | Get Market V7 |
| `GET` | `/api/v7/projects/{project_id}/marketing` | `None` | `200, 422` | Get Marketing V7 |
| `POST` | `/api/v7/projects/{project_id}/restore` | `None` | `200, 422` | Restore Project V7 |
| `POST` | `/api/v7/projects/{project_id}/restore-version` | `RestoreVersionRequestV7` | `200, 422` | Restore Version V7 |
| `GET` | `/api/v7/projects/{project_id}/roadmap` | `None` | `200, 422` | Get Roadmap V7 |
| `POST` | `/api/v7/projects/{project_id}/roadmap` | `RoadmapTaskCreateV7` | `201, 422` | Add Roadmap Task V7 |
| `PATCH` | `/api/v7/projects/{project_id}/roadmap/{task_id}` | `RoadmapTaskPatchV7` | `200, 422` | Patch Roadmap Task V7 |
| `POST` | `/api/v7/projects/{project_id}/simulate` | `object` | `200, 422` | Financial Projection V7 |
| `POST` | `/api/v7/projects/{project_id}/stress-test` | `None` | `200, 422` | Stress Test V7 |
| `GET` | `/api/v7/projects/{project_id}/suppliers` | `None` | `200, 422` | Get Suppliers V7 |
| `GET` | `/api/v7/projects/{project_id}/swot` | `None` | `200, 422` | Get Swot V7 |
| `PUT` | `/api/v7/projects/{project_id}/swot` | `SwotUpdateV7` | `200, 422` | Put Swot V7 |
| `GET` | `/api/v7/projects/{project_id}/versions` | `None` | `200, 422` | List Versions V7 |
| `POST` | `/api/v7_3/chat` | `ChatRequestV66` | `200, 422` | Chat V73 |
| `POST` | `/api/v7_3/chat/stream` | `ChatRequestV66` | `200, 422` | Chat Stream V73 |
| `POST` | `/api/v7_5/financial/scenarios` | `FinancialScenariosRequestV75` | `200, 422` | Financial Scenarios V75 |
| `POST` | `/api/v7_5/financial/what-if` | `WhatIfRequestV75` | `200, 422` | Financial What If V75 |
| `POST` | `/api/v7_5/profile/validate` | `ProfileValidateRequestV75` | `200, 422` | Profile Validate V75 |
| `POST` | `/api/v7_5/recommend` | `RecommendRequestV75` | `200, 422` | Recommend Endpoint V75 |
| `POST` | `/api/v7_6/chat` | `ChatRequestV76` | `200, 422` | Chat V76 |
| `GET` | `/api/v7_6/diagnostics` | `None` | `200` | Diagnostics V76 |
| `POST` | `/api/v7_6/nlu/analyze` | `NluAnalyzeRequestV76` | `200, 422` | Nlu Analyze V76 |
| `POST` | `/api/v7_6/rag/search` | `RagSearchRequestV76` | `200, 422` | Rag Search V76 |

### 3.2 Diagnostic, Health & Testing UI Endpoints (18 operations)
*Use `/health` and `/api/v7_3/llm/health` for Spring Boot liveness/readiness probes and Ollama monitoring.*

| Method | Path | Request Schema | Responses | Summary |
|---|---|---|---|---|
| `GET` | `/` | `None` | `200` | Home |
| `GET` | `/api/v2/health` | `None` | `200` | Health |
| `GET` | `/api/v5/health` | `None` | `200` | Health |
| `GET` | `/api/v5/knowledge/status` | `None` | `200` | Status |
| `GET` | `/api/v5/models/status` | `None` | `200` | Providers |
| `GET` | `/api/v6/health` | `None` | `200` | Health |
| `GET` | `/api/v6/models/status` | `None` | `200` | Models |
| `GET` | `/api/v6_5/health` | `None` | `200` | Healthy |
| `GET` | `/api/v6_5/system/status` | `None` | `200` | Coverage |
| `GET` | `/api/v6_6/health` | `None` | `200` | Health V66 |
| `GET` | `/api/v6_6/system/status` | `None` | `200, 422` | System Status V66 |
| `GET` | `/api/v7/health` | `None` | `200` | Health V7 |
| `GET` | `/api/v7/system/status` | `None` | `200` | System Status V7 |
| `GET` | `/api/v7_1/health` | `None` | `200` | Health V71 |
| `GET` | `/api/v7_2/health` | `None` | `200` | Health V72 |
| `GET` | `/api/v7_3/health` | `None` | `200` | Health V73 |
| `GET` | `/api/v7_3/llm/health` | `None` | `200, 422` | Llm Health V73 |
| `GET` | `/health` | `None` | `200` | Health |

### 3.3 Human Evaluation Participant Endpoints (15 operations — Research Study)
*Academic thesis human evaluation portal endpoints (`TEST` / `PILOT` / `REAL` mode isolated).*

| Method | Path | Request Schema | Responses | Summary |
|---|---|---|---|---|
| `POST` | `/api/v7_7/chat` | `EvalChatProxyRequest` | `200, 422` | Api Eval Chat |
| `POST` | `/api/v7_7/consent` | `ConsentSubmissionRequest` | `200, 422` | Api Record Consent |
| `POST` | `/api/v7_7/draft` | `DraftSaveRequest` | `200, 422` | Api Save Draft |
| `GET` | `/api/v7_7/expert/pool/{scenario_code}` | `None` | `200, 422` | Api Get Blinded Expert Pool |
| `POST` | `/api/v7_7/expert/submit` | `ExpertBlindSubmissionRequest` | `200, 422` | Api Submit Expert Ratings |
| `POST` | `/api/v7_7/khmer-review/submit` | `KhmerReviewSubmissionRequest` | `200, 422` | Api Submit Khmer Review |
| `POST` | `/api/v7_7/profile` | `ParticipantProfileRequest` | `200, 422` | Api Update Profile |
| `GET` | `/api/v7_7/questionnaire` | `None` | `200` | Get Questionnaire |
| `GET` | `/api/v7_7/scenarios` | `None` | `200` | Get Public Scenarios |
| `POST` | `/api/v7_7/session/resume` | `SessionResumeRequest` | `200, 422` | Api Resume Session |
| `POST` | `/api/v7_7/session/start` | `SessionStartRequest` | `200, 422` | Api Start Session |
| `GET` | `/api/v7_7/study` | `None` | `200` | Get Study Info |
| `POST` | `/api/v7_7/submit` | `FinalSubmissionRequest` | `200, 422` | Api Submit Evaluation |
| `POST` | `/api/v7_7/tasks/attempt` | `TaskAttemptRequest` | `200, 422` | Api Record Task Attempt |
| `POST` | `/api/v7_7/withdraw` | `WithdrawRequest` | `200, 422` | Api Withdraw |

### 3.4 Researcher Evaluation Admin Endpoints (12 operations — Internal Restricted)
*Protected by `X-Researcher-Token`. Do NOT expose to consumer mobile apps.*

| Method | Path | Request Schema | Responses | Summary |
|---|---|---|---|---|
| `GET` | `/api/v7_7/admin/audit` | `None` | `200, 422` | Api Admin Audit |
| `POST` | `/api/v7_7/admin/charts` | `None` | `200, 422` | Api Admin Charts |
| `GET` | `/api/v7_7/admin/config` | `None` | `200, 422` | Api Admin Get Config |
| `PUT` | `/api/v7_7/admin/config` | `AdminResearcherConfigUpdateRequest` | `200, 422` | Api Admin Update Config |
| `GET` | `/api/v7_7/admin/export/{fmt}` | `None` | `200, 422` | Api Admin Export |
| `GET` | `/api/v7_7/admin/feedback` | `None` | `200, 422` | Api Admin Feedback |
| `POST` | `/api/v7_7/admin/feedback/{feedback_id}/code` | `FeedbackCodeTagRequest` | `200, 422` | Api Admin Code Feedback |
| `POST` | `/api/v7_7/admin/mode` | `AdminModeSwitchRequest` | `200, 422` | Api Admin Switch Mode |
| `GET` | `/api/v7_7/admin/overview` | `None` | `200, 422` | Api Admin Overview |
| `GET` | `/api/v7_7/admin/participants` | `None` | `200, 422` | Api Admin Participants |
| `GET` | `/api/v7_7/admin/statistics` | `None` | `200, 422` | Api Admin Statistics |
| `POST` | `/api/v7_7/admin/targets` | `AdminTargetUpdateRequest` | `200, 422` | Api Admin Update Targets |

### 3.5 Extended Planning & Research Endpoints (40 operations)
*Supporting V7.x business planning, financial modeling, and research inspection routes.*

| Method | Path | Request Schema | Responses | Summary |
|---|---|---|---|---|
| `POST` | `/api/v7/auth/session` | `None` | `200` | Mint Session Token V7 |
| `GET` | `/api/v7_1/jobs/{job_id}` | `None` | `200, 422` | Get Job Status V71 |
| `POST` | `/api/v7_1/jobs/{job_id}/cancel` | `None` | `200, 422` | Cancel Job V71 |
| `GET` | `/api/v7_1/khmer/glossary` | `None` | `200` | Khmer Glossary V71 |
| `POST` | `/api/v7_1/projects/{project_id}/export/swot` | `object` | `200, 422` | Export Swot V71 |
| `GET` | `/api/v7_1/projects/{project_id}/jobs` | `None` | `200, 422` | List Project Jobs V71 |
| `POST` | `/api/v7_1/projects/{project_id}/jobs/generate` | `object` | `202, 422` | Start Generation Job V71 |
| `GET` | `/api/v7_1/projects/{project_id}/quality-score` | `None` | `200, 422` | Get Quality Score V71 |
| `POST` | `/api/v7_1/projects/{project_id}/quality-score` | `object` | `200, 422` | Post Quality Score V71 |
| `POST` | `/api/v7_1/recommend` | `RecommendationRequestV66` | `200, 422` | Recommend V71 |
| `GET` | `/api/v7_1/system/telemetry` | `None` | `200` | System Telemetry V71 |
| `POST` | `/api/v7_2/chat` | `ChatRequestV66` | `200, 422` | Chat V72 |
| `POST` | `/api/v7_2/chat/stream` | `ChatRequestV66` | `200, 422` | Chat Stream V72 |
| `GET` | `/api/v7_2/datasets/audit` | `None` | `200` | Datasets Audit V72 |
| `GET` | `/api/v7_2/moc/discover` | `None` | `200, 422` | Moc Discover V72 |
| `POST` | `/api/v7_2/recommend` | `RecommendationRequestV66` | `200, 422` | Recommend V72 |
| `GET` | `/api/v7_3/catalog` | `None` | `200, 422` | List Catalog V73 |
| `POST` | `/api/v7_3/catalog/calculate` | `ModelCalcRequestV73` | `200, 422` | Calculate Model V73 |
| `GET` | `/api/v7_3/catalog/models` | `None` | `200` | List Business Models V73 |
| `GET` | `/api/v7_3/catalog/{category_id}` | `None` | `200, 422` | Category Detail V73 |
| `GET` | `/api/v7_3/data/entity-matches` | `None` | `200, 422` | Entity Matches V73 |
| `GET` | `/api/v7_3/data/lineage` | `None` | `200` | Data Lineage V73 |
| `GET` | `/api/v7_3/data/moc/search` | `None` | `200, 422` | Moc Search V73 |
| `GET` | `/api/v7_3/diagnostics` | `None` | `200` | Diagnostics V73 |
| `POST` | `/api/v7_3/financial/scenarios` | `FinancialAssumptionsV7` | `200, 422` | Financial Scenarios V73 |
| `POST` | `/api/v7_3/financial/what-if` | `WhatIfRequestV73` | `200, 422` | Financial What If V73 |
| `POST` | `/api/v7_3/llm/warmup` | `None` | `200, 422` | Llm Warmup V73 |
| `GET` | `/api/v7_3/ml/inventory` | `None` | `200` | Ml Inventory V73 |
| `GET` | `/api/v7_3/nlu/benchmark` | `None` | `200` | Nlu Benchmark V73 |
| `POST` | `/api/v7_3/nlu/extract` | `NLURequestV73` | `200, 422` | Nlu Extract V73 |
| `GET` | `/api/v7_3/rag/evaluate` | `None` | `200` | Rag Evaluate V73 |
| `POST` | `/api/v7_3/rag/search` | `EvidenceSearchRequestV66` | `200, 422` | Rag Search V73 |
| `POST` | `/api/v7_3/recommend` | `RecommendationRequestV66` | `200, 422` | Recommend Endpoint V73 |
| `POST` | `/api/v7_5/action-plan` | `ActionPlanRequestV75` | `200, 422` | Action Plan V75 |
| `POST` | `/api/v7_5/business/compare` | `CompareRequestV75` | `200, 422` | Business Compare V75 |
| `GET` | `/api/v7_5/businesses` | `None` | `200, 422` | List Businesses V75 |
| `POST` | `/api/v7_5/chat` | `ChatRequestV75` | `200, 422` | Chat V75 |
| `GET` | `/api/v7_5/diagnostics` | `None` | `200` | Diagnostics V75 |
| `POST` | `/api/v7_5/market/analyze` | `MarketAnalyzeRequestV75` | `200, 422` | Market Analyze V75 |
| `POST` | `/api/v7_5/risk/assess` | `RiskAssessRequestV75` | `200, 422` | Risk Assess V75 |

### 3.6 Historical Compatibility Endpoints — V1 through V6.6 (129 operations)
*Retained strictly for backward compatibility and regression test verification. New Spring Boot integrations should prefer Section 3.1 (`v7_6`, `v7_5`, `v7_3`, `v7`).*

| Method | Path | Request Schema | Responses | Summary |
|---|---|---|---|---|
| `POST` | `/api/v2/business-cluster` | `Location` | `200, 422` | Cluster |
| `GET` | `/api/v2/categories` | `None` | `200` | Categories |
| `POST` | `/api/v2/compare-businesses` | `Compare` | `200, 422` | Compare |
| `POST` | `/api/v2/competition-analysis` | `Category` | `200, 422` | Competition |
| `POST` | `/api/v2/financial-analysis` | `Finance` | `200, 422` | Finance |
| `POST` | `/api/v2/location-analysis` | `Location` | `200, 422` | Location |
| `GET` | `/api/v2/locations/provinces` | `None` | `200` | List Provinces |
| `GET` | `/api/v2/locations/provinces/{province_code}` | `None` | `200, 422` | Get Province |
| `POST` | `/api/v2/locations/resolve` | `Coordinates` | `200, 422` | Resolve |
| `GET` | `/api/v2/model-info` | `None` | `200` | Model Info |
| `POST` | `/api/v2/profitability-prediction` | `Strict` | `200, 422` | Predict |
| `GET` | `/api/v2/provinces` | `None` | `200` | Provinces |
| `POST` | `/api/v2/recommend` | `src__recommendation_engine_v2__Profile` | `200, 422` | Ranking |
| `POST` | `/api/v2/risk-assessment` | `Finance` | `200, 422` | Risk |
| `POST` | `/api/v3/compare-businesses` | `Compare` | `200, 422` | Compare |
| `GET` | `/api/v3/datasets` | `None` | `200` | Datasets |
| `POST` | `/api/v3/location-intelligence` | `Category` | `200, 422` | Location |
| `POST` | `/api/v3/recommend` | `src__recommendation_engine_v2__Profile` | `200, 422` | Rank |
| `GET` | `/api/v4/business-categories` | `None` | `200` | Categories |
| `GET` | `/api/v4/business-sources` | `None` | `200` | Sources |
| `GET` | `/api/v4/business-subcategories` | `None` | `200, 422` | Subs |
| `GET` | `/api/v4/businesses` | `None` | `200, 422` | Businesses |
| `GET` | `/api/v4/businesses/nearby` | `None` | `200, 422` | Nearby |
| `GET` | `/api/v4/businesses/search` | `None` | `200, 422` | Businesses |
| `GET` | `/api/v4/businesses/statistics` | `None` | `200` | Statistics |
| `GET` | `/api/v4/businesses/{business_id}` | `None` | `200, 422` | Detail |
| `GET` | `/api/v4/businesses/{business_id}/activities` | `None` | `200, 422` | Activities |
| `GET` | `/api/v4/businesses/{business_id}/locations` | `None` | `200, 422` | Locations |
| `GET` | `/api/v4/businesses/{business_id}/similar` | `None` | `200, 422` | Similar |
| `POST` | `/api/v4/compare-businesses` | `Compare` | `200, 422` | Compare |
| `POST` | `/api/v4/competition-analysis` | `Category` | `200, 422` | Market |
| `GET` | `/api/v4/evaluation` | `None` | `200` | Evaluation |
| `POST` | `/api/v4/location-intelligence` | `Category` | `200, 422` | Market |
| `GET` | `/api/v4/locations/communes` | `None` | `200, 422` | Communes |
| `GET` | `/api/v4/locations/districts` | `None` | `200, 422` | Districts |
| `GET` | `/api/v4/locations/provinces` | `None` | `200` | Provinces |
| `POST` | `/api/v4/market-intelligence` | `Category` | `200, 422` | Market |
| `GET` | `/api/v4/matches` | `None` | `200, 422` | Matches |
| `POST` | `/api/v4/matches/review` | `api__v4__Review` | `200, 422` | Review |
| `POST` | `/api/v4/recommend` | `src__recommendation_engine_v2__Profile` | `200, 422` | Rank |
| `GET` | `/api/v4/supplier-candidates` | `None` | `200, 422` | Suppliers |
| `POST` | `/api/v5/admin/knowledge/refresh` | `None` | `200, 422` | Refresh |
| `POST` | `/api/v5/admin/knowledge/reindex` | `None` | `200, 422` | Reindex |
| `POST` | `/api/v5/business-report` | `Report` | `200, 422` | Report |
| `POST` | `/api/v5/business/compare` | `Comparison` | `200, 422` | Compare |
| `POST` | `/api/v5/business/search` | `Filters` | `200, 422` | Businesses |
| `POST` | `/api/v5/chat` | `src__v5__service__Chat` | `200, 422` | Chat |
| `POST` | `/api/v5/chat/stream` | `src__v5__service__Chat` | `200, 422` | Stream |
| `GET` | `/api/v5/evaluation` | `None` | `200` | Evaluation |
| `POST` | `/api/v5/explain` | `Ranking-Input` | `200, 422` | Recommend |
| `POST` | `/api/v5/intent/extract` | `src__v5__service__Chat` | `200, 422` | Intent |
| `POST` | `/api/v5/knowledge/search` | `Query` | `200, 422` | Knowledge |
| `GET` | `/api/v5/providers` | `None` | `200` | Providers |
| `POST` | `/api/v5/recommend` | `Ranking-Input` | `200, 422` | Recommend |
| `POST` | `/api/v5/suppliers/search` | `Filters` | `200, 422` | Suppliers |
| `GET` | `/api/v5/system/info` | `None` | `200` | System |
| `GET` | `/api/v6/business-categories` | `None` | `200, 422` | Categories |
| `POST` | `/api/v6/chat` | `api__v6__Chat` | `200, 422` | Chat |
| `POST` | `/api/v6/chat/stream` | `api__v6__Chat` | `200, 422` | Stream |
| `POST` | `/api/v6/compare` | `Options` | `200, 422` | Compare |
| `GET` | `/api/v6/conversations` | `None` | `200` | Conversations |
| `GET` | `/api/v6/conversations/{id}` | `None` | `200, 422` | Conversation |
| `DELETE` | `/api/v6/conversations/{id}` | `None` | `200, 422` | Delete |
| `POST` | `/api/v6/feedback` | `Feedback` | `200, 422` | Feedback |
| `GET` | `/api/v6/feedback/export` | `None` | `200` | Export Labels |
| `POST` | `/api/v6/financial/analyze` | `Scenario` | `200, 422` | Finance |
| `POST` | `/api/v6/financial/simulate` | `Scenario` | `200, 422` | Finance |
| `POST` | `/api/v6/financial/stress-test` | `Scenario` | `200, 422` | Finance |
| `PUT` | `/api/v6/memory` | `Consent` | `200, 422` | Consent |
| `GET` | `/api/v6/profile` | `None` | `200` | Get Profile |
| `PUT` | `/api/v6/profile` | `src__v6__engine__Profile` | `200, 422` | Put Profile |
| `DELETE` | `/api/v6/profile` | `None` | `200` | Clear |
| `POST` | `/api/v6/profile/analyze` | `src__v6__engine__Profile` | `200, 422` | Analyze |
| `POST` | `/api/v6/profile/completeness` | `src__v6__engine__Profile` | `200, 422` | Analyze |
| `POST` | `/api/v6/recommend` | `Options` | `200, 422` | Recommend |
| `POST` | `/api/v6/recommend/alternatives` | `Options` | `200, 422` | Alternatives |
| `POST` | `/api/v6/recommend/explain` | `Options` | `200, 422` | Explain |
| `POST` | `/api/v6/risk/analyze` | `Risk-Input` | `200, 422` | Risk |
| `POST` | `/api/v6/suppliers` | `Supplier` | `200, 422` | Supplier |
| `GET` | `/api/v6_5/admin/categories` | `None` | `200, 422` | Mapping |
| `POST` | `/api/v6_5/admin/categories/review` | `Mapping` | `200, 422` | Classify |
| `GET` | `/api/v6_5/admin/history` | `None` | `200, 422` | History |
| `POST` | `/api/v6_5/admin/models/benchmark` | `Probe` | `200, 422` | Benchmark |
| `GET` | `/api/v6_5/admin/survey/export` | `None` | `200, 422` | Export |
| `GET` | `/api/v6_5/admin/survey/responses` | `None` | `200, 422` | Responses |
| `POST` | `/api/v6_5/admin/survey/review` | `api__v65__Review` | `200, 422` | Review |
| `GET` | `/api/v6_5/categories` | `None` | `200, 422` | Categories |
| `GET` | `/api/v6_5/categories/financial-coverage` | `None` | `200, 422` | Financial Coverage |
| `POST` | `/api/v6_5/chat` | `api__v6__Chat` | `200, 422` | Chat |
| `POST` | `/api/v6_5/chat/stream` | `api__v6__Chat` | `200, 422` | Stream |
| `GET` | `/api/v6_5/datasets` | `None` | `200, 422` | Datasets |
| `GET` | `/api/v6_5/datasets/coverage` | `None` | `200` | Coverage |
| `POST` | `/api/v6_5/datasets/import/confirm` | `Confirm` | `200, 422` | Confirm |
| `POST` | `/api/v6_5/datasets/import/preview` | `Upload` | `200, 422` | Preview |
| `GET` | `/api/v6_5/datasets/quality` | `None` | `200, 422` | Quality |
| `GET` | `/api/v6_5/datasets/sources` | `None` | `200, 422` | Sources |
| `POST` | `/api/v6_5/financial/estimate` | `Seasonal` | `200, 422` | Simulate |
| `POST` | `/api/v6_5/financial/simulate` | `Seasonal` | `200, 422` | Simulate |
| `POST` | `/api/v6_5/knowledge/feedback` | `Judgment` | `200, 422` | Judge |
| `POST` | `/api/v6_5/knowledge/search` | `Search` | `200, 422` | Retrieve |
| `GET` | `/api/v6_5/models` | `None` | `200` | Available |
| `GET` | `/api/v6_5/models/availability` | `None` | `200` | Available |
| `GET` | `/api/v6_5/models/evaluation` | `None` | `200` | Metrics |
| `POST` | `/api/v6_5/personalized` | `Choice` | `200, 422` | Personalized |
| `POST` | `/api/v6_5/recommend` | `Choice` | `200, 422` | Recommend |
| `POST` | `/api/v6_5/recommend/explain` | `Choice` | `200, 422` | Recommend |
| `POST` | `/api/v6_5/survey` | `Survey` | `200, 422` | Collect |
| `POST` | `/api/v6_5/survey/change` | `Change` | `200, 422` | Change |
| `GET` | `/api/v6_5/survey/schema` | `None` | `200` | Schema |
| `GET` | `/api/v6_6/categories/classification` | `None` | `200, 422` | List Classifications V66 |
| `GET` | `/api/v6_6/categories/classification/coverage` | `None` | `200` | Classification Coverage V66 |
| `POST` | `/api/v6_6/categories/classification/review` | `ClassificationReviewRequest` | `200, 422` | Review Classification V66 |
| `GET` | `/api/v6_6/categories/classification/{code}` | `None` | `200, 422` | Inspect Classification Code V66 |
| `POST` | `/api/v6_6/chat` | `ChatRequestV66` | `200, 422` | Chat V66 |
| `POST` | `/api/v6_6/chat/stream` | `ChatRequestV66` | `200, 422` | Chat Stream V66 |
| `GET` | `/api/v6_6/datasets/coverage` | `None` | `200` | Datasets Coverage V66 |
| `POST` | `/api/v6_6/evidence/search` | `EvidenceSearchRequestV66` | `200, 422` | Evidence Search V66 |
| `GET` | `/api/v6_6/financial/coverage` | `None` | `200` | Financial Coverage V66 |
| `POST` | `/api/v6_6/financial/simulate` | `UniversalSimulationRequest` | `200, 422` | Financial Simulate V66 |
| `POST` | `/api/v6_6/financial/validate` | `FinancialValidationRequest` | `200, 422` | Financial Validate V66 |
| `POST` | `/api/v6_6/intent/extract` | `IntentRequestV66` | `200, 422` | Extract Intent V66 |
| `GET` | `/api/v6_6/models` | `None` | `200` | Models Info V66 |
| `POST` | `/api/v6_6/models/probe` | `LLMProbeRequest` | `200, 422` | Probe Llm V66 |
| `POST` | `/api/v6_6/recommend` | `RecommendationRequestV66` | `200, 422` | Recommend Endpoint V66 |
| `POST` | `/api/v6_6/recommend/compare` | `CompareRequestV66` | `200, 422` | Compare Endpoint V66 |
| `POST` | `/api/v6_6/recommend/explain` | `RecommendationRequestV66` | `200, 422` | Explain Endpoint V66 |
| `GET` | `/categories` | `None` | `200` | Categories |
| `GET` | `/provinces` | `None` | `200` | Provinces |
| `POST` | `/recommend` | `RecommendationRequest` | `200, 422` | Recommend |
