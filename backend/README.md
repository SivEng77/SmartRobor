# SmartRobor Backend (Spring Boot)

Spring Boot 4.2.0 REST API for **SmartRobor** built with Java 21, Spring Security, stateless HS256 JWT authentication, Spring Data JPA, PostgreSQL 16 + PostGIS 3.4, and a resilient HTTP bridge to the FastAPI AI V7.5 recommendation service.

---

## 1. Prerequisites

- **JDK 21** (`java -version`) for native host runs.
- **Maven Wrapper** included (`.\mvnw.cmd` on Windows PowerShell, `./mvnw` on macOS/Linux) — no global Maven install required.
- **Docker Desktop / Docker Engine** for local PostGIS (`compose.yaml`) and default Testcontainers integration tests.
- **PostgreSQL 16+ with PostGIS** (local Docker `postgis/postgis:16-3.4` or shared Supabase Session Pooler).

> Always run native commands from `backend/` so Spring Boot resolves `optional:file:./.env[.properties]` cleanly.

---

## 2. Package Structure

Feature-based organization under `src/main/java/com/smartrobor/backend/`:

```text
com.smartrobor.backend
├── ai/                  # FastAPI V7.5 client, config properties, RFC-1123 URI validation, /api/v1/ai/health
├── auth/                # Registration, login, current user profile, BCrypt 72-byte UTF-8 policy, User entity
├── common/              # ApiResponse/ApiErrorResponse envelopes, GlobalExceptionHandler, CorsProperties
├── planning/
│   ├── project/         # Owner-isolated BusinessProject CRUD, PostGIS GPS coordinates, row-locked deletion
│   └── idea/            # AI Business Idea CRUD, selection, local benchmark evaluation, 3-phase AI generation
└── security/            # SecurityConfig, JwtService, JwtAuthenticationFilter, live account status check
```

---

## 3. Local Environment Setup

1. Copy the template once (never commit `backend/.env`):
   - **Windows PowerShell:** `Copy-Item .env.example .env`
   - **macOS / Linux:** `cp .env.example .env`
2. Generate a random `JWT_SECRET` of **at least 32 UTF-8 bytes** (HS256 requirement — no hardcoded fallback exists):
   - **Windows PowerShell:**
     ```powershell
     $bytes = New-Object byte[] 48; [System.Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($bytes); [Convert]::ToBase64String($bytes)
     ```
   - **macOS / Linux:**
     ```bash
     openssl rand -base64 48
     ```
3. Choose your database mode in `backend/.env` (unquoted Java properties; escape literal backslashes as `\\`):
   - **Local Docker PostGIS (recommended for isolated development):**
     - Inside Docker Compose `backend`: `DB_URL=jdbc:postgresql://postgis:5432/smartrobor?sslmode=disable`
     - Native `mvnw` against Docker PostGIS: `DB_URL=jdbc:postgresql://127.0.0.1:5433/smartrobor?sslmode=disable`
     - `DB_USERNAME=postgres`, `DB_PASSWORD=smartrobor_local_dev`
   - **Shared Supabase Session Pooler:**
     - Keep `DB_URL` commented out (not blank), and set `DB_HOST`, `DB_PORT=5432`, `DB_NAME=postgres`, `DB_USERNAME`, and `DB_PASSWORD` from private team credentials.

### Environment Variables

