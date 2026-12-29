# Research reports and earlier releases

These notes preserve the original release instructions and their historical results. For current commands, see the [run guide](../getting_started/run_and_test.md).

> **Start here if you are exploring or presenting this repository:**
> - **[V7.7.2 Final Pilot & Research Integrity Readiness Report](../../reports/v7_7_2/FINAL_PILOT_READINESS_REPORT.md)** · **[Future Integration API Reference (`247` OpenAPI Paths)](../../docs/integration/SMARTROBOR_AI_API_REFERENCE.md)** · **[Updated 15 Thesis Docs + 6 `.docx` Forms + 37-Question Review Matrix](../../docs/thesis/human_evaluation/)** · **[8 V7.7.2 Chrome Screenshots](../../reports/v7_7_2/screenshots/)** — Eliminates **all** preselected positive ratings (`16` participant selects, prechecked financial disclaimer, `9` Khmer criteria, blinded Expert `2/3` defaults), enforces strict **5-state missing-response separation** (`ANSWERED`, `NOT_APPLICABLE`, `UNANSWERED`, `SKIPPED_BY_PARTICIPANT`, `NOT_PRESENTED`; never auto-converting unanswered items to `NA` or `0`), adds per-question **Clear** buttons, live Answered/NA/Unanswered counters, bilingual unanswered confirmation modal, financial concept guide, explicit `0` (Irrelevant) vs `NULL` (Unjudged) expert IR coverage, admin multi-filters + bilingual empty state (`Human evaluation has not started.` / `ការវាយតម្លៃដោយអ្នកចូលរួមជាក់ស្តែងមិនទាន់បានចាប់ផ្តើមនៅឡើយទេ។`), SPSS `-98/-99/-97` missing codes + long-form status CSV, **`592 passed / 0 failed / 0 skipped / 0 warnings`** (`310.26s`, `V5_LIVE=1 V7_LIVE_OLLAMA=1`), and **all `5/5` Chrome viewports passed** (`0 px` overflow, `0` errors). Default DB stays in **`TEST`** mode with **`REAL = 0`**. Two separate decisions: **A. Technical Pilot Readiness: `TECHNICALLY READY FOR CONTROLLED PILOT`**; **B. Academic Readiness for Human Data Collection: `NOT YET AUTHORIZED FOR REAL FIELDWORK` (pending supervisor approval, ethics clearance, Khmer review, and researcher configuration confirmation)**.
> - **[V7.7.1 Pilot Study Readiness Baseline (Preserved)](../../reports/v7_7_1/PILOT_READINESS_REPORT.md)** · **[20 V7.7.1 Screenshots](../../reports/v7_7_1/screenshots/)**
> - **[V7.7.0 Controlled Human Evaluation Baseline (Preserved)](../../reports/v7_7/HUMAN_EVALUATION_READINESS_REPORT.md)**
> - **[V7.6.2 Authoritative Reliability, Bug-Fix & End-to-End Evaluation Report](../../reports/v7_6_2/FINAL_RELIABILITY_REPORT.md)** · [`reports/v7_6_2/figures/`](../../reports/v7_6_2/figures/) (`5` 300-DPI PNG + SVG) — Single authoritative run (`v762-20261227T051524Z-4118a3`, verified `Passed + Failed + Skipped == Total` across all modules): fixes context-aware business negation & contrast (`"I never want to run a bar or nightlife venue."` → `excluded=["bar"]`, **`25/25 = 100%`** end-to-end exclusion compliance), structured budget range + reserve Decimal math (`"between $650 and $950, keep $100 in reserve"` → `available_capital_min=550, available_capital_max=850`, percentage reserves, gross vs net-after-reserve, mixed USD+KHR guard: **`22/22 = 100%`** + **`22/22`** zero-import oracle), all 4 V7.6.1 multi-turn failures (`REC_12`, `REC_16`, `FIN_03`, `CORR_08` → **`99/100 = 99.0%`** across `100` distinct 5–22 turn scenarios, `0` concurrent session leaks), full bilingual skills/equipment ownership taxonomy & unit-economics P&L (`6.5M / 3.9M / 2.6M / 1.6M KHR`), **`24/24 = 100%`** claim verification (`CLM_13` fixed + 7 canonical classes), **`rrf_v762` RAG** (`Original 260`: **`95.15%` Recall@5 / `100%` Hit@5 / `100%` abstention**; `Frozen Unseen Challenge 60`: **`87.78%` Recall@5 / `100%` abstention**), **`143/150 (95.33%)`** on the frozen unseen 150-case challenge set (`0` overlap with V7.6.1), **`100/100 (100%)`** pipeline correctness on 100 NEW real `POST /api/v7_6/chat` + live Ollama `qwen3:4b` questions (`61` `LLM_GENERATED`, `2` `FALLBACK_RESPONSE`, `37` `DETERMINISTIC_GROUNDED`, `163.15 ms` streaming TTFT), `510`-profile regression (`0` budget/Issue A/exclusion violations), and `5/5` Chrome viewports + PDF/DOCX/XLSX exports (`0 px` overflow). Human evaluation remains **`NOT EVALUATED`**; decision: **READY FOR CONTROLLED HUMAN EVALUATION**.
> - **[V7.6.1 Conversational Reliability Baseline (Preserved)](../../reports/v7_6_1/CONVERSATION_RELIABILITY_REPORT.md)** · [`reports/v7_6_1/figures/`](../../reports/v7_6_1/figures/) (`5` PNG + SVG)
> - **[V7.6.0 Conversational AI, Khmer NLP & Hybrid RAG Baseline (Preserved)](../../reports/v7_6/CONVERSATIONAL_AI_RESEARCH_REPORT.md)** · [`reports/v7_6/figures/`](../../reports/v7_6/figures/) (`6` PNG + SVG) · [`reports/v7_6/human_khmer_evaluation_template.xlsx`](../../reports/v7_6/human_khmer_evaluation_template.xlsx) (`NOT EVALUATED`)
> - [V7.5.1 Recommendation Improvement & Verification Report](../../reports/v7_5_1/RECOMMENDATION_IMPROVEMENT_REPORT.md) · [`reports/v7_5_1/figures/`](../../reports/v7_5_1/figures/) (`4` PNG + SVG) · [`reports/v7_5_1/human_evaluation_template.xlsx`](../../reports/v7_5_1/human_evaluation_template.xlsx) — Root-cause audit of all 88 V7.5.0 zero-result profiles, `52` documented Cambodian business contexts across 8 investment tiers (within preserved 115 taxonomy), verified owned-equipment deductions, MMR diversity (`50.0% → 14.55%` legacy-3 concentration), claim-level evidence (`100%` support), strict `PASS`/`FAIL`/`NOT_APPLICABLE` evaluation across **510 profiles** (`250` regression: `64.8% → 88.0%` overall / `100%` feasible coverage + `260` frozen holdout: `100%` feasible coverage / `100%` correct rejection, `0` budget violations), and full `250×3` stability (`100%`)
> - [V7.5.0 Baseline Report (Preserved)](../../reports/v7_5/RECOMMENDATION_RESEARCH_REPORT.md) · [`reports/v7_5/figures/`](../../reports/v7_5/figures/) (`5` PNG + SVG)
> - [V7.4.1 Research Correction Report](../../reports/v7_4_1/RESEARCH_CORRECTION_REPORT.md) & [V7.4 ML Research Report](../../reports/v7_4/ML_RESEARCH_REPORT.md) — World Bank ISBS 2024 raw `.dta` audit, 278-duplicate proof, Siem Reap investigation, 8-algorithm & 4-city LOCO benchmark (`168/168` CM verified; profitability ML stays **DISABLED**)
> - [docs/getting_started/start_here.md](../../docs/getting_started/start_here.md) — Beginner-friendly bilingual (Khmer + English) quick orientation
> - [docs/architecture/overview.md](../../docs/architecture/overview.md) — Clean system architecture, dataflow, and domain package map (`src/core` → `src/v7_6`)
> - [docs/project/status.md](../../docs/project/status.md) — Verified metrics, active vs. disabled components, and honest research limitations
> - [docs/datasets/registry.md](../../docs/datasets/registry.md) · [datasets/metadata/dataset_registry.csv](../../datasets/metadata/dataset_registry.csv) — Authoritative registry of all Cambodian & synthetic datasets (`85/85` original datasets SHA-256 intact)
> - [docs/machine_learning/registry.md](../../docs/machine_learning/registry.md) · [models/metadata/model_registry.csv](../../models/metadata/model_registry.csv) — Authoritative registry of all ML/AI artifacts (`44/44` original models SHA-256 intact)
> - [docs/thesis/research_evaluation.md](../../docs/thesis/research_evaluation.md) — Thesis evidence & ML generalization audit
> - [notebooks/README.md](../../notebooks/README.md) — Complete index of all **169** portable research notebooks (`01`–`167` preserved + `168`–`169` V7.6.1) organized into 12 numbered categories
> - [CHANGELOG.md](../../CHANGELOG.md) — Full version history (`V1` → `V7.6.2`)
> - [docs/getting_started/how_the_ai_works.md](../../docs/getting_started/how_the_ai_works.md) · [docs/architecture/ai_workflow.md](../../docs/architecture/ai_workflow.md) · [docs/thesis/defense_guide.md](../../docs/thesis/defense_guide.md) · [docs/getting_started/run_and_test.md](../../docs/getting_started/run_and_test.md)
> - [V7.3.1 Stability Report](../../reports/v7_3_1/STABILITY_VALIDATION_REPORT.md) · [Repository Restructure Report](../../reports/repository_restructure/RESTRUCTURE_REPORT.md)

