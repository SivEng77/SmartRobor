# SmartRobor

SmartRobor is a business planning, location-aware feasibility, and AI-assisted decision support platform designed for Cambodian entrepreneurs. This monorepo unifies the Spring Boot REST API, PostgreSQL/PostGIS database schema, FastAPI Machine Learning service (SmartRobor AI V7.5 / V7.7.2 research track), React web client, Flutter cross-platform client, and standardized Docker Compose workflows.

---

## 1. Project Overview & Implementation Status

| Module | Directory | Current Status | Summary |
| --- | --- | --- | --- |
| **Backend REST API** | [`backend/`](backend/README.md) | **Implemented (Sprint 1)** | Spring Boot 4.2.0 REST API with JWT authentication, RBAC (`ENTREPRENEUR`, `PROVIDER`, `ADMIN`), owner-isolated Business Project CRUD with PostGIS GPS coordinates, AI Business Idea CRUD/selection, and a three-phase transactional bridge to FastAPI V7.5. |
| **PostgreSQL + PostGIS Schema** | [`docker/postgres/`](docker/postgres/init-smartrobor.sql) & [`V1__initial_smartrobor_schema.sql`](backend/src/main/resources/db/migration/V1__initial_smartrobor_schema.sql) | **Implemented (V1 Schema)** | 14 approved SmartRobor tables, 28 foreign-key relationships, PostGIS (`extensions` schema), Row Level Security (RLS), and project-isolation triggers. |
| **FastAPI AI Service** | [`machine_learning/`](machine_learning/README.md) | **Implemented (External Datasets Required)** | Python 3.12 / FastAPI service exposing `/live`, `/health`, `/ready`, and `/api/v7_5/recommend` (profitability prediction intentionally disabled). Builds cleanly from Git; requires external team-managed ML datasets mounted read-only at runtime for live recommendations. |
| **Web Application** | [`web_app/`](web_app/README.md) | **Starter UI Playground** | React 19 + Vite 8 + Tailwind CSS v4 style verification app. Authentication and backend API integration are planned for upcoming sprints. |
| **Mobile Application** | [`mobile_app/`](mobile_app/README.md) | **Starter Counter Demo** | Default Flutter 3.47.1 template app with Docker Web preview and widget test pipeline. Business planning screens and API integration are planned for upcoming sprints. |

> **Scope note:** Sprint 2+ features (marketplace listings, supplier quotations, live financial monitoring dashboards, and connected React/Flutter client screens) are not yet implemented.

---

## 2. System Architecture

Clients communicate exclusively through the Spring Boot REST API; neither the React nor Flutter client connects directly to PostgreSQL or Supabase.

```mermaid
flowchart LR
    Web["React Web App (web_app:5173)\n[Starter UI — planned API integration]"]
    Mobile["Flutter Client (mobile_app:3000 / Native)\n[Starter Demo — planned API integration]"]
    Backend["Spring Boot REST API (backend:8080)\nJWT Auth · RBAC · Spring Data JPA"]
    LocalDB[("Mode A: Local Docker PostGIS\npostgis:5432 / host 127.0.0.1:5433\n14 tables · extensions.postgis")]
    Supabase[("Mode B: Optional Supabase\nSession Pooler (TLS)\nExternal shared dev DB")]
    FastAPI["FastAPI AI Service (ai-service:8172)\n[Optional: compose.ai.yaml or host]"]
    Datasets[("External Team ML Datasets\nMounted :ro at /data/datasets")]

    Web -. "Planned REST + JWT (CORS)" .-> Backend
    Mobile -. "Planned REST + JWT (CORS)" .-> Backend
    Backend -->|"JDBC (Mode A: Local Docker)"| LocalDB
    Backend -. "JDBC TLS (Mode B: Optional)" .-> Supabase
    Backend -->|"HTTP /health & /api/v7_5/recommend\n(outside DB transaction)"| FastAPI
    FastAPI -->|"Read-only CSV & SQLite"| Datasets
```

---

## 3. Repository Structure

