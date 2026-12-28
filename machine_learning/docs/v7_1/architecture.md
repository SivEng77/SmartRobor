# SmartRobor AI V7.1 — System Architecture

**Version:** 7.1.0 (`engine: 7.1`)  
**Target Service Port:** `127.0.0.1:8170` (preserving V7.0 on `8169`, V6.6 on `8168`, V6.5 on `8167`, V5.1 on `8000`)

---

## 1. Layered Microservice Architecture

SmartRobor AI V7.1 extends the V1–V7.0 research platform in-place without breaking backward compatibility or rebuilding existing layers:

```
┌──────────────────────────────────────────────────────────────────────┐
│  Future Production Clients: Flutter Mobile App  /  V7.1 Web Testing  │
└───────────────────────────────┬──────────────────────────────────────┘
                                │ HTTPS + JWT (Future Spring Boot Gateway)
                                ▼
┌──────────────────────────────────────────────────────────────────────┐
│                FastAPI AI Microservice (api/main.py)                 │
│  /api/v2..v6_6 (preserved) | /api/v7/* (preserved) | /api/v7_1/*     │
└──────┬────────────────────┬────────────────────┬─────────────────────┘
       │                    │                    │
       ▼                    ▼                    ▼
┌──────────────┐   ┌──────────────────┐   ┌────────────────────────────┐
│ Deterministic│   │ Grounded AI &    │   │ Professional Exports       │
│ Engines      │   │ Background Jobs  │   │                            │
│ - Decimal    │   │ - Ollama qwen3:4b│   │ - 13-Sheet 658-Formula XLSX│
│   Financial  │   │   (keep_alive)   │   │ - HarfBuzz Khmer/EN A4 PDF │
│ - V6.6/V7.1  │   │ - SHA-256 Cache  │   │ - A4 Editable DOCX (Word)  │
│   Scoring    │   │ - 7-Stage Jobs   │   │ - 2x DPI BMC & SWOT PNG    │
│ - Quality    │   │ - Khmer Glossary │   │ - Structured JSON          │
│   Score (10) │   │   & Guardrails   │   │                            │
└──────┬───────┘   └────────┬─────────┘   └────────────────────────────┘
       │                    │
       ▼                    ▼
┌──────────────────────────────────────────────────────────────────────┐
│  Local Research Storage (SQLite + Qdrant + BM25 + Parquet/CSV)       │
│  - MoC 30,874 (no GPS)  | OSM 18,134 (mapped) | Census 2022 (25)    │
│  - ISBS 2024 (1,448)    | Isolated V7 Projects SQLite                │
└──────────────────────────────────────────────────────────────────────┘
```

## 2. New V7.1 Modules (`src/v7_1/` & `api/v71.py`)

| Module | Purpose |
|---|---|
| `src/v7_1/excel_verifier.py` | Live 13-sheet formula audit + real Microsoft Excel 16.0 COM recalculation across 11 mutations |
| `src/v7_1/jobs.py` | Thread-safe async background generation jobs, 7 real stages, cancellation, SHA-256 section cache, CPU/RAM/VRAM telemetry |
| `src/v7_1/khmer_terminology.py` | 28-term bilingual business glossary, script/repetition/echo/coeng guardrails, 100 bilingual scenarios, blank human eval form |
| `src/v7_1/quality_score.py` | Explainable 10-criterion weighted Business Plan Quality Score (`config/v71.json`) |
| `src/v7_1/recommendations.py` | Empty-profile root-cause classifier + structured honest alternatives (0% hard-gate bypass) |
| `api/v71.py` | Versioned `/api/v7_1/*` endpoints with `X-Request-ID`, `X-Engine: 7.1`, `Server-Timing` |

## 3. Preserved Scientific Invariants

1. Startup profitability prediction remains **DISABLED** (LOCO ROC-AUC `0.1535`).
2. LLMs never calculate or overwrite financial numbers.
3. MoC registrations (no GPS) and OSM mapped features remain strictly separated.
4. No synthetic/simulated values are labeled as verified market facts.
