# AI Workflow & Real Execution Traces — SmartRobor AI V7.6.2 / V7.6.1 / V7.5.1 (លំហូរដំណើរការ AI)

> **V7.6.2 Conversational Reliability, Multi-Amount Financial & `rrf_v762` RAG Pipeline (`/api/v7_6/chat`):**
> `User Message (KM / Informal KM / Mixed / EN)` → `Khmer Normalization, Compound Magnitudes & Range/Correction Disambiguation (khmer_nlp.py)` → `25+ Entity Extraction with Context-Aware Clause Negation, Multi-Amount Roles (budget_min/max, reserve, % reserve, gross vs net-after-reserve, future capital, daily revenue, rent, unit price vs unit cost), Khmer+ASCII-Safe Skills & Equipment Ownership (entity_extractor.py)` → `Hybrid 36-Intent & Multi-Intent Router (intent_router.py)` → `7-Layer Long-Conversation Session Memory (memory_v76.py: automatic Decimal available_capital_min/max, exclusion reconsideration, temporary hypothetical exclusion isolation, sr6 HMAC cookie)` → `Mixed-Currency, Missing-Currency, Ambiguous-Unit-Cost & Reserve-Conflict Clarification Gates` → `Authoritative Deterministic Tool Execution (V7.5.1 Lower-Bound Eligible vs Upper-Bound Conditional Recommendations / Full Unit-Economics P&L Cascade / Comparison / 12-Category Risk / 30-Day Plan / Separate MoC & OSM Intelligence / rrf_v762 Bilingual RAG with Title Alignment & PII/Foreign Abstention Guard)` → `Optional Local Ollama qwen3:4b Concise Structured JSON Polish (num_predict=520 KM / 280 EN)` → `7-Canonical-Class Claim Verification & Hallucination Prevention Gate (claim_verifier.py)` → `Safe Memory Commit & JSON Response with Range/Reserve/Exclusion Bar, Inline Decimal Financial Card & Expandable Citations`.

> **V7.5.1 10-Stage Decision-Support Pipeline (`/api/v7_5/*`):**
> `User Profile (Provenance + Owned Equipment + Operating Config)` → `Candidate Retrieval (52 documented contexts / 115 taxonomy)` → `Hard Eligibility Constraints (ELIGIBLE / CONDITIONALLY_ELIGIBLE / INSUFFICIENT_INFORMATION / INELIGIBLE; 6 structured result statuses)` → `15-Factor Capital-Scale-Aware Scoring (0 inflation for missing signals)` → `25-Province + 500m–10km GPS & Bilingual MoC Market Intelligence` → `Fast Exact-Decimal Financial Feasibility (with verified owned-equipment deductions)` → `12-Category Risk Assessment (Business Risk vs Data Uncertainty)` → `MMR Diversity-Aware Reranking (λ=0.85, 0% duplicates)` → `Bilingual Explanation + Claim-Level Evidence Verification (6 evidence statuses)` → `Stage 10 Factual/Financial & Empty-Result Guidance Gate`.

---

## 1. End-to-End Active Architecture Diagram

```mermaid
flowchart TD
    U["1. User Browser<br/>web/index73.html + web/js/v66.js"] -->|POST /api/v7_3/chat/stream| MW["2. FastAPI + Middlewares<br/>api/main.py + api/v73.py<br/>sr6 Cookie (src/v6/memory.py)"]
    MW --> ADV["3. Conversation Brain<br/>src/v7_3/memory_advisor.py::respond_v73()"]
    ADV --> NLU["4. Bilingual NLU<br/>src/v7_3/khmer_nlu.py::extract_v73_intent()<br/>Khmer NFC + 11 Financial Slots + Intents"]
    NLU --> ROUTE{"5. Intent Router"}
    ROUTE -->|Concept Q| CON["src/v7_3/financial_concepts.py<br/>(Preserves profile, never repeats stale budget)"]
    ROUTE -->|MoC Directory Q| DIR["src/v7_3/data_intelligence.py::search_moc_fast()<br/>(30,874 MoC firms, FTS5 warm P50 2.74 ms, has_gps=False)"]
    ROUTE -->|What-If Q| WIF["src/v7_3/financial_qa.py<br/>(Decimal 12-month engine, rent %, payback, runway)"]
    ROUTE -->|Recommend / Compare| REC["6. 15-Factor Ranker + Diversity<br/>src/v7_3/recommendations.py::recommend_v73()<br/>-> src/v7_1/recommendations.py -> src/v6_6/scoring.py"]
    REC --> RAG["7. Hybrid RAG Retrieval<br/>src/v7_3/rag_v73.py -> src/v6_6/rag.py<br/>BM25 + E5-Small (384-dim) + Path Scrubbing"]
    CON --> RAG
    RAG --> LLM{"8. use_llm=True?"}
    LLM -->|Yes + Ollama Online| QW["src/v7_3/llm_service.py<br/>Ollama qwen3:4b (Structured JSON, c=1)"]
    LLM -->|No or Offline| DET["Deterministic Bilingual Answer"]
    QW --> CHK["9. 9-Rule Self-Checker<br/>src/v7_3/self_check.py<br/>(Reject -> 1 Retry -> Grounded Fallback)"]
    DET --> CHK
    CHK --> RES["10. JSON / SSE Response + sr6 Cookie<br/>Rendered into Cards, Sources & Profile Strip"]
```

---

## 2. Real 15-Step Execution Trace (Synthetic Khmer Example)