```text
SmartRobor/
├── backend/                     # Spring Boot 4.2.0 REST API (Java 21, Maven Wrapper, PostGIS JPA, Tests)
├── web_app/                     # React 19 + Vite 8 + Tailwind CSS v4 frontend (currently starter UI)
├── mobile_app/                  # Flutter 3.47.1 cross-platform app (currently starter demo + Docker Web preview)
├── machine_learning/            # Python 3.12 FastAPI AI microservice & SmartRobor AI V7.5/V7.7.2 research track
├── docker/
│   └── postgres/
│       └── init-smartrobor.sql  # Fresh-volume PostGIS bootstrap script loading V1__initial_smartrobor_schema.sql
├── compose.yaml                 # PostGIS, backend and web with mobile, ai and test profiles
├── compose.ai.yaml              # Full-Docker AI overlay (starts ai-service and routes backend -> http://ai-service:8172)
├── .gitignore                   # Root ignore rules (protects .env files and generated build outputs)
├── .gitattributes               # Cross-platform LF normalization for Dockerfiles, Compose YAML, and shell scripts
└── README.md                    # Team entry point (this file)
```

---

## 4. Technology Stack

Exact version pins are distinguished from floating Docker image tags and semver ranges:

| Component | Technology | Version | Pin Type | Source of Truth |
| --- | --- | --- | --- | --- |
| **Backend Runtime** | Eclipse Temurin JDK / JRE | Java `21` (`eclipse-temurin:21-jdk` / `21-jre`) | Floating major tag (`21`) | [`backend/Dockerfile`](backend/Dockerfile), [`backend/pom.xml`](backend/pom.xml) |
| **Backend Framework** | Spring Boot + Maven Wrapper | Spring Boot `4.2.0`, Maven `3.10.2` (wrapper `3.3.4`) | Exact pin | [`backend/pom.xml`](backend/pom.xml), [`backend/.mvn/wrapper/maven-wrapper.properties`](backend/.mvn/wrapper/maven-wrapper.properties) |
| **Database** | PostgreSQL + PostGIS | `postgis/postgis:16-3.4` (`extensions` schema) | Major/minor image tag (`16-3.4`) | [`compose.yaml`](compose.yaml), [`AbstractPostgisIntegrationTest.java`](backend/src/test/java/com/smartrobor/backend/support/AbstractPostgisIntegrationTest.java) |
| **Web Runtime** | Node.js | `26.13.0` (`node:26.13.0-slim`); engine `>=22.12.0` | Exact pin (Docker/`.nvmrc`) / range (`package.json`) | [`web_app/Dockerfile`](web_app/Dockerfile), [`web_app/.nvmrc`](web_app/.nvmrc), [`web_app/package.json`](web_app/package.json) |
| **Web Stack** | React, Vite, Tailwind CSS, ESLint | React `19.3.1`, Vite `8.4.1`, Tailwind `4.3.5`, ESLint `10.16.0` | Exact lockfile pin | [`web_app/package-lock.json`](web_app/package-lock.json) |
| **Mobile Stack** | Flutter + Dart | Flutter `3.47.1`, Dart `3.13.1` (`sdk: ^3.12.2`) | Exact pin (Docker/`.fvmrc`) / range (`pubspec.yaml`) | [`mobile_app/Dockerfile`](mobile_app/Dockerfile), [`mobile_app/.fvmrc`](mobile_app/.fvmrc), [`mobile_app/pubspec.yaml`](mobile_app/pubspec.yaml) |
| **Static Web Server** | Nginx (production stages) | `nginx:1.27-alpine` | Minor image tag (`1.27`) | [`web_app/Dockerfile`](web_app/Dockerfile), [`mobile_app/Dockerfile`](mobile_app/Dockerfile) |
| **AI Service Runtime** | Python + FastAPI + Uvicorn | `python:3.12-slim`, FastAPI `0.168.4`, Uvicorn `0.58.0`, Pydantic `2.14.4` | Floating minor tag (`3.12-slim`) / exact pip pins | [`machine_learning/Dockerfile`](machine_learning/Dockerfile), [`machine_learning/requirements-service.txt`](machine_learning/requirements-service.txt) |