| Variable | Required | Default | Description |
| --- | --- | --- | --- |
| `DB_URL` | Local mode | Derived from `DB_HOST/PORT/NAME` (`?sslmode=require`) | Full JDBC URL override |
| `DB_HOST` | Supabase mode | *(none)* | PostgreSQL / Supabase Session Pooler host |
| `DB_PORT` | No | `5432` | Database port |
| `DB_NAME` | No | `postgres` | Database name |
| `DB_USERNAME` | Yes | *(none)* | Database username |
| `DB_PASSWORD` | Yes | *(none)* | Database password |
| `JWT_SECRET` | **Yes** | *(none — fails startup)* | HS256 signing key (minimum 32 UTF-8 bytes) |
| `JWT_ISSUER` | No | `smartrobor-backend` | Expected JWT `iss` claim |
| `JWT_EXPIRATION_MS` | No | `86400000` (24h) | Token lifetime in milliseconds |
| `CORS_ALLOWED_ORIGINS` | No | `http://localhost:5173,http://localhost:3000,http://127.0.0.1:5173,http://127.0.0.1:3000` | Explicit allowed browser origins (wildcards rejected) |
| `SERVER_PORT` | No | `8080` | HTTP server port |
| `JPA_DDL_AUTO` | No | `validate` | Must stay `validate`; never auto-mutate schema |
| `JPA_SHOW_SQL` | No | `false` | Log formatted Hibernate SQL locally |
| `AI_SERVICE_ENABLED` | No | `true` | Toggle FastAPI AI microservice integration |
| `AI_SERVICE_URL` | No | `http://127.0.0.1:8172` | FastAPI base URL (overridden by Compose in Docker) |
| `AI_CONNECT_TIMEOUT_MS` | No | `3000` | FastAPI connect timeout (ms) |
| `AI_READ_TIMEOUT_MS` | No | `10000` | FastAPI read timeout (ms) |
| `AI_BENCHMARK_MAX_AGE_DAYS` | No | `365` | Freshness window for `market_benchmarks` citations |

Process environment variables override `backend/.env`.

---

## 4. Database Schema, PostGIS & Migration Model

- **Version-Controlled SQL Schema:** All 14 approved SmartRobor tables and 28 foreign keys live in [`src/main/resources/db/migration/V1__initial_smartrobor_schema.sql`](src/main/resources/db/migration/V1__initial_smartrobor_schema.sql) (`users`, `product_categories`, `market_benchmarks`, `business_projects`, `ai_business_ideas`, `financial_scenarios`, `scenario_cost_items`, `provider_stores`, `marketplace_listings`, `quotations`, `ai_reports`, `ai_recommendations`, `project_tasks`, `financial_entries`).
- **No Automatic Runtime Migration Tool:** This backend does **not** use Flyway or Liquibase at application startup. Hibernate runs strictly with `spring.jpa.hibernate.ddl-auto=validate` so custom triggers, RLS policies, and PostGIS columns are never overwritten.
  - Local Docker PostGIS initializes fresh volumes automatically via [`docker/postgres/init-smartrobor.sql`](../docker/postgres/init-smartrobor.sql).
  - Shared Supabase migrations remain coordinated with the database owner (Ron Namchheav). Note that `V1__initial_smartrobor_schema.sql` includes the fixed `fn_enforce_project_isolation()` trigger (checking `TG_TABLE_NAME` before accessing table-specific `NEW` columns) and revokes direct PostgREST `anon`/`authenticated` table privileges alongside RLS.
- **PostGIS Dynamic Schema Resolution:** Spatial queries inspect `pg_extension`/`pg_namespace` at runtime so `ST_MakePoint`, `ST_SetSRID(..., 4326)`, `ST_X`, `ST_Y`, `geometry`, and `geography` work seamlessly when PostGIS is installed in the `extensions` schema outside `search_path`.
- **Protected Project Deletion:** `BusinessProjectService.deleteMyProject()` acquires an owner-scoped `SELECT ... FOR UPDATE` PostgreSQL row lock before checking dependent records (`financial_entries`, `ai_reports`, `quotations`, `financial_scenarios`, `project_tasks`) and returns `409 Conflict` if protected child records exist.

---

## 5. FastAPI AI Service Modes & Transaction Architecture

| Mode | Topology | Effective `AI_SERVICE_URL` | How to Configure |
| --- | --- | --- | --- |
| **A — Native** | Host `mvnw` + Host FastAPI | `http://127.0.0.1:8172` | Default in `backend/.env` |
| **B — Docker Backend + Host AI** | Docker `backend` + Host FastAPI | `http://host.docker.internal:8172` | Default in root [`compose.yaml`](../compose.yaml) |
| **C — Full Docker AI** | Docker `backend` + Docker `ai-service` | `http://ai-service:8172` | Start root stack with `-f compose.yaml -f compose.ai.yaml` |
| **D — AI Disabled** | Any environment | *(disabled)* | Set `AI_SERVICE_ENABLED=false` in `backend/.env` |

