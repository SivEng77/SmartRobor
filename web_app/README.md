# SmartRobor Web App (`web_app`)

React + Vite + Tailwind CSS v4 frontend module for **SmartRobor**.

> **Current Implementation Status:** `web_app` is currently a **starter UI style playground** ([`src/App.jsx`](src/App.jsx)) used to verify Tailwind CSS v4 tokens, dark/light themes, responsive breakpoints, and form interactions. Authentication flows, business project screens, and live Spring Boot REST API calls are not yet wired.

---

## 1. Versions & Tooling

| Tool / Package | Version | Source of Truth |
| --- | --- | --- |
| Node.js | `26.13.0` (Docker & `.nvmrc`); engine range `>=22.12.0` | [`Dockerfile`](Dockerfile), [`.nvmrc`](.nvmrc), [`package.json`](package.json) |
| React / React DOM | `19.3.1` | [`package-lock.json`](package-lock.json) |
| Vite | `8.4.1` | [`package-lock.json`](package-lock.json) |
| Tailwind CSS (`@tailwindcss/vite`) | `4.3.5` | [`package-lock.json`](package-lock.json) |
| ESLint | `10.16.0` | [`package-lock.json`](package-lock.json) |
| Production Web Server | `nginx:1.27-alpine` | [`Dockerfile`](Dockerfile), [`nginx.conf`](nginx.conf) |

---

## 2. Running with Docker Compose (Recommended)

From the repository root:

```powershell
docker compose up -d --build web_app
```

- **Dev Server URL:** `http://127.0.0.1:5173` (or `http://localhost:5173`)
- **Hot Module Replacement (HMR):** Root [`compose.yaml`](../compose.yaml) sets `CHOKIDAR_USEPOLLING=true` and isolates `/app/node_modules` inside the Linux container so Windows/macOS host binaries never conflict.
- **After modifying `package-lock.json`:** Refresh the isolated `node_modules` volume with:
  ```powershell
  docker compose up -d --build -V web_app
  ```

---

## 3. Native Local Development

From `web_app/` with Node.js `26.13.0` (`>=22.12.0`):

```powershell
npm ci
npm run dev
```

Default Vite URL: `http://localhost:5173`.

---

## 4. Backend API URL & CORS Notes

- No frontend `.env` API URL variable is currently read by [`src/App.jsx`](src/App.jsx). When backend client integration is added in upcoming sprints, configure the Spring Boot base URL via Vite environment variables (`VITE_*`) and never store secrets in client bundles.
- Spring Boot (`backend/.env`) allows both `http://localhost:5173` and `http://127.0.0.1:5173` in `CORS_ALLOWED_ORIGINS` (with `Authorization` and `Content-Type` headers enabled and wildcards disabled).

---

## 5. Lint, Production Build & Nginx Runtime

### Inside Docker Container

```powershell
docker compose exec web_app npm run lint
docker compose exec web_app npm run build
```

### Native Host (from `web_app/`)

```powershell
npm run lint
npm run build
npm run preview
```

### Production Nginx Stage

[`Dockerfile`](Dockerfile) includes a multi-stage `runtime` target (`nginx:1.27-alpine`) using [`nginx.conf`](nginx.conf) with `try_files $uri $uri/ /index.html;` so client-side SPA routes resolve cleanly on direct browser refresh:

```powershell
docker build --target runtime -t smartrobor-web-prod ./web_app
```