---

## 5. Prerequisites

### Docker-Only Workflow (Recommended for Onboarding)

- **Git**
- **Docker Desktop** (Windows/macOS) or **Docker Engine + Docker Compose v2** (Linux)
- *(Optional, for live AI recommendations)* The **team-managed ML dataset bundle** obtained privately from the ML track (never committed to Git).

### Native Host Development (Optional, Per Module)

- **Backend:** JDK 21 (`java -version`). Maven Wrapper (`.\mvnw.cmd` / `./mvnw`) is included.
- **Web App:** Node.js `26.13.0` (matches [`web_app/.nvmrc`](web_app/.nvmrc); minimum `>=22.12.0`).
- **Mobile App:** Flutter `3.47.1` (matches [`mobile_app/.fvmrc`](mobile_app/.fvmrc) via `fvm use`) plus Android Studio / Xcode for native device builds.
- **FastAPI AI Service:** Python `3.12` virtual environment (`.venv`) and runtime requirements from [`machine_learning/requirements-service.txt`](machine_learning/requirements-service.txt).

---

## 6. Quick Start for New Teammates

This default quick start uses an **isolated local Docker PostGIS database** and safe local-only credentials so you can run the entire stack without touching shared Supabase data.

### Step 1 — Clone and Select Branch

```powershell
git clone https://github.com/SivEng77/SmartRobor.git
cd SmartRobor
git switch develop
```

*(If reviewing or working on the Docker setup branch, switch to `chore/docker-setup` instead.)*

### Step 2 — Create `backend/.env` from the Template

- **Windows PowerShell:**
  ```powershell
  Copy-Item backend\.env.example backend\.env
  ```
- **macOS / Linux:**
  ```bash
  cp backend/.env.example backend/.env
  ```

Never commit `backend/.env` to Git (it is ignored by `.gitignore` and excluded by `.dockerignore`).

### Step 3 — Generate a Strong Local `JWT_SECRET` (Minimum 32 UTF-8 Bytes)

- **Windows PowerShell:**
  ```powershell
  $bytes = New-Object byte[] 48; [System.Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($bytes); [Convert]::ToBase64String($bytes)
  ```
- **macOS / Linux:**
  ```bash
  openssl rand -base64 48
  ```

### Step 4 — Configure Safe Local PostGIS in `backend/.env`

Open `backend/.env` and set:

```properties
DB_URL=jdbc:postgresql://postgis:5432/smartrobor?sslmode=disable
DB_USERNAME=postgres
DB_PASSWORD=smartrobor_local_dev
JWT_SECRET=<paste-generated-secret-here>
CORS_ALLOWED_ORIGINS=http://localhost:5173,http://localhost:3000,http://127.0.0.1:5173,http://127.0.0.1:3000
```

Leave `AI_SERVICE_ENABLED=true` (or set `AI_SERVICE_ENABLED=false` if you want to disable the AI bridge completely).

### Step 5 — Start the Default Development Stack

```powershell
docker compose up -d --build
```

### Step 6 — Verify Service Health

```powershell
docker compose ps
```

Wait until `postgis`, `backend` and `web_app` report `healthy`. The development backend still follows `backend/.env` and may use Supabase even when PostGIS is running.

#### Optional services in the same Compose project

If native FastAPI occupies 8172, put `DOCKER_AI_PORT=18197` in the ignored repository-root `.env`. This changes only the published Docker port. The internal port stays 8172.

```powershell
docker compose --profile mobile up -d mobile_app
docker compose --profile ai up -d ai-service
# Start only the isolated API, its database and the shared Docker AI service.
docker compose --profile test up -d backend-test
docker compose --profile "*" ps
# Stop optional services when finished. Keep ai-service running if dev uses the AI overlay.
docker compose --profile "*" stop backend-test postgis-test mobile_app ai-service
```

Use `http://127.0.0.1:18097` for Postman tests. Test SQL uses `postgis-test:5432` (host 15497) and the separate `postgis_test_data` volume. Sign in again after each test backend restart because its signing key is ephemeral. The AI server is shared with Docker AI mode. The ai profile alone starts the server without switching development traffic. Use Step 8 for that switch.

