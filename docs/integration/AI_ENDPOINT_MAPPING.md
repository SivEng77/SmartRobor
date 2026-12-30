# SmartRobor V8.0 — Spring Boot to FastAPI Endpoint Mapping

All Spring Boot endpoints require `Authorization: Bearer <JWT>` and return the standard `ApiResponse<T>` JSON envelope (except binary document exports which return `application/octet-stream` / MIME-typed attachments).

---

## 1. Verified Integrated Endpoints

| Capability | Spring Boot Endpoint (`:8080`) | Verified FastAPI Upstream (`:8172`) | Timeout Profile | PostgreSQL Persistence |
| --- | --- | --- | --- | --- |
| AI Service Health | `GET /api/v1/ai/health` | `GET /health` | Fast (10s) | Stateless |
| AI Runtime Diagnostics | `GET /api/v1/ai/diagnostics` | `GET /api/v7_5/diagnostics` | Fast (10s) | Stateless |
| Local LLM / Ollama Health | `GET /api/v1/ai/llm/health` | `GET /api/v7_3/llm/health` | Fast (10s) | Stateless |
| User Business Profile (Read/Save) | `GET /api/v1/ai/profile`, `PUT /api/v1/ai/profile` | Local PostgreSQL | N/A | `user_business_profiles` |
| Profile Validation (AI Rules) | `POST /api/v1/ai/profile/validate` | `POST /api/v7_5/profile/validate` | Fast (10s) | Stateless |
| Business Recommendations | `POST /api/v1/ai/recommendations` | `POST /api/v7_5/recommend` | Fast (10s) | `ai_recommendation_runs` |
| Recommendation History | `GET /api/v1/ai/recommendations`, `GET /api/v1/ai/recommendations/{runId}` | Local PostgreSQL | N/A | `ai_recommendation_runs` |
| Project Idea Generation (SP1-05) | `POST /api/v1/projects/{projectId}/ideas/generate` | `POST /api/v7_5/recommend` | Fast (10s) | `ai_business_ideas` |
| Business Catalog (52 Cambodian Contexts) | `GET /api/v1/ai/businesses` | `GET /api/v7_5/businesses` | Fast (10s) | Stateless |
| Side-by-Side Business Comparison | `POST /api/v1/ai/businesses/compare` | `POST /api/v7_5/business/compare` | Fast (10s) | Stateless |
| Financial Feasibility, Startup Cost & Break-Even | `POST /api/v1/ai/financial/scenarios` | `POST /api/v7_5/financial/scenarios` | Fast (10s) | `ai_financial_simulations` |
| Financial What-If Stress Scenarios | `POST /api/v1/ai/financial/what-if` | `POST /api/v7_5/financial/what-if` | Fast (10s) | `ai_financial_simulations` |
| Financial Simulation History | `GET /api/v1/ai/financial/simulations`, `GET /api/v1/ai/financial/simulations/{id}` | Local PostgreSQL | N/A | `ai_financial_simulations` |
| 12-Category Risk Assessment | `POST /api/v1/ai/risk/assess`, `GET /api/v1/ai/risk/assessments[/{id}]` | `POST /api/v7_5/risk/assess` | Fast (10s) | `ai_risk_assessments` |
| Geographic & Market Competition Analysis | `POST /api/v1/ai/market/analyze` | `POST /api/v7_5/market/analyze` | Fast (10s) | Stateless |
| 25 Cambodian Provinces Reference | `GET /api/v1/ai/locations/provinces` | `GET /api/v2/locations/provinces` | Fast (10s) | Stateless |
| Reverse Coordinate Resolution | `POST /api/v1/ai/locations/resolve` | `POST /api/v2/locations/resolve` | Fast (10s) | Stateless |
| Cambodian Business Directory Search | `GET /api/v1/ai/directory/businesses` | `GET /api/v4/businesses` | Fast (10s) | Stateless |
| Nearby Mapped Businesses (OSM GPS) | `GET /api/v1/ai/directory/businesses/nearby` | `GET /api/v4/businesses/nearby` | Fast (10s) | Stateless |
| Directory Dataset Statistics | `GET /api/v1/ai/directory/statistics` | `GET /api/v4/businesses/statistics` | Fast (10s) | Stateless |
| MoC Registry Fast Search (Zero GPS) | `GET /api/v1/ai/directory/moc/search` | `GET /api/v7_3/data/moc/search` | Fast (10s) | Stateless |
| AI Assistant Conversations (CRUD) | `POST/GET /api/v1/ai/conversations`, `GET/DELETE /api/v1/ai/conversations/{id}` | Local PostgreSQL | N/A | `ai_conversations`, `ai_chat_messages` |
| AI Assistant Multi-Turn Chat | `POST /api/v1/ai/conversations/{id}/messages` | `POST /api/v7_6/chat` (`Cookie: sr6=<token>`) | Fast (10s) / Long (45s if `useLlm=true`) | `ai_conversations`, `ai_chat_messages` |
| Khmer/English NLU Inspector | `POST /api/v1/ai/nlu/analyze` | `POST /api/v7_6/nlu/analyze` | Fast (10s) | Stateless |
| Bilingual Hybrid RAG Search | `POST /api/v1/ai/rag/search` | `POST /api/v7_6/rag/search` | Fast (10s) | Stateless |
| 17-Section Business Plan Generation | `POST /api/v1/ai/plans`, `GET /api/v1/ai/plans[/{planId}]` | `POST /api/v7/auth/session` → `POST /api/v7/projects` → `POST /api/v7/projects/{id}/generate` | Long (45s) | `ai_business_plans` |
| SWOT Analysis (Read & Edit) | `GET/PUT /api/v1/ai/plans/{planId}/swot` | `GET/PUT /api/v7/projects/{id}/swot` | Fast (10s) | `ai_business_plans` |
| Business Model Canvas (Read & Edit) | `GET/PUT /api/v1/ai/plans/{planId}/canvas` | `GET/PUT /api/v7/projects/{id}/canvas` | Fast (10s) | `ai_business_plans` |
| 30-Day Tailored Action Plan | `POST /api/v1/ai/plans/action-plan` | `POST /api/v7_5/action-plan` | Fast (10s) | Stateless |
| Document Exports (`json`, `docx`, `xlsx`, `pdf`, `canvas`, `swot`) | `POST /api/v1/ai/plans/{planId}/export/{format}` | `POST /api/v7/projects/{id}/export/{json,docx,xlsx,pdf,canvas}`, `POST /api/v7_1/projects/{id}/export/swot` | Long (45s) | Reads `ai_business_plans` |
| Consumer App Feedback | `POST/GET /api/v1/ai/feedback` | Local PostgreSQL only | N/A | `ai_user_feedback` |

---

## 2. Intentionally Excluded / Internal FastAPI Endpoints

These FastAPI routes are **deliberately NOT exposed** through Spring Boot:

| FastAPI Prefix / Route | Reason Excluded |
| --- | --- |
| `POST /api/v2/profitability-prediction` | Startup profitability ML prediction is **scientifically DISABLED** (ISBS LOCO generalization collapse `< 0.50` ROC-AUC). |
| `/api/v7_7/**` & `/api/v7_7/admin/**` | Independent academic thesis human evaluation study — must remain strictly isolated from consumer application accounts and feedback. |
| `/api/v6_5/admin/**`, `/api/v5/admin/**` | Research administration & offline indexing endpoints; never exposed to mobile/web clients. |
| `/api/v1..v6_6` legacy routes | Superseded by V7/V7.3/V7.5/V7.6 endpoints; retained in FastAPI solely for research regression tests. |
| `POST /api/v7_3/chat/stream` (SSE) | Synchronous turn-based `/api/v1/ai/conversations/{id}/messages` is integrated first; SSE streaming proxy is deferred to V8.1 if needed by Flutter/React. |
