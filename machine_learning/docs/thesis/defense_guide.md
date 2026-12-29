# 14-Day Learning Roadmap & Thesis Defense Guide — SmartRobor AI V7.7.2 / V7.7.1 / V7.7.0 / V7.6.2 / V7.5.1 / V7.4.1 Research (ផែនការសិក្សា ១៤ ថ្ងៃ និងមគ្គុទ្ទេសក៍ការពារនិក្ខេបបទ)

*Updated for **`V7.7.2`** Research Integrity, Zero Preselected Ratings, 5-State Missing-Response Precision & Future Integration API Reference ([`reports/v7_7_2/FINAL_PILOT_READINESS_REPORT.md`](../../reports/v7_7_2/FINAL_PILOT_READINESS_REPORT.md), [`docs/integration/SMARTROBOR_AI_API_REFERENCE.md`](../integration/SMARTROBOR_AI_API_REFERENCE.md), [`docs/thesis/human_evaluation/`](human_evaluation), `247` OpenAPI path keys preserved, `592 passed / 0 failed / 0 skipped / 0 warnings`, `5/5` Chrome viewports passed with `0 px` overflow, `TEST` mode & `REAL = 0`; **A. Technical Pilot: `TECHNICALLY READY FOR CONTROLLED PILOT`** / **B. Academic Fieldwork: `PENDING SUPERVISOR/ETHICS/KHMER APPROVAL`**), **`V7.7.1`**, **`V7.7.0`**, **`V7.6.2`**, **`V7.6.1`**, **`V7.6.0`**, **`V7.5.1`**, **`V7.4.1`** Verified ML Research (`168/168` CM verified), and `V7.3.1` runtime.*

> **V7.7.2 Thesis Defense Q&A (EN & ភាសាខ្មែរ — Measurement Integrity & Missing-Data Rigor):**
> 1. **Why did you remove all preselected 4/5 ratings and auto-NA conversion in V7.7.2? / ហេតុអ្វីបានជាដកការជ្រើសរើសលំនាំដើម ៤/៥ និងការបម្លែងសំណួរមិនទាន់ឆ្លើយទៅជា NA ចេញ?** Preselected positive ratings create severe anchoring and acquiescence bias if a participant submits quickly without touching a dropdown, while auto-converting unanswered items to `Not Applicable` conflates accidental omission with genuine non-applicability. V7.7.2 starts every participant, Khmer specialist, and blinded expert control unselected (`""`), enforces a bilingual confirmation modal before partial submission, adds per-question Clear buttons, and separates all 5 response states (`ANSWERED`, `NOT_APPLICABLE`, `UNANSWERED`, `SKIPPED_BY_PARTICIPANT`, `NOT_PRESENTED`) with distinct SPSS missing codes (`-98`, `-99`, `-97`).
> 2. **How do you distinguish an expert rating a business `0` (Irrelevant) from leaving it unjudged? / របៀបបំបែករវាងពិន្ទុ ០ (មិនពាក់ព័ន្ធ) និងការមិនទាន់វាយតម្លៃដោយអ្នកជំនាញ?** Explicit `"0"` is parsed and stored as integer `0` (`ANSWERED`), whereas an untouched dropdown (`""`) is normalized to `NULL` (`UNANSWERED`, never coerced to `0` by JavaScript `Number("")`). Unjudged candidates are excluded from `Precision@5` and `NDCG@5`, and expert `evaluation_coverage_pct` is reported separately alongside `explicit_irrelevant_zero_count`.