Existing databases keep their schema. Check migration compatibility before rebuilding the test backend against an older database. Stop optional services explicitly because a default `up` leaves them running. Avoid volume removal and pruning when retaining data.

### Step 7 — Open Local Services

- **Backend REST API:** `http://127.0.0.1:8080` (unauthenticated `GET /api/v1/auth/me` returns `401` when healthy)
- **React Web App:** `http://127.0.0.1:5173` (or `http://localhost:5173`)
- **Flutter Web Preview** (mobile profile) on `http://127.0.0.1:3000`
- **Local PostGIS Database:** `127.0.0.1:5433` (database `smartrobor`)

### Step 8 — Optional: Start Full-Docker Stack with FastAPI AI Service

Use [`compose.ai.yaml`](compose.ai.yaml) so Docker starts `ai-service` and automatically routes `backend` to `http://ai-service:8172` over internal Docker DNS:

- **Windows PowerShell (with team ML dataset directory):**
  ```powershell
  $env:ML_DATASETS_DIR="C:\path\to\smartrobor-ml-datasets"
  docker compose -f compose.yaml -f compose.ai.yaml up -d --build
  ```
- **macOS / Linux:**
  ```bash
  ML_DATASETS_DIR=/path/to/smartrobor-ml-datasets docker compose -f compose.yaml -f compose.ai.yaml up -d --build
  ```

> Without the 6 required external ML datasets, `ai-service` starts and serves `/live` (`200`) and `/health` (`200`, `status: "degraded"`), while `/ready` and `POST /api/v7_5/recommend` fail closed with HTTP `503` so Docker never reports missing-data AI as healthy. See [`machine_learning/README.md`](machine_learning/README.md) for the dataset manifest.

---

## 7. Environment Configuration

### Precedence Rules

1. **Docker Compose interpolation (`${VAR:-default}`)** reads your shell environment (and an optional root `.env` if you create one) to resolve host port mappings, `LOCAL_DB_*`, `DOCKER_AI_SERVICE_URL`, and `ML_DATASETS_DIR`.
2. **Docker Compose `environment:`** on a service overrides values loaded from `env_file`. In [`compose.yaml`](compose.yaml), `backend` pins `SERVER_PORT=8080`, `JPA_DDL_AUTO=validate`, and `AI_SERVICE_URL` (`http://host.docker.internal:8172` by default, or `http://ai-service:8172` when using [`compose.ai.yaml`](compose.ai.yaml)).
3. **Docker Compose `env_file: ./backend/.env`** supplies backend database, JWT, CORS, and AI toggle settings to the `backend` container.
4. **Native Spring Boot (`mvnw`)** reads `backend/.env` automatically via `spring.config.import=optional:file:./.env[.properties]` when executed from `backend/` (process environment variables override `.env`).
5. **FastAPI (`machine_learning/`)** reads process environment variables (`AI_SERVICE_HOST`, `AI_SERVICE_PORT`, `SMARTROBOR_DATASETS_DIR`); inside Docker, `SMARTROBOR_DATASETS_DIR` is set to `/data/datasets`.

### Key Environment Variables

