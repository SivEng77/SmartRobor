# SmartRobor AI V6.6 — System Architecture

**Version:** 6.6.0  
**Date:** 2026-12-24  
**Scope:** Local research service extending V1–V6.5 with zero breaking changes.

---

## 1. Layered Local Research Architecture

```
+-------------------------------------------------------------------------+
| Web Testing Dashboard (web/index66.html, web/js/v66.js, web/css/v66.css)|
|  5-group Fintech Navigation · Bilingual EN/KH · Previous Versions Hub   |
+------------------------------------+------------------------------------+
                                     | HTTP / SSE (JSON, CSP-hardened)
                                     v
+-------------------------------------------------------------------------+
| FastAPI Microservice (api/main.py -> api/v66.py + legacy api/v2..v65)   |
|  Port 8168 (V6.6) · Preserves V6.5 on 8167 and V5.1 on 8000             |
+----+--------------------+--------------------+--------------------+-----+
     |                    |                    |                    |
     v                    v                    v                    v
+------------+     +--------------+     +---------------+    +-------------+
| Khmer NLU  |     | Multi-Factor |     | Deterministic |    | Audited RAG |
| & Advisor  |     | Scoring      |     | Finance (Dec) |    | E5 + BM25   |
| (v6_6/)    |     | (11 factors) |     | HTTP 422 gate |    | MoC != OSM  |
+-----+------+     +------+-------+     +-------+-------+    +------+------+
      |                   |                     |                   |
      v                   v                     v                   v
+-------------------------------------------------------------------------+
| Local Persistence & Inference                                           |
| - SQLite Directory (datasets/v4/directory.sqlite: 30,874 MoC + 18,134   |
|   OSM, 120,009 activities)                                              |
| - Isolated Review/Survey Store (.workbook/v65/private.sqlite)           |
| - Local Multilingual E5-small (models/v5/e5, 384-dim, CPU)              |
| - Local Ollama qwen3:4b (optional routing/prose; deterministic fallback)|
+-------------------------------------------------------------------------+
```

## 2. Production Target Architecture

SmartRobor AI V6.6 is engineered as a stateless-capable AI microservice compatible with:

```
Flutter Mobile Application
        |
        v
Spring Boot Backend (Auth, RBAC, User/Order Domain, PostgreSQL)
        |
        v
FastAPI AI Microservice (/api/v6_6/* — Pydantic v2 + OpenAPI 3.1)
```

No Laravel components are used or added. All `/api/v6_6/*` endpoints return deterministic JSON contracts, explicit provenance tags, and HTTP 422 validation errors.

## 3. Core Design Invariants

1. **Deterministic arithmetic:** Every financial calculation runs on Python `Decimal` outside any LLM.
2. **Evidence separation:** MoC registrations (30,874; zero GPS) and OSM mapped features (18,134; with coordinates) are never merged into one count or assigned fabricated coordinates.
3. **Research honesty:** Startup profitability prediction remains disabled due to verified geographic generalization failure (pooled LOCO ROC-AUC 0.1535–0.246).
4. **Backward compatibility:** All V1–V6.5 APIs, datasets, models, and notebooks `01`–`95` remain intact; pre-V6.6 code snapshot is backed up under `backups/pre-v6_6/`.
