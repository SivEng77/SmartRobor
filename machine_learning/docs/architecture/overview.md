# SmartRobor AI — System Architecture (ស្ថាបត្យកម្មប្រព័ន្ធ SmartRobor AI)

**Current Version:** **`7.7.2`** (`api.main:app`, `247` OpenAPI path keys preserved; `V7.7.1`–`V7.3.1` & `V7.4.1` baselines preserved) · **Technical Pilot:** `TECHNICALLY READY FOR CONTROLLED PILOT` · **Academic Fieldwork:** `PENDING SUPERVISOR/ETHICS/KHMER APPROVAL` · **Future API Spec:** [`docs/integration/SMARTROBOR_AI_API_REFERENCE.md`](../integration/SMARTROBOR_AI_API_REFERENCE.md) (V8 NOT started)

---

## 1. Responsibility-Based Repository Layout

| Directory | Responsibility | Key Entry Points |
|---|---|---|
| `api/` | FastAPI HTTP & SSE endpoints (`247` OpenAPI path keys: `221` preserved V1–V7.6.2 + `26` `/api/v7_7/*` path keys) + `/evaluation` (14-screen bilingual portal) & `/evaluation/admin` (7-tab researcher dashboard) strict-CSP portals | `api/main.py`, `api/v77.py`, `api/v76.py`, `api/v75.py`, `api/v73.py`, `api/dashboard.py` |
| `src/v7_7/` | **V7.7.2 Research-Integrity Human Evaluation, Neutral Ratings & 5-State Analytics System:** 17-table SQLite WAL DB with additive migrations (`response_status`, nullable `simulated_disclaimer_noticed` & `simulated_disclaimer_choice`, `expires_at`, `draft_version` optimistic lock, `questionnaire_version`, `researcher_code_tag`), centralized researcher configuration & REAL-mode readiness gate (`__init__.py`, `database.py`), pseudonymous privacy/hashing/PII redaction/small-cell suppression/fail-closed admin auth (`privacy.py`), neutral-default strict schemas (`validation.py`), versioned 37-question `V7.7.2-Q3` bilingual instrument (`questionnaire.py`), 12 standardized Cambodian scenarios & single-blind expert pool (`scenario_service.py`), consent/session-recovery/withdrawal/feedback/evaluation services, 5-state missing-data statistical engine with admin filters & expert coverage (`statistics_service.py`), status-preserving CSV/14-sheet Excel/SPSS (`-98/-99/-97` + long-form CSV)/JSON/A4 PDF exporter (`export_service.py`), empty-state/300-DPI charts (`charts_service.py`), and 15-MD + 6-DOCX + XLSX thesis pack generator (`thesis_docs_generator.py`) | `src/v7_7/{__init__,database,privacy,validation,questionnaire,scenario_service,consent_service,participant_service,feedback_service,evaluation_service,statistics_service,export_service,charts_service,thesis_docs_generator}.py` |
| `src/v7_6/` | **V7.6.2 Conversational Reliability, Multi-Amount Financial & Corrected RAG Suite:** Khmer/bilingual normalization (`khmer_nlp.py`), 25+ entity extractor with context-aware clause negation, structured range+reserve (`available_capital_min/max`), percentage reserves, gross vs net-after-reserve, Khmer+ASCII-safe skills/equipment ownership taxonomy & unit-economics P&L (`entity_extractor.py`), 36-intent router (`intent_router.py`), 7-layer long-conversation memory (`memory_v76.py`), 6-method RRF Hybrid RAG (`rrf_v762`) with bilingual title alignment & PII/foreign scope guard (`rag_v76.py`), 7-canonical-class claim verifier & hallucination gate (`claim_verifier.py`), standalone zero-import `Decimal` financial oracle (`independent_finance_ref.py`), range+reserve conflict-safe advisor with Khmer `num_predict=520` structured JSON (`advisor_v76.py`), frozen challenge sets (`challenge_sets_v762.py`), and single authoritative evaluation runner (`evaluation_v762.py`) | `src/v7_6/{khmer_nlp,entity_extractor,intent_router,memory_v76,rag_v76,claim_verifier,independent_finance_ref,glossary,advisor_v76,challenge_sets_v762,evaluation_v762}.py` |
| `src/v7_5/` | **V7.5.1 Decision-Support Suite:** provenance profiling, `52` documented Cambodian contexts (`low_capital_catalog.py` + `catalog.py`) with owned-equipment deductions & 8 operating configs, 10-stage MMR (`λ=0.85`) engine (Issue A fixed), claim-level evidence verifier (`evidence.py`), fast exact-Decimal screening, 25-province + GPS & MoC search, 12-category risk, 2–5 comparison, 30-day plan, & 510-profile evaluator (`evaluation_v751.py`) | `src/v7_5/{profiling,catalog,low_capital_catalog,engine,evidence,location_market,financial_scenarios,risk_compare_plan,advisor,evaluation,evaluation_v751}.py` |
| `src/core/` | Shared configuration (`config/v73.json`), single-source `VERSION` (`7.3.1`), portable `resolve_project_root`, `Strict` schema | `src/core/__init__.py`, `src/core/paths.py` |
| `src/assistant/` | Bilingual Khmer/English NLU, concept resolver, conversation memory (`sr6` cookie), 9-rule self-checker | `src/assistant/__init__.py` → `src/v7_3/{memory_advisor,khmer_nlu,financial_concepts,self_check}.py`, `src/v6/memory.py` |
| `src/recommendation/` | Explainable 15-factor rule-based ranking + sector diversity | `src/recommendation/__init__.py` → `src/v7_3/recommendations.py` |
| `src/financial/` | Deterministic `Decimal` financial engine, 12-month cash flow, 8 stress scenarios, 5 what-if QA modes | `src/financial/__init__.py` → `src/v7/financial/engine.py`, `src/v7_3/financial_qa.py` |
| `src/business_directory/` | Strictly separated MoC registry (`30,874`, FTS5 fast search, NO GPS) & OSM mapped POIs (`18,134`, GPS) | `src/business_directory/__init__.py` → `src/v7_3/data_intelligence.py`, `src/directory.py` |
| `src/geographic/` | 25 Cambodian province polygons, Economic Census 2022, UTM proximity | `src/geographic/__init__.py` → `src/geographic_engine.py`, `src/v6/engine.py` |
| `src/llm/` | Local Ollama `qwen3:4b` client (Structured JSON Schema, `Semaphore(1)` for GTX 1660 Ti, timeouts, retries) | `src/llm/__init__.py` → `src/v7_3/llm_service.py` |
| `src/rag/` | Hybrid BM25 + Multilingual E5-Small (`384`-dim) retrieval & developer-path scrubbing | `src/rag/__init__.py` → `src/v7_3/rag_v73.py`, `src/v5/knowledge.py` |
| `src/business_planning/` | V7/V7.1 17-section plan generator, Canvas, SWOT, Roadmap, PDF/DOCX/XLSX/JSON exports | `src/business_planning/__init__.py` → `src/v7/*`, `src/v7_1/*` |
| `src/data/` & `src/ml/` | 115-category catalog, 10 business-model structures, data lineage, ML inventory & LOCO audits | `src/data/__init__.py`, `src/ml/__init__.py` |
| `web/` | Single-origin Khmer-first + English HTML/CSS/JS testing dashboard (`/ui` → `index73.html` with V7.5 Decision Support + V7 + V6.6 views) | `web/index73.html`, `web/js/app.js`, `web/js/v75.js`, `web/js/v66.js`, `web/js/v7.js` |