### One-Command Quick Start (PowerShell)

~~~powershell
# Start FastAPI (V7.3.1 on port 8172)
Set-Location D:\AI-Research; $env:LLM_PROVIDER="ollama"; $env:OLLAMA_MODEL="qwen3:4b"; & .\.venv\Scripts\python.exe -m uvicorn api.main:app --host 127.0.0.1 --port 8172

# Run complete automated test suite
Set-Location D:\AI-Research; $env:V5_LIVE="1"; $env:V7_LIVE_OLLAMA="1"; & .\.venv\Scripts\python.exe -m pytest -q
~~~

---

## V7.3 — Advanced AI Intelligence, Recommendation Accuracy & Reliability Optimization (2026-12-25)

[Implementation Report](../../reports/v7_3/implementation_report.md) · [Project Audit](../../reports/v7_3/project_audit.md) · [Bugs Discovered](../../reports/v7_3/bugs_discovered.md) · [Bugs Fixed](../../reports/v7_3/bugs_fixed.md) · [Remaining Bugs](../../reports/v7_3/remaining_bugs.md) · [Financial Validation](../../reports/v7_3/financial_validation.md) · [RAG Evaluation](../../reports/v7_3/rag_evaluation.md) · [EN Summary](../../reports/v7_3/research_summary_en.md) · [KM Summary](../../reports/v7_3/research_summary_km.md) · [Limitations](../../reports/v7_3/remaining_limitations.md) · [Agent Handover](../../docs/project/handover.md)