### Three-Phase AI Generation Transaction Pattern

`AiIdeaGenerationService.generateAndSaveIdeas()` never holds a database connection or row lock across external HTTP calls:

1. **Phase 1 (Short read-only DB transaction):** Loads the owned project, validates Cambodia province/coordinate/budget constraints against FastAPI V7.5 limits, and captures a project input snapshot.
2. **Phase 2 (No DB transaction):** Calls `POST /api/v7_5/recommend` over HTTP with configured connect/read timeouts and validates the V7.5 response schema and scientific invariants (`FastApiV75ResponseValidator`).
3. **Phase 3 (Short write DB transaction):** Acquires an owner-scoped row lock on `business_projects`, verifies snapshot consistency (returns `409 Conflict` if the project changed or `404` if deleted during AI inference), evaluates provincial `market_benchmarks` citations, and atomically persists `ai_business_ideas`.

---

## 6. Running the Backend

### Native Host Execution (from `backend/`)

- **Windows PowerShell:** `.\mvnw.cmd spring-boot:run`
- **macOS / Linux:** `./mvnw spring-boot:run`

### Docker Compose Execution (from repository root)

```powershell
docker compose up -d --build backend
```

Default base URL: `http://127.0.0.1:8080`.

---

## 7. REST API Endpoints

All endpoints return the standard `ApiResponse<T>` envelope (`{ "success": true, "message": "...", "data": ... }`) on success and `ApiErrorResponse` on errors.