> **V7.7.0 Thesis Defense Q&A (EN & ភាសាខ្មែរ — Human Evaluation Ethics, Blinding & Statistics):**
> 1. **How do you guarantee participant privacy and prevent fake or mixed test data? / តើធ្វើយ៉ាងណាដើម្បីធានាភាពអនាមិក និងមិនលាយទិន្នន័យសាកល្បងជាមួយអ្នកចូលរួមពិត?** No names, emails, phone numbers, or national IDs are collected. Participants receive an anonymous `P-*` ID and a salted SHA-256 hashed withdrawal code (`WDR-*`), raw chat text is OFF by default unless separately consented, small demographic cells (`k < 5`) are suppressed, spreadsheets escape formula injection, and `TEST` / `PILOT` / `REAL` modes are strictly isolated in SQLite (`REAL` starts at `0` and requires explicit authenticated researcher activation `ACTIVATE REAL`).
> 2. **How do you avoid bias in expert recommendation evaluation? / របៀបជៀសវាងភាពលម្អៀងក្នុងការវាយតម្លៃដោយអ្នកជំនាញ?** Experts see a randomized, single-blind candidate pool containing both AI Top-5 recommendations and non-recommended control businesses from the 52-opportunity catalog with AI ranks and scores hidden. Server-side ground truth maps their `0–3` ratings to compute `Precision@5`, `NDCG@5`, `Hit@5`, `Pool Recall@5`, quadratic weighted Cohen's kappa, and Krippendorff's alpha.
> 3. **Why is Cronbach's alpha computed separately per construct instead of across all 31 items? / ហេតុអ្វីគណនា Cronbach's alpha ដាច់ដោយឡែកតាមក្រុមសំណួរ?** Because the 8 sections (`PU`, `PEOU`, `RQ`, `FD`, `KL`, `TT`, `BI`, `OS`) measure distinct latent constructs; pooling unrelated scales artificially inflates alpha. Each construct reports its own alpha, corrected item-total correlations, alpha-if-deleted, and bootstrap 95% CI, excluding `NA` from numeric means.

> **V7.6.2 Thesis Defense Q&A (EN & ភាសាខ្មែរ — Engineering Rigor & Real End-to-End Evaluation):**
> 1. **How did you guarantee V7.6.2 fixes didn't just overfit known test cases? / តើធ្វើយ៉ាងណាដើម្បីធានាថាការជួសជុលមិនមែនជាការទន្ទេញសំណួរចាស់?** Before editing code, we froze two zero-overlap independent challenge sets with SHA-256 checksums (`150` conversation cases `SHA-256 3080105b...` → **`143/150 = 95.33%`**, and `60` RAG queries `SHA-256 24548c81...` → **`87.78%` Recall@5 / `100%` abstention** vs `95.15%` on the original 260). Reporting the honest `87.78%` gap without editing frozen labels proves scientific integrity.
> 2. **What real bug did end-to-end live Ollama testing uncover that synthetic prompts missed? / តើការសាកល្បង API + Ollama ផ្ទាល់រកឃើញបញ្ហាអ្វី?** Running real `POST /api/v7_6/chat` with `use_llm=True` caught Khmer structured JSON truncating mid-sentence at `num_predict=256` (causing `41` fallbacks). Increasing Khmer `num_predict` to `520` cut fallbacks from `41 → 2` (`61` `LLM_GENERATED`, `2` `FALLBACK_RESPONSE`, `37` `DETERMINISTIC_GROUNDED`, `100/100` pipeline correctness, `163.15 ms` TTFT on GTX 1660 Ti).
> 3. **Is SmartRobor production-ready now? / តើប្រព័ន្ធរួចរាល់សម្រាប់ដាក់ប្រើជាផ្លូវការហើយឬនៅ?** No — the honest readiness decision is **READY FOR CONTROLLED HUMAN EVALUATION**, because independent Cambodian human evaluation (`Khmer naturalness`, `Answer usefulness`, `User satisfaction`) remains **`NOT EVALUATED`**, field startup cost quotes remain `0` verified, and startup profitability ML prediction stays **DISABLED**.