**444 automated tests passed (0 failed, 0 skipped, 0 warnings — with `V5_LIVE=1 V7_LIVE_OLLAMA=1`, live `qwen3:4b` EN/KM structured inference & 2,000 synthetic profiles across 25 provinces)** · **1–50 concurrent real HTTP users verified (`0` errors, `0` session isolation leaks, `21.59 req/s` at 50 users)** · **Real Chrome desktop (`1440×900`) & mobile (`390×844`) E2E passed on port `8172`** · **Notebooks 141–155 executed (155 total)**. V7.3 adds reliable local Ollama health & GTX 1660 Ti concurrency control (`src/v7_3/llm_service.py`), 11-field financial Khmer/English NLU (`16/16` Phase 3 utterances, `520`-utterance `SYNTHETIC_EVALUATION` benchmark), 15-factor explainable recommendations with sector diversity (`1.6715 → 1.9475` mean distinct sectors across 2,000 profiles, `0` violations), a 115-category knowledge catalog with 10 reusable business-model calculators (0 fabricated startup costs), fast FTS5 MoC search (`519.13 ms → 8.22 ms` Warm P95, `63.2×`, `has_gps=False`), 166 pending entity-matching inspection (`0` auto-approvals), 9-rule AI Response Self-Checking with retry & fallback, 100% developer-path-scrubbed RAG citations, and deterministic Decimal financial what-if Q&A. Startup profitability prediction remains **DISABLED**. V8 has **NOT** started.

### Start Local Ollama & SmartRobor AI V7.3 (Port 8172 — preserves V7.2 on 8171)

