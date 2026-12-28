# Active Runtime Files — SmartRobor AI V7.3 (ឯកសារដែលដំណើរការពិតប្រាកដ)

When you run:
```powershell
.\.venv\Scripts\python.exe -m uvicorn api.main:app --host 127.0.0.1 --port 8172
```
Python loads **exactly 90 repository `.py` files** (verified directly by inspecting `sys.modules` after `import api.main`).

---

## 1. Primary V7.3 Runtime Files (Start Studying Here!)

| File | Role | Key Function(s) | Input → Processing → Output | Called in Runtime? |
|---|---|---|---|---|
| `web/index73.html` + `web/js/app.js` + `web/js/v66.js` | Frontend HTML/JS dashboard | `mountV66()`, `renderAssistant()`, `renderSystemStatus()` | User browser clicks → `fetch('/api/v7_3/chat/stream')` / `/api/v7_3/recommend` / `/api/v7_3/diagnostics` → renders cards, chat, diagnostics | **Yes (Browser)** |
| `api/main.py` | FastAPI entry point | `app`, `v6_metadata()` | Mounts all routers V1–V7.3; attaches `sr6` session cookie via `attach_session_cookie()` | **Yes (Every request)** |
| `api/dashboard.py` | Static UI server | `static_file()`, `province_map()` | Serves `/ui` (`index73.html`), `/ui-static/*`, and legacy `/ui-v71`, `/ui-v7`, `/ui-v66`, `/ui-v65` | **Yes (UI loads)** |
| `api/v73.py` | V7.3 REST & SSE API (21 routes) | `chat_v73()`, `chat_stream_v73()`, `recommend_endpoint_v73()`, `moc_search_v73()`, `financial_what_if_v73()`, `diagnostics_v73()`, `middleware_v73()` | Validates JSON via Pydantic → calls `src/v7_3/*` → adds `X-Engine: 7.3`, `X-Request-ID`, `sr6` cookie | **Yes (V7.3 API)** |
| `src/v7_3/memory_advisor.py` | V7.3 conversational brain | `respond_v73(state, message, lang, use_llm, model)` | Runs NLU → updates session profile → routes to Concept / What-If / Explain / Risk Compare / Plan Handoff / 15-Factor Recommendations → RAG → optional LLM → Self-Check → JSON dict | **Yes (`/api/v7_3/chat`)** |
| `src/v7_3/khmer_nlu.py` | Bilingual Khmer/English NLU | `normalize_khmer_unicode()`, `extract_v73_intent()` | Raw Khmer/EN text + current profile → normalized text, intents, 11 distinct financial slots, premises, exclusions, ordinals, what-if, concept topic | **Yes (Every chat turn)** |
| `src/v7_3/financial_concepts.py` | Financial/business concept resolver | `is_concept_question()`, `build_concept_answer()` | Definition question (e.g., `តើចំណុចរួចដើមមានន័យដូចម្តេច?`) → grounded EN/KM definition without repeating stale budget | **Yes (Concept turns)** |
| `src/v7_3/recommendations.py` | 15-factor personalized ranker | `recommend_v73(req)` | `RecommendationRequestV66` → hard eligibility gate → 15-factor weighted scoring → sector diversity selection → ranked cards with explanations & next actions | **Yes (`/recommend` & `/chat`)** |
| `src/v7_3/financial_qa.py` | Deterministic Decimal finance QA | `serialize_money()`, `run_v73_scenario_suite()`, `answer_financial_what_if()` | What-if question or assumptions → exact `Decimal` math via `compute_financial_plan()` → reconciled 12-month cash flow + bilingual answer | **Yes (`/financial/*` & chat what-if)** |
| `src/v7_3/catalog.py` | 115-category knowledge catalog | `build_115_category_catalog()`, `calculate_model_structure_scenario()` | Taxonomy + 12 simulated templates → 115 enriched cards (`0` fabricated costs) + 10 reusable business-model calculators | **Yes (`/catalog/*`)** |
| `src/v7_3/data_intelligence.py` | Data lineage, fast MoC FTS5 & 166 matches | `ensure_moc_fts_index()`, `search_moc_fast()`, `inspect_entity_matching_candidates()`, `get_data_lineage()` | Filters → queries `.workbook/v7_3/moc_fts.sqlite` (`~8 ms` P95, `has_gps=False`) or 166 pending matches (`0` auto-approvals) | **Yes (`/data/*`)** |
| `src/v7_3/rag_v73.py` | Hybrid RAG & citation hygiene | `search_evidence_v73()`, `humanize_source_label()` | Normalized query → BM25 + E5 vector reranking → scrubs internal file paths → clean citations + conflict notices | **Yes (`/rag/*` & `/chat`)** |
| `src/v7_3/llm_service.py` | Local Ollama Qwen3 4B client | `get_llm_health()`, `warmup_local_llm()`, `generate_structured_answer()` | Prompt + JSON Schema → `Semaphore(1)` GPU slot → `127.0.0.1:11434/api/generate` → clean answer or honest `deterministic_fallback` | **Yes (When `use_llm=True` & `/health`)** |
| `src/v7_3/self_check.py` | 9-rule hallucination validator | `check_response_grounding()`, `validate_and_finalize_response()` | Candidate text + allowed numbers + constraints → validates → retries once on LLM failure → deterministic fallback if still invalid | **Yes (Every V7.3 chat response)** |
| `src/v7_3/ml_research.py` | ML transparency inventory | `build_v73_model_inventory()`, `get_annotation_workflow_spec()` | Audits `models/` artifacts & returns honest enabled/disabled status + annotation workflow | **Yes (`/ml/inventory`)** |