> **V7.6.1 Thesis Defense Q&A (EN & ភាសាខ្មែរ — Conversational Reliability & Scientific Honesty):**
> 1. **How does SmartRobor handle Khmer financial ranges and compound numbers safely? / របៀបគណនាចន្លោះដើមទុន និងលេខខ្មែរចម្រុះ?** `khmer_nlp.py` + `entity_extractor.py` parse `ខ្ញុំមានដើមទុនចន្លោះ ៥០០ និង ៨០០ ដុល្លារ` into `budget_min=500, budget_max=800, budget_qualifier="range"` (and `២លាន ៥សែនរៀល` → `2,500,000 KHR`, **`22/22`**). Recommendations use the conservative lower bound (`$500`) for eligible options and clearly label `$501–$800` options as conditional — never assuming the upper bound is confirmed and never reducing emergency reserves.
> 2. **Why did RAG Recall@5 drop from 95.38% (V7.6.0) to 88.86% (V7.6.1)? / ហេតុអ្វី Recall@5 ធ្លាក់ពី 95.38% មក 88.86%?** Because V7.6.1 replaced lenient keyword-substring matching (`Keyword Hit@5 = 92.73%`) with strict **Document-ID graded relevance (`0`–`3`)** across `260` queries (`220` answerable + `40` abstention), where `True Recall@5 = |retrieved ∩ relevant| / |relevant|`. Reporting `88.86%` honestly (1.14% below a 90% aspirational target) alongside `Doc Hit@5 = 93.18%`, `Graded NDCG@5 = 84.56%`, and `90.0%` abstention is stronger thesis science than inflating a keyword-hit proxy.
> 3. **How did you prove long-conversation reliability & live LLM grounding? / របៀបផ្ទៀងផ្ទាត់ការចងចាំយូរ និង Qwen3 ផ្ទាល់?** V7.6.1 upgraded to **7-layer memory** with per-field metadata and tested **`80` genuinely distinct 5–20 turn scenarios** (`593` turns, `77/80` = `96.25%`, `100%` on 20-turn marathons), plus **`100` live Ollama `qwen3:4b` questions** on GTX 1660 Ti (`99/100` `LLM_GENERATED`, `1` caught by Hallucination Gate as `FALLBACK_RESPONSE`, `641.2 ms` TTFT, `58.85 tok/s`). Strict entity FP auditing even caught and fixed a real Khmer substring bug (`កែប` matching inside `កែប្រែ`!). Human evaluation remains transparently **`NOT EVALUATED`**.

> **V7.6.0 Thesis Defense Q&A (EN & ភាសាខ្មែរ — Conversational AI & Hybrid RAG):**
> 1. **How does SmartRobor handle informal Khmer, negations, and missing currency? / របៀបយល់ភាសាខ្មែរក្រៅផ្លូវការ និងការបដិសេធ?** `khmer_nlp.py` preserves original text, strips zero-width chars, converts Khmer digits & spoken scales (`បីពាន់ដុល្លារ` → `3000 USD`, `១លានរៀល` → `1000000 KHR`), and normalizes currency spacing so Khmer suffixes never break token matching. `entity_extractor.py` enforces strict negation (`មិនចង់បើកហាងកាហ្វេ` → `excluded_categories`, `មិនមានកុំព្យូទ័រ` → `unavailable_equipment`, `មិនចេះធ្វើម្ហូប` → `lacked_skills`) and asks clarification when currency is missing instead of guessing.
> 2. **How does 5-layer memory distinguish hypothetical what-ifs from explicit corrections? / របៀបបំបែកសេណារីយ៉ូសាកល្បង និងការកែសម្រួលពិត?** `memory_v76.py` evaluates temporary what-ifs (`ចុះបើនៅសៀមរាបវិញ?`, `What about Kampot?`, `បើថ្លៃជួលឡើង ២០% វិញ?`) in `temporary_scenarios` without mutating `confirmed_profile`, while explicit corrections (`អត់ទេ ខ្ញុំសរសេរខុស ដើមទុនពិតគឺ ២០០០ ដុល្លារ`) cleanly update `confirmed_profile` with an audit trail (`100%` across `50` 5-turn scenarios; `0` cross-session leaks).
> 3. **Why RRF Hybrid RAG & how do you prevent hallucinations? / ហេតុអ្វីប្រើ RRF Hybrid RAG និងវិធីការពារការឆ្លើយក្លែងក្លាយ?** Combining BM25 lexical ranks + Multilingual E5-Small (`query:`/`passage:` prefixes) via Reciprocal Rank Fusion + metadata filters over `278` structured docs achieved `95.38%` Recall@5, `91.21%` MRR, `100%` citation hygiene, and `100%` abstention on out-of-scope EN+KM questions (`9.88 ms` mean). Every response passes a content-inspecting claim verifier (`12/12`) and Hallucination Prevention Gate; financial math runs strictly in `Decimal` (verified `18/18` against a zero-import oracle), Qwen3 4B is pretrained (NOT trained from scratch) and optional, profitability prediction stays **DISABLED**, and human Khmer evaluation is honestly marked **`NOT EVALUATED`** (`human_khmer_evaluation_template.xlsx`).