**Input Message (synthetic profile — no private user data):**
> `ខ្ញុំមានលុយ ៥០០០ ដុល្លារ នៅបាត់ដំបង ចង់ទុក ១០០០ ដុល្លារសម្រាប់បន្ទាន់ សូមណែនាំអាជីវកម្មចំនួន ៣`

Below is the **exact verified runtime trace** executed through `TestClient(app)` against `POST /api/v7_3/chat`:

| Step | Stage | Executed Function / File | Actual Runtime Result |
|---:|---|---|---|
| **1** | **User message** | `web/js/v66.js` (`#v66-chat-form`) | User submits Khmer message in `#v66-input` |
| **2** | **HTTP request** | `api/main.py` → `api/v73.py::chat_v73()` | `POST /api/v7_3/chat`, `memory = Depends(session, scope="function")` resolves or mints a 64-hex `sr6` session token |
| **3** | **Language detection** | `src/v7_3/khmer_nlu.py::normalize_khmer_unicode()` | Detects Khmer Unicode block (`[\u1780-\u17ff]`) → `language = "km"` |
| **4** | **Intent classification** | `src/v7_3/khmer_nlu.py::extract_v73_intent()` | `primary_intent = "recommend"`, `intents = ["recommend", "set_reserve"]`, `requested_count = 3`, `is_compare = False`, `what_if = None`, `concept_topic = None` |
| **5** | **Entity extraction** | `src/v7_3/khmer_nlu.py` + `src/v6_6/finance.py` | Converts `៥០០០ → 5000`, `១០០០ → 1000`, `៣ → 3`; extracts `province = "Battambang"`, `currency = "USD"`, `investment_budget = Decimal("5000")`, `emergency_reserve = Decimal("1000")` |
| **6** | **Profile update** | `src/v6_6/advisor.py::patch_profile_v66()` | Validates `ProfileV66` strictly (`reserve <= budget`); persists `state["profile"]`, `state["v66_profile_extras"]`, and `state["v73_financial_slots"]` (`completeness_pct = 57%`, `missing_fields = ["premises", "experience_years", "hours_per_week"]`) |
| **7** | **Budget calculation** | `src/v7_3/memory_advisor.py::_build_profile_summary()` | Exact `Decimal`: `available_capital = 5000.00 - 1000.00 = 4000.00 USD`; monetary contract emits `{"amount": 4000.0, "decimal": "4000.00", "currency": "USD"}` |
| **8** | **Business candidate retrieval** | `src/v7_3/recommendations.py::recommend_v73()` | Loads all 12 simulated USD templates from `src/v6/engine.py::catalog` + 115 discoverable taxonomy categories from `src/v6_5/planning.py` |
| **9** | **Eligibility filtering** | `src/v6_6/scoring.py::recommend_v66()` (Hard Gate) | Filters out all 9 templates requiring `> $4,000.00`; exactly **3** eligible templates pass (`fast_food` `$3,230`, `clothes` `$3,260`, `cafe` `$3,780`) |
| **10** | **Recommendation scoring** | `src/v7_3/recommendations.py::recommend_v73()` | Scores all 15 documented factors + sector diversity (`distinct_sectors_returned = 2`):<br/>• **#1 `fast_food`** (`ហាងអាហាររហ័ស`) — req `$3,230`, rem `$770`, fit **`67.39/100`**, evidence `38%`<br/>• **#2 `clothes`** (`ហាងសម្លៀកបំពាក់`) — req `$3,260`, rem `$740`, fit **`66.86/100`**, evidence `38%`<br/>• **#3 `cafe`** (`ហាងកាហ្វេ`) — req `$3,780`, rem `$220`, fit **`58.91/100`**, evidence `38%` |
| **11** | **Evidence retrieval** | `src/v7_3/rag_v73.py::search_evidence_v73()` | Hybrid BM25 + E5-Small returns 3 scrubbed readable sources: `Economic Census 2022 (NIS Cambodia)` (`0.706`), `Economic Census 2022 (NIS Cambodia)` (`0.689`), `SmartRobor Bilingual Planning Guide` (`0.687`) — zero internal file paths |
| **12** | **LLM generation (optional)** | `src/v7_3/llm_service.py::generate_structured_answer()` | If `use_llm=False`: keeps deterministic Khmer explanation (`provider="deterministic"`). If `use_llm=True` & Ollama online: calls local `qwen3:4b` with Structured JSON Schema (`~1.2–4.0s`) |
| **13** | **Response validation** | `src/v7_3/self_check.py::validate_and_finalize_response()` | Checks all 9 grounding rules (numbers in whitelist, no profit guarantee, no `<think>`, no dev paths, province matches `Battambang`, Khmer script valid) → `self_check = {"passed": True, "status": "passed", "failure_reasons": []}` |
| **14** | **Final JSON response** | `api/v73.py::middleware_v73()` + `attach_session_cookie()` | Returns `HTTP 200`, `X-Engine: 7.3`, `Set-Cookie: sr6=<64-hex>; HttpOnly; Path=/api; SameSite=strict`, exact 3 cards + Khmer answer matching all 3 cards + 1 minimal optional follow-up (`តើអ្នកមានទីតាំងផ្ទាល់ខ្លួន ឬត្រូវជួល?`) |
| **15** | **Dashboard rendering** | `web/js/v66.js::renderAssistant()` | Updates top Profile Strip (`$5,000` / `$1,000` / `$4,000` / `Battambang`), renders Khmer bubble + Self-Check badge + 3 Recommendation Cards + expandable Factor Breakdown & Supporting Sources |