| Variable | Purpose | Required | Default | Configuration File / Consumer |
| --- | --- | --- | --- | --- |
| `DB_URL` | Full JDBC URL override (used for Local PostGIS Mode A) | Mode A only | Derived from `DB_HOST/PORT/NAME` with `?sslmode=require` | `backend/.env` (Spring Boot) |
| `DB_HOST` | PostgreSQL / Supabase host (Mode B; keep `DB_URL` commented out) | Mode B only | *(none)* | `backend/.env` (Spring Boot) |
| `DB_PORT` | Remote PostgreSQL port | No | `5432` | `backend/.env` (Spring Boot) |
| `DB_NAME` | Remote PostgreSQL database name | No | `postgres` | `backend/.env` (Spring Boot) |
| `DB_USERNAME` | Database username | Yes | *(none)* | `backend/.env` (Spring Boot) |
| `DB_PASSWORD` | Database password | Yes | *(none)* | `backend/.env` (Spring Boot) |
| `LOCAL_DB_PORT` | Host port mapped to local `postgis:5432` | No | `5433` | Shell / `compose.yaml` interpolation |
| `LOCAL_DB_USERNAME` | Local Docker PostGIS bootstrap user | No | `postgres` | Shell / `compose.yaml` interpolation |
| `LOCAL_DB_PASSWORD` | Local Docker PostGIS bootstrap password | No | `smartrobor_local_dev` | Shell / `compose.yaml` interpolation |
| `JWT_SECRET` | HS256 signing key (minimum 32 UTF-8 bytes; no fallback) | **Yes** | *(none — fails fast)* | `backend/.env` (Spring Boot) |
| `JWT_ISSUER` | Expected JWT `iss` claim | No | `smartrobor-backend` | `backend/.env` (Spring Boot) |
| `JWT_EXPIRATION_MS` | Access token TTL in milliseconds | No | `86400000` (24h) | `backend/.env` (Spring Boot) |
| `CORS_ALLOWED_ORIGINS` | Comma-separated browser origins (wildcards rejected) | No | `http://localhost:5173,http://localhost:3000,http://127.0.0.1:5173,http://127.0.0.1:3000` | `backend/.env` (Spring Boot) |
| `SERVER_PORT` | Native Spring Boot HTTP port (pinned to `8080` inside Docker) | No | `8080` | `backend/.env` / `compose.yaml` |
| `BACKEND_PORT` | Host port mapped to `backend:8080` | No | `8080` | Shell / `compose.yaml` interpolation |
| `WEB_PORT` | Host port mapped to `web_app:5173` | No | `5173` | Shell / `compose.yaml` interpolation |
| `MOBILE_WEB_PORT` | Host port mapped to `mobile_app:3000` | No | `3000` | Shell / `compose.yaml` interpolation |
| `JPA_DDL_AUTO` | Hibernate schema strategy (pinned to `validate` in Docker) | No | `validate` | `backend/.env` / `compose.yaml` |
| `AI_SERVICE_ENABLED` | Enables or disables Spring Boot FastAPI bridge | No | `true` | `backend/.env` (Spring Boot) |
| `AI_SERVICE_URL` | FastAPI base URL for native host `mvnw` runs | No | `http://127.0.0.1:8172` | `backend/.env` (Spring Boot) |
| `DOCKER_AI_SERVICE_URL` | Overrides backend AI URL inside Docker Compose | No | `http://host.docker.internal:8172` (default) / `http://ai-service:8172` (`compose.ai.yaml`) | Shell / `compose.yaml` / `compose.ai.yaml` |
| `AI_SERVICE_PORT` | FastAPI host-facing port | No | `8172` | Shell / `compose.yaml` / `machine_learning/.env` |
| `AI_CONNECT_TIMEOUT_MS` | FastAPI HTTP connect timeout (ms) | No | `3000` | `backend/.env` (Spring Boot) |
| `AI_READ_TIMEOUT_MS` | FastAPI HTTP read timeout (ms) | No | `10000` | `backend/.env` (Spring Boot) |
| `AI_BENCHMARK_MAX_AGE_DAYS` | Provincial benchmark freshness window (days) | No | `365` | `backend/.env` (Spring Boot) |
| `ML_DATASETS_DIR` | Host path mounted read-only into `ai-service:/data/datasets` | For live AI | `./machine_learning/datasets` | Shell / `compose.yaml` |
| `SMARTROBOR_DATASETS_DIR` | Runtime dataset directory read by FastAPI | For live AI | `/data/datasets` (Docker) / repo `datasets/` (native) | `machine_learning/Dockerfile` / host env |

---

## 8. Database Modes

### Mode A — Local Docker PostgreSQL 16 + PostGIS 3.4 (Default Onboarding)

