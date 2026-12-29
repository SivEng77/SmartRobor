# SmartRobor AI V7 — API Contract (`/api/v7`)

**Base URL (V7 local instance):** `http://127.0.0.1:8169`  
**OpenAPI JSON:** `docs/v7/openapi.json` · Live Swagger UI: `http://127.0.0.1:8169/docs`  
**Headers:** `X-V7-Token` (HMAC signed token from `POST /api/v7/auth/session` or Spring Boot gateway) or browser HttpOnly cookie `sr7_uid`. Every response includes `X-Request-ID`, `X-Engine: 7.0`, `Cache-Control: no-store`, `Server-Timing`.

---

## Complete V7 Route Table (37 Endpoints)

| Group | Method | Path | Notes |
|---|---|---|---|
| System | `GET` | `/api/v7/health` | V7 health & capabilities |
| System | `GET` | `/api/v7/system/status` | Live diagnostics & export readiness |
| Auth | `POST` | `/api/v7/auth/session` | Mint server-signed HMAC `X-V7-Token` |
| Projects | `GET` | `/api/v7/projects` | Paginated owner-scoped list (`include_archived`, `page`, `size`) |
| Projects | `POST` | `/api/v7/projects` | Create project (HTTP 201; HTTP 422 on invalid reserve/margin) |
| Projects | `POST` | `/api/v7/projects/compare` | Compare 2–5 owned projects side by side |
| Projects | `GET` | `/api/v7/projects/{id}` | Fetch project & artifacts (HTTP 403 if not owner) |
| Projects | `PATCH` | `/api/v7/projects/{id}` | Edit project (`expected_version` -> HTTP 409 on conflict) |
| Projects | `DELETE` | `/api/v7/projects/{id}` | Delete owned project |
| Projects | `POST` | `/api/v7/projects/{id}/duplicate` | Duplicate project as `DRAFT` |
| Projects | `POST` | `/api/v7/projects/{id}/archive` | Set status to `ARCHIVED` |
| Projects | `POST` | `/api/v7/projects/{id}/restore` | Restore archived project |
| Plan | `POST` | `/api/v7/projects/{id}/generate` | Generate all 17 structured sections + artifacts |
| Plan | `POST` | `/api/v7/projects/{id}/generate-section` | Regenerate single section preserving manual edits |
| Plan | `POST` | `/api/v7/projects/{id}/edit-with-ai` | Natural-language or manual edit + financial cascade |
| Versions | `GET` | `/api/v7/projects/{id}/versions` | List immutable version snapshots |
| Versions | `POST` | `/api/v7/projects/{id}/restore-version` | Restore project to specified `version_number` |
| Strategy | `GET` / `PUT` | `/api/v7/projects/{id}/canvas` | Read/update 9-block Business Model Canvas |
| Strategy | `POST` | `/api/v7/projects/{id}/canvas/regenerate/{block_key}` | Regenerate a single BMC block |
| Strategy | `GET` / `PUT` | `/api/v7/projects/{id}/swot` | Read/update personalized 4-quadrant SWOT |
| Strategy | `GET` | `/api/v7/projects/{id}/marketing` | Cambodia marketing strategy synced to budget |
| Market | `GET` | `/api/v7/projects/{id}/market` | 25-province Census + separate MoC/OSM + radius |
| Market | `GET` | `/api/v7/projects/{id}/suppliers` | MoC/OSM supplier candidates + quotation worksheet |
| Finance | `POST` | `/api/v7/projects/{id}/financial-projection` | Deterministic 12-month projection & reconciliation |
| Finance | `POST` | `/api/v7/projects/{id}/simulate` | Alias for updated assumption simulation |
| Finance | `POST` | `/api/v7/projects/{id}/stress-test` | 8 adverse stress scenarios |
| Roadmap | `GET` / `POST` | `/api/v7/projects/{id}/roadmap` | Read 30/60/90-day roadmap or add task |
| Roadmap | `PATCH` | `/api/v7/projects/{id}/roadmap/{task_id}` | Toggle completion / update task details |
| Export | `POST` | `/api/v7/projects/{id}/export/pdf` | A4 PDF (EN or KM, HarfBuzz Khmer shaping) |
| Export | `POST` | `/api/v7/projects/{id}/export/docx` | Editable Word DOCX (EN or KM) |
| Export | `POST` | `/api/v7/projects/{id}/export/xlsx` | 13-sheet formula-driven Excel workbook |
| Export | `POST` | `/api/v7/projects/{id}/export/canvas` | Business Model Canvas (`png` or `pdf`) |
| Export | `POST` | `/api/v7/projects/{id}/export/json` | Structured JSON export |
| Quality | `GET` | `/api/v7/projects/{id}/evaluate` | Objective plan quality evaluation metrics |