| Method | Endpoint | Authentication / Role | Purpose |
| --- | --- | --- | --- |
| `POST` | `/api/v1/auth/register` | Public | Legacy direct registration endpoint (blocked with `400` when `AUTH_REQUIRE_OTP_FOR_REGISTER=true`, default) |
| `POST` | `/api/v1/auth/register/request-otp` | Public | Validate signup payload, store an isolated BCrypt-hashed pending registration with an opaque `registrationId` and absolute lifetime (`900s` default), and send a 6-digit OTP email (`mailpit` `http://127.0.0.1:8025` / test `http://127.0.0.1:18025`) |
| `POST` | `/api/v1/auth/register/resend-otp` | Public | Issue a fresh 6-digit OTP for the specified `registrationId` + `email` after cooldown, capped to the original `registration_expires_at` ceiling (`429` if requested too soon) |
| `POST` | `/api/v1/auth/register/verify-otp` | Public | Verify 6-digit OTP for the specified `registrationId` + `email`, create `ACTIVE` user, remove pending OTP rows for that email, and return HS256 Bearer JWT (`201 Created`) |
| `POST` | `/api/v1/auth/password-reset/request-otp` | Public | Anti-enumeration password reset OTP request (`200` + opaque `resetId` for active, unknown, or suspended emails; sends email only for `ACTIVE` users) |
| `POST` | `/api/v1/auth/password-reset/resend-otp` | Public | Issue a fresh 6-digit reset OTP for `resetId` + `email` after cooldown, capped to `request_expires_at` (`429` if requested too soon) |
| `POST` | `/api/v1/auth/password-reset/verify-otp` | Public | Verify 6-digit reset OTP and issue a single-use `resetToken` (BCrypt-hashed in DB, `300s` default capped by `request_expires_at`) |
| `POST` | `/api/v1/auth/password-reset/confirm` | Public | Confirm `resetId` + `email` + single-use `resetToken` + `newPassword` (`>= 8` chars, `<= 72` UTF-8 bytes) and delete all pending reset sessions for that user |
| `POST` | `/api/v1/auth/login` | Public | Authenticate email/password and issue HS256 Bearer JWT |
| `GET` | `/api/v1/auth/me` | Authenticated JWT | Retrieve live profile for the authenticated user (rejects suspended accounts) |
| `GET` | `/api/v1/ai/health` | Authenticated JWT | Check FastAPI AI bridge status (`UP`, `DEGRADED`, `DOWN`, or `DISABLED`) |
| `POST` | `/api/v1/projects` | JWT + `ENTREPRENEUR` or `PROVIDER` | Create a `NEW` or `EXISTING` business project (validates mode-specific fields and optional PostGIS coordinates) |
| `GET` | `/api/v1/projects` | JWT + `ENTREPRENEUR` or `PROVIDER` | List projects owned by the authenticated user |
| `GET` | `/api/v1/projects/{projectId}` | JWT + `ENTREPRENEUR` or `PROVIDER` | Retrieve a single owned project by UUID |
| `PATCH` | `/api/v1/projects/{projectId}` | JWT + `ENTREPRENEUR` or `PROVIDER` | Partially update an owned project, coordinates, status, or clear location |
| `DELETE` | `/api/v1/projects/{projectId}` | JWT + `ENTREPRENEUR` or `PROVIDER` | Delete an owned project (returns `409` if protected dependent records exist) |
| `POST` | `/api/v1/projects/{projectId}/ideas/generate` | JWT + `ENTREPRENEUR` or `PROVIDER` | Generate and persist AI business ideas via FastAPI V7.5 (`201` if saved, `200` if empty guidance) |
| `POST` | `/api/v1/projects/{projectId}/ideas` | JWT + `ENTREPRENEUR` or `PROVIDER` | Manually save a single business idea under an owned project |
| `POST` | `/api/v1/projects/{projectId}/ideas/batch` | JWT + `ENTREPRENEUR` or `PROVIDER` | Atomically save a batch of business ideas under an owned project |
| `GET` | `/api/v1/projects/{projectId}/ideas` | JWT + `ENTREPRENEUR` or `PROVIDER` | List business ideas belonging to an owned project |
| `GET` | `/api/v1/projects/{projectId}/ideas/{ideaId}` | JWT + `ENTREPRENEUR` or `PROVIDER` | Retrieve a single business idea under an owned project |
| `DELETE` | `/api/v1/projects/{projectId}/ideas/{ideaId}` | JWT + `ENTREPRENEUR` or `PROVIDER` | Delete a business idea (clears `selectedIdeaId` cleanly if needed) |
| `PUT` | `/api/v1/projects/{projectId}/selected-idea` | JWT + `ENTREPRENEUR` or `PROVIDER` | Select a persisted business idea for the owned project |
| `DELETE` | `/api/v1/projects/{projectId}/selected-idea` | JWT + `ENTREPRENEUR` or `PROVIDER` | Clear the currently selected business idea |

**Authorization & Validation Notes (FST-06 FR-01 / FR-02):**

- **One sign-in, strict ownership (`FR-01`):** Both `ENTREPRENEUR` and `PROVIDER` accounts may manage only their own projects and business ideas. Cross-owner access is always rejected with `403 Forbidden`.
- **Admin separation:** `/api/v1/admin/**` endpoints require the `ADMIN` role (`ENTREPRENEUR` and `PROVIDER` receive `403 Forbidden`). `ADMIN` accounts cannot access owner `/api/v1/projects/**` endpoints (`403 Forbidden`).
- **Project validation (`FR-02` / WBS `1.2.2`):**
  - `entryMode: "NEW"` requires non-blank `title`, `province`, `skills`, `goals`, and `budgetAmount >= 0` (`0` is allowed; negative values rejected).
  - `entryMode: "EXISTING"` requires non-blank `title`, `province`, and `openedOn` when effective status is `OPERATING` (the default for `EXISTING`). `budgetAmount`, `skills`, and `goals` may be omitted (`null`), but negative capital and blank/whitespace-only strings (including Unicode whitespace such as `U+2003`) are rejected.
  - Optional GPS coordinates must be provided as a valid, finite `latitude`/`longitude` pair within bounds.
  - `PATCH /api/v1/projects/{projectId}` preserves omitted (`null`) fields and rejects blank/whitespace-only `title`, `province`, `skills`, or `goals` instead of erasing stored data.

---

## 8. Request Examples (Verified Against Java DTOs)

