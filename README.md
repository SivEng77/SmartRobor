# SmartRobor

Standardized team Docker environment and toolchain pins so every teammate runs the exact same Spring Boot, React, Flutter, and PostGIS versions across Windows, macOS, and Linux.

## Pinned Team Versions

| Service / Module | Runtime / Framework | Pinned Version | Docker / Version Source |
| --- | --- | --- | --- |
| `backend` (`backend/`) | Java (Eclipse Temurin) + Spring Boot + Maven | Java `21` (`21.0.13.1`), Spring Boot `4.2.0`, Maven `3.10.2` | `backend/Dockerfile`, `backend/pom.xml`, `maven-wrapper.properties` |
| `postgis` (Database) | PostgreSQL + PostGIS | `postgis/postgis:16-3.4` (`extensions` schema) | `compose.yaml`, `AbstractPostgisIntegrationTest.java` |
| `web_app` (`web_app/`) | Node.js + React + Vite + Tailwind | Node `26.13.0` LTS, React `19.3.1`, Vite `8.4.1`, Tailwind `4.3.5` | `web_app/Dockerfile`, `web_app/.nvmrc`, `web_app/package-lock.json` |
| `mobile_app` (`mobile_app/`) | Flutter + Dart | Flutter `3.47.1`, Dart `3.13.1` (`sdk: ^3.12.2`) | `mobile_app/Dockerfile`, `mobile_app/.fvmrc`, `mobile_app/pubspec.lock` |
| `machine_learning/` | Python + FastAPI | Python `3.12-slim` | `machine_learning/Dockerfile` (managed independently by ML track) |

> **Note on Flutter:** `mobile_app` inside Docker guarantees every teammate runs the exact same **Flutter `3.47.1` / Dart `3.13.1`** for Web preview (`http://127.0.0.1:3000`), `flutter test`, `flutter analyze`, and `flutter build web`. For Android Emulator / iOS Simulator / USB devices on the host, install Flutter `3.47.1` via `fvm use` (reads `mobile_app/.fvmrc`).

---

## Quick Start (Docker Compose — Single `backend/.env`)

All backend secrets/config live in **`backend/.env`** (no separate root `.env` needed).

1. Copy the Spring Boot template once (never commit `backend/.env`):
   - **Windows PowerShell:** `Copy-Item backend\.env.example backend\.env`
   - **macOS / Linux:** `cp backend/.env.example backend/.env`
2. Set `JWT_SECRET` (minimum 32 UTF-8 bytes) and choose your DB mode inside `backend/.env`:
   - **Mode A (Supabase):** Fill `DB_HOST`, `DB_USERNAME`, `DB_PASSWORD` and keep `DB_URL` commented out.
   - **Mode B (Local Docker PostGIS `16-3.4`):** Uncomment `DB_URL=jdbc:postgresql://postgis:5432/smartrobor?sslmode=disable` and set `DB_USERNAME=postgres`, `DB_PASSWORD=smartrobor_local_dev`.
3. Start the full team stack (Spring Boot + PostGIS + React + Flutter Web):
   ```powershell
   docker compose up -d --build
   ```
   Or start individual services:
   ```powershell
   docker compose up -d --build web_app
   docker compose up -d --build mobile_app
   docker compose up -d --build --no-deps backend   # When using Supabase in backend/.env
   ```
4. URLs & ports:
   - **Backend (Spring Boot Java 21):** `http://127.0.0.1:8080`
   - **Web App (React / Vite Node 26.13.0):** `http://127.0.0.1:5173`
   - **Mobile App Web Preview (Flutter 3.47.1):** `http://127.0.0.1:3000`
   - **Local PostGIS (`smartrobor` DB):** `127.0.0.1:5433`

### Useful Commands

```powershell
# Check status and health of all containers
docker compose ps

# Run lint/build/tests inside the exact pinned containers
docker compose exec web_app npm run lint
docker compose exec web_app npm run build
docker compose exec mobile_app flutter --version
docker compose exec mobile_app flutter analyze
docker compose exec mobile_app flutter test

# Rebuild web_app after changing package-lock.json (refreshes isolated node_modules volume)
docker compose up -d --build -V web_app

# Stop containers (preserves local PostGIS data)
docker compose down

# Stop containers AND reset local PostGIS database to clean V1 schema
docker compose down -v
```

### Automated Tests on Host

- **Backend Full Suite (160 tests, Testcontainers PostGIS — requires Docker Desktop running):**
  ```powershell
  cd backend
  .\mvnw.cmd clean test
  ```
- **Backend Fast Suite (126 Unit + Web Security tests — no Docker/DB needed):**
  ```powershell
  cd backend
  .\mvnw.cmd "-Dtest=!*IntegrationTest,!BackendApplicationTests" test
  ```
- **Machine Learning:** `cd machine_learning; .\run.ps1 -Task tests`
