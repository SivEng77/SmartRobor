# SmartRobor AI V7 — Spring Boot Integration Contract (V8 Ready)

## 1. Service Boundary

```
Flutter App --(JWT)--> Spring Boot API Gateway --(HMAC X-V7-Token)--> FastAPI AI Microservice (:8169)
                              |
                        PostgreSQL DB
```

- **Spring Boot owns:** User registration/login (JWT/OAuth2), roles, billing/subscriptions, notifications, file object storage (S3/MinIO), and production PostgreSQL tables matching `ProjectRepositoryProtocol` (`src/v7/projects/repository.py`).
- **FastAPI V7 owns:** Deterministic Decimal financial projections, 25-province Census/MoC/OSM spatial intelligence, hybrid RAG (E5-small + BM25), grounded local LLM (`qwen3:4b`) narrative generation, 17-section business plan orchestration, and PDF/DOCX/XLSX/PNG export rendering.

## 2. Shared HMAC Identity Forwarding (Java / Spring Boot)

Configure identical `SMARTROBOR_V7_SESSION_SECRET` in both Spring Boot and FastAPI, then forward the authenticated Spring Security `principal.getUserId()` signed with HMAC-SHA256:

```java
String sig = hmacSha256Hex(v7SessionSecret, authenticatedUserId).substring(0, 32);
String headerValue = authenticatedUserId + "." + sig;
// Pass as header: X-V7-Token: <headerValue>
```

## 3. PostgreSQL Table Mapping (Future V8 Migration)

`src/v7/projects/repository.py` exposes `ProjectRepositoryProtocol` matching two relational tables (`projects` with `JSONB` columns for `data_json`, `plan_json`, `canvas_json`, `swot_json`, `financial_json`, `roadmap_json`, plus `project_versions` with `(project_id, version_number)` index and optimistic `version` locking).

## 4. Error Contract

- `401 Unauthorized` — Invalid or tampered `X-V7-Token`
- `403 Forbidden` — Authenticated user does not own requested `project_id`
- `404 Not Found` — Project, version, or task does not exist
- `409 Conflict` — Optimistic concurrency mismatch (`expected_version != current_version`)
- `422 Unprocessable Entity` — Strict Pydantic validation failure (e.g., `emergency_reserve > investment_budget`, `unit_cost >= selling_price`)