### Register (`POST /api/v1/auth/register`)

```bash
curl -X POST http://127.0.0.1:8080/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "email": "dara.example@smartrobor.test",
    "password": "SmartRoborExample#2026",
    "fullName": "Sok Dara",
    "phone": "012345678",
    "role": "ENTREPRENEUR",
    "languagePreference": "en"
  }'
```

### Login (`POST /api/v1/auth/login`)

```bash
curl -X POST http://127.0.0.1:8080/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "email": "dara.example@smartrobor.test",
    "password": "SmartRoborExample#2026"
  }'
```

### Get Current User (`GET /api/v1/auth/me`)

```bash
curl http://127.0.0.1:8080/api/v1/auth/me \
  -H "Authorization: Bearer <ACCESS_TOKEN>"
```

### Create Business Project (`POST /api/v1/projects`)

```bash
curl -X POST http://127.0.0.1:8080/api/v1/projects \
  -H "Authorization: Bearer <ACCESS_TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Phnom Penh Coffee Corner",
    "entryMode": "NEW",
    "province": "Phnom Penh",
    "budgetAmount": 2500.00,
    "skills": "barista, customer service",
    "goals": "stable monthly income",
    "latitude": 11.5564,
    "longitude": 104.9282
  }'
```

### Update Business Project (`PATCH /api/v1/projects/{projectId}`)

```bash
curl -X PATCH http://127.0.0.1:8080/api/v1/projects/<PROJECT_ID> \
  -H "Authorization: Bearer <ACCESS_TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{
    "budgetAmount": 3200.00,
    "skills": "barista, inventory, sales",
    "clearLocation": false
  }'
```

### Generate AI Business Ideas (`POST /api/v1/projects/{projectId}/ideas/generate`)

All request fields are optional (defaults derive from the saved PostgreSQL project):

```bash
curl -X POST http://127.0.0.1:8080/api/v1/projects/<PROJECT_ID>/ideas/generate \
  -H "Authorization: Bearer <ACCESS_TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{
    "topN": 3,
    "emergencyReserve": 500.00,
    "premises": "rent",
    "workCommitment": "full_time",
    "availableHoursPerWeek": 45.0,
    "riskTolerance": "moderate",
    "businessModes": ["physical", "online"],
    "includeRagEvidence": false
  }'
```

### Retrieve Ideas & Select an Idea

```bash
# List generated or manual ideas
curl http://127.0.0.1:8080/api/v1/projects/<PROJECT_ID>/ideas \
  -H "Authorization: Bearer <ACCESS_TOKEN>"

# Select an idea
curl -X PUT http://127.0.0.1:8080/api/v1/projects/<PROJECT_ID>/selected-idea \
  -H "Authorization: Bearer <ACCESS_TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{
    "ideaId": "<IDEA_ID>"
  }'
```

---

## 9. Automated Tests & Database Isolation

Automated tests load `src/test/resources/application-test.properties` (isolated test-only JWT secret) and **never target shared Supabase or normal dev databases**.

### Fast Tests (Unit, Validation, CORS, Security, AI Client & DB Safeguards — No Docker Needed)

- **Windows PowerShell:**
  ```powershell
  .\mvnw.cmd "-Dtest=!*IntegrationTest,!BackendApplicationTests" test
  ```
- **macOS / Linux:**
  ```bash
  ./mvnw '-Dtest=!*IntegrationTest,!BackendApplicationTests' test
  ```

### Full Verification (Includes Real PostGIS Integration & Concurrency Tests)

- **Option A — Default Disposable Testcontainers (Docker Desktop running):**
  - Windows PowerShell: `.\mvnw.cmd clean verify`
  - macOS / Linux: `./mvnw clean verify`