- **Database:** `smartrobor` (with `postgis` installed in schema `extensions` and all 14 approved tables from [`V1__initial_smartrobor_schema.sql`](backend/src/main/resources/db/migration/V1__initial_smartrobor_schema.sql)).
- **Container address:** `postgis:5432`
- **Host address:** `127.0.0.1:5433`
- **JDBC URL inside Docker `backend`:** `jdbc:postgresql://postgis:5432/smartrobor?sslmode=disable`
- **JDBC URL for native host `mvnw`:** `jdbc:postgresql://127.0.0.1:5433/smartrobor?sslmode=disable`
- **Initialization behavior:** [`docker/postgres/init-smartrobor.sql`](docker/postgres/init-smartrobor.sql) executes **only when the `smartrobor_postgis_data` volume is initialized for the first time**. Existing persistent volumes keep their data across restarts and do not automatically re-run init scripts.

### Mode B — Shared Supabase Session Pooler (Optional)

- Comment out `DB_URL` in `backend/.env` (do not set it to blank) and fill in the private team credentials:
  ```properties
  DB_HOST=<your-supabase-session-pooler-host>
  DB_PORT=5432
  DB_NAME=postgres
  DB_USERNAME=<your-supabase-username>
  DB_PASSWORD=<your-supabase-password>
  # DB_URL=jdbc:postgresql://postgis:5432/smartrobor?sslmode=disable
  ```
- Spring Boot automatically builds `jdbc:postgresql://${DB_HOST}:${DB_PORT}/${DB_NAME}?sslmode=require`.
- Start `backend` without launching local PostGIS when using Supabase:
  ```powershell
  docker compose up -d --build --no-deps backend
  ```
- Never run synthetic integration or write tests against shared Supabase.

---

## 9. Service Ports & Networking

| Service | Host URL | Container Address | Purpose |
| --- | --- | --- | --- |
| `backend` | `http://127.0.0.1:8080` (`http://localhost:8080`) | `http://backend:8080` | Spring Boot REST API |
| `web_app` | `http://127.0.0.1:5173` (`http://localhost:5173`) | `http://web_app:5173` | React + Vite dev server |
| `mobile_app` | `http://127.0.0.1:3000` (`http://localhost:3000`) | `http://mobile_app:3000` | Flutter Web dev preview |
| `postgis` | `127.0.0.1:5433` | `postgis:5432` | Local PostgreSQL 16 + PostGIS 3.4 |
| `ai-service` *(optional)* | `http://127.0.0.1:8172` | `http://ai-service:8172` | FastAPI AI microservice & Swagger `/docs` |

- **`localhost` vs `127.0.0.1`:** Browsers treat these as distinct CORS origins. Spring Boot allows all four local frontend origins (`localhost:5173`, `127.0.0.1:5173`, `localhost:3000`, `127.0.0.1:3000`) by default without wildcards.
- **`host.docker.internal`:** Used by the default `compose.yaml` so a containerized `backend` reaches a natively running host FastAPI server on port `8172` (`extra_hosts: host.docker.internal:host-gateway` enables Linux support too).
- **Docker Service DNS (`postgis`, `ai-service`):** Used for container-to-container traffic inside Compose networks. The hyphenated `ai-service` name complies with RFC-1123 so Java's `HttpClient` accepts it cleanly.

---

## 10. Docker Command Reference

### Safe Daily Commands (Preserve Database Volumes)

```powershell
# Validate Compose configurations
docker compose config --quiet
docker compose config --services
docker compose -f compose.yaml -f compose.ai.yaml config --services

# Build images
docker compose build
docker compose -f compose.yaml -f compose.ai.yaml build ai-service

# Start default lightweight stack (postgis, backend, web_app)
docker compose up -d --build

# Start an individual service
docker compose up -d --build web_app

# Start full-Docker AI-enabled stack (backend routes automatically to http://ai-service:8172)
docker compose -f compose.yaml -f compose.ai.yaml up -d --build

# Inspect service health and logs
docker compose ps
docker compose logs --tail=100
docker compose logs -f backend
docker compose -f compose.yaml -f compose.ai.yaml logs -f ai-service

# Run commands inside pinned containers
docker compose exec web_app npm run lint
docker compose exec mobile_app flutter analyze

# Restart or rebuild a changed service
docker compose restart backend
docker compose up -d --build backend

# Stop containers cleanly WITHOUT deleting local PostGIS data
docker compose down
```