~~~powershell
# Window 1: Local Ollama (existing repo binary & local qwen3:4b weights, no downloads)
Set-Location D:\AI-Research
if (-not (Get-NetTCPConnection -State Listen -LocalPort 11434 -ErrorAction SilentlyContinue)) {
  $env:OLLAMA_MODELS = "$PWD\models\v5\ollama"
  $env:OLLAMA_NO_CLOUD = "1"
  $env:OLLAMA_HOST = "127.0.0.1:11434"
  $env:OLLAMA_NUM_PARALLEL = "1"
  & .\.workbook\v5\local\ollama.exe serve
}

# Window 2: SmartRobor AI V7.3 FastAPI Server (Port 8172)
Set-Location D:\AI-Research
if (Get-NetTCPConnection -State Listen -LocalPort 8172 -ErrorAction SilentlyContinue) { throw 'Port 8172 is occupied' }
$env:LLM_PROVIDER = "ollama"
$env:OLLAMA_MODEL = "qwen3:4b"
& .\.venv\Scripts\python.exe -m uvicorn api.main:app --host 127.0.0.1 --port 8172
~~~

Open [V7.3 AI Assistant](http://127.0.0.1:8172/ui#assistant66), [AI Diagnostics](http://127.0.0.1:8172/ui#status66), [15-Factor Recommendations](http://127.0.0.1:8172/ui#recommend66), or [OpenAPI Docs](http://127.0.0.1:8172/docs).

---

## V7.2 — AI Accuracy, Reliability, Data Intelligence & Comprehensive Bug Fixing (2026-12-24)

[Implementation Report](../../reports/v7_2/implementation_report.md) · [Project Audit](../../reports/v7_2/project_audit.md) · [Confirmed Bugs](../../reports/v7_2/confirmed_bugs.md) · [Bugs Fixed](../../reports/v7_2/bugs_fixed.md) · [Remaining Bugs](../../reports/v7_2/remaining_bugs.md) · [ML Evaluation](../../reports/v7_2/ml_evaluation.md) · [Limitations](../../reports/v7_2/remaining_limitations.md) · [Agent Handover](../../docs/project/handover.md)

**410 automated tests passed (0 failed, 0 skipped, 0 warnings — including 1,000 synthetic profiles across 25 provinces, real Excel 16.0 COM recalculation & live Ollama EN/KM)** · **Desktop (`1440×900`) & Mobile (`390×844`) Chrome E2E passed (`11/11` routes, `8/8` workflows, `0` errors)** · **Notebooks 131–140 executed (140 total)**. V7.2 reproduces and fixes **15 confirmed bugs** (missing currency silent-zero, 7 critical Khmer NLU/multi-turn bugs raising the 10-turn Khmer benchmark from `3/10 → 10/10`, `expand_exclusions` substring bug `"food" in "fast_food"`, RAG prompt-injection & `<think>` neutralization, tenant/version cache isolation, `car_repair` business plan archetype, optional depreciation & loan interest accounting), audits all **84 dataset files** (`dataset_usage_matrix.csv`) and all **26 ML artifacts** (`model_usage_matrix.csv`), diagnoses the exact mathematical cause of ISBS LOCO collapse across 6 models (keeping profitability prediction **DISABLED**), and benchmarks valid MoC Activity Classification (`92.20%` Acc / `0.9189` Weighted-F1 via 5-Fold GroupKFold). V8 has **NOT** started.

### Start SmartRobor AI V7.2 (Port 8171 — preserves V7.1 on 8170, V7 on 8169, V6.6 on 8168, V6.5 on 8167)

~~~powershell
Set-Location D:\AI-Research
if (Get-NetTCPConnection -State Listen -LocalPort 8171 -ErrorAction SilentlyContinue) { throw 'Port 8171 is occupied' }
& .\.venv\Scripts\python.exe -m uvicorn api.main:app --host 127.0.0.1 --port 8171
~~~

Open [V7.2 Dashboard](http://127.0.0.1:8171/ui#projects7), [AI Assistant](http://127.0.0.1:8171/ui#assistant66), or [OpenAPI Docs](http://127.0.0.1:8171/docs).

---

## V7.1 — AI Quality, Financial Accuracy, Document Export & Performance Optimization (2026-12-24)

[Implementation Report](../../reports/v7_1/implementation_report.md) · [Architecture](../../docs/v7_1/architecture.md) · [Excel Methodology](../../docs/v7_1/excel_methodology.md) · [LLM Verification](../../docs/v7_1/llm_verification.md) · [API Integration Readiness](../../docs/v7_1/api_integration_readiness.md) · [Limitations](../../reports/v7_1/remaining_limitations.md) · [Agent Handover](../../docs/project/handover.md)

**401 automated tests passed (0 failed, 0 skipped, 0 warnings — including live Ollama EN/KM & real Microsoft Excel 16.0 COM recalculation)** · **40/40 Chrome Playwright checks passed across 5 viewports (`1440×900`, `1366×768`, `768×1024`, `390×844`, `360×800`)** · **Notebooks 121–130 executed (130 total)**. V7.1 upgrades the 13-sheet Excel workbook from 240 to **658 live formulas** (Stress Testing `0 → 234`, Scenario Comparison `5 → 78`, passing `12/12` real Microsoft Excel 16.0 COM recalculation suites / `372/372` metric checks with `0.0000` max difference), fixes live Ollama test attribution and Qwen3 Khmer CoT leakage via Structured JSON Schema (`5/5` EN & `5/5` KM live `qwen3:4b`, `20–22×` SHA-256 cached speedup), adds async 7-stage background generation jobs with cancellation, 28-term Khmer glossary & guardrails, 10-archetype personalization, explainable 10-criterion plan quality scoring, structured recommendation alternatives (0% hard-gate bypass), SWOT PNG export, 3-pane SaaS Plan Editor, and Spring Boot/Flutter integration contracts. Startup profitability prediction remains intentionally disabled.

### Start SmartRobor AI V7.1 (Port 8170 — preserves V7 on 8169, V6.6 on 8168, V6.5 on 8167)

~~~powershell
Set-Location D:\AI-Research
if (Get-NetTCPConnection -State Listen -LocalPort 8170 -ErrorAction SilentlyContinue) { throw 'Port 8170 is occupied' }
& .\.venv\Scripts\python.exe -m uvicorn api.main:app --host 127.0.0.1 --port 8170
~~~

Open [V7.1 Business Projects](http://127.0.0.1:8170/ui#projects7), [3-Pane AI Plan Editor](http://127.0.0.1:8170/ui#editor7), [Export Center](http://127.0.0.1:8170/ui#exports7), or [OpenAPI Docs](http://127.0.0.1:8170/docs). Updated demonstration outputs live under `outputs/smartrobor-v7_1/`.

---

## V7 — AI Business Plan Generator and Intelligent Business Planning System (2026-12-24)

[Implementation Report](../../reports/v7/implementation_report.md) · [Architecture](../../docs/v7/architecture.md) · [API Contract](../../docs/v7/api_contract.md) · [Export Verification](../../reports/v7/export_validation.md) · [Limitations](../../reports/v7/remaining_limitations.md) · [Agent Handover](../../docs/project/handover.md)

**390 automated tests passed (0 failed, 0 skipped, 0 warnings)** · **21/21 Chrome desktop & mobile checks passed** · **Notebooks 106–120 executed (120 total)**. V7 adds full Business Project Management with server-signed HMAC user isolation, an 8-step Business Plan Wizard (supporting AI recommendations, all 115 categories, and custom ideas), a 17-section structured JSON plan generator, interactive AI Plan Editor with deterministic financial cascade & version history, 9-block Business Model Canvas, evidence-grounded SWOT, budget-synced Cambodia Marketing Strategy, 12-month reconciled Decimal financial projections & stress tests, MoC/OSM Supplier Planning, 30/60/90-day Roadmap, and verified Khmer/English exports (**A4 PDF**, **Word DOCX**, **13-sheet 240-formula Excel**, **BMC PNG/PDF**, and **JSON**). Startup profitability prediction remains intentionally disabled.

### Start SmartRobor AI V7 (Port 8169 — preserves V6.6 on 8168 and V6.5 on 8167)

~~~powershell
Set-Location D:\AI-Research
if (Get-NetTCPConnection -State Listen -LocalPort 8169 -ErrorAction SilentlyContinue) { throw 'Port 8169 is occupied' }
& .\.venv\Scripts\python.exe -m uvicorn api.main:app --host 127.0.0.1 --port 8169
~~~

Open [V7 Business Projects](http://127.0.0.1:8169/ui#projects7), [8-Step Plan Wizard](http://127.0.0.1:8169/ui#wizard7), [Export Center](http://127.0.0.1:8169/ui#exports7), or [OpenAPI Docs](http://127.0.0.1:8169/docs). Example demonstration outputs live under `outputs/smartrobor-v7/`.

---

## V6.6 — Recommendation Accuracy, Data Intelligence and AI Quality Optimization (2026-12-24)

[Implementation Report](../../reports/v6_6/implementation_report.md) · [Architecture](../../docs/v6_6/architecture.md) · [API Contract](../../docs/v6_6/api_contract.md) · [Limitations](../../reports/v6_6/remaining_limitations.md) · [Agent Handover](../../docs/project/handover.md)

**375 automated tests passed (0 failed, 0 skipped, 0 warnings)** · **24/24 Chrome desktop & mobile checks passed** · **Notebooks 96–105 executed**. V6.6 fixes the recommendation count truncation bug (`Top 1/2/3/5/10` in Khmer & English), replaces surplus-dominated scores with an 11-factor explainable engine, enforces HTTP 422 financial validation (including `reserve > budget`), expands MoC deterministic activity classification from **15.74% to 78.97%** of records (741/1,007 codes) with researcher review for pending candidates, provides an interactive 115-category financial assumption builder, audits all 26 ML artifacts, optimizes local `qwen3:4b` prompts, and delivers a redesigned fintech dashboard with live System Status diagnostics. Startup profitability prediction remains disabled.

### Start SmartRobor AI V6.6 (Port 8168 — preserves V6.5 on 8167)

~~~powershell
Set-Location D:\AI-Research
if (Get-NetTCPConnection -State Listen -LocalPort 8168 -ErrorAction SilentlyContinue) { throw 'Port 8168 is occupied' }
& .\.venv\Scripts\python.exe -m uvicorn api.main:app --host 127.0.0.1 --port 8168
~~~

Open [V6.6 Dashboard](http://127.0.0.1:8168/ui#dashboard66), [AI Business Assistant](http://127.0.0.1:8168/ui#assistant66), [System Status](http://127.0.0.1:8168/ui#status66), or [OpenAPI Docs](http://127.0.0.1:8168/docs).

---

## V6.5 local research release

[Implementation and verification](../../reports/v6_5/implementation_report.md) · [Methods](../../docs/v6_5/system_architecture.md) · [Limits](../../reports/v6_5/remaining_limitations.md)

353 tests passed. The 1,448 survey records with monetary data describe existing enterprises. All 12 launch templates remain simulated. Geographic transfer failed validation and profitability prediction stays disabled.

From the existing local installation, use a free loopback port. The current instance already occupies 8167. To restart after it exits, run

~~~powershell
Set-Location D:\AI-Research
if (Get-NetTCPConnection -State Listen -LocalPort 8167 -ErrorAction SilentlyContinue) { throw 'Port 8167 is occupied' }
& .\.venv\Scripts\python.exe -m uvicorn api.main:app --host 127.0.0.1 --port 8167
~~~

For researcher access, set the following variable in that PowerShell session before starting the server. Enter a private random ASCII token of at least 32 characters. Use the same value in the dashboard. Leave it unset for public-only mode.

~~~powershell
$env:SMARTROBOR_RESEARCH_TOKEN = [Net.NetworkCredential]::new('', (Read-Host 'Research token' -AsSecureString)).Password
~~~

Open [dashboard](http://127.0.0.1:8167/ui#overview65), [survey](http://127.0.0.1:8167/ui#collect65) or [API](http://127.0.0.1:8167/docs). Ollama is optional for planning. For the live probe follow docs/v5/installation.md and use the installed qwen3:4b.

---

# SmartRobor AI V6 — Personalized Business Intelligence and Adaptive AI Assistant for Cambodian Entrepreneurs

24 December 2026 · [Implementation report](../../reports/v6/implementation_report.md) · [Limitations](../../reports/v6/remaining_limitations.md) · [API](../../docs/v6/api_contract.md) · [Research checklist](../../reports/v6/implementation_checklist.md)

The V6 research dashboard opens at /ui. Earlier screens remain under the navigation menu. Financial costs are simulated. Optional memory is disabled by default. The live-enabled test suite passed 317 tests.

From PowerShell, when port 8000 is free, run

~~~powershell
Set-Location D:\AI-Research
.\.venv\Scripts\Activate.ps1
python -m uvicorn api.main:app --host 127.0.0.1 --port 8000
~~~

Open http://127.0.0.1:8000/ui or /docs. On this machine the existing V5.1 process was listening on port 8000. It was left untouched. The V6 verification instance used http://127.0.0.1:8166/ui. To launch it again when 8166 is free, use the following command in the activated environment.

~~~powershell
python -m uvicorn api.main:app --host 127.0.0.1 --port 8166
~~~

---

# SmartRobor AI

## V5.1 · Assistant update
Open [the assistant](http://127.0.0.1:8000/ui#assistant) after [starting the local services](../../docs/v5/installation.md). A province and USD budget enable a preliminary screen. Complete the site profile for the V4 geographic checks. [Diagnosis](../../reports/v5_1/bug_analysis.md) · [Comparison](../../reports/v5_1/before_after_comparison.md) · [Live evaluation](../../reports/v5_1/ai_quality_evaluation.md) · [Tests](../../reports/v5_1/test_results.json)

## V5 · Local bilingual business assistant
Run the [Windows startup commands](../../docs/v5/installation.md) and open [the assistant](http://127.0.0.1:8000/ui#assistant). Use the business profile panel for USD feasibility, location and optional financial scenarios. Explore sources in Knowledge Base or create a 17-section report in Business Reports. The earlier recommendation page retains its existing behavior.

[Architecture](../../docs/v5/architecture.md) · [API](../../docs/v5/api_contract.md) · [Evaluation](../../docs/v5/evaluation_methodology.md) · [Verification report](../../reports/v5/implementation_report.md) · [Limitations](../../docs/v5/limitations.md)

This research service uses local Ollama, E5, Qdrant and BM25. Registry status does not establish operation or supplier fit. Costs are simulated and pre-launch profitability remains disabled. Keep the runtime directory when cleaning local work files.


## V4 · Business directory and market intelligence

The existing [dashboard](http://127.0.0.1:8000/ui#directory) includes bilingual search, area filters, separate registered and mapped evidence, match review and a V4 ranking option. V1–V3 remain available. The directory contains independent source records, including companies with no coordinates. The MoC extract is partial. Operating status and launch profitability are unverified. Costs remain simulated.

Start with [V4 results](../../reports/v4/implementation_report.md), [verification and rebuild](../../docs/testing/v4_testing_guide.md), [API](../../docs/api/v4_api_contract.md) and [research limitations](../../docs/v4_research_limitations.md). Before importing a new snapshot, back up the directory, review history and all versioned outputs. The local dashboard requires no separate frontend server. Keep review credentials separate from ordinary API access.


Cambodia business screening and retrospective profit research. The service runs locally on CPU without an LLM. V2 recommends physical business simulations using USD profiles. It supports independent USD or KHR calculations using user inputs. Startup prediction stays unavailable.

## Run in Windows PowerShell

```powershell
Set-Location D:\AI-Research
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m uvicorn api.main:app --host 127.0.0.1 --port 8000
```

Visit [local documentation](http://127.0.0.1:8000/docs). Stop with Ctrl+C. For separate installation and regeneration see [installation](../../docs/getting_started/installation_guide.md). For one end-to-end local run including archival use `powershell -NoProfile -ExecutionPolicy Bypass -File .\run.ps1 all`. Run from this trusted project only.

## Contents

| Directory | Purpose |
|---|---|
| api | Five legacy routes plus versioned HTTP boundary |
| src | Decimal finance, BallTree, ranking, risk, explanation and evaluation |
| config | Scoring weights and service settings |
| scripts | Audit, experiments, survey import, benchmarks, charts and notebook execution |
| datasets/raw and processed | Preserved research sources and legacy outputs |
| datasets/v2 and templates | Analytic exports, UTM grid and blank collection forms |
| models | Preserved pipelines and v2 experiment metadata |
| reports/v2 | Fold metrics, uncertainty, timing and 300 DPI figures |
| notebooks | Preserved 01–13 and executed 14–24 |
| tests | Regression, service, finance and collection tests |
| backups | Original files and versioned rerun snapshots |
| docs | Methods, results, bilingual instruments and integration contracts |

Start with [results](../../docs/thesis/thesis_results.md), [API](../../docs/api/api_contract.md), [user manual](../../docs/getting_started/user_manual.md) and [progress](../../docs/project/progress.md). Treat data and images containing project data as private. Do not run the original notebooks in place because they write to unversioned paths.
