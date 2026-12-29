# SmartRobor AI V6.6 — API Contract (`/api/v6_6`)

**Base URL (V6.6 local instance):** `http://127.0.0.1:8168`  
**OpenAPI JSON:** `docs/v6_6/openapi.json` and live at `http://127.0.0.1:8168/docs`  
**Backward Compatibility:** All V1, V2, V3, V4, V5, V6, and V6.5 endpoints remain intact.  
**Production Integration Target:** `Flutter Mobile App -> Spring Boot Backend -> FastAPI AI Microservice` (zero Laravel dependency).

---

## Endpoint Summary

| Method | Path | Auth | Purpose |
|---|---|---|---|
| `GET` | `/api/v6_6/health` | Public | V6.6 health & scoring paradigm status |
| `POST` | `/api/v6_6/intent/extract` | Session | Bilingual Khmer/English NLU extraction (counts, skills, schedule, currency, exclusions) |
| `POST` | `/api/v6_6/chat` | Session | Bilingual advisor with exact count alignment, deterministic math & provider attribution |
| `POST` | `/api/v6_6/chat/stream` | Session | Server-Sent Events (`event: delta`, `event: result`) streaming chat |
| `POST` | `/api/v6_6/recommend` | Session | Multi-factor ranking (Top 1/2/3/5/10), HTTP 422 on invalid financial inputs |
| `POST` | `/api/v6_6/recommend/explain` | Session | Per-factor contributions, available/unavailable signals, confidence & risks |
| `POST` | `/api/v6_6/recommend/compare` | Session | Intentional 2-item or explicit business ID comparison |
| `POST` | `/api/v6_6/financial/validate` | Public | Strict HTTP 422 financial input validation & deterministic summary |
| `POST` | `/api/v6_6/financial/simulate` | Public | Interactive 115-category financial assumption builder (12m + seasonal + stress) |
| `GET` | `/api/v6_6/financial/coverage` | Public | ISBS 1,448 interviews vs 12 simulated vs 103 missing templates audit |
| `GET` | `/api/v6_6/categories/classification` | Public | Paginated hierarchical MoC activity classification (1,007 codes / 120,009 rows) |
| `GET` | `/api/v6_6/categories/classification/coverage` | Public | Before V6.5 vs After V6.6 code & record coverage summary |
| `GET` | `/api/v6_6/categories/classification/{code}` | Public | Inspect all original MoC descriptions for a code |
| `POST` | `/api/v6_6/categories/classification/review` | `X-Research-Token` | Researcher approve / reject / correct / unclassified override |
| `POST` | `/api/v6_6/evidence/search` | Public | Audited hybrid RAG + separated MoC/OSM directory search |
| `GET` | `/api/v6_6/models` | Public | Complete ML model usage matrix + Ollama compatibility |
| `POST` | `/api/v6_6/models/probe` | `X-Research-Token` | Live optimized `qwen3:4b` structured JSON probe |
| `GET` | `/api/v6_6/system/status` | Public / Token | Live runtime diagnostics (`runtime_sensitive` gated by `X-Research-Token`) |
| `GET` | `/api/v6_6/datasets/coverage` | Public | Unified dataset, classification, financial & RAG coverage |

---

## Example Payloads

### 1. Multi-Factor Recommendation (`POST /api/v6_6/recommend`)
```json
{
  "profile": {
    "investment_budget": 5000,
    "emergency_reserve": 1000,
    "currency": "USD",
    "province": "Battambang"
  },
  "top_n": 3,
  "strategy": "balanced"
}
```

### 2. Invalid Financial Request (`emergency_reserve > investment_budget`) -> **HTTP 422**
```json
{
  "profile": {
    "investment_budget": 5000,
    "emergency_reserve": 5001,
    "currency": "USD",
    "province": "Battambang"
  },
  "top_n": 3
}
```

### 3. Khmer Chat Request (`POST /api/v6_6/chat`)
```json
{
  "message": "សូមណែនាំអាជីវកម្មចំនួន ៣ នៅបាត់ដំបង មានលុយ ៥០០០ ដុល្លារ ទុកបម្រុង ១០០០ ដុល្លារ",
  "use_llm": false
}
```