> **V7.5.1 Thesis Defense Q&A (EN & ភាសាខ្មែរ — All 10 Key Scientific Topics):**
> 1. **Why some V7.5.0 profiles received no results / ហេតុអ្វីប្រវត្តិខ្លះគ្មានលទ្ធផលក្នុង V7.5.0?** Of 88 zero-result profiles, 30 were legitimately non-eligible (20 missing budget/currency + 10 contradictory/0 hours) and 58 were feasible low-capital profiles (`$100–$1,000`) unserved because the cheapest V7.5.0 item required `$320`. V7.5.1 added 23 documented low-capital contexts (`52` total within preserved 115 taxonomy), lifting overall coverage from `64.8% → 88.0%` (`100%` of independently feasible profiles) while still rejecting `100%` of infeasible/conflicting profiles.
> 2. **How affordability & owned-equipment deductions work / របៀបកំណត់លទ្ធភាពហិរញ្ញវត្ថុ?** Affordability strictly enforces `available_capital = investment_budget - emergency_reserve >= startup_after_verified_deductions + working_capital`. Suitability-verified equipment you already own (e.g., laptop for video editing) deducts only that matched cost; unsuitable items deduct `$0`; unknown fees are never treated as `$0`; emergency reserves are never reduced.
> 3. **How coverage, stability, evidence, personalization & human evaluation are measured / របៀបវាយតម្លៃ?** Empty results are marked `NOT_APPLICABLE` (never `PASS`); deterministic stability is verified across all `250×3` runs (`100%`) separately from stochastic LLM output; claim-level evidence checks source relevance (`6,252/6,252` regression & `5,790/5,790` holdout supported); counterfactuals confirm `4/4` distinct Top-1 matches at `$1,000` and language invariance; recommendations are transparent fit scores (**NOT** profit probabilities); independent human evaluation uses 3 blinded stakeholder forms (`reports/v7_5_1/human_evaluation_template.xlsx`, currently `NOT EVALUATED`).
> 4. **Remaining scientific limitations / ដែនកំណត់វិទ្យាសាស្ត្រ៖** `0` independently field-verified Cambodian startup cost surveys (`12` simulated + `40` documented illustrative assumptions), unobserved street foot traffic/demand, sparse rural OSM mapping, unverified MoC operating status, and pending independent human evaluation.

---

## Part A — 14-Day Hands-On Learning Roadmap (ផែនការសិក្សា ១៤ ថ្ងៃ)

### Day 1 — Project Structure & Workspaces (រចនាសម្ព័ន្ធគម្រោង)
- **Files to read:** `docs/getting_started/start_here.md`, `docs/architecture/structure_audit_v7_3.md`, `SmartRobor-Development.code-workspace`, `SmartRobor-Research.code-workspace`
- **Concepts:** Separation of active runtime (`api/`, `src/v7_3/`, `web/`, `config/`) vs. research artifacts (`notebooks/`, `reports/`, `datasets/`, `models/`), why `.workbook/` must stay.
- **Exercise:** Open `SmartRobor-Development.code-workspace` in VS Code, then switch to `SmartRobor-Research.code-workspace`.
- **Expected result:** Clean, distraction-free explorer showing only active files in Dev mode and thesis files in Research mode.
- **Questions you should answer:** *Which folder holds the portable Ollama binary? Why are `src/v6/` and `src/v7/` still needed by V7.3?*