### Destructive Reset (Local Disposable Database Only)

> **WARNING:** The command below **permanently deletes** the local `smartrobor_postgis_data` Docker volume so PostGIS re-initializes from [`V1__initial_smartrobor_schema.sql`](backend/src/main/resources/db/migration/V1__initial_smartrobor_schema.sql) on next startup. Do **not** run this if you need to keep local database rows.

```powershell
docker compose down -v
```

---

## 11. Running Tests

### Backend (Spring Boot)

- **Fast Suite (Unit + Web Security + CORS + DB Safeguard Validator — no Docker required):**
  - Windows PowerShell:
    ```powershell
    cd backend
    .\mvnw.cmd "-Dtest=!*IntegrationTest,!BackendApplicationTests" test
    ```
  - macOS / Linux:
    ```bash
    cd backend
    ./mvnw '-Dtest=!*IntegrationTest,!BackendApplicationTests' test
    ```
- **Full Verification (includes real Testcontainers PostgreSQL 16 + PostGIS 3.4 integration & concurrency tests — requires Docker running):**
  - Windows PowerShell:
    ```powershell
    cd backend
    .\mvnw.cmd clean verify
    ```
  - macOS / Linux:
    ```bash
    cd backend
    ./mvnw clean verify
    ```
- Integration tests are protected by [`IsolatedTestDatabaseValidator`](backend/src/test/java/com/smartrobor/backend/support/IsolatedTestDatabaseValidator.java), which rejects Supabase, remote hosts, and non-test database names before opening any connection.

### React Web App

```powershell
docker compose exec web_app npm ci
docker compose exec web_app npm run lint
docker compose exec web_app npm run build
```

### Flutter Mobile App

```powershell
docker compose exec mobile_app flutter --version
docker compose exec mobile_app dart --version
docker compose exec mobile_app flutter pub get --enforce-lockfile
docker compose exec mobile_app flutter analyze
docker compose exec mobile_app flutter test
docker compose exec mobile_app flutter build web --release
```

### FastAPI AI Service

- **Native (from `machine_learning/` with `.venv`):**
  ```powershell
  cd machine_learning
  .\.venv\Scripts\python.exe -m pytest -v tests/test_runtime_assets_and_readiness.py
  ```
- **Docker Health & AI Connectivity Checks:**
  ```powershell
  docker compose ps
  curl.exe -s http://127.0.0.1:8172/live
  curl.exe -s http://127.0.0.1:8172/health
  curl.exe -i http://127.0.0.1:8172/ready
  ```

---

## 12. Git Branch Workflow

```text
feature/*  |  fix/*  |  chore/*
              │
              ▼  Pull Request + Review
           develop       (team integration)
              │
              ▼  Pull Request + Integration Testing
           staging       (pre-release verification)
              │
              ▼  Pull Request + Final Acceptance
            main         (approved stable baseline)
```

- Create task-specific branches from `develop` and promote changes through Pull Requests.
- Never commit real `.env` files, database passwords, JWT secrets, or private ML datasets.
- Never force-push or rewrite history on shared branches (`develop`, `staging`, `main`).

---

## 13. Troubleshooting