---

## 2. End-to-End Request Architecture

```mermaid
flowchart LR
    UI["Browser Dashboard (/ui)<br/>web/index73.html + js/v66.js"] --> API["FastAPI (api/main.py + api/v73.py)<br/>sr6 HttpOnly Session Cookie"]
    API --> NLU["src/assistant (khmer_nlu + financial_concepts)<br/>11 Financial Slots & Topic Switching"]
    NLU --> REC["src/recommendation (15 Factors + Diversity)"]
    NLU --> FIN["src/financial (Exact Decimal Math)"]
    NLU --> RAG["src/rag (BM25 + E5-Small 384-dim)"]
    REC --> LLM["src/llm (Optional Local Ollama qwen3:4b)<br/>Structured JSON + Semaphore(1)"]
    RAG --> LLM
    LLM --> CHK["src/assistant/self_check (9 Grounding Rules)"]
    FIN --> CHK
    CHK --> UI
```

## 3. Non-Negotiable Architectural & Scientific Invariants
1. **LLMs Never Compute Financial Numbers:** Every dollar/riel value is computed by deterministic Python `Decimal` code first; `qwen3:4b` only synthesizes language and is gated by the 9-rule Self-Checker.
2. **Startup Profitability Prediction Remains DISABLED:** Historical ISBS 2024 supervised models collapsed on Leave-One-City-Out validation (`0.307–0.441` AUC) and remain disabled.
3. **MoC vs. OSM Strict Separation:** Registered MoC companies (`30,874`) have zero fabricated GPS coordinates and are never summed with OSM mapped locations (`18,134`).
4. **Backward Compatibility:** All 206 original OpenAPI paths across V1–V7.3.1 remain intact alongside the 11 additive `/api/v7_5/*` endpoints (`217` total) and all `src/v*` + `src/<domain>/` module imports.