### Day 2 — Python Source Code & Architecture (កូដ Python និងរចនាសម្ព័ន្ធ)
- **Files to read:** `docs/architecture/runtime_files.md`, `src/v7_3/__init__.py`, `config/v73.json`
- **Concepts:** Python packages/modules, Pydantic strict validation, reading configurable JSON weights instead of hardcoding magic numbers.
- **Exercise:** Inspect `config/v73.json` and trace the 15 weights (`recommendation_weights_15`) summing to `100.0`.
- **Expected result:** You can explain how changing a weight in `config/v73.json` changes ranking without rewriting code.
- **Questions you should answer:** *How many repo Python files load on startup? Why are weights stored in `config/v73.json`?*

### Day 3 — FastAPI & REST/SSE APIs (ប្រព័ន្ធ FastAPI)
- **Files to read:** `api/main.py`, `api/v73.py`, `api/dashboard.py`
- **Concepts:** FastAPI routers (`APIRouter`), HTTP status codes (`200`, `401`, `422`), middleware (`Server-Timing`, `X-Engine`, `sr6` cookie), OpenAPI Swagger (`/docs`), SSE streaming (`/chat/stream`).
- **Exercise:** Start Uvicorn on port `8172`, open `http://127.0.0.1:8172/docs`, and test `GET /api/v7_3/health` and `POST /api/v7_3/recommend`.
- **Expected result:** JSON responses with `engine: "7.3"` and `422` when `emergency_reserve > investment_budget`.
- **Questions you should answer:** *Why does invalid reserve return HTTP 422 instead of HTTP 200? How is FastAPI ready for Spring Boot + Flutter in V8?*

### Day 4 — Understanding Cambodian Datasets (ការយល់ដឹងអំពីទិន្នន័យកម្ពុជា)
- **Files to read:** `docs/datasets/guide.md`, `reports/v7_3/dataset_usage_matrix.csv`, `src/v7_3/data_intelligence.py`
- **Concepts:** Administrative registrations (MoC `30,874`) vs. crowdsourced GPS maps (OSM `18,134`), macro aggregates (Economic Census 2022), existing-firm surveys (ISBS 2024, 4 cities), and epistemic tags (`OBSERVED`, `SIMULATED`, `USER_PROVIDED`, `UNKNOWN`).
- **Exercise:** Call `GET /api/v7_3/data/lineage` and `GET /api/v7_3/data/moc/search?province=Battambang&category=cafe`.
- **Expected result:** Real MoC companies returned in `< 15 ms` with `has_gps: false` and `gps_fabricated: false`.
- **Questions you should answer:** *Why must MoC and OSM never be added together? Why is low OSM count not proof of high demand?*

### Day 5 — Data Preprocessing, Classification & FTS5 Indexing (ការរៀបចំទិន្នន័យ)
- **Files to read:** `src/v7_3/data_intelligence.py` (`ensure_moc_fts_index`), `src/v6_6/classification.py`, `notebooks/146_cambodian_data_intelligence.ipynb`
- **Concepts:** SQLite FTS5 full-text search vs. slow `LIKE '%...%'` table scans (`519 ms → 8.22 ms`), hierarchical ISIC/CSIC activity code mapping, keeping 166 entity-matching pairs pending human review.
- **Exercise:** Call `GET /api/v7_3/data/entity-matches?size=5` and inspect `auto_approvals_performed: 0`.
- **Expected result:** Clear view of candidate MoC ↔ OSM pairs awaiting researcher review.
- **Questions you should answer:** *How did V7.3 speed up MoC search by 63× without modifying `datasets/v4/directory.sqlite`?*

