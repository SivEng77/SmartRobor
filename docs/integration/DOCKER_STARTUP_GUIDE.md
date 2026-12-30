# SmartRobor V8.0 — Docker Compose Startup & Operations Guide

---

## 1. Container Topology

```mermaid
flowchart LR
    HOST["Developer Workstation<br/>Windows / macOS / Linux"]
    PG["postgis (16-3.4)<br/>127.0.0.1:5433 -> 5432<br/>Volume: smartrobor_postgis_data"]
    BE["backend (Spring Boot 4.2 / Java 21)<br/>127.0.0.1:8080 -> 8080<br/>JPA_DDL_AUTO=validate"]
    AI["ai-service (FastAPI / Python 3.12)<br/>127.0.0.1:8172 -> 8172<br/>Mount: ML_DATASETS_DIR -> /data/datasets:ro"]
    WEB["web_app (React / Vite)<br/>127.0.0.1:5173 -> 5173"]
    MOB["mobile_app (Flutter Web)<br/>127.0.0.1:3000 -> 3000"]

    BE -->|JDBC postgis:5432/smartrobor| PG
    BE -->|Internal DNS http://ai-service:8172<br/>via compose.ai.yaml| AI
    WEB -->|HTTP| BE
    MOB -->|HTTP| BE
```

---

## 2. Prerequisites (Zero Secret Commits)

1. Ensure `backend/.env` exists locally (copied from `backend/.env.example`, never committed to Git):
   ```powershell
   Copy-Item backend\.env.example backend\.env
   ```
   Configure `JWT_SECRET` (>= 32 UTF-8 bytes) and for local Docker PostGIS mode uncomment:
   ```properties
   DB_URL=jdbc:postgresql://postgis:5432/smartrobor?sslmode=disable
   DB_USERNAME=postgres
   DB_PASSWORD=smartrobor_local_dev
   ```
2. Verify ML datasets exist at `./machine_learning/datasets` (or point `ML_DATASETS_DIR` at your external team dataset bundle containing `processed/`, `raw/`, `v4/`, `v5/`).

---

## 3. Starting the Full Stack (Preserving Existing Volumes)

From `D:\Thesis-AUB\SmartRobor`:

```powershell
# Recommended full-Docker mode (PostGIS + Spring Boot + FastAPI ai-service + Web + Mobile)
docker compose -f compose.yaml -f compose.ai.yaml up -d --build
```

Start only the backend stack (`postgis` + `ai-service` + `backend`):
```powershell
docker compose -f compose.yaml -f compose.ai.yaml up -d --build postgis ai-service backend
```

> **WARNING — Preserve Database Volumes:** Never run `docker compose down -v` unless you intentionally want to wipe `smartrobor_smartrobor_postgis_data`. Use `docker compose stop` or `docker compose down` (without `-v`).

---

## 4. Applying V2 Migration to an Existing PostGIS Volume (Non-Destructive)

Fresh databases run both `V1__initial_smartrobor_schema.sql` and `V2__v8_ai_integration_tables.sql` automatically via `docker/postgres/init-smartrobor.sql`.

For an **existing** Docker volume already initialized with V1 (14 tables), apply the idempotent V2 migration in place without resetting or losing any records:

```powershell
Get-Content -Raw backend\src\main\resources\db\migration\V2__v8_ai_integration_tables.sql |
  docker compose exec -T postgis psql -U postgres -d smartrobor -v ON_ERROR_STOP=1
```

Verify all 22 tables exist (`14` V1 + `8` V2):
```powershell
docker compose exec -T postgis psql -U postgres -d smartrobor -Atqc "SELECT COUNT(*) FROM information_schema.tables WHERE table_schema='public' AND table_type='BASE TABLE';"
# Expected output: 22
```

---

## 5. Health Check Verification Commands

```powershell
# Container statuses
docker compose -f compose.yaml -f compose.ai.yaml ps

# FastAPI liveness, health, readiness, and LLM status
curl.exe -s http://127.0.0.1:8172/live
curl.exe -s http://127.0.0.1:8172/health
curl.exe -s http://127.0.0.1:8172/ready
curl.exe -s http://127.0.0.1:8172/api/v7_3/llm/health

# Spring Boot -> FastAPI health (requires Bearer JWT)
curl.exe -s -H "Authorization: Bearer <JWT>" http://127.0.0.1:8080/api/v1/ai/health
```

---

## 6. Optional Local Ollama Connectivity (Host GPU)

- By default, `ai-service` uses deterministic grounded calculations and falls back cleanly when Ollama is offline (`generation_mode: "deterministic_fallback"`).
- To enable optional local Ollama (`qwen3:4b`) from inside the Docker `ai-service` container, start Ollama on the host bound to `0.0.0.0:11434` and set `OLLAMA_BASE_URL=http://host.docker.internal:11434` for `ai-service` (with `extra_hosts: ["host.docker.internal:host-gateway"]`), then verify `GET /api/v1/ai/llm/health`.