| Issue | Likely Cause | Verified Fix |
| --- | --- | --- |
| Docker daemon connection error | Docker Desktop / Engine is not running | Start Docker Desktop and wait for `docker version` to return server info. |
| Port already in use (`8080`, `5173`, `3000`, `5433`, `8172`) | Another local service or container is bound to that port | Stop the conflicting process or override `BACKEND_PORT`, `WEB_PORT`, `MOBILE_WEB_PORT`, `LOCAL_DB_PORT`, or `AI_SERVICE_PORT`. |
| `backend/.env` missing | Template was not copied | Run `Copy-Item backend\.env.example backend\.env` (`cp backend/.env.example backend/.env`) and set `JWT_SECRET`. |
| `JWT_SECRET (app.jwt.secret) must be configured externally` | Missing, blank, or `< 32` UTF-8 byte `JWT_SECRET` | Generate a 48-byte Base64 secret (Step 3) and add `JWT_SECRET=...` to `backend/.env`. |
| Database connection refused / auth error | Wrong DB mode in `backend/.env` (`DB_URL` vs `DB_HOST`) | For local Docker PostGIS, use `DB_URL=jdbc:postgresql://postgis:5432/smartrobor?sslmode=disable`. For Supabase, comment out `DB_URL` and set `DB_HOST/USERNAME/PASSWORD`. |
| PostGIS schema validation failed (`missing table`) | Target DB lacks the 14-table V1 schema or PostGIS `extensions` schema | Verify local PostGIS initialized cleanly (`docker compose logs postgis`) or check shared Supabase migration status. |
| Updated `init-smartrobor.sql` did not run on existing volume | PostgreSQL init scripts run only on brand-new volumes | Only for disposable local data: reset the local volume with `docker compose down -v` and start again. |
| `backend` container unhealthy | Startup failure (bad DB credentials, invalid `JWT_SECRET`, or schema mismatch) | Inspect `docker compose logs --tail=100 backend` to see the exact startup error. |
| Browser CORS `403 Forbidden` | Origin not listed in `CORS_ALLOWED_ORIGINS` (e.g., `127.0.0.1` missing in old `backend/.env`) | Update `CORS_ALLOWED_ORIGINS` in `backend/.env` to include both `localhost` and `127.0.0.1` ports, then run `docker compose up -d backend`. |
| FastAPI connection failure (`503` / AI health `DOWN`) | FastAPI is not running or `backend` points to the wrong host | For full Docker AI, start with `docker compose -f compose.yaml -f compose.ai.yaml up -d --build`. For host FastAPI, run `uvicorn` on port `8172`. |
| AI health `DEGRADED` / `/ready` returns `503` | External ML datasets are not mounted or contain 0-byte placeholders | Set `ML_DATASETS_DIR` to the real team dataset folder containing the 6 required files listed in [`machine_learning/README.md`](machine_learning/README.md). |
| `ai-service` does not start with `docker compose up` | `ai-service` uses the optional `ai` profile by default | Start with `docker compose -f compose.yaml -f compose.ai.yaml up -d --build` (or pass `--profile ai` with `DOCKER_AI_SERVICE_URL=http://ai-service:8172`). |
| Java `IllegalArgumentException` on AI hostname | Underscores in custom Docker service names fail Java RFC-1123 URI parsing | Keep the hyphenated service DNS name `ai-service` (`http://ai-service:8172`). |
| `./mvnw: Permission denied` or CRLF `\r` error | Windows checkout line endings on shell scripts | `.gitattributes` enforces LF; inside Docker `backend/Dockerfile` strips `\r` and runs `chmod +x mvnw`. On Linux/macOS host run `chmod +x backend/mvnw`. |
| React native binary / `node_modules` errors on Windows | Host Windows `node_modules` conflicting with Linux container | Keep `/app/node_modules` isolated in `compose.yaml`; refresh with `docker compose up -d --build -V web_app` after lockfile edits. |
| Flutter dependency mismatch | `pubspec.lock` drift or wrong host Flutter version | Run `docker compose exec mobile_app flutter pub get --enforce-lockfile` or use `fvm use` (`3.47.1`) on host. |

---

## Module Documentation

- [`backend/README.md`](backend/README.md) — Spring Boot API endpoints, DTO examples, PostGIS schema, AI bridge modes, and backend test isolation.
- [`machine_learning/README.md`](machine_learning/README.md) — FastAPI runtime setup, external ML dataset manifest, Docker mounting, readiness checks, and research documentation links.
- [`web_app/README.md`](web_app/README.md) — React + Vite + Tailwind v4 starter setup, Docker dev/Nginx runtime, and lint/build commands.
- [`mobile_app/README.md`](mobile_app/README.md) — Flutter 3.47.1 starter setup, Docker Web preview, and native Android/iOS workflow notes.