### Day 6 — Machine Learning Fundamentals in SmartRobor (មូលដ្ឋាន Machine Learning)
- **Files to read:** `docs/machine_learning/guide.md`, `docs/getting_started/how_the_ai_works.md`, `src/v7_3/ml_research.py`
- **Concepts:** Difference between supervised ML, pretrained LLMs, pretrained embeddings, rule-based algorithms, and deterministic financial formulas.
- **Exercise:** Call `GET /api/v7_3/ml/inventory` and list which models are active vs. disabled.
- **Expected result:** Exact distinction between active (`multilingual-e5-small`, `qwen3:4b`) and disabled (`ISBS profitability models`).
- **Questions you should answer:** *Is SmartRobor's 15-factor recommendation score a trained ML model or a rule-based algorithm?*

### Day 7 — Model Training & Leakage Prevention (ការបណ្តុះបណ្តាលម៉ូដែល)
- **Files to read:** `src/v7_2/ml_audit.py`, `notebooks/133_ml_reliability_evaluation.ipynb`, `notebooks/147_advanced_ml_research.ipynb`
- **Concepts:** Random split vs. GroupKFold vs. Leave-One-City-Out (LOCO), exact duplicate leakage (`278` duplicate rows in ISBS), target/post-launch feature leakage.
- **Exercise:** Open Notebook `133` and compare random-split AUC (`~0.85`) against LOCO AUC (`0.307–0.441`).
- **Expected result:** Clear grasp of why random-split accuracy can fool researchers when cities have different base rates (`8.8%` vs `95.5%`).
- **Questions you should answer:** *Why did MoC Activity Sector Classification use GroupKFold by `activity_code` instead of a random split?*

### Day 8 — Model Evaluation & Scientific Honesty (ការវាយតម្លៃម៉ូដែល)
- **Files to read:** `reports/v7_3/model_usage_matrix.csv`, `reports/v7_3/remaining_limitations.md`
- **Concepts:** ROC-AUC, Precision, Recall, Weighted-F1, calibration, why disabling a failing model is superior engineering ethics.
- **Exercise:** Review `get_annotation_workflow_spec()` in `src/v7_3/ml_research.py`.
- **Expected result:** Ability to explain exactly what real-world field data is needed before enabling profitability prediction.
- **Questions you should answer:** *What exact data would you need to collect to safely train a startup outcome model in Cambodia?*

### Day 9 — 15-Factor Recommendation Engine & Diversity (ម៉ាស៊ីនណែនាំអាជីវកម្ម ១៥ កត្តា)
- **Files to read:** `src/v7_3/recommendations.py`, `src/v6_6/scoring.py`, `notebooks/148_recommendation_personalization.ipynb`
- **Concepts:** Hard constraints vs. soft preferences, re-normalizing missing factors honestly, sector diversity penalty (`-4.0` per repeated sector), separating `FINANCIALLY_ELIGIBLE` from `DISCOVERY_ONLY`.
- **Exercise:** Send two `POST /api/v7_3/recommend` requests with `$15,000`: one with `skills: ["barista"]`, one with `skills: ["mechanic"]`.
- **Expected result:** Two different Top-1 businesses (`cafe` vs `car_repair`) with 15-factor score breakdowns.
- **Questions you should answer:** *Why is suitability score NOT a probability of business success? What happens when a user has only $500?*

### Day 10 — Financial Calculations, What-If QA & 10 Business Models (ការគណនាហិរញ្ញវត្ថុ)
- **Files to read:** `src/v7_3/financial_qa.py`, `src/v7_3/catalog.py`, `src/v7/financial/engine.py`, `reports/v7_3/financial_validation.md`
- **Concepts:** Exact `Decimal` arithmetic (`ROUND_HALF_UP`), Break-Even Units/Revenue, Contribution Margin, Working Capital, Emergency Reserve separation, Cash Flow reconciliation, 8 stress scenarios, 10 business-model structures.
- **Exercise:** Test all 5 what-if questions at `POST /api/v7_3/financial/what-if` (e.g., `"What happens if sales decrease by 20%?"`).
- **Expected result:** Exact deterministic dollar calculations with zero LLM math involvement.
- **Questions you should answer:** *Why does SmartRobor use `Decimal` instead of `float`? Why is Emergency Reserve kept outside business operating cash?*

