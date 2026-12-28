# SmartRobor AI V7 — System Architecture

**Version:** 7.0.0 — AI Business Plan Generator and Intelligent Business Planning System  
**Date:** 2026-12-24  
**Live Local Port:** `8169` (preserves V6.6 on `8168`, V6.5 on `8167`, V5.1 on `8000`)

---

## 1. Modular V7 Package Architecture (`src/v7/`)

```
src/v7/
  validation/schemas.py     — Strict Pydantic v2 contracts, optimistic concurrency, formula-injection guard
  projects/repository.py    — SQLite isolated store + PostgreSQL Protocol + server-signed HMAC user isolation
  financial/engine.py       — Deterministic Decimal financial planning, 12-month cash flow reconciliation, scenarios, stress tests
  market/intelligence.py    — 25-province Census 2022 + separate MoC (no GPS) & OSM (radius 500m–10km) intelligence
  market/suppliers.py       — Procurement needs + separate MoC/OSM supplier candidates + manual quotation calculator
  strategy/canvas.py        — 9-block Osterwalder Business Model Canvas + selective block regeneration
  strategy/swot.py          — Personalized SWOT separating OBSERVED_EVIDENCE / USER_INPUT from AI_HYPOTHESIS
  strategy/marketing.py     — Cambodia digital/offline marketing strategy synced to financial marketing budget
  strategy/roadmap.py       — 30 / 60 / 90-day preparation checklist + official Cambodia regulatory verification checklist
  services/llm_rag.py       — Local Ollama Qwen3 4B + V6.6 Hybrid RAG orchestrator with strict numeric/citation validator
  planning/generator.py     — 17-section structured JSON business plan generator + selective single-section regeneration
  planning/editor.py        — Natural-language & manual plan editor with deterministic financial cascade & version history
  reports/evaluator.py      — Objective business plan quality evaluator + blank bilingual human evaluation workbooks
  exports/
    pdf_export.py           — A4 PDF Business Plan + Landscape BMC PDF/PNG via Chrome/HarfBuzz (Noto Sans Khmer)
    docx_export.py          — Editable Microsoft Word (.docx) with styles, tables, page numbers & Khmer typography
    xlsx_export.py          — 13-worksheet formula-driven Excel workbook + charts + formula-injection neutralization
    json_export.py          — Structured JSON export with provenance & engine version metadata
```

## 2. Production Target Architecture (V8 Ready)

```
Flutter Mobile Application
          |
          v
Spring Boot Backend (JWT/OAuth2 Identity, Billing, Notifications, PostgreSQL)
          |  X-V7-Token (HMAC signed user_id) / REST JSON
          v
FastAPI AI Microservice (/api/v7/* + /api/v6_6/* + legacy routes)
```

No Laravel components are used. Every V1–V6.6 endpoint, dataset, model, and notebook (`01`–`105`) remains untouched.