- **Option B — Isolated Local PostGIS Test Database (No Docker):**
  Provision a disposable loopback database whose name explicitly identifies it as a test database (for example `smartrobor_test`) and load `V1__initial_smartrobor_schema.sql`:
  - Windows PowerShell:
    ```powershell
    $env:SMARTROBOR_TEST_DB_URL="jdbc:postgresql://127.0.0.1:5432/smartrobor_test"
    $env:SMARTROBOR_TEST_DB_USERNAME="postgres"
    $env:SMARTROBOR_TEST_DB_PASSWORD="your-local-test-password"
    .\mvnw.cmd clean verify
    ```
  - macOS / Linux:
    ```bash
    SMARTROBOR_TEST_DB_URL=jdbc:postgresql://127.0.0.1:5432/smartrobor_test \
    SMARTROBOR_TEST_DB_USERNAME=postgres \
    SMARTROBOR_TEST_DB_PASSWORD=your-local-test-password \
    ./mvnw clean verify
    ```

**Safety Guard (`IsolatedTestDatabaseValidator`):** Before any integration test initializes or writes data, external `SMARTROBOR_TEST_DB_URL` overrides are parsed and rejected if they target non-loopback hosts, Supabase hosts/poolers, multi-host JDBC strings, unsafe parameter overrides, or non-test database names (such as `postgres`, `smartrobor`, `dev`, or `prod`).

---

## 10. Common Error Responses

| HTTP Status | Meaning | Typical Cause |
| --- | --- | --- |
| `400 Bad Request` | Validation or malformed payload (`fieldErrors`) | Missing required `NEW` fields (`budgetAmount`, `skills`, `goals`), negative capital, blank/Unicode-whitespace strings, missing `openedOn` for `OPERATING`, invalid province/GPS bounds, or password > 72 UTF-8 bytes |
| `401 Unauthorized` | Missing, expired, or invalid JWT | No `Authorization: Bearer ...` header or suspended/non-existent user |
| `403 Forbidden` | Role, ownership, or CORS denial | `ADMIN` calling `/api/v1/projects/**`, non-`ADMIN` (`ENTREPRENEUR`/`PROVIDER`) calling `/api/v1/admin/**`, accessing another owner's project/idea, `ADMIN` self-registration, or unapproved CORS origin |
| `404 Not Found` | Missing resource | Unknown project or idea UUID |
| `409 Conflict` | Business/DB integrity conflict | Duplicate email, deleting project with protected children, or stale project snapshot during AI generation |
| `502 Bad Gateway` | Invalid upstream AI payload | FastAPI returned malformed JSON or violated V7.5 scientific invariants |
| `503 Service Unavailable` | AI service disabled or unavailable | `AI_SERVICE_ENABLED=false`, FastAPI offline/timed out, or FastAPI missing external ML datasets (`503`) |

---

## 11. Troubleshooting

| Symptom | Cause | Resolution |
| --- | --- | --- |
| `JWT_SECRET (app.jwt.secret) must be configured externally` | Missing or `< 32` UTF-8 byte `JWT_SECRET` | Generate a 48-byte Base64 secret and set `JWT_SECRET` in `backend/.env`. |
| `Wildcard CORS origins are not allowed` | `*` placed in `CORS_ALLOWED_ORIGINS` | Use explicit comma-separated origins (e.g. `http://localhost:5173,http://127.0.0.1:5173`). |
| `Schema-validation: missing table [public.users]` | Target database does not have the 14-table V1 schema | Use fresh local Docker PostGIS (`compose.yaml`) or confirm Supabase schema deployment. |
| `Password must not exceed 72 UTF-8 bytes` | Multibyte Khmer/Unicode password exceeds BCrypt's 72-byte limit | Use a password at least 8 characters long and within 72 UTF-8 bytes. |
| `Could not find a valid Docker environment` during `mvnw clean verify` | Docker daemon stopped and `SMARTROBOR_TEST_DB_URL` unset | Start Docker Desktop, configure an isolated local `smartrobor_test` DB, or run the fast test subset. |
| `GET /api/v1/ai/health` returns `DEGRADED` or `DOWN` | FastAPI lacks external ML datasets (`DEGRADED`) or is unreachable (`DOWN`) | Start FastAPI via `compose.ai.yaml` and mount team ML datasets via `ML_DATASETS_DIR` (see [`machine_learning/README.md`](../machine_learning/README.md)). |