### Day 11 — Khmer Language Processing & Conversation Memory (ការយល់ភាសាខ្មែរ និងការចងចាំ)
- **Files to read:** `src/v7_3/khmer_nlu.py`, `src/v7_3/financial_concepts.py`, `src/v7_3/memory_advisor.py`, `src/v6/memory.py`
- **Concepts:** Khmer Unicode NFC normalization, zero-width space removal, Khmer numerals & scale words (`ពាន់`, `ម៉ឺន`, `លាន`), 11-field financial disambiguation, topic switching (concept questions vs. recommendations), `sr6` cookie + thread-safe locking + SQLite WAL.
- **Exercise:** Run a 3-turn chat: `$100` in Battambang → `"តើចំណុចរួចដើមមានន័យដូចម្តេច?"` → `"បើខ្ញុំមាន ៥០០០ ដុល្លារវិញ?"`.
- **Expected result:** Turn 2 explains break-even clearly (without repeating `$100`); Turn 3 updates budget to `$5,000` while remembering `Battambang`.
- **Questions you should answer:** *How does V7.3 stop `"ខ្ញុំមានបំណុល ១០០០ ដុល្លារ"` from overwriting `investment_budget`?*

### Day 12 — Local LLM (Ollama Qwen3 4B), Hybrid RAG & Self-Checking (LLM, RAG និងការត្រួតពិនិត្យចម្លើយ)
- **Files to read:** `src/v7_3/llm_service.py`, `src/v7_3/rag_v73.py`, `src/v7_3/self_check.py`, `notebooks/142_local_llm_reliability.ipynb`, `notebooks/149_hybrid_rag_optimization.ipynb`
- **Concepts:** Structured JSON Schema eliminating Qwen3 English CoT leaks, GTX 1660 Ti `Semaphore(1)` serialization, BM25 + E5 Hybrid RAG, Recall@5/MRR/NDCG@5, 9-rule Self-Checker (reject → 1 retry → deterministic fallback).
- **Exercise:** Check `http://127.0.0.1:8172/ui#status66`, click **Warm Up Local LLM**, then ask a Khmer concept question with **Use local Qwen3 4B polish** enabled.
- **Expected result:** Clean natural Khmer answer with `provider: ollama`, `model: qwen3:4b`, `self_check: passed`.
- **Questions you should answer:** *What happens if Ollama is offline or hallucinates a fake dollar number?*

### Day 13 — Testing, Concurrency & Debugging (ការធ្វើតេស្ត និងដោះស្រាយកំហុស)
- **Files to read:** `tests/test_v73.py`, `tests/test_v72_sessions.py`, `scripts/v7_3_performance/run_benchmarks.py`, `scripts/v7_3_performance/verify_browser_workflows.py`
- **Concepts:** Test-first regression testing, synthetic invariant testing (`2,000` profiles, `0` violations), real HTTP concurrency (`1–50` users, `0` errors, `0` leaks), Playwright Chrome verification.
- **Exercise:** Run `.\.venv\Scripts\python.exe -m pytest tests/test_v73.py tests/test_v72_sessions.py -v`.
- **Expected result:** All tests pass with `0` warnings and `0` hangs.
- **Questions you should answer:** *Why does passing 445 automated tests still NOT prove a system is 100% bug-free?*

### Day 14 — Thesis Presentation & Live Defense Rehearsal (ការធ្វើបទបង្ហាញ និងការពារនិក្ខេបបទ)
- **Files to read:** `reports/v7_3/research_summary_en.md`, `reports/v7_3/research_summary_km.md`, `reports/v7_3/before_after_comparison.csv`, `reports/v7_3/figure_155.png`
- **Exercise:** Practice the 5-minute live demo script below from start to finish!

---

## Part B — 5-Minute Live Thesis Defense Demo Script (ស្គ្រីបបង្ហាញផ្ទាល់ពេលការពារនិក្ខេបបទ)