---

## 2. Shared Runtime Dependencies from Earlier Versions (All Loaded at Startup)

These older files ARE actively called by V7.3 or preserved legacy API routes:
- **Session & Core Finance/Geo:** `src/v6/memory.py` (`sr6` cookie, `_acquire_lock`, SQLite WAL), `src/v6/engine.py` (12 simulated templates, census, profile summary), `src/v6/advisor.py` (`risks`, `suppliers`, `extract_requested_count`), `src/financial_engine.py`, `src/geographic_engine.py`, `src/directory.py`.
- **V6.6 / V7.1 Scoring, NLU & RAG Foundations:** `src/v6_6/{finance,khmer_nlu,scoring,rag,advisor,classification,diagnostics,llm}.py`, `src/v7_1/{recommendations,jobs,khmer_terminology,quality_score}.py`, `src/v5/{intent,knowledge,screening,service,reports,llm/providers}.py`.
- **V7 Business Plan & Export Engine:** `src/v7/{projects/repository,validation/schemas,financial/engine,market/intelligence,market/suppliers,strategy/canvas,strategy/swot,strategy/marketing,strategy/roadmap,planning/generator,planning/editor,services/llm_rag,exports/pdf_export,exports/docx_export,exports/xlsx_export,exports/json_export}.py`.
- **V6.5 & V7.2 Audits:** `src/v6_5/{data,planning,survey,knowledge,bench}.py`, `src/v7_2/{datasets_audit,ml_audit}.py`.
- **Preserved API Routers (Backward Compatibility):** `api/{v2,v3,v4,v5,v6,v65,v66,v7,v71,v72}.py`, `api/locations.py`, `api/schemas.py`, `src/recommendation_engine{,_v2,_v3,_v4}.py`, `src/explanation_engine.py`, `src/risk_engine.py`, `src/opportunity.py`.

---

## 3. Non-Runtime Files (Not Imported by FastAPI)
- `notebooks/*.ipynb` (`155` research notebooks)
- `tests/*.py` (`45` pytest suites)
- `scripts/*.py` (`112` offline audit/benchmark/browser/notebook scripts)
- `backups/`, `reports/`, `outputs/`, `docs/`