1. **System Transparency (`#status66`, 45 sec):** Show FastAPI (`Operational`), Ollama `qwen3:4b` (`Operational` on GTX 1660 Ti), RAG index, `12/115` simulated templates (`0` verified), and **Profitability Prediction: Disabled** (explain why!).
2. **Bilingual Khmer Multi-Turn Chat (`#assistant66`, 90 sec):**
   - Type: `ខ្ញុំមានលុយ ៥០០០ ដុល្លារ នៅបាត់ដំបង ចង់ទុក ១០០០ ដុល្លារសម្រាប់បន្ទាន់ សូមណែនាំអាជីវកម្មចំនួន ៣` → Show exact 3 cards, `$4,000` available capital, Khmer explanation, and expandable 15-factor breakdown & readable citations.
   - Type: `តើចំណុចរួចដើមមានន័យដូចម្តេច?` → Show clean topic switch explaining break-even while keeping `$5,000 / $1,000 / Battambang` preserved!
   - Type: `What happens if sales decrease by 20%?` → Show deterministic Decimal financial recalculation!
3. **15-Factor Recommendations (`#recommend66`, 45 sec):** Change skills from `barista` to `mechanic` (or exclude `food`) → show instant transparent ranking change & hard budget gate.
4. **Business Planning & Exports (`#projects7` / `#exports7`, 60 sec):** Show 17-section structured plan, Business Model Canvas, SWOT, and verified 658-formula Excel / Khmer A4 PDF exports.
5. **Research Credibility (60 sec):** Show `figure_146.png` (`63.2×` MoC FTS5 speedup), `figure_148.png` (2,000-profile diversity), `figure_153.png` (50 concurrent users, `0` leaks), and `figure_155.png` (scorecard).

---

## Part C — Likely Committee Questions & Model Answers (សំណួរគណៈកម្មការ និងចម្លើយគំរូ)

1. **Q: Why did you disable startup profitability prediction instead of reporting your 85% random-split accuracy?**
   - **A (EN):** Because random-split cross-validation leaks geographic confounding. When we applied strict Leave-One-City-Out validation across the 4 ISBS 2024 cities (`n=1,237` deduplicated), AUC collapsed to `0.307–0.441` due to extreme base-rate shift (`City 3=8.8%` vs `City 4=95.5%`). Disabling an unreliable predictor protects Cambodian entrepreneurs from misleading advice.
   - **A (KM):** ព្រោះការបែងចែកទិន្នន័យដោយចៃដន្យលាក់បាំងភាពលំអៀងតាមខេត្ត-ក្រុង។ ពេលយើងផ្ទៀងផ្ទាត់តាម Leave-One-City-Out លើក្រុងទាំង ៤ នៃ ISBS 2024 ពិន្ទុ AUC ធ្លាក់មកត្រឹម `0.307–0.441`។ ការបិទការព្យាករណ៍ដែលមិនគួរឱ្យទុកចិត្ត គឺជាក្រមសីលធម៌វិទ្យាសាស្ត្រដើម្បីការពារសហគ្រិន។
2. **Q: How do you stop the LLM (`qwen3:4b`) from hallucinating wrong financial numbers?**
   - **A:** The LLM **never** calculates numbers. All financial math runs in deterministic Python `Decimal` code first, the LLM receives only verified tool summaries under a Structured JSON Schema, and our 9-rule Self-Checker (`src/v7_3/self_check.py`) rejects any ungrounded number, profit guarantee, or wrong province and falls back to the verified deterministic text.
3. **Q: Are your 12 startup costs real Cambodian prices?**
   - **A:** No — they are explicitly labeled `SIMULATED` illustrative USD baselines, and the other 103 categories are labeled `UNKNOWN` and handled through 10 reusable `USER_PROVIDED` financial assumption calculators. Collecting verified national field cost surveys is documented as our next research phase.
4. **Q: How will this move from research into your production Flutter + Spring Boot + PostgreSQL architecture (V8)?**
   - **A:** SmartRobor AI is already isolated as a stateless-contract FastAPI AI microservice with OpenAPI specs, strict HTTP 422 validation, signed gateway identity support (`x-v6-identity`), and repository interfaces ready for Spring Boot + PostgreSQL + Flutter integration in V8.
