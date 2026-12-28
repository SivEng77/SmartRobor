# SmartRobor AI | Thesis evidence audit

> **V7.7.2 Research Integrity, Zero Preselected Ratings, 5-State Missing-Response Precision & Future Integration API Reference Addendum (2026-12-27):** Preserved `V7.7.1` (`reports/v7_7_1/` untouched, `backups/pre-v7_7_2/`) and resolved all questionnaire bias and missing-data measurement risks before pilot launch: (1) removed **all** preselected positive ratings (`16` participant dropdowns on Screens 07–10, prechecked financial disclaimer checkbox replaced with neutral `Yes/No/Unsure`, `9` Khmer specialist criteria `KR1–KR9`, and blinded Expert `2/3` defaults — every rating starts unselected `""`); (2) separated all **5 response states** (`ANSWERED`, `NOT_APPLICABLE`, `UNANSWERED`, `SKIPPED_BY_PARTICIPANT`, `NOT_PRESENTED`) end-to-end across Frontend -> API -> SQLite -> Statistics -> Exports (eliminating auto-conversion of unanswered items to `NA` and preventing `Number("") === 0` coercion); (3) added per-question **Clear** buttons, live Answered/NA/Unanswered counters, bilingual unanswered confirmation modal before partial submission, and a Screen 09 financial concepts guide; (4) corrected statistical missing-data handling (only valid numeric `1..5` enter means/medians/SDs/IQRs/CIs/Cronbach's α, construct minimum-items rule `max(2, ceil(k/2))`, explicit `0` Irrelevant preserved distinctly from `NULL` Unjudged with expert `evaluation_coverage_pct`, admin multi-filters, and bilingual empty state); (5) updated all 5 exports (`CSV`, `14-sheet XLSX`, `SPSS ZIP` with `-98=NA, -99=UNANSWERED/SKIPPED, -97=NOT_PRESENTED` + long-form status CSV, `JSON`, `A4 PDF`); (6) generated [`docs/integration/SMARTROBOR_AI_API_REFERENCE.md`](../integration/SMARTROBOR_AI_API_REFERENCE.md) from live OpenAPI (`247` paths) without starting V8/Spring Boot/Flutter; (7) verified **`5/5` Chrome viewports** (`0 px` overflow, `0` errors, `8` screenshots), **`592 passed / 0 failed / 0 skipped / 0 warnings`** (`310.26s`, `V5_LIVE=1 V7_LIVE_OLLAMA=1`), **`85/85` datasets & `44/44` models SHA-256 identical**, and default DB in **`TEST`** mode with **`REAL = 0`**. Two separate readiness decisions: **A. Technical Pilot Readiness: `TECHNICALLY READY FOR CONTROLLED PILOT`**; **B. Academic Readiness for Human Data Collection: `NOT YET AUTHORIZED FOR REAL FIELDWORK` (pending supervisor approval, ethics clearance, Khmer linguistic sign-off, and researcher metadata confirmation)**. Full report: [`reports/v7_7_2/FINAL_PILOT_READINESS_REPORT.md`](../../reports/v7_7_2/FINAL_PILOT_READINESS_REPORT.md). Startup profitability prediction remains **DISABLED**.

> **V7.7.1 Pilot Study Readiness, Session Recovery, Questionnaire Refinement & Full 5-Viewport E2E Addendum (2026-12-27):** Preserved `V7.7.0` (`reports/v7_7/` untouched) and upgraded the evaluation platform to **`V7.7.1`**: centralized researcher configuration (`config/v77.json` with draft defaults `Namchheav`, `ACLEDA University of Business`, `Business Information Technology and Financial Technology`, `.env.example`, protected `GET/PUT /api/v7_7/admin/config`, and programmatic HTTP `422` gate blocking `ACTIVATE REAL` until all 13 mandatory fields + approval status are complete), secure participant session recovery (`Participant ID + Resume Credential`, `sessionStorage` reload recovery, 72h expiry `410`, `draft_version` optimistic locking `409`, debounced autosave, Shared-Device Exit), immediate post-consent Screen 04 Private Participation Receipt with confirmation modal & transparent withdrawal limitations, versioned 37-question `V7.7.1-Q2` questionnaire (removing double-barreled items across all 37 preserved IDs + `QUESTIONNAIRE_REVIEW_MATRIX.xlsx`), 7-tab `/evaluation/admin` dashboard, 14-sheet Excel (`Data_Dictionary` + AutoFilters) + A4 Title-Page PDF with page numbers + SPSS measurement levels, standardized statistical states (`NOT_STARTED`, `INSUFFICIENT_DATA`, `NOT_APPLICABLE`, `NOT_EVALUATED`, `AVAILABLE`), `15` Markdown thesis docs + `6` editable `.docx` forms (`PILOT_OBSERVATION_FORM.docx`), and **full 9-stage E2E workflow + recovery + withdrawal + admin + exports passed separately across ALL `5/5` Chrome viewports** (`1440×900`, `1920×1080`, `375×812`, `390×844`, `412×915`; `0 px` overflow, `0` console/JS errors, `20` screenshots; emulated mobile viewports explicitly distinguished from physical hardware). Default DB remains in **`TEST`** mode with **`REAL participants = 0` & `REAL submissions = 0`**. Readiness decision: **`TECHNICALLY READY FOR CONTROLLED PILOT PENDING SUPERVISOR APPROVAL`**. Full report: [`reports/v7_7_1/PILOT_READINESS_REPORT.md`](../../reports/v7_7_1/PILOT_READINESS_REPORT.md). Startup profitability prediction remains **DISABLED**.

> **V7.7.0 Controlled Human Evaluation & Academic Thesis Validation Readiness Addendum (2026-12-27):** Fixed the remaining V7.6.2 `FIN_10` multi-turn failure (`"No more than $1,500 budget in Phnom Penh"` → `province="Phnom Penh"`, lifting multi-turn reliability to **`100/100`** with `0` session leaks while preserving `25/25` negation and `22/22` financial edge/oracle) and built the complete bilingual human evaluation platform: 17-table SQLite WAL database (`.workbook/v7_7/evaluation.sqlite`, default `TEST` mode, strict `TEST`/`PILOT`/`REAL` isolation, **`REAL participants = 0` & `REAL submissions = 0`**), `23` additive `/api/v7_7/*` endpoints (`244` total OpenAPI paths; all `221` prior paths preserved), strict-CSP bilingual `/evaluation` (15-step participant workflow, 12 standardized Cambodian scenarios, 8-section 31-item Likert 1–5+NA, 6 open feedback fields, blinded expert `0–3` pool with non-AI controls, Khmer 9-criterion + 7-flag review, private withdrawal) and protected `/evaluation/admin` dashboard (fail-closed `SMARTROBOR_EVAL_ADMIN_TOKEN`, small-cell suppression `k < 5`, per-construct Cronbach's alpha + Spearman + Kruskal-Wallis + Expert IR & inter-rater metrics, 5 export formats CSV/13-sheet XLSX/JSON/SPSS ZIP/A4 Khmer-EN PDF), `12` Markdown thesis documents + `5` editable `.docx` forms under `docs/thesis/human_evaluation/`, and `5/5` real Chrome viewports passed (`0 px` overflow, `0` console/page errors). Human evaluation remains strictly **`NOT STARTED`** (`REAL N = 0`); readiness decision: **`READY FOR SUPERVISOR REVIEW AND PILOT PREPARATION`**. Full report: [`reports/v7_7/HUMAN_EVALUATION_READINESS_REPORT.md`](../../reports/v7_7/HUMAN_EVALUATION_READINESS_REPORT.md). Startup profitability prediction remains **DISABLED**.

> **V7.6.2 Authoritative Reliability, Bug-Fix & End-to-End Evaluation Addendum (2026-12-27, Run `v762-20261227T051524Z-4118a3`):** Executed ONE immutable authoritative evaluation run (`Passed + Failed + Skipped == Total` verified across all 7 modules) after freezing two zero-overlap challenge sets BEFORE tuning (`conversation_challenge_cases.csv` `n=150`, SHA-256 `3080105b...`; `rag_challenge_queries.csv` `n=60`, SHA-256 `24548c81...`). Confirmed & fixed 8 bugs: (1) context-aware business negation (`"I never want to run a bar or nightlife venue."` → `excluded=["bar"]`, **`25/25 = 100.0%`** end-to-end exclusion compliance); (2) budget range + reserve Decimal math (`"between $650 and $950, keep $100 in reserve"` → `avail_min=550, avail_max=850`, percentage reserves, gross vs net-after-reserve, mixed USD+KHR guard, full KHR P&L: **`22/22 = 100.0%`** + **`22/22`** zero-import oracle); (3) all 4 V7.6.1 multi-turn failures (`REC_12`, `REC_16`, `FIN_03`, `CORR_08`) + `REC_14` (`finditer` + Khmer/ASCII-safe boundaries) → **`99/100 (99.0%)`** across `100` distinct 5–22 turn scenarios (`20/20` new stress scenarios, `0/8` concurrent session leaks); (4) `rrf_v762` RAG across 6 retrievers (`Original 260`: **`95.15%` Recall@5 / `100.0%` Hit@5 / `100.0%` abstention**; `Frozen Unseen Challenge 60`: **`87.78%` Recall@5 / `100.0%` abstention** — honestly `2.22%` below a `90%` aspirational target without modifying frozen labels); (5) `CLM_13` fixed (`"unavailable"` → `INSUFFICIENT_EVIDENCE`) + 7 canonical classes: **`24/24 (100.0%)`**; (6) Frozen unseen `150`-case challenge set: **`143/150 (95.33%)`** (`97.33%` intent, `98.56%` entity assertions); (7) **`100` NEW real `POST /api/v7_6/chat` + live Ollama `qwen3:4b`** questions on GTX 1660 Ti: **`100/100 (100.0%)`** pipeline correctness, **`61` `LLM_GENERATED`**, **`2` `FALLBACK_RESPONSE`** (after fixing Khmer structured JSON `num_predict=520`), **`37` `DETERMINISTIC_GROUNDED`**, `163.15 ms` streaming TTFT; (8) `510`-profile regression (`422/510 = 82.75%`, `0` budget/Issue A/exclusion violations). Human evaluation remains strictly **`NOT EVALUATED`**; readiness decision: **READY FOR CONTROLLED HUMAN EVALUATION**. Full report: [`reports/v7_6_2/FINAL_RELIABILITY_REPORT.md`](../../reports/v7_6_2/FINAL_RELIABILITY_REPORT.md). Startup profitability prediction remains **DISABLED**.

> **V7.6.1 Conversational Reliability, Corrected RAG & Live Qwen3 Evaluation Addendum (2026-12-26):** Independently verified and resolved all confirmed V7.6.0 conversational reliability and evaluation defects while preserving `reports/v7_6/` untouched: (1) fixed Khmer financial range (`ចន្លោះ ៥០០ និង ៨០០ ដុល្លារ` → `budget_min=500, budget_max=800, qualifier="range"`, conservative lower-bound eligibility + conditional upper-bound alternatives, never reducing reserves) and compound magnitudes (`២លាន ៥សែនរៀល` → `2,500,000 KHR`, `$1.5k` → `1,500 USD`): **`22/22` (`100.0%`)**; (2) fixed negated corrections (`មិនមែន៣០០០ទេ គឺ៣០០`), contrast/historical clauses, and a genuine `កែប` (`Kep`) vs `កែប្រែ` (`modify`) substring bug discovered by strict entity FP auditing (`province` now **`406/406` = `100.0%` Precision/Recall, `0` FP**); (3) expanded to **`734` unique bilingual cases** (`495` preserved + `239` new, `0` duplicates, `0` dev/holdout overlap, `36/36` intents, 3-mode comparison: Rules **`96.73%`** all / **`96.12%`** frozen holdout / **`93.65%`** Macro F1 vs Dense E5 `44.01%` vs Hybrid `95.91%`); (4) upgraded to **7-layer long-conversation memory** and evaluated **`80` genuinely distinct 5–20 turn scenarios** (`593` turns, `24` with `10+` turns, `5` twenty-turn marathons): **`77/80` (`96.25%`)**, `100%` on 20-turn marathons; (5) corrected RAG evaluation across **`260` queries** (`220` answerable + `40` abstention) with independent Document-ID grades (`0`–`3`) explicitly separating legacy `Keyword Hit@5` (`92.73%`) from true Document-ID **`Recall@5` (`88.86%` — honestly `1.14%` below a `90%` aspirational target)**, `Doc Hit@5` (`93.18%`), `Graded NDCG@5` (`84.56%`), and `Correct Abstention` (`90.0%`, `9.76 ms` mean); (6) ran **`100` real live Ollama `qwen3:4b` questions** on GTX 1660 Ti: **`99/100` (`99.0%`) `LLM_GENERATED`**, `1` cleanly caught by Hallucination Gate (`FALLBACK_RESPONSE`), `641.20 ms` mean TTFT, `2,276.22 ms` mean total, `58.85 tok/s`; (7) verified **`22/22` (`100%`)** standalone zero-import financial oracle (`oracle_imports_production_code=False`), **`17/18` (`94.44%`)** 12-category claim checks, and `510`-profile regression (`422/510` = `82.75%`, `0` budget/Issue A violations). Human Khmer naturalness, usefulness & user satisfaction remain strictly **`NOT EVALUATED`**. Full report: [`reports/v7_6_1/CONVERSATION_RELIABILITY_REPORT.md`](../../reports/v7_6_1/CONVERSATION_RELIABILITY_REPORT.md). Startup profitability prediction remains **DISABLED**.

> **V7.6.0 Conversational AI, Khmer NLP, Hybrid RAG & Independent Verification Addendum (2026-12-26):** Resolved all three V7.5.1 review findings: (A) `min_additional_capital_usd` is now `0.0` whenever eligible businesses exist (`0` violations across `510` profiles, `422/510` = `82.75%`, `2,007` recs, `0` budget violations); (B) built a standalone zero-import `Decimal` financial oracle (`src/v7_6/independent_finance_ref.py`: `18/18` = `100%` pass) and labeled shared-logic screening explicitly as `rule_based_feasibility_agreement`; (C) upgraded claim verification to inspect actual Census 2022/MoC/OSM/Decimal values & forbidden over-claims (`src/v7_6/claim_verifier.py`: `12/12` = `100%`). Evaluated **`520` bilingual conversational cases** (`30%` frozen holdout): **`99.80%`** overall 36-intent accuracy (**`100.00%`** holdout, **`99.81%`** Macro F1, `0.27 ms` mean), **`50` 5-turn scenarios** (`250` turns: **`100.0%`** context retention, hypothetical preservation, follow-up resolution, correction & task completion, `0` HTTP session leaks), and **`150` traceable bilingual RAG queries** across 5 methods (`rrf_filtered`: **`95.38%` Recall@5**, **`91.21%` MRR**, **`90.55%` NDCG@5**, **`100.0%` citation hygiene**, **`100.0%` abstention on 20/20 EN+KM out-of-scope**, `9.88 ms` mean). Human Khmer naturalness & user satisfaction remain strictly **`NOT EVALUATED`** in [`reports/v7_6/human_khmer_evaluation_template.xlsx`](../../reports/v7_6/human_khmer_evaluation_template.xlsx). Full report: [`reports/v7_6/CONVERSATIONAL_AI_RESEARCH_REPORT.md`](../../reports/v7_6/CONVERSATIONAL_AI_RESEARCH_REPORT.md). Startup profitability prediction remains **DISABLED**.

> **V7.5.1 Low-Capital Coverage, Corrected Evaluation & 510-Profile Holdout Verification Addendum (2026-12-26):** Audited all `88` V7.5.0 zero-result profiles (`30` legitimately missing-info/contradictory; `58` feasible low-capital/mode profiles), expanded documented contexts to **`52`** across all 8 investment tiers (preserving exact `115` taxonomy, `0` fabricated market prices) with verified owned-equipment deductions and MMR diversity (`λ=0.85`), replaced naive source counting with claim-level source-relevance verification (`6,252/6,252` regression + `5,790/5,790` holdout claims supported, `0` unsupported), enforced explicit `PASS` / `FAIL` / `NOT_APPLICABLE` / `NOT_EVALUATED` states (never counting empty results as `PASS`), verified full **`250×3` stability (`100%`)**, improved original 250-profile coverage **`64.8% → 88.0%`** (**`100%` feasible coverage**, **`100%` correct rejection**, `0` budget violations), and verified **`260` frozen independent holdout profiles** (`SHA-256 bc0e2e0f...`, **`100%` feasible coverage**, **`100%` correct rejection**, `0` budget violations, warm P50 `25.58 ms`). Independent human metrics remain strictly **`NOT EVALUATED`** in [`reports/v7_5_1/human_evaluation_template.xlsx`](../../reports/v7_5_1/human_evaluation_template.xlsx) (3 blinded stakeholder forms). Full report: [`reports/v7_5_1/RECOMMENDATION_IMPROVEMENT_REPORT.md`](../../reports/v7_5_1/RECOMMENDATION_IMPROVEMENT_REPORT.md). Startup profitability prediction remains **DISABLED**.

> **V7.5.0 Personalized Recommendation & Decision-Support Evaluation Addendum (2026-12-26):** Implemented a 10-stage, 15-factor deterministic decision-support engine (`src/v7_5/`) evaluated across **`250` clearly labeled `SYNTHETIC_EVALUATION` profiles** covering all **25 Cambodian jurisdictions** and **10 budget tiers (`$100–$50,000`)**. Automated engineering compliance achieved **`100.0%`** budget & hard-constraint compliance, **`0.0%`** duplicate rate, **`100.0%`** deterministic ranking stability (`50/50` re-runs), **`26/26`** deterministic Decimal financial scenario/what-if checks, **`3.167`** mean distinct sectors in non-empty Top-5, and **`1.0000`** mean Top-5 Jaccard overlap under `+/-20%` weight perturbations (`83.3%` Top-1 stability). Automated compliance is strictly distinguished from independent human relevance: `Precision@5`, `Recall@5`, `NDCG@5`, suitability, usefulness, Khmer quality, and user satisfaction remain **`NOT EVALUATED`** in [`reports/v7_5/human_evaluation_template.xlsx`](../../reports/v7_5/human_evaluation_template.xlsx). Full report: [`reports/v7_5/RECOMMENDATION_RESEARCH_REPORT.md`](../../reports/v7_5/RECOMMENDATION_RESEARCH_REPORT.md). Startup profitability prediction remains **DISABLED**.

> **V7.4.1 Research Correction & Independent Mathematical Verification (2026-12-26):** Corrected three V7.4 reporting defects without altering any dataset/model or runtime behavior: (1) standardized repeated CV naming to `5×2` (`10` folds, `rskf_5x2_*`, zero `5×3` references); (2) executed **genuine 10-outer-fold (`5×2`) repeated nested CV** for `XGBoost_NestedTuned` (`0.7166 ± 0.0026` mean-rep pre-startup, `5.17s`; `0.7929 ± 0.0010` analytic V2 no-city, `4.43s`) with separate per-repetition OOF arrays (zero silent overwrites); and (3) separated `positive_prevalence` (`mean(y_true)`) from actual `true_positive_rate` (`TP/(TP+FN) == recall`), mathematically verifying **`168 / 168`** confusion matrices in [`reports/v7_4_1/metric_verification.csv`](../../reports/v7_4_1/metric_verification.csv). On Siem Reap (`XGBoost_Default`, pre-startup), observed `positive_prevalence = 0.0876` while actual `TPR = Recall = 1.0000` (`Specificity = 0.0099`, `299` false positives). Full report: [`reports/v7_4_1/RESEARCH_CORRECTION_REPORT.md`](../../reports/v7_4_1/RESEARCH_CORRECTION_REPORT.md). Profitability inference remains **DISABLED**.

> **V7.4 Deep ML & Raw Data Quality Audit Addendum (2026-12-26):** Full audit of `datasets/raw/Cambodia-2024-ISBS-full-data.dta` (`1,759 × 192`) and official World Bank Implementation Report proved: (1) `0` duplicate interviews (`1,759/1,759` unique `idstd`; all `278` repeated rows in `analytic.csv` are feature-projection collisions including `34` opposite-target groups); (2) `d10` is *Weekly Operating Hours* (not sales) with `1.1%–63.3%` city-confounded missingness; (3) Siem Reap's `8.76%` profit rate (`wmedian` `9.16%`) reflects `89.43%` "Zero profit" (`n7=3`) + `27.25%` DK (`n7=-9`), not high losses (`1.81%`); (4) `d4`/`n7a` contain severe Battambang currency-scale corruption (`96.83% < 50,000`); and (5) across all 8 ML algorithms (`Dummy`, `LR`, `DT`, `RF`, `ET`, `XGB`, `LGBM`, `CatBoost`) on 14 strictly pre-startup features, every model collapses below `0.50` ROC-AUC under unseen-city LOCO (`0.159–0.309` pooled; `0.437–0.478` mean city; `ECE 0.305–0.427`). Full 20-section report & 17 figures: [`reports/v7_4/ML_RESEARCH_REPORT.md`](../../reports/v7_4/ML_RESEARCH_REPORT.md). Profitability inference remains **DISABLED**.

> **V7.3.1 Independent Verification Addendum (2026-12-26):** Live re-execution on `datasets/v2/analytic.csv` (`1,515` raw rows, `278` exact duplicates, `1,237` unique rows across 4 cities with positive rates `84.65%`, `73.00%`, `9.27%`, `93.63%`) independently reproduced XGBoost's collapse from Raw Stratified 5-Fold CV with city (`ROC-AUC 0.9048`) → Deduplicated Stratified CV without city (`0.8064`, 95% CI `[0.7831, 0.8262]`) → Leave-One-City-Out pooled **`0.4041`** (`95% CI [0.3746, 0.4359]`, Brier `0.3405`, worse than DummyMajority `0.5000`). Full 5-model comparison, confusion matrices, and calibration metrics are recorded in [`reports/v7_3_1/STABILITY_VALIDATION_REPORT.md`](../../reports/v7_3_1/STABILITY_VALIDATION_REPORT.md). Profitability inference remains **DISABLED**.

**Defense conclusion.** SmartRobor supports business screening and scenario analysis. The evidence does not validate a probability of future startup success. Keep profitability inference disabled. The clearest evidence is the persistent failure to transfer across survey cities, even after duplicate removal.

This review covers the local snapshot. Paths are relative to the project root. “Reported” means saved outputs checked against implementation, not a new training run. “Recounted” means calculated here from local records. NOT VERIFIED means insufficient evidence. No estimators were trained, model binaries executed, services started or tests rerun. No external download provenance or current server state was verified.

## Three defense answers | ចម្លើយសម្រាប់ការពារនិក្ខេបបទ

### 1. Where did the data come from? | ទិន្នន័យមកពីណា?

**English.** I used the World Bank’s 2024 Cambodia informal business survey. Of 1,759 interviews in four cities, 1,515 reported profit, break-even or loss last month. I classified profit against the other two answers. The label is self-reported. I also studied employment growth using linked enterprise surveys and sector classification using registry descriptions with mapped labels. Simulated costs and profiles support scenario tests.

**ខ្មែរ។** ខ្ញុំបានប្រើទិន្នន័យស្ទង់មតិរបស់ធនាគារពិភពលោកឆ្នាំ២០២៤ ស្តីពីអាជីវកម្មក្រៅប្រព័ន្ធនៅកម្ពុជា។ ក្នុងចំណោមការសម្ភាសន៍ ១ ៧៥៩ នៅទីក្រុងចំនួនបួន មាន ១ ៥១៥ ដែលបានរាយការណ៍ថា ចំណេញ រួចដើម ឬខាតក្នុងខែមុន។ ខ្ញុំបានបែងចែកជាពីរក្រុម គឺចំណេញ និងមិនចំណេញ។ ចម្លើយនេះផ្អែកលើការរាយការណ៍របស់ម្ចាស់អាជីវកម្ម។ ខ្ញុំក៏បានប្រើទិន្នន័យសហគ្រាសពីច្រើនឆ្នាំសម្រាប់សិក្សាកំណើនការងារ និងការពិពណ៌នាសកម្មភាពក្នុងបញ្ជីពាណិជ្ជកម្មសម្រាប់ចាត់ថ្នាក់វិស័យ។ ខ្ញុំប្រើថ្លៃចំណាយ និងប្រវត្តិអ្នកប្រើប្រាស់ដែលបានបង្កើតឡើងសម្រាប់សាកល្បងសេណារីយ៉ូ។

### 2. Does it generalize? | តើម៉ូដែលអាចប្រើបានល្អលើទិន្នន័យថ្មីដែរឬទេ?

**English.** I tested generalization in two ways. After removing repeated rows, XGBoost achieved ROC-AUC 0.9004 in five stratified folds with city included. When I withheld one whole city at a time and omitted city as an input, pooled AUC fell to 0.4048. The two tests change both the split and the inputs. A separate fixed-feature test also failed. I cannot claim reliable transfer to new cities or future startups.

**ខ្មែរ។** ក្រោយដកជួរទិន្នន័យស្ទួន ខ្ញុំបានបែងចែកទិន្នន័យជា ៥ ផ្នែក ដោយរក្សាសមាមាត្រថ្នាក់ និងប្រើទីក្រុងជាអថេរបញ្ចូល។ XGBoost ទទួលបាន ROC-AUC ០.៩០០៤។ ពេលទុកទិន្នន័យទីក្រុងមួយទាំងមូលសម្រាប់សាកល្បងម្តងៗ និងដកអថេរទីក្រុងចេញ លទ្ធផល ROC-AUC រួមធ្លាក់មក ០.៤០៤៨។ ការសាកល្បងផ្សេងទៀតដែលរក្សាអថេរដូចគ្នាក៏បង្ហាញបញ្ហានេះដែរ។ ខ្ញុំមិនអាចអះអាងថាម៉ូដែលនេះអាចព្យាករបានគួរឱ្យទុកចិត្តសម្រាប់ទីក្រុងថ្មី ឬអាជីវកម្មដែលមិនទាន់បើកបានទេ។

### 3. How is reliability measured? | តើវាស់ភាពត្រឹមត្រូវ និងភាពជឿទុកចិត្តដោយរបៀបណា?

**English.** I count correct and incorrect classifications, examine precision, recall, F1 and ROC-AUC, and measure probability errors. In the city test, logistic regression correctly identified 480 of 764 profitable cases but also predicted profit for 366 of 473 nonprofitable cases. I evaluate recommendation constraints, retrieval and language generation separately. User benefit and future financial accuracy remain unverified.

**ខ្មែរ។** ខ្ញុំរាប់ចំនួនករណីដែលចាត់ថ្នាក់ត្រូវ និងខុស ពិនិត្យ Precision, Recall, F1 និង ROC-AUC ព្រមទាំងវាស់កំហុសនៃប្រូបាប៊ីលីតេ។ ក្នុងការសាកល្បងតាមទីក្រុង ម៉ូដែល Logistic Regression រកឃើញត្រឹមត្រូវ ៤៨០ ក្នុងចំណោម ៧៦៤ ករណីដែលចំណេញ ប៉ុន្តែវាក៏ចាត់ទុក ៣៦៦ ក្នុងចំណោម ៤៧៣ ករណីដែលមិនចំណេញថាចំណេញដែរ។ ខ្ញុំវាយតម្លៃការគោរពកម្រិតថវិកា ការស្វែងរកឯកសារ និងការបង្កើតចម្លើយដោយឡែកពីគ្នា។ អត្ថប្រយោជន៍ជាក់ស្តែងសម្រាប់អ្នកប្រើប្រាស់ និងភាពត្រឹមត្រូវនៃការព្យាករហិរញ្ញវត្ថុនាពេលអនាគតនៅមិនទាន់បានផ្ទៀងផ្ទាត់ទេ។

## Dataset lineage and training roles

See Appendix B for every file, sheet, schema and count. Use the following source families to interpret it. Identical names across raw/ and v3/source/ represent overlapping source collections. Never sum source, panel, export, joined and indexed rows as independent businesses.

|Family under datasets/|Coverage, provenance and use|
|---|---|
|raw/Cambodia-2024-ISBS-full-data.dta and v3/source/ copy|World Bank ISBS, existing informal businesses in four Cambodian cities. Real responses → V1, V2, V4, V5, V6.5, V6.6 and V7.2 profit experiments. processed/business_features.csv is a legacy derivative. v2/analytic.csv is the later fit input. launch_proxy.csv contains activity alone, no outcomes.|
|v3/source/ other Stata files|World Bank Cambodia enterprise cross-sections 2007, 2013, 2016, 2023, informal 2013 and two overlapping panels. Historical analysis per scripts/v3_geospatial_analysis/analyze_panel_data.py and reports/v3/historical.csv. The three-wave panel supplies employment labels. Separate model fitting on each other survey NOT VERIFIED. Subnational representativeness NOT VERIFIED.|
|companies.sqlite, SmartRobor_MoC_Companies.xlsx|Cambodian Ministry of Commerce registry extract, 30,874 companies and 120,009 activity rows. The source_url field points to businessregistration.moc.gov.kh. Real administrative descriptions feed sector training and text retrieval. Registration does not confirm ongoing operation. processed/ companies, activities, categories, province and competition tables are derived. See scripts/v4_business_directory/audit_sources_and_search.py and reports/v4/moc_coverage.csv.|
|economic_census_2022*.sqlite, attribute CSV|Cambodia NIS 2022 Economic Census, 25 province-level records plus 339 dictionary rows. Geographic context and processed/economic_census_clean.csv. No firm profit target. NewBusinessRegistrationfrom2022to2024 (1).csv contains 12 Cambodia type/year totals including blanks. Original publisher of that CSV NOT VERIFIED.|
|Cambodia_POI.csv, PBF, v3 and v4 OSM extracts|OpenStreetMap contributors, Cambodia, ODbL per datasets/v3/source/README.txt. Map observations support spatial clusters, proximity and retrieval. reports/v3/osm.json reports 5,792,245 nodes, 759,617 ways, 2,034 relations and one geometry error. Different extraction filters yield different counts. Nearby and radius summaries are local scenarios. Exact national completeness NOT VERIFIED.|
|v4/directory.sqlite|Joined registry and OSM records, 49,008 business entries, 25 province codes. Activity text used in TF-IDF. 166 candidate links, 29 high-confidence candidates and 137 for review, zero review rows. Match precision NOT VERIFIED. Empty processed/cambodia_business_directory.sqlite has no evidence.|
|processed/v6_5 and v6_6|ISBS-derived observations and grouped statistics, four cities. Taxonomy, mappings and coverage are project constructs. 115 categories, 12 simulated financial templates and 103 gaps. Mapped sectors supply proxy labels. 525 generated V6.6 profiles are evaluation inputs. See scripts/v6_5_financial_analysis/extract_financial_observations.py and scripts/v6_6_recommendations/evaluate_recommendations.py.|
|processed/*simulated*, templates/|Illustrative USD costs and derived scenarios. No completed survey responses in template response sheets. No verified field startup cost or future-return labels.|
|v5/ and processed/v6_5/vectors.npy|Project knowledge index, 163 documents, 211 chunks and 384-dimensional embeddings per v5/index-v1/status.json. Generated 114 questions per scripts/v5_local_assistant/generate_test_prompts.py and reports/v5/evaluation.json. Retrieval and evaluation, no evidence of foundation-model fine-tuning.|
|outputs/|V5 human review workbook, V6.5 survey and expert review workbooks, V7 and V7.1 sample plans and financial projections. Templates and exports do not establish human judgments or realized outcomes.|

The ledger supersedes aggregate database counts in reports/v7_3/dataset_usage_matrix.csv. That inventory mixes metadata and observations and mislabels some historical surveys. Original provider URLs, chain of custody and independent authenticity are NOT VERIFIED beyond local documentation. One legacy Stata read emitted a Latin-1 fallback warning. Verify free text before reuse.

### Recounted label construction

scripts/v2_market_analysis/train_models.py lines 35–54 retains n7 codes 1–3. Profit = 978, zero profit = 516, loss = 21, unknown excluded = 244. Positive prevalence 64.55%. Break-even dominates the negative class. No monetary profit amount is predicted. Negative predictor codes become missing. Age = 2024 minus valid start year b3. Rebuilding all nine predictors and the target from the raw file matched all 1,515 saved rows in order. The survey labels and reports/v5/city.csv agree.

|City|Known|Profitable|Rate|
|---|---:|---:|---:|
|Battambang|263|226|85.93%|
|Phnom Penh|679|492|72.46%|
|Siem Reap|331|29|8.76%|
|Sihanoukville|242|231|95.45%|

Nine inputs are city, activity (a41a1), owner experience (b10), age, owners (b1), written records (ir4), digital receipts (k11e), operating hours (d10) and family workers (l2). No direct n7 input found. Operating history creates a timing mismatch for startup use. Survey selection, nonresponse and local reporting differences could affect rates. These are unweighted sample metrics.

## Model inventory and validation

### What the API actually uses

api/main.py registers api/v73.py. The recommendation route calls src/v7_3/recommendations.py for 15-factor scoring and diversity. Financial projections are scenario calculations. No serialized profit, growth or cluster estimator call was found in the API scoring path. Inventory endpoints describe artifacts. Presence on disk does not prove deployment.

- **Retrieval** — multilingual-e5-small (models/v5/e5/model.safetensors) supplies 384-dimensional embeddings alongside lexical retrieval. Trace src/v7_3/rag_v73.py → src/v6_6/rag.py. Actual dense execution per request depends on availability and mode.
- **Language** — config/v73.json and src/v7_3/llm_service.py configure optional local Ollama qwen3:4b. Manifest at models/v5/ollama/manifests/registry.ollama.ai/library/qwen3/4b. Two saved probes confirm historical use. The 26-row reports/v7_3/model_usage_matrix.csv omits this separate runtime. Current uptime and pretraining corpus details NOT VERIFIED.
- **Disabled legacy** — six models/*.pkl. profitability_model is logistic regression, random_forest_model is random forest, decision_tree_model is a decision tree and xgboost_model is XGBoost. improved_profitability_model is logistic regression adding age and written records. business_clustering_model is K-means on 166 spatial areas with 12 category features. See notebooks 01–05 and 09 below.
- **Research only** — 19 models/v4/*-4.0.joblib files. Nine profit stems prior, logit, tree, forest, extra, boost, tuned, calibrated, no_city correspond to prior dummy, logistic, depth-4 tree, random forest, Extra Trees, XGBoost and three logistic variants. Tuned searches C over 0.05, 0.5 and 5 with inner 3-fold CV. Calibrated uses 3-fold calibration. no_city removes geography. scripts/v4_business_directory/train_models.py fits within outer folds then refits on all rows for export. Three growth-* models and six grid models are named individually in Appendix A. activity-retrieval is character TF-IDF (3–5 grams) over concatenated directory activities per business, cosine neighbors per scripts/v4_business_directory/evaluate_activity_similarity.py. No relevance labels verified. Model binaries are identified by writers and filenames. Byte-level equivalence to evaluated fits NOT VERIFIED.
- **Other experiments** — models/v2/experiment.json is metadata. Appendix A includes the non-exported algorithms. V2 also tests K-means k=2–6, agglomerative, DBSCAN and HDBSCAN (scripts/v2_market_analysis/cluster_market_areas.py, reports/v2/clusters.csv). On 163 occupied 1 km cells agglomerative silhouette 0.2488, K-means k=2 stability 0.8889, DBSCAN retained 39.88%, HDBSCAN retained none. Internal structure does not measure business success.

### Profit experiments and leakage checks

1. Legacy notebooks use 1,460 records after filtering for known status and nonnegative experience, city/activity/experience inputs, 1,168 train and 292 test, stratified 80/20 seed 42. Notebook 01 reports test accuracy 0.8425 and AUC 0.8223. Notebook 04 compares five folds **within training**. Its forest training AUC 0.8771 vs validation 0.8270 shows a 0.0501 gap, larger than logistic's 0.0124. Notebook 05 reports 82.28% accuracy, 86.94% AUC and mean location AUC 0.4522. Reusing one split for comparisons limits independence.
2. V2 scripts/v2_market_analysis/train_models.py compares A city, B activity/experience/age/owners, C B plus city, D all nine, E activity, F D minus city. Five shuffled stratified folds seed 42 and four leave-one-city-out (LOCO) folds. Fold-fitted preprocessing. D adds nested grid, randomized search and calibration. Inner search uses three folds grouped by city for LOCO. V2 comparison stores means, so use sums from folds.csv for matrices. V4 and V5 use pooled out-of-fold probabilities. V5 adds two city-group folds and ablations (scripts/v5_local_assistant/train_models.py).
3. **Overlap measured.** Replaying seed-42 stratified row indices without fitting, 383 of 1,515 test positions have an identical complete row somewhere in their training fold. There are 278 excess copies globally. These counts differ because both members can appear as test cases. Equal survey vectors do not establish identical firms. Deduplicating including target changes prevalence and leaves potential same-feature conflicts. Firm-disjoint profit evaluation NOT VERIFIED.
4. V6.5 scripts/v6_5_financial_analysis/train_models.py uses B/C inputs, seed 65, 1,212 development and 303 random test, five development folds, inner three-fold logistic tuning. Two-group and LOCO evaluations use the full sample separately. Tuned holdout AUC with city 0.8395 (reported interval 0.7915–0.8827), without city 0.5586 (0.4891–0.6232). Without city it calls every test case positive. This split is internal. V6.6 scripts/v6_6_recommendations/evaluate_recommendations.py selects available columns by name, so activity and employees do not match the analytic schema. See reports/v6_6/ml_geographic_audit.csv.
5. **Controlled comparison.** V5 logistic using the same features falls from random AUC 0.88175 to grouped 0.36281 and LOCO 0.23273. City alone gives 0.82335 random. reports/v4/city_shift.csv shows mean predicted 87.92% against 8.76% observed in Siem Reap and 45.45% against 95.45% in Sihanoukville. Pooled LOCO compares scores from different fitted models across very different base rates. Within-city AUC measures a different question.
6. **Main sensitivity analysis.** src/v7_2/ml_audit.py lines 55–160 removes exact rows, leaving 1,237 including 764 positives. Median imputation and scaling for age, ir4, k11e, d10 and l2, mode imputation and one-hot encoding for activity, experience, owners and optionally city. Five shuffled stratified folds seed 42 include city. LOCO excludes it. No untouched external startup cohort, prospective validation or city-level confidence interval verified. V7.3 references this audit in src/v7_3/ml_research.py.

### Primary results on real survey labels

Source reports/v7_2/ml_metrics.json, loco_diagnosis.models. Only the first AUC is random CV. Remaining columns are LOCO. Mean AUC averages cities equally. AP is average precision, labeled PR-AUC by the code. Threshold ≥0.5. Matrix order **[[TN, FP], [FN, TP]]** with actual rows and predicted columns. Counts inferred uniquely from rounded accuracy and recall and checked against precision and F1. Individual V7.2 predictions NOT VERIFIED.

|Model|CV-AUC|Pooled-AUC|Mean-AUC|Accuracy|Precision|Recall|F1|AP|Brier|MAE|RMSE|Matrix|
|---|---|---|---|---|---|---|---|---|---|---|---|---|
|LogisticRegression|0.8717|0.4411|0.5886|0.4745|0.5674|0.6283|0.5963|0.6424|0.3003|0.4901|0.548|[[107, 366], [284, 480]]|
|DecisionTree|0.8724|0.4193|0.5448|0.4382|0.5475|0.5209|0.5339|0.6081|0.3362|0.5039|0.5798|[[144, 329], [366, 398]]|
|RandomForest|0.8959|0.3072|0.559|0.5028|0.5802|0.7055|0.6367|0.4857|0.3012|0.5136|0.5489|[[83, 390], [225, 539]]|
|XGBoost|0.9004|0.4048|0.5543|0.4648|0.5609|0.6152|0.5868|0.591|0.3363|0.5048|0.5799|[[105, 368], [294, 470]]|
|LightGBM|0.8972|0.3792|0.5436|0.4762|0.5673|0.6401|0.6015|0.5367|0.3385|0.5096|0.5818|[[100, 373], [275, 489]]|
|CatBoost|0.8985|0.3816|0.5537|0.4624|0.5574|0.6296|0.5913|0.5514|0.3248|0.5077|0.5699|[[91, 382], [283, 481]]|

Accuracy counts correct labels. Precision asks how often predicted profit is correct. Recall asks how many profitable firms were found. F1 balances the two. ROC-AUC measures ranking over thresholds. Every pooled LOCO AUC falls below 0.5. Even the highest LOCO accuracy falls short of a constant positive prediction (764/1,237 = 61.76%). Do not select a deployment winner.

Brier is mean squared probability error. RMSE is its square root and MAE averages absolute probability errors against binary labels. Lower is better. These errors have no currency unit. **R², monetary MAE and monetary RMSE are NOT VERIFIED.** No paired forecasts and realized startup profits were established. Formula checks cannot supply these metrics.

### Other targets

- **Headcount growth.** scripts/v3_geospatial_analysis/analyze_panel_data.py and scripts/v4_business_directory/train_models.py use log employment and finance obstacle k30, target later permanent employment greater than baseline. Train 2013→2016 and test 2016→2023 excluding overlapping firm IDs. V3 reports 94/101, zero firm overlap and logistic AUC 0.61795 vs prior 0.5 (reports/v3/model_comparison.csv). V4 uses 96/101. All three V4 matrices miss every increase at threshold 0.5. Different horizons and small linked samples limit transfer.
- **Sector.** src/v7_2/ml_audit.py uses 987 code-description examples, 731 codes, 16 sectors, retaining classes with ≥10 examples. Character TF-IDF 2–4 grams fitted inside five GroupKFold splits by activity code. Registry text is real. Targets combine VERIFIED, EXACT_CODE and RULE_BASED mappings. Grouping prevents shared codes, while similar text and rules can persist. Independent human sector truth NOT VERIFIED.

|model|accuracy|macro_f1|weighted_f1|
|---|---|---|---|
|LogisticRegression|0.9078|0.8634|0.9044|
|DecisionTree|0.8713|0.7159|0.8757|
|RandomForest|0.922|0.8707|0.9189|
|LightGBM|0.9108|0.842|0.9092|

- **Intent.** Same module, 36 authored bilingual examples, stratified seed 42, 24 train and 12 test. Character TF-IDF logistic regression got 7/12 correct, macro F1 0.6111. No representative user sample. Sector and intent confusion matrices NOT VERIFIED.

## Ranking, retrieval and language reliability

**Recommendation relevance.** scripts/v6_5_financial_analysis/evaluate_ranking.py creates 500 synthetic profiles using 25 repeating base profiles, 350 development and 150 held out. reports/v6_5/engine_comparison.csv full scope shows preferred-item hit rates at 1/3/5 of 22%/29.33%/30% for V6.5 vs 18%/28%/29.33% for V6. Coverage 78% for both. The preference is supplied as input. This tests compliance, not independently judged relevance.

**V7.3.** scripts/v7_3_performance/run_benchmarks.py lines 96–155 and reports/v7_3/recommendation_summary.json report 2,000 synthetic profiles across 25 provinces, 895 with results from both methods (44.75%). Among these, average distinct categories increased from 1.6715 to 1.9475 and 122 first choices changed (13.63%). The baseline labeled V7.2 calls recommend_v71_with_alternatives. Zero reported violations refers specifically to required capital exceeding budget minus reserve by more than 0.01. The CSV retains only the first 200, with 88 nonempty V7.3 lists and 16 changed first choices recounted. Full totals cannot be independently reconstructed from this sample. Human ranking NDCG, conversion and realized returns NOT VERIFIED.

**RAG.** reports/v7_3/rag_eval_summary.json and src/v7_3/rag_v73.py lines 127–178 use ten relevant and two irrelevant authored queries. Reported Recall@5 1.0000 means any keyword hit on 10/10, not coverage of all relevant documents. Precision@5 0.3767 divides by returned count. MRR 0.8700 and NDCG@5 0.8821 use keyword matches with ideal ranking based on found hits. One of two irrelevant queries was rejected. Citation hygiene 100% checks path strings only. Evidence entailment and human relevance NOT VERIFIED.

**Generation.** reports/v6_6/llm_benchmark_v66.csv contains 20 successful Qwen3:4b runs. Tool checks passed 14/20, province 18/20, amount and count each 19/20, zero flagged unsupported citations or echoes. These are scripted checks. reports/v7_3/llm_verification.json confirms English and Khmer probes with no retry or fallback at 1,222.46 and 3,989.59 ms. reports/v7_3/khmer_evaluation_summary.json reports perfect intent, entity and slot P/R/F1 on 520 synthetic NLU cases (src/v7_3/khmer_nlu.py). Different tasks and samples prevent direct comparison. reports/v5/evaluation.json has null human quality fields. Real-user factual accuracy and hallucination rate NOT VERIFIED.

**Software.** reports/v7_3/suite_full_live.xml records 444 tests with zero failures, errors or skips. See tests/test_v73.py, tests/test_v72.py and reports/v7_3/test_results.json. Passing tests establish specified behaviors only.

## Defense priorities and reproduction

Use the source and split with every score. Before stronger claims, collect consented startup-time predictors with dated follow-up outcomes, hold out firms, cities and later cohorts, fit preprocessing and tune only on development data, then report calibration and uncertainty by city. Blind independent reviewers to engine identity and grade recommendation relevance, source support, Khmer quality and abstention on natural queries.

Read-only checks from project root with the existing Python environment. No fit or export calls.

```python
import pandas as pd
from sklearn.model_selection import StratifiedKFold
d = pd.read_csv("datasets/v2/analytic.csv")
print(d.groupby("city").target.agg(["size", "sum", "mean"]))
print(d.drop_duplicates().target.value_counts())
keys = d.apply(tuple, axis=1).astype(str)
cv = StratifiedKFold(5, shuffle=True, random_state=42)
print(sum(keys.iloc[b].isin(keys.iloc[a]).sum() for a,b in cv.split(d,d.target)))
p = pd.read_csv("reports/v2/predictions.csv")
for name,g in p.groupby(["scheme","model"]):
    print(name, pd.crosstab(g.target, g.probability >= .5))
```

Notebook trail under notebooks/ (saved analyses and report readers, not independent replications)

- [01_data_exploration.ipynb](../../notebooks/03_exploratory_analysis/01_data_exploration.ipynb)
- [02_random_forest.ipynb](../../notebooks/05_model_training/02_random_forest.ipynb)
- [03_decision_tree.ipynb](../../notebooks/05_model_training/03_decision_tree.ipynb)
- [04_xgboost.ipynb](../../notebooks/05_model_training/04_xgboost.ipynb)
- [05_feature_engineering.ipynb](../../notebooks/04_feature_engineering/05_feature_engineering.ipynb)
- [09_business_clustering.ipynb](../../notebooks/07_geospatial_analysis/09_business_clustering.ipynb)
- [13_model_validation.ipynb](../../notebooks/06_model_evaluation/13_model_validation.ipynb)
- [16_advanced_model_training.ipynb](../../notebooks/05_model_training/16_advanced_model_training.ipynb)
- [17_hyperparameter_optimization.ipynb](../../notebooks/05_model_training/17_hyperparameter_optimization.ipynb)
- [18_advanced_model_validation.ipynb](../../notebooks/06_model_evaluation/18_advanced_model_validation.ipynb)
- [23_recommendation_evaluation.ipynb](../../notebooks/09_recommendation_system/23_recommendation_evaluation.ipynb)
- [25_complete_dataset_inventory.ipynb](../../notebooks/01_data_collection/25_complete_dataset_inventory.ipynb)
- [27_world_bank_panel_analysis.ipynb](../../notebooks/03_exploratory_analysis/27_world_bank_panel_analysis.ipynb)
- [43_advanced_tabular_ml.ipynb](../../notebooks/05_model_training/43_advanced_tabular_ml.ipynb)
- [44_ml_model_evaluation.ipynb](../../notebooks/06_model_evaluation/44_ml_model_evaluation.ipynb)
- [62_retrieval_evaluation.ipynb](../../notebooks/10_llm_and_rag/62_retrieval_evaluation.ipynb)
- [87_ml_algorithm_comparison.ipynb](../../notebooks/05_model_training/87_ml_algorithm_comparison.ipynb)
- [88_geographic_generalization.ipynb](../../notebooks/06_model_evaluation/88_geographic_generalization.ipynb)
- [101_machine_learning_usage_audit.ipynb](../../notebooks/06_model_evaluation/101_machine_learning_usage_audit.ipynb)
- [133_ml_reliability_evaluation.ipynb](../../notebooks/06_model_evaluation/133_ml_reliability_evaluation.ipynb)
- [135_recommendation_quality.ipynb](../../notebooks/09_recommendation_system/135_recommendation_quality.ipynb)
- [137_rag_grounding_evaluation.ipynb](../../notebooks/10_llm_and_rag/137_rag_grounding_evaluation.ipynb)
- [142_local_llm_reliability.ipynb](../../notebooks/10_llm_and_rag/142_local_llm_reliability.ipynb)
- [147_advanced_ml_research.ipynb](../../notebooks/05_model_training/147_advanced_ml_research.ipynb)
- [148_recommendation_personalization.ipynb](../../notebooks/09_recommendation_system/148_recommendation_personalization.ipynb)
- [149_hybrid_rag_optimization.ipynb](../../notebooks/10_llm_and_rag/149_hybrid_rag_optimization.ipynb)
- [155_v73_final_research_results.ipynb](../../notebooks/12_thesis_results/155_v73_final_research_results.ipynb)

## Appendix A. Comparison tables

Saved values rounded to five decimals. Blank cells mean inapplicable or NOT VERIFIED. Do not compare scores across targets or validation populations as one leaderboard.

### reports/four_models_comparison.csv

|Model|Accuracy|Precision|Recall|F1|ROC-AUC|Balanced Accuracy|Training AUC|Overfitting Gap|
|---|---|---|---|---|---|---|---|---|
|XGBoost|0.82362|0.80164|0.96689|0.87647|0.83611|0.76428|0.86503|0.02892|
|Logistic Regression|0.82362|0.80164|0.96689|0.87647|0.8301|0.76428|0.84254|0.01244|
|Random Forest|0.82362|0.80164|0.96689|0.87647|0.82703|0.76428|0.87709|0.05006|
|Decision Tree|0.82104|0.80251|0.96026|0.87412|0.82643|0.76341|0.86089|0.03446|

### reports/v2/folds.csv — mean fold scores and summed counts

|experiment|model|scheme|accuracy|precision|recall|f1|auc|brier|tn|fp|fn|tp|
|---|---|---|---|---|---|---|---|---|---|---|---|---|
|A|DecisionTreeClassifier|city|0.65652|0.65652|1.0|0.72562|0.5|0.27117|0|537|0|978|
|A|DecisionTreeClassifier|random|0.82574|0.80188|0.97031|0.8779|0.83044|0.13517|302|235|29|949|
|A|DummyClassifier|city|0.65652|0.65652|1.0|0.72562|0.5|0.29403|0|537|0|978|
|A|DummyClassifier|random|0.64554|0.64554|1.0|0.7846|0.5|0.22882|0|537|0|978|
|A|ExtraTreesClassifier|city|0.65652|0.65652|1.0|0.72562|0.5|0.31639|0|537|0|978|
|A|ExtraTreesClassifier|random|0.82574|0.80188|0.97031|0.8779|0.83044|0.13517|302|235|29|949|
|A|GradientBoostingClassifier|city|0.65652|0.65652|1.0|0.72562|0.5|0.2981|0|537|0|978|
|A|GradientBoostingClassifier|random|0.82574|0.80188|0.97031|0.8779|0.83044|0.13517|302|235|29|949|
|A|HistGradientBoostingClassifier|city|0.65652|0.65652|1.0|0.72562|0.5|0.2841|0|537|0|978|
|A|HistGradientBoostingClassifier|random|0.82574|0.80188|0.97031|0.8779|0.83044|0.13517|302|235|29|949|
|A|LogisticRegression|city|0.65652|0.65652|1.0|0.72562|0.5|0.32337|0|537|0|978|
|A|LogisticRegression|random|0.82574|0.80188|0.97031|0.8779|0.83044|0.1352|302|235|29|949|
|A|RandomForestClassifier|city|0.65652|0.65652|1.0|0.72562|0.5|0.32381|0|537|0|978|
|A|RandomForestClassifier|random|0.82574|0.80188|0.97031|0.8779|0.83044|0.13523|302|235|29|949|
|A|XGBClassifier|city|0.65652|0.65652|1.0|0.72562|0.5|0.29696|0|537|0|978|
|A|XGBClassifier|random|0.82574|0.80188|0.97031|0.8779|0.83044|0.13517|302|235|29|949|
|B|DecisionTreeClassifier|city|0.58559|0.65928|0.8766|0.67228|0.51305|0.31383|43|494|129|849|
|B|DecisionTreeClassifier|random|0.64686|0.6644|0.91509|0.76969|0.59387|0.22396|85|452|83|895|
|B|DummyClassifier|city|0.65652|0.65652|1.0|0.72562|0.5|0.29403|0|537|0|978|
|B|DummyClassifier|random|0.64554|0.64554|1.0|0.7846|0.5|0.22882|0|537|0|978|
|B|ExtraTreesClassifier|city|0.63175|0.65649|0.95467|0.7074|0.49442|0.30186|23|514|74|904|
|B|ExtraTreesClassifier|random|0.64686|0.6466|0.99897|0.78506|0.56791|0.22655|3|534|1|977|
|B|GradientBoostingClassifier|city|0.50337|0.65983|0.7798|0.6146|0.50288|0.31963|63|474|269|709|
|B|GradientBoostingClassifier|random|0.66469|0.67221|0.93862|0.7833|0.63476|0.21804|89|448|60|918|
|B|HistGradientBoostingClassifier|city|0.50292|0.65109|0.74045|0.60794|0.48424|0.31456|66|471|262|716|
|B|HistGradientBoostingClassifier|random|0.66535|0.67955|0.91204|0.77868|0.63995|0.21792|116|421|86|892|
|B|LogisticRegression|city|0.58849|0.64721|0.90261|0.6777|0.43387|0.31813|22|515|134|844|
|B|LogisticRegression|random|0.64158|0.64567|0.98568|0.78024|0.52967|0.22992|8|529|14|964|
|B|RandomForestClassifier|city|0.52616|0.65669|0.82358|0.63748|0.47986|0.30694|39|498|202|776|
|B|RandomForestClassifier|random|0.66205|0.66363|0.96624|0.78683|0.61523|0.21984|58|479|33|945|
|B|XGBClassifier|city|0.49553|0.65668|0.74059|0.60041|0.48806|0.32507|80|457|306|672|
|B|XGBClassifier|random|0.67591|0.68901|0.90794|0.78328|0.64937|0.21566|136|401|90|888|
|C|DecisionTreeClassifier|city|0.65652|0.65652|1.0|0.72562|0.53852|0.32091|0|537|0|978|
|C|DecisionTreeClassifier|random|0.82442|0.80529|0.96111|0.87604|0.83007|0.13873|309|228|38|940|
|C|DummyClassifier|city|0.65652|0.65652|1.0|0.72562|0.5|0.29403|0|537|0|978|
|C|DummyClassifier|random|0.64554|0.64554|1.0|0.7846|0.5|0.22882|0|537|0|978|
|C|ExtraTreesClassifier|city|0.65652|0.65652|1.0|0.72562|0.49684|0.29649|0|537|0|978|
|C|ExtraTreesClassifier|random|0.82574|0.80188|0.97031|0.8779|0.84597|0.13518|302|235|29|949|
|C|GradientBoostingClassifier|city|0.65525|0.66025|0.97844|0.72012|0.52185|0.28322|26|511|39|939|
|C|GradientBoostingClassifier|random|0.8264|0.80739|0.96111|0.87727|0.86084|0.13278|312|225|38|940|
|C|HistGradientBoostingClassifier|city|0.64929|0.65618|0.99242|0.72178|0.47425|0.29802|0|537|7|971|
|C|HistGradientBoostingClassifier|random|0.8198|0.80404|0.95394|0.87229|0.86478|0.13069|309|228|45|933|
|C|LogisticRegression|city|0.62579|0.65502|0.95509|0.70585|0.44051|0.33904|15|522|63|915|
|C|LogisticRegression|random|0.82508|0.80171|0.96929|0.87736|0.83039|0.1367|302|235|30|948|
|C|RandomForestClassifier|city|0.6337|0.65445|0.97124|0.71146|0.50149|0.3063|2|535|26|952|
|C|RandomForestClassifier|random|0.82574|0.80243|0.96929|0.87777|0.85099|0.13287|303|234|30|948|
|C|XGBClassifier|city|0.6499|0.65635|0.99184|0.72189|0.50678|0.30204|2|535|8|970|
|C|XGBClassifier|random|0.82904|0.81385|0.95394|0.87803|0.87191|0.12847|323|214|45|933|
|D|DecisionTreeClassifier|city|0.6128|0.66611|0.86138|0.68607|0.54702|0.32495|46|491|94|884|
|D|DecisionTreeClassifier|random|0.83894|0.8592|0.90082|0.87824|0.8861|0.11606|390|147|97|881|
|D|DummyClassifier|city|0.65652|0.65652|1.0|0.72562|0.5|0.29403|0|537|0|978|
|D|DummyClassifier|random|0.64554|0.64554|1.0|0.7846|0.5|0.22882|0|537|0|978|
|D|ExtraTreesClassifier|city|0.57622|0.65414|0.89462|0.67369|0.48504|0.32517|17|520|138|840|
|D|ExtraTreesClassifier|random|0.87591|0.87213|0.94679|0.90772|0.9075|0.10645|401|136|52|926|
|D|GradientBoostingClassifier|city|0.62099|0.66098|0.91429|0.6984|0.50051|0.30129|19|518|55|923|
|D|GradientBoostingClassifier|random|0.87327|0.88048|0.93042|0.90442|0.90917|0.10509|413|124|68|910|
|D|HistGradientBoostingClassifier|city|0.61485|0.65792|0.92391|0.6971|0.53079|0.30852|9|528|51|927|
|D|HistGradientBoostingClassifier|random|0.87459|0.87975|0.93348|0.90555|0.91723|0.09998|412|125|65|913|
|D|LogisticRegression|city|0.38879|0.63424|0.64715|0.49722|0.50912|0.38451|64|473|469|509|
|D|LogisticRegression|random|0.86601|0.86875|0.93451|0.89997|0.88366|0.11528|398|139|64|914|
|D|RandomForestClassifier|city|0.51598|0.64209|0.7998|0.62003|0.45523|0.33243|52|485|298|680|
|D|RandomForestClassifier|random|0.87657|0.87224|0.94781|0.90826|0.91721|0.1027|401|136|51|927|
|D|XGBClassifier|city|0.59775|0.65741|0.87023|0.68144|0.52963|0.32329|25|512|95|883|
|D|XGBClassifier|random|0.87393|0.88128|0.93042|0.90482|0.91904|0.09908|414|123|68|910|
|D|calibrated|city|0.64267|0.65523|0.97497|0.71527|0.43728|0.32077|13|524|47|931|
|D|calibrated|random|0.82046|0.7971|0.96929|0.87456|0.87874|0.12645|295|242|30|948|
|D|nested|city|0.49444|0.66023|0.64079|0.53497|0.50029|0.27917|137|400|322|656|
|D|nested|random|0.86601|0.86875|0.93451|0.89997|0.88366|0.11528|398|139|64|914|
|D|search|city|0.43075|0.65296|0.55894|0.48087|0.49837|0.298|144|393|396|582|
|D|search|random|0.85413|0.89069|0.88236|0.88619|0.88429|0.12327|431|106|115|863|
|E|DecisionTreeClassifier|city|0.65652|0.65652|1.0|0.72562|0.45994|0.29623|0|537|0|978|
|E|DecisionTreeClassifier|random|0.64554|0.64554|1.0|0.7846|0.46889|0.23017|0|537|0|978|
|E|DummyClassifier|city|0.65652|0.65652|1.0|0.72562|0.5|0.29403|0|537|0|978|
|E|DummyClassifier|random|0.64554|0.64554|1.0|0.7846|0.5|0.22882|0|537|0|978|
|E|ExtraTreesClassifier|city|0.65652|0.65652|1.0|0.72562|0.46001|0.29626|0|537|0|978|
|E|ExtraTreesClassifier|random|0.64554|0.64554|1.0|0.7846|0.46889|0.23017|0|537|0|978|
|E|GradientBoostingClassifier|city|0.65652|0.65652|1.0|0.72562|0.46001|0.29626|0|537|0|978|
|E|GradientBoostingClassifier|random|0.64554|0.64554|1.0|0.7846|0.46889|0.23017|0|537|0|978|
|E|HistGradientBoostingClassifier|city|0.65652|0.65652|1.0|0.72562|0.46001|0.29609|0|537|0|978|
|E|HistGradientBoostingClassifier|random|0.64554|0.64554|1.0|0.7846|0.46889|0.22972|0|537|0|978|
|E|LogisticRegression|city|0.65652|0.65652|1.0|0.72562|0.46001|0.2962|0|537|0|978|
|E|LogisticRegression|random|0.64554|0.64554|1.0|0.7846|0.46889|0.23008|0|537|0|978|
|E|RandomForestClassifier|city|0.65652|0.65652|1.0|0.72562|0.45987|0.29502|0|537|0|978|
|E|RandomForestClassifier|random|0.64554|0.64554|1.0|0.7846|0.46889|0.23025|0|537|0|978|
|E|XGBClassifier|city|0.65652|0.65652|1.0|0.72562|0.46001|0.29626|0|537|0|978|
|E|XGBClassifier|random|0.64554|0.64554|1.0|0.7846|0.46889|0.23017|0|537|0|978|
|F|DecisionTreeClassifier|city|0.43393|0.65483|0.64375|0.53334|0.48959|0.39888|76|461|380|598|
|F|DecisionTreeClassifier|random|0.68911|0.68898|0.94687|0.79721|0.74613|0.18703|118|419|52|926|
|F|DummyClassifier|city|0.65652|0.65652|1.0|0.72562|0.5|0.29403|0|537|0|978|
|F|DummyClassifier|random|0.64554|0.64554|1.0|0.7846|0.5|0.22882|0|537|0|978|
|F|ExtraTreesClassifier|city|0.46715|0.66339|0.72822|0.57673|0.51803|0.35171|62|475|311|667|
|F|ExtraTreesClassifier|random|0.73069|0.74944|0.87631|0.80771|0.79503|0.17996|250|287|121|857|
|F|GradientBoostingClassifier|city|0.42894|0.6626|0.64594|0.53877|0.5244|0.37046|74|463|369|609|
|F|GradientBoostingClassifier|random|0.73927|0.76059|0.87322|0.81226|0.81198|0.16865|266|271|124|854|
|F|HistGradientBoostingClassifier|city|0.42711|0.65658|0.64265|0.53875|0.50109|0.39239|65|472|359|619|
|F|HistGradientBoostingClassifier|random|0.74125|0.76756|0.86299|0.81174|0.81592|0.16561|279|258|134|844|
|F|LogisticRegression|city|0.38194|0.66021|0.63919|0.49916|0.57083|0.37086|65|472|401|577|
|F|LogisticRegression|random|0.70099|0.71132|0.90388|0.79603|0.74032|0.1948|178|359|94|884|
|F|RandomForestClassifier|city|0.42527|0.66264|0.68315|0.54165|0.49673|0.36322|61|476|353|625|
|F|RandomForestClassifier|random|0.73993|0.76774|0.8579|0.80984|0.81647|0.16721|282|255|139|839|
|F|XGBClassifier|city|0.45033|0.66484|0.65103|0.55482|0.51933|0.39881|80|457|344|634|
|F|XGBClassifier|random|0.75116|0.7892|0.83946|0.81334|0.82538|0.1617|317|220|157|821|

### reports/v4/model_comparison.csv

|task|model|validation|n_train_min|n_test|accuracy|balanced|precision|recall|f1|macro_f1|auc|average_precision|brier|confusion|silhouette|davies|calinski|
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
|profit|prior|random|1212|1515.0|0.64554|0.5|0.64554|1.0|0.7846|0.3923|0.49827|0.64475|0.22882|[[0, 537], [0, 978]]||||
|profit|prior|city|836|1515.0|0.64554|0.5|0.64554|1.0|0.7846|0.3923|0.28674|0.56386|0.28859|[[0, 537], [0, 978]]||||
|profit|logit|random|1212|1515.0|0.86601|0.83786|0.868|0.93456|0.90005|0.84842|0.88175|0.90409|0.11528|[[398, 139], [64, 914]]||||
|profit|logit|city|836|1515.0|0.37822|0.31982|0.51833|0.52045|0.51939|0.31951|0.23273|0.48967|0.37989|[[64, 473], [469, 509]]||||
|profit|tree|random|1212|1515.0|0.84158|0.81684|0.85965|0.90184|0.88024|0.82316|0.87312|0.88784|0.11905|[[393, 144], [96, 882]]||||
|profit|tree|city|836|1515.0|0.60858|0.48145|0.63643|0.9182|0.75178|0.41333|0.33062|0.56207|0.33754|[[24, 513], [80, 898]]||||
|profit|forest|random|1212|1515.0|0.87525|0.84627|0.87182|0.94581|0.90731|0.8583|0.91829|0.93725|0.10177|[[401, 136], [53, 925]]||||
|profit|forest|city|836|1515.0|0.53993|0.4329|0.60934|0.80061|0.692|0.39163|0.23719|0.48852|0.31998|[[35, 502], [195, 783]]||||
|profit|extra|random|1212|1515.0|0.87789|0.84916|0.8737|0.94785|0.90927|0.86129|0.91|0.93049|0.10404|[[403, 134], [51, 927]]||||
|profit|extra|city|836|1515.0|0.57756|0.45616|0.62336|0.87321|0.72743|0.39451|0.21657|0.48213|0.31021|[[21, 516], [124, 854]]||||
|profit|boost|random|1212|1515.0|0.87459|0.85122|0.88104|0.93149|0.90557|0.85946|0.91815|0.93833|0.09917|[[414, 123], [67, 911]]||||
|profit|boost|city|836|1515.0|0.61254|0.48325|0.63739|0.9274|0.75552|0.41115|0.42023|0.60087|0.30716|[[21, 516], [71, 907]]||||
|profit|tuned|random|1212|1515.0|0.86535|0.83819|0.86927|0.93149|0.89931|0.84806|0.88159|0.90493|0.11481|[[400, 137], [67, 911]]||||
|profit|tuned|city|836|1515.0|0.44752|0.36468|0.56244|0.64928|0.60275|0.34796|0.20185|0.47725|0.36779|[[43, 494], [343, 635]]||||
|profit|calibrated|random|1212|1515.0|0.82046|0.75934|0.79664|0.96933|0.87454|0.7795|0.87631|0.89728|0.12645|[[295, 242], [30, 948]]||||
|profit|calibrated|city|836|1515.0|0.47723|0.39734|0.58245|0.67178|0.62393|0.38339|0.27025|0.5009|0.33238|[[66, 471], [321, 657]]||||
|profit|no_city|random|1212|1515.0|0.70099|0.61768|0.71118|0.90389|0.79604|0.61804|0.73793|0.81592|0.1948|[[178, 359], [94, 884]]||||
|profit|no_city|city|836|1515.0|0.42376|0.35551|0.55005|0.58998|0.56931|0.34946|0.34589|0.58936|0.36965|[[65, 472], [401, 577]]||||
|headcount|DummyClassifier|temporal|96|101.0|0.64356|0.5|0.0|0.0|0.0|0.39157|0.5|0.35644|0.23358|[[65, 0], [36, 0]]||||
|headcount|LogisticRegression|temporal|96|101.0|0.64356|0.5|0.0|0.0|0.0|0.39157|0.63248|0.55537|0.22683|[[65, 0], [36, 0]]||||
|headcount|ExtraTreesClassifier|temporal|96|101.0|0.64356|0.5|0.0|0.0|0.0|0.39157|0.52906|0.37847|0.2308|[[65, 0], [36, 0]]||||
|grid|KMeans3|internal|163||||||||||||0.19682|1.76307|67.74308|
|grid|AgglomerativeClustering3|internal|163||||||||||||0.17473|1.92183|64.54742|
|grid|KMeans5|internal|163||||||||||||0.16121|1.67581|49.57067|
|grid|AgglomerativeClustering5|internal|163||||||||||||0.1723|1.70048|46.64429|
|grid|KMeans7|internal|163||||||||||||0.17853|1.62069|41.49946|
|grid|AgglomerativeClustering7|internal|163||||||||||||0.15808|1.76196|39.37474|

### reports/v5/ml.csv

|model|split|auc|pr_auc|accuracy|balanced|precision|recall|f1|brier|confusion|
|---|---|---|---|---|---|---|---|---|---|---|
|prior|random|0.49827|0.64475|0.64554|0.5|0.64554|1.0|0.7846|0.22882|[[0, 537], [0, 978]]|
|prior|groups|0.42258|0.61364|0.64554|0.5|0.64554|1.0|0.7846|0.24426|[[0, 537], [0, 978]]|
|prior|city|0.28674|0.56386|0.64554|0.5|0.64554|1.0|0.7846|0.28859|[[0, 537], [0, 978]]|
|logistic|random|0.88175|0.90409|0.86601|0.83786|0.868|0.93456|0.90005|0.11528|[[398, 139], [64, 914]]|
|logistic|groups|0.36281|0.56533|0.44488|0.37817|0.56518|0.60736|0.58551|0.32329|[[80, 457], [384, 594]]|
|logistic|city|0.23273|0.48967|0.37822|0.31982|0.51833|0.52045|0.51939|0.37989|[[64, 473], [469, 509]]|
|tree|random|0.87312|0.88784|0.84158|0.81684|0.85965|0.90184|0.88024|0.11905|[[393, 144], [96, 882]]|
|tree|groups|0.60216|0.7017|0.6198|0.49728|0.64419|0.9182|0.75717|0.29475|[[41, 496], [80, 898]]|
|tree|city|0.33062|0.56207|0.60858|0.48145|0.63643|0.9182|0.75178|0.33754|[[24, 513], [80, 898]]|
|forest|random|0.91829|0.93725|0.87525|0.84627|0.87182|0.94581|0.90731|0.10177|[[401, 136], [53, 925]]|
|forest|groups|0.40021|0.60392|0.56568|0.45703|0.6227|0.83027|0.71166|0.27017|[[45, 492], [166, 812]]|
|forest|city|0.23719|0.48852|0.53993|0.4329|0.60934|0.80061|0.692|0.31998|[[35, 502], [195, 783]]|
|extra|random|0.91|0.93049|0.87789|0.84916|0.8737|0.94785|0.90927|0.10404|[[403, 134], [51, 927]]|
|extra|groups|0.39365|0.59315|0.58416|0.46379|0.62719|0.8773|0.73146|0.25943|[[27, 510], [120, 858]]|
|extra|city|0.21657|0.48213|0.57756|0.45616|0.62336|0.87321|0.72743|0.31021|[[21, 516], [124, 854]]|
|xgb|random|0.91815|0.93833|0.87459|0.85122|0.88104|0.93149|0.90557|0.09917|[[414, 123], [67, 911]]|
|xgb|groups|0.49052|0.65291|0.6033|0.49121|0.64099|0.87628|0.74039|0.28824|[[57, 480], [121, 857]]|
|xgb|city|0.42023|0.60087|0.61254|0.48325|0.63739|0.9274|0.75552|0.30716|[[21, 516], [71, 907]]|
|catboost|random|0.91473|0.938|0.87657|0.85317|0.88213|0.93354|0.9071|0.10022|[[415, 122], [65, 913]]|
|catboost|groups|0.51542|0.69146|0.62178|0.48915|0.64033|0.94479|0.76332|0.27048|[[18, 519], [54, 924]]|
|catboost|city|0.34632|0.54421|0.6165|0.4838|0.63775|0.93967|0.75982|0.30176|[[15, 522], [59, 919]]|
|lightgbm|random|0.91414|0.93589|0.87129|0.84615|0.87608|0.93252|0.90342|0.1022|[[408, 129], [66, 912]]|
|lightgbm|groups|0.52253|0.68472|0.59472|0.47911|0.63481|0.87628|0.73625|0.29016|[[44, 493], [121, 857]]|
|lightgbm|city|0.44383|0.62365|0.61848|0.48324|0.63755|0.94785|0.76234|0.31019|[[10, 527], [51, 927]]|
|city_only|random|0.82335|0.86862|0.82574|0.76637|0.80152|0.97035|0.87789|0.1352|[[302, 235], [29, 949]]|
|city_only|groups|0.42258|0.61364|0.64554|0.5|0.64554|1.0|0.7846|0.23563|[[0, 537], [0, 978]]|
|city_only|city|0.16899|0.55018|0.64554|0.5|0.64554|1.0|0.7846|0.30773|[[0, 537], [0, 978]]|
|no_city|random|0.73793|0.81592|0.70099|0.61768|0.71118|0.90389|0.79604|0.1948|[[178, 359], [94, 884]]|
|no_city|groups|0.42801|0.62541|0.52673|0.43527|0.6083|0.74949|0.67155|0.32616|[[65, 472], [245, 733]]|
|no_city|city|0.34589|0.58936|0.42376|0.35551|0.55005|0.58998|0.56931|0.36965|[[65, 472], [401, 577]]|
|activity_only|random|0.4539|0.61484|0.64554|0.5|0.64554|1.0|0.7846|0.23008|[[0, 537], [0, 978]]|
|activity_only|groups|0.40695|0.60038|0.64554|0.5|0.64554|1.0|0.7846|0.24717|[[0, 537], [0, 978]]|
|activity_only|city|0.19673|0.52251|0.64554|0.5|0.64554|1.0|0.7846|0.29102|[[0, 537], [0, 978]]|

### reports/v6_5/model_comparison.csv

|context|method|model|n|accuracy|precision|recall|f1|roc_auc|pr_auc|brier|
|---|---|---|---|---|---|---|---|---|---|---|
|False|stratified|prior|1212|0.64521|0.64521|1.0|0.78435|0.49923|0.64486|0.22891|
|False|stratified|logistic|1212|0.64439|0.6454|0.99616|0.78331|0.51632|0.65444|0.22982|
|False|stratified|tree|1212|0.64191|0.65732|0.92967|0.77013|0.57842|0.69998|0.22865|
|False|stratified|forest|1212|0.64191|0.65104|0.95908|0.77559|0.58707|0.70691|0.22399|
|False|stratified|extra|1212|0.64521|0.64521|1.0|0.78435|0.56558|0.69158|0.22765|
|False|stratified|knn|1212|0.61881|0.6421|0.92455|0.75786|0.55224|0.68325|0.23266|
|False|stratified|svm|1212|0.64521|0.6489|0.98082|0.78106|0.54751|0.68314|0.22874|
|False|stratified|xgboost|1212|0.65594|0.66883|0.92455|0.77617|0.62522|0.72799|0.21989|
|False|stratified|lightgbm|1212|0.66007|0.6691|0.93606|0.78038|0.60906|0.71162|0.2223|
|False|stratified|catboost|1212|0.64934|0.65727|0.95396|0.7783|0.58659|0.704|0.22391|
|False|stratified|tuned|1212|0.64439|0.64492|0.99872|0.78374|0.48958|0.64304|0.22957|
|False|group|prior|1515|0.64554|0.64554|1.0|0.7846|0.42258|0.61364|0.24426|
|False|group|logistic|1515|0.60066|0.63236|0.91104|0.74654|0.40378|0.57745|0.26621|
|False|group|tree|1515|0.62706|0.64739|0.9274|0.76251|0.52098|0.64847|0.24717|
|False|group|forest|1515|0.61452|0.63854|0.92843|0.75667|0.45512|0.6072|0.24548|
|False|group|extra|1515|0.61584|0.63827|0.93456|0.75851|0.41111|0.58796|0.24854|
|False|group|knn|1515|0.5703|0.62966|0.81186|0.70925|0.45373|0.61898|0.26103|
|False|group|svm|1515|0.60462|0.63623|0.90491|0.74715|0.42298|0.58848|0.24905|
|False|group|xgboost|1515|0.59538|0.64588|0.82618|0.72499|0.48322|0.62526|0.26273|
|False|group|lightgbm|1515|0.60066|0.64424|0.85174|0.7336|0.49343|0.62761|0.24779|
|False|group|catboost|1515|0.59538|0.63529|0.87628|0.73657|0.45064|0.60421|0.25463|
|False|group|tuned|1515|0.62574|0.64124|0.95399|0.76695|0.40815|0.5854|0.24876|
|False|city|prior|1515|0.64554|0.64554|1.0|0.7846|0.28674|0.56386|0.28859|
|False|city|logistic|1515|0.57162|0.62104|0.86299|0.72229|0.20916|0.48104|0.31682|
|False|city|tree|1515|0.58878|0.63217|0.8681|0.73158|0.30898|0.55001|0.30213|
|False|city|forest|1515|0.54587|0.61154|0.81288|0.69798|0.23883|0.49046|0.29769|
|False|city|extra|1515|0.6066|0.6347|0.92025|0.75125|0.22381|0.48514|0.29606|
|False|city|knn|1515|0.51485|0.60556|0.71268|0.65477|0.3022|0.53005|0.30334|
|False|city|svm|1515|0.57624|0.62335|0.8681|0.72564|0.21102|0.48126|0.30034|
|False|city|xgboost|1515|0.50693|0.59897|0.71472|0.65175|0.29696|0.52028|0.31801|
|False|city|lightgbm|1515|0.51815|0.60351|0.73926|0.66452|0.29135|0.51276|0.30298|
|False|city|catboost|1515|0.51947|0.60196|0.7546|0.66969|0.23747|0.49031|0.31014|
|False|city|tuned|1515|0.6132|0.63649|0.93456|0.75725|0.20011|0.47766|0.29544|
|False|independent_random|prior|303|0.64686|0.64686|1.0|0.78557|0.5|0.64686|0.22843|
|False|independent_random|tuned|303|0.64686|0.64686|1.0|0.78557|0.55863|0.66989|0.22637|
|True|stratified|prior|1212|0.64521|0.64521|1.0|0.78435|0.49923|0.64486|0.22891|
|True|stratified|logistic|1212|0.81683|0.79474|0.96547|0.87182|0.81803|0.87816|0.14093|
|True|stratified|tree|1212|0.81683|0.79979|0.95524|0.87063|0.82326|0.87654|0.14262|
|True|stratified|forest|1212|0.81766|0.79495|0.96675|0.87248|0.84326|0.89549|0.13759|
|True|stratified|extra|1212|0.81766|0.79495|0.96675|0.87248|0.83712|0.88851|0.13967|
|True|stratified|knn|1212|0.80611|0.79632|0.9399|0.86217|0.80814|0.85875|0.15359|
|True|stratified|svm|1212|0.81518|0.8|0.95141|0.86916|0.80578|0.85918|0.14671|
|True|stratified|xgboost|1212|0.82178|0.80628|0.95269|0.87339|0.85611|0.89903|0.13384|
|True|stratified|lightgbm|1212|0.81601|0.79639|0.96036|0.87072|0.84804|0.89534|0.13668|
|True|stratified|catboost|1212|0.82013|0.79873|0.96419|0.8737|0.84621|0.89195|0.13644|
|True|stratified|tuned|1212|0.81683|0.79474|0.96547|0.87182|0.8186|0.87726|0.1412|
|True|group|prior|1515|0.64554|0.64554|1.0|0.7846|0.42258|0.61364|0.24426|
|True|group|logistic|1515|0.6264|0.64129|0.95603|0.76765|0.41979|0.59142|0.25981|
|True|group|tree|1515|0.6429|0.64915|0.97239|0.77855|0.54923|0.67287|0.24668|
|True|group|forest|1515|0.64554|0.64554|1.0|0.7846|0.49241|0.62171|0.23691|
|True|group|extra|1515|0.64554|0.64554|1.0|0.7846|0.51838|0.65959|0.23772|
|True|group|knn|1515|0.5769|0.63216|0.82413|0.71549|0.45491|0.61664|0.25982|
|True|group|svm|1515|0.62442|0.64211|0.94479|0.76458|0.43149|0.5914|0.24621|
|True|group|xgboost|1515|0.65215|0.65825|0.9591|0.78069|0.58091|0.68961|0.25263|
|True|group|lightgbm|1515|0.64488|0.65299|0.96012|0.77732|0.58811|0.70197|0.25579|
|True|group|catboost|1515|0.64224|0.6473|0.97955|0.7795|0.58135|0.70983|0.24312|
|True|group|tuned|1515|0.61452|0.63681|0.93763|0.75848|0.40943|0.59115|0.26129|
|True|city|prior|1515|0.64554|0.64554|1.0|0.7846|0.28674|0.56386|0.28859|
|True|city|logistic|1515|0.61386|0.63674|0.93558|0.75776|0.15841|0.46748|0.33156|
|True|city|tree|1515|0.6363|0.643|0.9816|0.77701|0.46173|0.63012|0.28339|
|True|city|forest|1515|0.64356|0.64484|0.99693|0.78313|0.19728|0.47726|0.29035|
|True|city|extra|1515|0.64554|0.64554|1.0|0.7846|0.17194|0.46958|0.29596|
|True|city|knn|1515|0.51551|0.60554|0.71575|0.65604|0.27856|0.51834|0.31167|
|True|city|svm|1515|0.6198|0.63939|0.94274|0.76198|0.26395|0.49939|0.28205|
|True|city|xgboost|1515|0.64224|0.64475|0.99284|0.7818|0.51633|0.67166|0.30312|
|True|city|lightgbm|1515|0.64422|0.64508|0.99796|0.78362|0.57693|0.71543|0.30377|
|True|city|catboost|1515|0.64686|0.64698|0.99693|0.78471|0.39207|0.59974|0.27865|
|True|city|tuned|1515|0.60792|0.63427|0.9274|0.75332|0.24611|0.49308|0.28801|
|True|independent_random|prior|303|0.64686|0.64686|1.0|0.78557|0.5|0.64686|0.22843|
|True|independent_random|tuned|303|0.85809|0.82833|0.98469|0.89977|0.83948|0.88958|0.11884|

### reports/v6_6/ml_geographic_audit.csv

|scheme|feature_set|n_samples|roc_auc|pr_auc|precision|recall|f1|brier|
|---|---|---|---|---|---|---|---|---|
|stratified_5fold|with_city|1515|0.8306|0.8811|0.8015|0.9703|0.8779|0.1361|
|leave_one_city_out_pooled|with_city|1515|0.1535|0.4666|0.643|0.9836|0.7777|0.3119|
|stratified_5fold|without_city|1515|0.5482|0.679|0.6443|0.9836|0.7786|0.229|
|leave_one_city_out_pooled|without_city|1515|0.214|0.4831|0.632|0.908|0.7453|0.2989|

## Appendix B. Physical dataset ledger

Counted local data records excluding headers, by table or sheet. JSON objects count keys, arrays count items, NPY shows shape. Questionnaire instructions are not responses. Database indexes and spatial metadata mostly omitted. N/A means documentation or infrastructure. Expand for exact column names. Repeated exports are not additional samples.

|Path under datasets/|Table or sheet|Rows or shape|Fields|
|---|---|---:|---|
|processed/affordable_businesses_simulated.csv||3|26 fields below|
|processed/business_activities.csv||44852|registration_id, name_km, name_en, register, entity_type, status, registered_date, province, district, commune, employees_male, employees_female, employees_cambodian, employees_foreign, source_url, list_collected_at, detail_collected_at, activity_code, activity_label|
|processed/business_categories.csv||689|activity_code, activity_label, total_companies|
|processed/business_clusters.csv||166|row, col, bar, cafe, car_repair, clinic, clothes, convenience, fast_food, guest_house, hotel, pharmacy, restaurant, supermarket, cluster, total_businesses|
|processed/business_competition.csv||5837|province, district, activity_code, registered_business_count|
|processed/business_features.csv||1460|city, business_type, experience, start_year, financial_records, profit_status, business_age, target|
|processed/business_financial_analysis_simulated.csv||12|31 fields below|
|processed/business_market_analysis_simulated.csv||12|35 fields below|
|processed/cambodia_business_directory.sqlite||0||
|processed/cluster_profiles.csv||2|cluster, bar, cafe, car_repair, clinic, clothes, convenience, fast_food, guest_house, hotel, pharmacy, restaurant, supermarket|
|processed/companies_clean.csv||30776|registration_id, name_km, name_en, register, entity_type, status, registered_date, province, district, commune, employees_male, employees_female, employees_cambodian, employees_foreign, source_url, list_collected_at, detail_collected_at|
|processed/competition_multi_radius.csv||48|category, business, competitors, density_per_km2, nearest_distance_m, average_distance_m, radius_m, latitude, longitude|
|processed/competition_scores.csv||12|category, business, competitors, density_per_km2, nearest_distance_m, average_distance_m, radius_m, latitude, longitude, competition_score, competition_level|
|processed/economic_census_clean.csv||25|province_code, province, province_kh, total_establishments, male_establishments, female_establishments, total_persons_engaged, male_engaged, female_engaged, business_share, engagement_share, avg_people_per_business, business_score, engagement_score, economic_activity_score, activity_level|
|processed/financial_dataset_simulated.csv||12|26 fields below|
|processed/nearby_competitors.csv||111|osm_key, name, name_km, name_en, tag, category, latitude, longitude, method, city, province, hours, distance_m, distance_km|
|processed/poi_clean.csv||18067|osm_key, name, name_km, name_en, tag, category, latitude, longitude, method, city, province, hours|
|processed/province_summary.csv||25|province, total_companies|
|processed/radius_analysis.csv||4|radius_m, total_locations, coffee_shops, restaurants, hotels, banks, markets, pharmacies, supermarkets|
|processed/recommendations_simulated.csv||3|42 fields below|
|processed/v6_5/activity_mapping.csv||1007|code, example, records, variants, parent, candidate, status|
|processed/v6_5/business_financial_observations.csv||1759|43 fields below|
|processed/v6_5/financial_category_coverage.csv||115|id, group, name, financial, geographic, startup_evidence, verified_observations, reason|
|processed/v6_5/financial_data_gaps.csv||103|id, group, name, financial, geographic, startup_evidence, verified_observations, reason|
|processed/v6_5/financial_statistics.csv||1134|city, business_type, observation_date, currency, size, count, median, mean, min, max, std, p25, p75, missing_rate, field|
|processed/v6_5/taxonomy.json||115|id, name, group, records, geographic, financial, source, name_km, name_en, synonyms, skills, complexity, physical, online, status|
|processed/v6_5/vectors.npy||(211, 384)|embedding|
|processed/v6_6/activity_mapping_v66.csv||1007|code, div2, parent, sector, example, normalized_description, records, variants, candidate, status, stage, confidence, reason|
|processed/v6_6/synthetic_profiles_v66.jsonl||525|profile_id, split, synthetic_only, top_n, profile|
|raw/Cambodia-2024-ISBS-full-data.dta||1759|192 fields below|
|raw/Cambodia_POI.csv||18067|osm_key, name, name_km, name_en, tag, category, latitude, longitude, method, city, province, hours|
|raw/companies.sqlite|companies|30874|registration_id, name_km, name_en, register, entity_type, status, registered_date, province, district, commune, employees_male, employees_female, employees_cambodian, employees_foreign, source_url, list_collected_at, detail_collected_at|
|raw/companies.sqlite|activities|120009|registration_id, activity_role, activity_code, activity_label, source_url|
|raw/companies.sqlite|planned_searches|1|query|
|raw/companies.sqlite|detail_errors|0|registration_id, reason, last_attempt, attempts|
|raw/companies.sqlite|search_runs|1|query, completed_at, pages_observed, records_seen|
|raw/economic-census-2022-attribute.csv||339|no, Field Attribute, English, Khmer|
|raw/economic_census_2022.sqlite|sql_statements_log|0|id, time_start, time_end, user_agent, sql_statement, success, error_cause|
|raw/economic_census_2022.sqlite|economic|25|342 fields below|
|templates/business_financial_survey.xlsx|Survey|0|27 fields below|
|templates/business_survey_v6_5.xlsx|Survey|5|SmartRobor AI V6.5, Business research survey, ការស្ទង់មតិអាជីវកម្ម|
|templates/business_survey_v6_5.xlsx|Responses|0|38 fields below|
|templates/business_survey_v6_5.xlsx|Questions|38|Field, English, ខ្មែរ, Step|
|templates/business_survey_v6_5.xlsx|Categories|115|ID, Business type, ប្រភេទអាជីវកម្ម|
|templates/business_training_template.csv||0|27 fields below|
|v2/analytic.csv||1515|city, a41a1, b10, age, b1, ir4, k11e, d10, l2, target|
|v2/grid.csv||163|east, north, bar, cafe, car_repair, clinic, clothes, convenience, fast_food, guest_house, hotel, pharmacy, restaurant, supermarket, cluster|
|v2/launch_proxy.csv||1515|a41a1|
|v3/osm.csv.gz||240200|osm_id, kind, name, lon, lat, tags, wkb, province, duplicate_of|
|v3/points.csv||229056|osm_id, kind, name, lon, lat, province, duplicate_of|
|v3/source/2023 Cambodia ES_BEE questionnaire.pdf||N/A|support file|
|v3/source/316103533b_Notes on Panel Datasets.pdf||N/A|support file|
|v3/source/Cambodia 2016 ES Implementation Report.pdf||N/A|support file|
|v3/source/Cambodia 2023_ES_Implementation Report.pdf||N/A|support file|
|v3/source/Cambodia _2013_2016_2023_.dta||1364|985 fields below|
|v3/source/Cambodia Implementation Report v3.pdf||N/A|support file|
|v3/source/Cambodia Implementation Report.pdf||N/A|support file|
|v3/source/Cambodia Informal Implementation Report.pdf||N/A|support file|
|v3/source/Cambodia Informal Sector Enterprise Survey_2024.pdf||N/A|support file|
|v3/source/Cambodia-2007--full-data-1.dta||502|828 fields below|
|v3/source/Cambodia-2013-full-data.dta||472|578 fields below|
|v3/source/Cambodia-2016-full-data.dta||373|353 fields below|
|v3/source/Cambodia-2023-full-data.dta||519|368 fields below|
|v3/source/Cambodia-2024-ISBS-full-data.dta||1759|192 fields below|
|v3/source/cambodia-261218.osm (1).pbf||240,200 extracted|OSM features per reports/v3/osm.json|
|v3/source/Cambodia-Informal-2013-full-data.dta||303|579 fields below|
|v3/source/Cambodia_2013_2016.dta||845|789 fields below|
|v3/source/Cambodia_2016_ES_Questionnaire_ Manufacturing.pdf||N/A|support file|
|v3/source/Cambodia_2016_ES_Questionnaire_ Services.pdf||N/A|support file|
|v3/source/Cambodia_POI.csv||18067|osm_key, name, name_km, name_en, tag, category, latitude, longitude, method, city, province, hours|
|v3/source/Cities in Cambodia2024_Informal Sector Enterprise Surveys_Implementation Report.pdf||N/A|support file|
|v3/source/companies.sqlite|companies|30874|registration_id, name_km, name_en, register, entity_type, status, registered_date, province, district, commune, employees_male, employees_female, employees_cambodian, employees_foreign, source_url, list_collected_at, detail_collected_at|
|v3/source/companies.sqlite|activities|120009|registration_id, activity_role, activity_code, activity_label, source_url|
|v3/source/companies.sqlite|planned_searches|1|query|
|v3/source/companies.sqlite|detail_errors|0|registration_id, reason, last_attempt, attempts|
|v3/source/companies.sqlite|search_runs|1|query, completed_at, pages_observed, records_seen|
|v3/source/economic-census-2022-attribute.csv||339|no, Field Attribute, English, Khmer|
|v3/source/economic_census_2022 (1).sqlite|sql_statements_log|0|id, time_start, time_end, user_agent, sql_statement, success, error_cause|
|v3/source/economic_census_2022 (1).sqlite|economic|25|342 fields below|
|v3/source/missing_activity_ids.txt||N/A|support file|
|v3/source/NewBusinessRegistrationfrom2022to2024 (1).csv||12|new_business_registration, number_of_registration, year|
|v3/source/Notes on Panel Datasets.pdf||N/A|support file|
|v3/source/Q - WB - ICS 2007 Eng (FINAL) - Oct 270001.pdf||N/A|support file|
|v3/source/Q_WB - ESR_FINAL_ToBeUsedForBriefings_PART1.pdf||N/A|support file|
|v3/source/Q_WB - ESR_FINAL_ToBeUsedForBriefings_PART2.pdf||N/A|support file|
|v3/source/Q_WB - ESR_FINAL_ToBeUsedForBriefings_PART3.pdf||N/A|support file|
|v3/source/README.txt||N/A|support file|
|v3/source/Sampling Procedure Cambodia ICA v9.pdf||N/A|support file|
|v3/source/SmartRobor_MoC_Companies.xlsx|Companies|30874|Registration ID, Company name (Khmer), Company name (English), Register, Entity type, Registry status, Registered date, Province, District, Commune, Male employees, Female employees, Cambodian employees, Foreign employees, Business objective, Business activities, Source URL, List collected at (UTC), Detail collected at (UTC)|
|v3/source/SmartRobor_MoC_Companies.xlsx|Business Activities|120009|Registration ID, Activity role, Activity code, Activity description, Source URL|
|v3/source/SmartRobor_MoC_Companies.xlsx|Collection Progress|17|Metric, Value|
|v3/source/START_HERE.txt||N/A|support file|
|v4/directory.sqlite|provinces|25|code, province, km|
|v4/directory.sqlite|businesses|49008|id, source, source_id, registration_id, legal_type, registration_status, registered_date, collected, updated, source_url, operating_status|
|v4/directory.sqlite|names|81499|id, language, name, normalized|
|v4/directory.sqlite|locations|49008|id, province, district, commune, latitude, longitude, location_precision|
|v4/directory.sqlite|activities|120009|id, role, code, description, url|
|v4/directory.sqlite|mappings|1583|code, description, category, subcategory, method, confidence, review_status|
|v4/directory.sqlite|categories|57399|id, category, subcategory|
|v4/directory.sqlite|possible_duplicates|41|id, possible_original|
|v4/directory.sqlite|matches|166|moc, osm, score, evidence, status|
|v4/directory.sqlite|reviews|0|seq, moc, osm, decision, reviewed_at|
|v4/directory.sqlite|source_evidence|18134|id, company_ref, website_host|
|v4/directory.sqlite|dataset_versions|2|source, path, license|
|v4/directory.sqlite|supplier_profiles|0|company_id, verification, verified_at|
|v4/directory.sqlite|ownership_claims|0|claim_id, company_id, private_account_ref, status|
|v4/directory.sqlite|product_categories|0|id, label|
|v4/directory.sqlite|supplier_products|0|id, company_id, location_id, category_id, label, minimum_units, wholesale_minor, currency|
|v4/directory.sqlite|quotation_requests|0|id, product_id, units, requester_ref|
|v4/directory.sqlite|quotations|0|id, request_id, total_minor, currency, valid_until|
|v4/directory.sqlite|registry_context|34743|id, province, district, commune, year, category, latitude|
|v4/directory.sqlite|name_index|81499|id, normalized|
|v4/osm.csv.gz||18402|osm_id, kind, name, lon, lat, tags, province, duplicate_of|
|v5/index-v1/qdrant/.lock||N/A|support file|
|v5/index-v1/qdrant/collection/knowledge_v1/storage.sqlite|points|211|id, point|
|v5/index-v1/qdrant/meta.json||3|collections, aliases, text_indexes|
|v5/index-v1/records.json||211|id, document_id, text, source, source_type, record_id, dataset_version, category, activity, province, district, language, publication_date, collection_date, indexed_on, status, precision, limitations|
|v5/index-v1/status.json||8|version, documents, chunks, changed, removed, checksum, embedding, dimensions|
|v5/questions.json||114|id, language, message, target, origin, province|

<details><summary>datasets/processed/affordable_businesses_simulated.csv </summary>

`category, business, equipment_cost, initial_inventory, setup_cost, monthly_rent, monthly_salary, monthly_utilities, other_monthly_cost, minimum_space, contribution_margin, data_source, currency, startup_cost, monthly_fixed_cost, working_capital, total_required, budget_difference, funding_gap, budget_score, budget_eligible, rent_eligible, space_eligible, eligible, break_even_monthly, break_even_daily`

</details>

<details><summary>datasets/processed/business_financial_analysis_simulated.csv </summary>

`category, business, equipment_cost, initial_inventory, setup_cost, monthly_rent, monthly_salary, monthly_utilities, other_monthly_cost, minimum_space, contribution_margin, data_source, currency, startup_cost, monthly_fixed_cost, working_capital, total_required, budget_difference, funding_gap, budget_score, budget_eligible, rent_eligible, space_eligible, eligible, break_even_monthly, break_even_daily, competitors, density_per_km2, nearest_distance_m, competition_score, competition_level`

</details>

<details><summary>datasets/processed/business_market_analysis_simulated.csv </summary>

`category, business, equipment_cost, initial_inventory, setup_cost, monthly_rent, monthly_salary, monthly_utilities, other_monthly_cost, minimum_space, contribution_margin, data_source, currency, startup_cost, monthly_fixed_cost, working_capital, total_required, budget_difference, funding_gap, budget_score, budget_eligible, rent_eligible, space_eligible, eligible, break_even_monthly, break_even_daily, competitors, density_per_km2, nearest_distance_m, competition_score, competition_level, province, economic_activity_score, activity_level, census_year`

</details>

<details><summary>datasets/processed/financial_dataset_simulated.csv </summary>

`category, business, equipment_cost, initial_inventory, setup_cost, monthly_rent, monthly_salary, monthly_utilities, other_monthly_cost, minimum_space, contribution_margin, data_source, currency, startup_cost, monthly_fixed_cost, working_capital, total_required, budget_difference, funding_gap, budget_score, budget_eligible, rent_eligible, space_eligible, eligible, break_even_monthly, break_even_daily`

</details>

<details><summary>datasets/processed/recommendations_simulated.csv </summary>

`category, business, equipment_cost, initial_inventory, setup_cost, monthly_rent, monthly_salary, monthly_utilities, other_monthly_cost, minimum_space, contribution_margin, data_source, currency, startup_cost, monthly_fixed_cost, working_capital, total_required, budget_difference, funding_gap, budget_score, budget_eligible, rent_eligible, space_eligible, eligible, break_even_monthly, break_even_daily, competitors, density_per_km2, nearest_distance_m, competition_score, competition_level, province, economic_activity_score, activity_level, census_year, budget_headroom_score, competition_opportunity, nearby_poi_count, preference_score, recommendation_score, explanation, rank`

</details>

<details><summary>datasets/processed/v6_5/business_financial_observations.csv </summary>

`source_id, original_record_id, dataset_version, collection_date, observation_date, city, province, geographic_precision, business_type, multiple_activity_answers, evidence_status, validation_status, currency, unit, monthly_revenue, monthly_salary, monthly_electricity, raw_material, inventory_purchases, number_of_employees, start_year, profit_status, reported_net_amount, scale_review, district, business_size, business_age_months, startup_capital, equipment_cost, initial_inventory, setup_cost, monthly_rent, monthly_utilities, monthly_transport, monthly_marketing, monthly_other_expenses, cost_of_goods_sold, monthly_operating_profit, operating_days, average_daily_customers, average_transaction_value, data_source, verification_status`

</details>

<details><summary>datasets/raw/Cambodia-2024-ISBS-full-data.dta </summary>

`idstd, id, id_square, id_cluster, status, city, a14d, a14m, a14y, a14h, a14min, a1, a1a, c1a, a41a1, a4m, a4r, a4s, a4x, sc0, sc2, sc3a, lf_select, lf_resp, b0, b1, b2, b2a, b3, b4, b6a, b6b, b6c, b6d, b8, b8a, b9, b10, b11, b12, b14, b15, b16, b17, b18, b19, b20, b21, CMBb1, b22, b23, b24, ir4, k3, c1a1, c1a2, c1a3, c1a4, c1a5, c3, c4, c5, c31, c31a, c31b, c32, c38, c39, c42a, c42c, d4, d6, d7, d8, d9, d10, d11, CMBd1, d13, CMBd2, ir1a, ir1b, ir1c, ir1d, ir1e, ir2, ir3, ir6, ir7, ir8, ir9, ir10, k4a, k4b, k4c, k4d, k4e, k4f, k3b, k3c, k5, k6, k8a, k8b, k8c, k8d, k8e, k10, k11, k11a, k11b, k11c, k11d, k11e, k11f, k12, k13, k16, k17, k18, l1a, l1b, l2, l6, l3, l4, l5, l7a, l7b, l7c, l7d, CMBl1a, CMBl1b, CMBl1c, CMBl2, CMBl3, CMBl4, CMBl5, CMBl6a, CMBl6b, CMBl6c, CMBl6d, r13, r2a, r2f, r2e, r2b, r2c, r2d, r2g, r3, r3_cost_pos, r3_lack_info_pos, r3_nobenefit_pos, r3_tax_pos, r3_inspection_pos, r3_informal_payment_pos, r3_competition_pos, r6a, r6b, r6c, r6d, r10, r5, n2a, n2c, CMBn2a, CMBn2b, n3, n3b, n4, n7, n7a, a15a1a, a15a1ax, a15a2a, a15a4a, a12, a2, a13, a15bx, a15y, a15d, a15m, a15h, a15min, wweak, wmedian, wstrict, stratificationregioncode, stratificationprobabilitycode, strata`

</details>

<details><summary>datasets/raw/economic_census_2022.sqlite economic</summary>

`ogc_fid, pro_code, province, province_k, bos_est, male_est, fema_est, p_bos, p_male, p_female, t_cam_no, cam, foreign, p_t_cam_no, p_cam, p_foreign, t_na_own, cam_na, chinese, south_kore, vietnam, other_asi, north_amer, other, p_t_na_own, p_cam_na, p_chinese, p_south_ko, p_vietnam, p_other_as, p_north_am, p_other, t_reg_n, reg, not_reg, p_reg_n, p_reg, p_not_reg, t_reg_n_1, reg_1, not_reg_1, p_t_reg_n, p_reg_1, p_not_reg_1, t_own, s_p_not_re, s_p_reg, ge_part, li_part, si_pri_com, pri_com, pub_com, in_ven, pub_en, state_en, state_ven, sub_com, bra_com, rep_off, coo_tive, non_org, oth, p_t_own, p_sp_n_reg, p_sp_w_reg, p_ge_part, p_li_part, p_sing_com, p_pri_com, p_pub_com, p_in_ven, p_pub_en, p_sta_en, p_sta_ven, p_sub_com, p_bra_com, p_rep_off, p_coo_tive, p_non_org, p_other_1, t_he_br, sin_un, head_off, br_ch, p_t_cam, p_si_un, p_head_un, p_br_ch, t_ten_bu, own, ren, oth_1, p_t_ten_bu, p_own, p_ren, p_oth, t_ty_bu, st_bu, ho_me, a_ment, tra_ma, mo_mall, ex_buil, oth_2, p_t_ty_bu, p_st_bu, p_ho_me, p_a_ment, p_tra_ma, p_mo_mall, p_ex_buil, p_other_2, t_ar_bu, ar_<0.5, ar_0.5_1, ar_1_3, ar_3_5, ar_5_10, ar_10_20, ar_20_50, ar_50_100, ar_>100, p_t_ar_bu, p_ar_<0.5, p_ar_0.5_1, p_ar_1_3, p_ar_3_5, p_ar_5_10, p_ar_10_20, p_ar_20_50, p_ar_50_100, p_ar_>100, t_y_bu, y_2022, y_2021, y_2020, y_15_19, y_10_14, y_00_09, y_99_be_1, p_t_y_bu, p_y_2022, p_y_2021, p_y_2020, p_y_15_19, p_y_10_14, p_y_00_09, p_y_99_be_1, bos_eng, male_eng, fema_eng, p_bos_eng, p_male_eng, p_fema_eng, bos_rep, male_rep, fema_rep, p_bos_rep, p_male_rep, p_fema_rep, t_cam_eng, cam_eng, for_eng, p_t_ca_eng, p_cam_eng, p_for_eng, t_own_eng, cam_eng_1, chi_eng, south_eng, viet_eng, oth_a_eng, north_eng, oth_eng, p_t_own_eng, p_cam_own_eng, p_chi_own_eng, p_south_own_eng, p_viet_own_eng, p_oth_asia_own_eng, p_north_own_eng, p_oth_own_eng, t_reg_n_2, reg_eng, n_reg_eng, p_t_reg_n_1, p_reg_eng, p_n_re_eng, person_total, s_p_not_reg, s_p_with_reg, gen_par, lim_par, s_me_pri, pr_li_com, pu_li_com, i_jo_ven, pu_ent, st_ent, s_jo_ven, s_fo_com, b_fo_com, r_at_off, c_at_own, n_g_o, by_other, p_person_total, p_s_p_not_reg, p_s_p_with_reg, p_gen_par, p_lim_par, p_s_me_pri, p_pr_li_com, p_pu_li_com, p_i_jo_ven, p_pu_ent, p_st_ent, p_s_jo_ven, p_s_fo_com, p_b_fo_com, p_r_at_off, p_c_at_own, p_n_g_o, p_by_other, h_of_br, sin_uni, h_office, branch, p_h_of_br, p_sin_uni, p_h_office, p_branch, t_bu_pl, owned, rented, other_1, p_t_bu_pl, p_owned, p_rented, p_other_3, t_bu_pla, st_bus, ho_bus, apart, tra_mar, m_sh_mal, e_bl_bui, other_2, p_t_bu_pla, p_st_bus, p_ho_bus, p_apart, p_tra_mar, p_m_sh_mal, p_e_bl_bui, p_other_4, t_ar_b, a<5m2, 5_10m2, 10_30m2, 30_50m2, 50_100m2, 100_200m2, 200_500m2, 500_1000m2, >1000m2, p_ar_b, p_<5m2, p_5_10m2, p_10_30m2, p_30_50m2, p_50_100m2, 100_200m2_1, p_200_500m2, p_500_1000m2, p_>1000m2, y_bu_sta, in_22, in_21, in_20, in15_19, in10_14, in_0_9, in_99, p_y_bu_sta, p_in_22, p_in_21, p_in_20, pin15_19, p_in10_14, p_in_0_9, p_in_99, a_sa_b, a_sa_m, a_sa_f, p_a_sa_b, p_a_sa_m, p_a_sa_f, a_e_b, a_e_m, a_e_f, p_a_e_b, p_a_e_m, p_a_e_f, a_p_b, a_p_m, a_p_f, p_a_p_b, p_a_p_m, p_a_p_f, e_e_co, no_eff, ge_bet, de_rev, de_mar, in_ex, in_pri, l_raw, l_sta, l_wor, d_a_cr, h_in, pro_su, red_nu, other_3, p_e_e_co, p_no_eff, p_ge_bet, p_de_rev, p_de_mar, p_in_ex, p_in_pri, p_l_raw, p_l_sta, p_di_wor, p_d_a_cr, p_h_in, p_pro_su, p_red_nu, p_other_5, reference, GEOMETRY`

</details>

<details><summary>datasets/templates/business_financial_survey.xlsx Survey</summary>

`business_id, consent, category, subcategory, province, district, commune, opening_date, observation_start, observation_end, collection_date, closed, source, currency, startup_capital, equipment_cost, initial_inventory, monthly_rent, employee_expenses, utility_expenses, monthly_sales, monthly_operating_expenses, monthly_profit, daily_customers, average_transaction, owner_experience_years, digital_payments`

</details>

<details><summary>datasets/templates/business_survey_v6_5.xlsx Responses</summary>

`category, province, district, commune, operating_months, size, employees, status, observation_month, currency, initial_investment, equipment, inventory, setup, deposit, working_capital, rent, salaries, electricity, water, internet, transport, marketing, materials, other, monthly_sales, daily_customers, selling_price, days, cogs, seasonality, reported_profit, profitability, expansion, closure_date, closure_reason, challenges, consent`

</details>

<details><summary>datasets/templates/business_training_template.csv </summary>

`business_id, consent, category, subcategory, province, district, commune, opening_date, observation_start, observation_end, collection_date, closed, source, currency, startup_capital, equipment_cost, initial_inventory, monthly_rent, employee_expenses, utility_expenses, monthly_sales, monthly_operating_expenses, monthly_profit, daily_customers, average_transaction, owner_experience_years, digital_payments`

</details>

<details><summary>datasets/v3/source/Cambodia _2013_2016_2023_.dta </summary>

`idstd, panelid, year, panel, eligibility2023, eligibility2016, a4a, a6a, _2023_a2, _2023_a1c, _2023_competition_select, _2023_tax_select, _2023_vat_applicable, _2023_a4b_v4, _2016_2023_a0, _2023_a3a, _2023_a6c, a7, _2023_panel, _2016_2023_a1a, _2016_2023_a14d, _2016_2023_a14m, _2016_2023_a14y, _2016_2023_a14h, _2016_2023_a14min, _2023_ic1, _2023_a20y, _2023_a20m, _2023_a20d, a1, _2016_2023_a12, a7a, _2023_a7b, a11, _2023_a7c, a9, b1, _2016_2023_b1x, _2023_b3a, b2a, b2b, b2c, b2d, _2016_2023_b4, _2016_2023_b4a, b5, b6, b6b, _2016_2023_b7, _2016_2023_b7a, b8, _2016_2023_b8x, c3, c4, c5, _2023_c31, _2023_c32, c6, c7, c8a, _2016_2023_c8b, c9a, _2016_2023_c9b, c10, c11, c12, c13, c14, _2023_c33, _2023_c34, _2023_c34b, _2023_c34bx, _2023_c152, _2023_c162, _2023_c172, _2023_c35a, _2023_c35b, c22b, _2023_c36, _2023_c37, _2023_c38, _2023_c39, _2023_c40a, _2023_c40b, _2023_c41a, _2023_c41b, _2023_c42, c30a, _2023_d1a1a, _2023_d1a6a, _2023_d1a6b, _2023_d1a6c, _2023_d1a6cx, _2016_2023_d1a3, _2016_2023_d2, _2016_2023_d2x, _2023_d2a1, _2023_d2a1x, _2016_2023_n3, _2016_2023_n3x, d3a, d3b, d3c, _2023_d31x, _2023_d32, _2023_d4a, _2023_d4b, _2023_d33a, _2023_d33b, _2023_d34, _2023_d35, _2023_d36a, _2023_d36b, _2023_d37, d8, d12a, _2016_2023_d12b, _2016_2023_d13, _2023_d38x, _2023_d39, _2023_d14a, _2023_d14b, _2023_d40a, _2023_d40b, _2023_d41, d30a, d30b, _2023_o1, _2023_o2, _2023_o3a, _2023_o3b, _2023_r1, _2023_r2, _2023_r3, _2023_r4, _2023_r5, _2023_r6, _2023_r7, _2023_r8, _2023_r9, _2023_r10, _2023_r11, _2016_2023_e1, _2016_2023_e2b, _2023_e31a, _2023_e31b, e6, _2016_2023_e11, _2023_e32, _2023_e33, _2023_e34, _2023_e35, e30, h1, h2, _2023_h3x, _2023_h4x, h5, _2023_h6x, _2023_h7x, _2016_2023_h8, _2023_h9, f1, g2, g3, g4, _2023_g31, _2023_g32, _2023_g33, _2016_2023_g5a, _2016_2023_g5b, _2016_2023_g5bx, g30a, _2023_ge3, _2023_ge3a, _2023_ge7, _2023_ge8d, k3a, k3bc, k3e, k3f, k3hd, k4, n5a, n5b, k5a, _2016_2023_k5a1, k5i, _2016_2023_k5i1, k5bc, _2016_2023_k5bc1, k5e, _2016_2023_k5e1, k5f, _2016_2023_k5f1, k5hdj, _2016_2023_k5hdj1, _2023_k4b, _2023_n5c, _2023_n5d, k6, k7, _2023_k82, k9, k10, k11, k13, k14a, k14b, k14c, k14d, k14e, k15a, k15b, k15c, k15d, _2023_k162, k17, _2023_k20a1, _2023_k31, _2023_k32, k21, _2023_k33, _2023_k34, _2023_k35, _2023_k36, _2023_k37, _2023_k38, _2023_k39, _2023_k40, k30, _2023_j31, j2, j3, j4, j5, _2023_j32, _2023_j33, _2023_j34, _2023_j35a, _2023_j35b, _2023_j36, _2023_j37, _2023_j38, _2023_j39, _2023_j40, _2016_2023_j6a, _2023_j41, _2023_j42, _2023_j43, j7a, _2016_2023_j7b, _2016_2023_j10, j11, j12, _2016_2023_j13, _2016_2023_j14, _2016_2023_j15, j30a, j30b, j30c, j30e, j30f, h30, i30, _2023_j30_taxrate_pos, _2023_j30_taxadmin_pos, _2023_j30_permit_pos, _2023_j30_instability_pos, _2023_j30_corruption_pos, _2023_j30_courts_pos, _2023_j30_crime_pos, l1, l2, _2016_2023_l3a, _2016_2023_l3b, _2023_l4a1, _2023_l4a2, l4b, _2016_2023_l5a, _2016_2023_l5b, l5, _2016_2023_l9b, _2023_l9b1, l10, l11a, _2023_l11a1, l11b, _2023_l11b1, _2023_l12a, _2023_l12a1, _2023_l31, _2023_l32, _2023_l33, _2023_l34, _2023_l35, _2023_l36, _2023_l1a, l6, l6a, l8, _2023_l37, _2023_l38, _2023_l39, _2023_l40, _2023_CMBl1a, _2023_CMBl1b, _2023_CMBl1c, _2023_CMBl1d, _2023_CMBl1e, _2023_CMBl1f, _2023_CMBl2, _2023_CMBl3, _2023_CMBl4a, _2023_CMBl4b, _2023_CMBl4c, _2023_CMBl4d, _2023_l41, l30a, l30b, m1a, _2023_m1a_finance_pos, _2023_m1a_land_pos, _2023_m1a_permit_pos, _2023_m1a_corruption_pos, _2023_m1a_courts_pos, _2023_m1a_crime_pos, _2023_m1a_trade_pos, _2023_m1a_electricity_pos, _2023_m1a_workforce_pos, _2023_m1a_labor_pos, _2023_m1a_instability_pos, _2023_m1a_informal_pos, _2023_m1a_taxadmin_pos, _2023_m1a_taxrate_pos, _2023_m1a_transport_pos, n2a, _2023_n2a2, n2b, _2023_n2k, _2023_n2l, _2016_2023_n2e, _2016_2023_n2i, _2023_n2a1, _2023_n2e1, n7a, _2023_n11, _2023_n12, _2016_2023_a15d, _2016_2023_a15m, _2016_2023_a15y, _2016_2023_a15h, _2016_2023_a15min, _2016_2023_a16, _2016_2023_a17, _2016_2023_a18, _2016_2023_a19h, _2016_2023_a19m, _2016_2023_a13, _2016_2023_a3b, _2016_2023_a3c, _2016_2023_a3, _2023_d1a2_v4, stratificationregioncode, stratificationsizecode, stratificationsectorcode, _2023_stratificationpanelcode, wstrict, wmedian, wweak, _2023_strata, a6b, _2016_preference, _2016_rotation, _2016_a3a2, _2016_a3x, a4b, a5, _2016_a8a, a10, _2016_a11a, _2016_eaa3a3w, _2016_eaa3a3x, _2016_eaa3a3y, _2016_eaa3a3z, b3, _2016_b6a, c15, c16, c17, c22a, c30b, _2016_d1a1x, _2016_d1a2, d4, _2016_ead4a, _2016_d6, _2016_d7, _2016_d10, _2016_d11, d14, d16, _2016_d17, _2016_eah2x, _2016_eah2a, _2016_eah4a, _2016_eah4b, _2016_eah4c, _2016_eah10, _2016_eah11a, _2016_eah11b, h3, _2016_h4a, _2016_h4b, _2016_eah12a, _2016_eah12b, _2016_eah13, _2016_eah14a, _2016_eah14b, _2016_eah14c, h6, h7, _2016_eah15, _2016_eah16, f2, _2016_g6a, _2016_g6b, _2016_g6c, g1a, g1b, g1c, _2016_i1, _2016_i2a, _2016_i2b, _2016_i3, _2016_i4a, i4b, k1c, k2c, k8, k16, _2016_k20a1, _2016_h7a, j6, l4a, _2016_eal4c, _2016_eal4d, eal5a, eal5b, _2016_eal5c, _2016_eal5d, _2016_eal5s, _2016_eal5a1, _2016_eal5a2, _2016_eal5b1, _2016_eal5b2, _2016_l9a, _2016_l9a2, _2016_eal10a, _2016_eal10b, _2016_eal11a, _2016_eal11b, _2016_eal11c, _2016_eal11d, _2016_eal12, _2016_eal13, _2016_eal14, _2016_eal15a, _2016_eal16a, _2016_eal17a, _2016_myal17, _2016_myal18a, _2016_myal18b, _2016_myal18c, _2016_myal18d, _2016_myal18e, _2016_myal18x, _2016_myal24, _2016_myal25a, _2016_myal25b, _2016_myal25c, _2016_myal25d, _2016_myal25e, _2016_myal25x, _2016_eal15b, _2016_eal16b, _2016_eal17b, _2016_myal32a, _2016_myal32b, _2016_myal32c, _2016_myal32d, _2016_myal32e, _2016_myal32x, _2016_eal15c, _2016_eal16c, _2016_eal17c, _2016_myal39a, _2016_myal39b, _2016_myal39c, _2016_myal39d, _2016_myal39e, _2016_myal39x, _2016_eal15d, _2016_eal16d, _2016_eal17d, _2016_myal46a, _2016_myal46b, _2016_myal46c, _2016_myal46d, _2016_myal46e, _2016_myal46x, _2016_eal18a, _2016_eal18b, _2016_eal18c, _2016_eal18d, _2016_eal18e, _2016_eal18f, _2016_eal18g, _2016_eal19, _2016_eal20, _2016_myal52a1, _2016_myal52a2, _2016_myal52b, _2016_myal52c, _2016_myal52d, n2f, _2016_n2p, _2016_n6a, _2016_n6b, n7b, _2016_a15a1ax, _2016_a15a2a, _2016_a15a3, _2016_a15a1bx, _2016_a15a2b, _2016_a15b3, _2016_a15a1cx, _2016_a15a2c, _2016_a15c3, _2016_a17x, _2016_stratificationsizecode, _2016_strata, _2013_panel, _2013_a2, _2013_a3a, _2013_formal, _2013_strata, _2013_date, _2013_q3a_7, _2013_q3a_8, _2013_q3a_9, _2013_q3a_10, _2013_q3a_11, _2013_q3a_12, _2013_q3a_13, _2013_q3a_14a, _2013_q3a_14, _2013_q3b_16, _2013_q3b_17, _2013_q3b_18, _2013_q3b_19, _2013_q3b_20, _2013_q3b_21, _2013_q3b_22, _2013_q6_28, _2013_q8a_30, _2013_q8a_31, _2013_q10_5, _2013_q11b_8, _2013_q11b_9, _2013_q11c_10, _2013_a8a, _2013_h4, _2013_q25_15, _2013_q26_16, _2013_q27_5, _2013_q27_6, _2013_q27_7, _2013_q27_8, _2013_q27_9a, _2013_q27_9, _2013_q28_10, _2013_q28_11, _2013_q28_12, _2013_q28_13, _2013_q28_14, _2013_q28_15, _2013_q28_16, _2013_q29_17, _2013_q34a_9, _2013_q34b_10, _2013_q38_16, _2013_q39_17, _2013_q41a_5, _2013_q41b_6, _2013_q42b_8, _2013_q42c_9, _2013_q43a_5, _2013_h7a, _2013_q44_7, _2013_q44_8, _2013_q44_9, _2013_q45a_10, _2013_q46_5, _2013_q47_6, _2013_q48_7, _2013_q49_8, _2013_q49_11, _2013_q49_13, _2013_q49_14, _2013_q49_16, _2013_q49_17, _2013_q49_18, _2013_q50_19, _2013_q51_7a, _2013_q62_12, _2013_q63_13, _2013_q64_14, _2013_q64_15, _2013_q64_16, _2013_q64_17, _2013_q64_18, _2013_q64_19, _2013_q64_20, _2013_q64_21, _2013_q64_22, _2013_q64_23, _2013_q64_24, _2013_q64_25, _2013_q64_26, _2013_q64_27, _2013_q64_28, _2013_q64_29, _2013_q64_30, _2013_q64_31, _2013_q64_32, _2013_q64_33, _2013_q65_34, _2013_q65_35, _2013_q65_36, _2013_q65_37, _2013_q65_38, _2013_q65_39, _2013_q65_40, _2013_q65_41, _2013_q66_42, _2013_q68_44, _2013_q73_49, _2013_q74_50, _2013_q74_51, _2013_q74_52, _2013_q74_53, _2013_q74_54, _2013_q74_55, _2013_q74_56, _2013_q74_57, _2013_q74_58, _2013_q74_59, _2013_q74_60, _2013_q78_10, _2013_q78_11, _2013_q78_12, _2013_q78_13, _2013_q78_14, _2013_q78_15, _2013_q78_16, _2013_q78_17, _2013_q80_19, _2013_q80_20, _2013_q80_21, _2013_q80_22, _2013_q80_23a, _2013_q80_23, _2013_q81_24, _2013_q81_25, _2013_q81_26, _2013_q81_27, _2013_q81_28, _2013_q81_29, _2013_q81_30a, _2013_q81_30, _2013_q82_31, _2013_q83_33, _2013_q83_34, _2013_q83_35, _2013_q83_36, _2013_q84_41, _2013_q85a_43, _2013_q85b_45, _2013_q86a_47, _2013_q82_32, _2013_q83_37, _2013_q83_38, _2013_q83_39, _2013_q83_40, _2013_q84_42, _2013_q85a_44, _2013_q85b_46, _2013_q86a_48, _2013_q86b_49, _2013_q86b_50, _2013_q86b_51, _2013_q86b_52, _2013_q86b_53, _2013_q86b_54, _2013_q86b_55, _2013_q86b_56, _2013_q86b_57, _2013_q86b_58, _2013_q86b_59, _2013_q86b_60, _2013_q87_61, _2013_q87_62, _2013_q88_64, _2013_q88_65, _2013_q89_66, _2013_q89_67, _2013_q89_68, _2013_q89_69, _2013_q89_70, _2013_q89_71, _2013_q91_73, _2013_q92_74, _2013_q94_76, _2013_q94_77, _2013_q95_78, _2013_q95_79, _2013_q96_80, _2013_q96_81, _2013_q97_82, _2013_q97_83, _2013_q99_85, _2013_q100_86, _2013_q102_5, _2013_q102_6, _2013_q102_7, _2013_q102_8, _2013_q102_9, _2013_q103_10, _2013_q104_11, _2013_q105_12, _2013_q106_13, _2013_q106_14, _2013_q106_15, _2013_q106_16, _2013_q106_17, _2013_q107_5, _2013_q107_6, _2013_q107_7, _2013_q107_8, _2013_q107_9, _2013_q107_10, _2013_q107_11, _2013_q107_12, _2013_q107_13, _2013_q107_14, _2013_q107_15, _2013_q107_16a, _2013_q107_16, _2013_q108a_17, _2013_q108a_18, _2013_q108a_19, _2013_q108a_20, _2013_q108a_21, _2013_q108a_22, _2013_q108a_23, _2013_q108a_24, _2013_q108a_25, _2013_q108a_26, _2013_q108a_27, _2013_q108a28a, _2013_q108a_28, _2013_q108b_29, _2013_q108b_30, _2013_q108b_31, _2013_q108b_32, _2013_q108b_33, _2013_q108b_34, _2013_q108b_35, _2013_q108b_36, _2013_q108b_37, _2013_q108b_38, _2013_q108b_39, _2013_q108b40a, _2013_q108b_40, _2013_q109_42, _2013_q109_47, _2013_q109_52, _2013_q109_53, _2013_q109_55, _2013_q109_58, _2013_q109_59, _2013_q110_61, _2013_q110_62, _2013_q111_63, _2013_q112_64, _2013_q113_5, _2013_q113a_6, _2013_q113b_7, _2013_q113c_8, _2013_q113d_9, _2013_q113e_10, _2013_q113f_11, _2013_q113_12, _2013_q113a_13, _2013_q113b_14, _2013_q113c_15, _2013_q113d_16, _2013_q113e_17, _2013_q113f_18, _2013_q113_19, _2013_q113a_20, _2013_q113b_21, _2013_q113c_22, _2013_q113d_23, _2013_q113e_24, _2013_q113f_25, _2013_q113_26, _2013_q113a_27, _2013_q113b_28, _2013_q113c_29, _2013_q113d_30, _2013_q113e_31, _2013_q113f_32, _2013_q113_33, _2013_q113a_34, _2013_q113b_35, _2013_q113c_36, _2013_q113d_37, _2013_q113e_38, _2013_q113f_39, _2013_q113_40, _2013_q113a_41, _2013_q113b_42, _2013_q113c_43, _2013_q113d_44, _2013_q113e_45, _2013_q113f_46, _2013_q113_47, _2013_q113a_48, _2013_q113b_49, _2013_q113c_50, _2013_q113d_51, _2013_q113e_52, _2013_q113f_53, _2013_k20a1, _2013_q131_5, _2013_q132_6, _2013_q133a_7, _2013_q133a_8, _2013_q133b_9, _2013_q134a_10, _2013_q134b_11, _2013_q135_12, _2013_q135_13, _2013_q135_14, _2013_q135_15, _2013_q135_16, _2013_q135_17, _2013_q135_18, _2013_q135_19, _2013_q135_20, _2013_q135_21, _2013_q135_22, _2013_q135_23, _2013_q135_24, _2013_q135_25, _2013_q135_26, _2013_q135_27, _2013_q135_28, _2013_q135_29, _2013_q135_30, _2013_q135_31, _2013_q135_32, _2013_q135_33, _2013_q135_34, _2013_q135_35, _2013_q135_36, _2013_q135_37, _2013_q135a_38, _2013_q135b_39, _2013_q135c_40, _2013_q135g_44, _2013_q135h_45, _2013_q135_46, _2013_q138a_49, _2013_q138a_50, _2013_q138a_51, _2013_q138a_52, _2013_q138a_53, _2013_q138b_54, _2013_q138b_55, _2013_q138b_56, _2013_q138b_57, _2013_q138b_58, _2013_q138c_59, _2013_q138c_60, _2013_q138c_61, _2013_q138c_62, _2013_q138c_63, _2013_q138d_64, _2013_q138d_65, _2013_q138d_66, _2013_q138d_67, _2013_q138d_68, _2013_q140a_76, _2013_q140a_77, _2013_q140a_78, _2013_q140a_79, _2013_q140a_80, _2013_q140b_81, _2013_q140b_82, _2013_q140b_83, _2013_q140b_84, _2013_q140b_85, _2013_q140c_86, _2013_q140c_87, _2013_q140c_88, _2013_q140c_89, _2013_q140c_90, _2013_q140d_91, _2013_q140d_92, _2013_q140d_93, _2013_q140d_94, _2013_q140d_95, _2013_q142_98, _2013_q143_99, _2013_q145a_6, _2013_q145a_7, _2013_q145a_10, _2013_q145b_12, _2013_q145b_13, _2013_q145b_16, _2013_q149_24, _2013_q150_25, _2013_q151_26, _2013_q152_27, _2013_q152_28, _2013_q152_29, _2013_q153a_30, _2013_q153a_31, _2013_q153a_32, _2013_q153a_33, _2013_q153a_34, _2013_q153a_35, _2013_q153a_36, _2013_q153a37a, _2013_q153a_37, _2013_q153a_38, _2013_q154_39, _2013_q155_40, _2013_s2_6, _2013_s3a_7, _2013_s3b_8, _2013_s3c_9, _2013_s4a_10, _2013_s4b_11, _2013_s4c_12, _2013_s4d_13a, _2013_s4d_13, _2013_s4d_14a, _2013_s4d_14, _2013_s4a_15a, _2013_s4d_15, _2013_s4b_16, _2013_s4c_17, _2013_s4d_18, _2013_s4d_19, _2013_s4d_20, _2013_s4d_21, _2013_s5_5, _2013_s5_6, _2013_s5_7, _2013_s6_5, _2013_s7_6, _2013_s8_7, _2013_s9_8, _2016_stratificationsectorcode, _2016_a2, _2016_a3a, _2016_stratificationregioncode, statuscode2023, id2013, id2016, id2023`

</details>

<details><summary>datasets/v3/source/Cambodia-2007--full-data-1.dta </summary>

`idstd, id_1, id_2, id_3, id_4, id_5, id_6, p_s, number_7, not_res9, date, hours, minute, when, s1a_12, s1b_13, s2_14, s2_14a, s3_15, sec_1, sec_2, s4_16, s5_17, s6_18, s7_19, s8_20, q1_10, q2_11, q3_12, q4_13, q5_14, q6_15, q6_16, q6_17, q6_18, q7_19, q7_20, q8a_21, q8b_22, q9_23, q10a_24, q10b_25, q11_26, q11_27, q12a_28, q12b_29, q13_skip, q13_5, q14_6, q14_7, q15_8, q16_9, q16_10, q17_11, q17_12, q17_13, q17_spe, q18_14, q19_5, q19_6, q19_7, q19_8, q19_othe, q19_9, q20a_10, q20a_11, q20a_12, q20a_13, q20a_oth, q20a_14, q20b_15, q20b_16, q20b_17, q20b_18, q20b_oth, q20b_19, q21_20, q21_21, q21_22, q21_23, q21_24, q21_25, q21_26, q22_27, q23_28, q24a_5, q24a_6, q24a_7, q24b_8, q24b_9, q24b_10, q24c_11, q24c_12, q24c_13, q24_14, q24_15, q24_16, q25a_17, q25a_now, q25a_18, q25a_204, q25b_19, q25c_20, q25d_21, q26a_22, q26a_23, q26a_24, q26b_25, q26b_cw, q26b_26, q26b_cpw, q26c_27, q26c_28, q27_29, q28_30, q29a_31, q29b_32, q30a_33, q30b_34, q30b_35, q30b_36, q30b_37, q30b_38, q30b_39, q31_40, q31_41, q31_42, q32a_43, q32b_44, q32b_45, q32b_46, q32b_47, q32b_48, q32b_49, q32b_50, q32b_51, q32b_52, q33a_69, q33a_70, q33a_71, q33a_72, q33a_73, q33a_74, q33a_75, q33a_76, q33a_77, q33a_78, q33a_79, q33a_80, q33a_81, q33a_82, q33a_83, q33a_84, q34a_5, q34a_6, q34b_7, q35a_8, q35b_9, q35c_10, q36_11, q37a_5, q37b_6, q38_7, q38_8, q38_9, q38_10, q39a_11, q39a_12, q39a_13, q39a_14, q39a_ski, q39b_15, q39b_16, q39b_17, q39b_18, q39_19, q39_20, q39_21, q39_22, q40_23, q40_24, q40_25, q40_26, q40_27, q40_28, q40_29, q40_30, q40_31, q40_32, q40_33, q40_34, q41a_35, q41b_36, q41c_37, q41d_38, q41e_39, q42_40, q43_5, q43_6, q44_7, q45a_8, q45b_9, q46_10, q46_11, q46_12, q46_13, q46_14, q46_15, q46_16, q46_17, q46_18, q46_19, q46_20, q47_21, q47_22, q47_23, q47_24, q48_25, q49a_26, q49b_27, q50_28, q50_29, q50_30, q50_31, q50_32, q50_33, q50_34, q50_35, q50_36, q51_37, q52_38, q52_39, q52_40, q52_41, q52_42, q52_43, q52_44, q52_45, q52_46, q52_47, q52_48, q52_49, q53_50, q53a_51, q53a_52, q53b_53, q53b_54, q53b_55, q53c_56, q53c_57, q53c_58, q53d_59, q53d_60, q53d_61, q53e_62, q53e_63, q53e_64, q53f_65, q53f_66, q53f_67, q54_68, q54_69, q55_70, q56_71, q57_72, q57_73, q57_74, q57_75, q57_76, q57_77, q57_78, q57_79, q57_80, q57_81, q57_82, q57_83, q57_84, q57_85, q57_86, q57_87, q57_88, q57_89, q57_90, q57_91, q58_92, q58_93, q58_94, q58_95, q58_96, q58_97, q58_98, q58_99, q59_100, q60_101, q60_102, q61_103, q62a_104, q62b_105, q62b_106, q62b_107, q62b_108, q62b_109, q62b_110, q62b_111, q62b_112, q62b_113, q62b_114, q62b_115, q62b_116, q62b_117, q62b_118, q62b_119, q62b_120, q62b_121, q62b_122, q62b_123, q62b_124, q63a_125, q63a_126, q63a_127, q63a_128, q63a_129, q63b_130, q63b_131, q63b_132, q63b_133, q63b_134, q63c_135, q63c_136, q63c_137, q63c_138, q63c_139, q64a_140, q64b_141, q65a_142, q65a_143, q65a_144, q65a_145, q65a_oth, q65a_146, q65b_147, q65b_148, q65b_149, q65b_150, q65b_151, q65b_152, q65b_153, q65b_154, q65b_155, q65b_156, q66_157, q67_158, q68_159, q68_160, q68_161, q68_162, q68_163, q68_164, q68_165, q68_166, q68_167, q68_168, q68_169, q69_170, q69_171, q69_172, q69_173, q69_174, q69_175, q69_176, q70_5, q71_6, q72a_7, q72a_8, q72a_9, q72a_ski, q72b_10, q72b_11, q72b_12, q72b_ote, q72b_13, q73a_14, q73b_15, q74_16, q74_17, q74_18, q74_19, q74_20, q74_21, q74_22, q74_23, q74_24, q74_25, q74_26, q74_27, q74_28, q74_29, q74_30, q74_31, q74_32, q74_33, q74_34, q74_35, q74_36, q74_37, q75_38, q76_5, q76_6, q77_7, q78_39, q79_40, q79_41, q79_42, q79_43, q79_44, q79_45, q79_46, q79_47, q80_48, q80_49, q81a_50, q81a_51, q81a_52, q81a_53, q81a_54, q81a_55, q81a_56, q81b_57, q81b_58, q81c_59, q81c_60, q81c_61, q81c_62, q81c_63, q81c_64, q81c_65, q81c_66, q82a_67, q82b_68, q83a_69, q83a_70, q83b_71, q83b_72, q83b_73, q83b_74, q83b_75, q83b_76, q83b_76a, q83b_76b, q84_77, q85_78, q86_79, q86_80, q86_81, q87_82, q87_83, q87_84, q87_85, q87_86, q87_87, q88_88, q89_89, q90_90, q91_skip, q91a_91, q91b_92, q92a_93, q92a_94, q92a_95, q92a_96, q92a_97, q92a_98, q92a_99, q92a_100, q92b_101, q92b_102, q92b_103, q92b_104, q92b_105, q92b_106, q92b_107, q92b_108, q92c_109, q92c_110, q92c_111, q92c_112, q92c_113, q92c_114, q92d_115, q92d_116, q92d_117, q92d_118, q92d_119, q92d_120, q92d_121, q92d_122, q92d_123, q92d_124, q92d_125, q93_126, q93_127, q93_128, q93_129, q93_130, q93_131, q93_132, q93_othe, q93_133, q93_134, q93_135, q93_136, q93_137, q93_138, q93_139, q93_140, q93_141, q93_142, q93_143, q93_144, q93_145, q93_146, q93_147, q93_148, q93_149, q93_150, q93_151, q93_153, q93_154, q93_155, q93_156, q93_157, q93_158, q93_159, q93_160, q93_161, q93_162, q93_163, q93_164, q93_165, q93_166, q93_167, q93_168, q93_169, q93_170, q93_171, q93_172, q93_173, q93_174, q93_175, q93_176, q93_177, q93_178, q93_179, q94_180, q95a_181, q95b_182, q96_183, q96_184, q97_185, q97_186, q98_187, q98_188, q99_189, q99_190, q100_ski, q100_191, q100_192, q101_193, q101_194, q102_195, q102_196, q102_197, q103_198, q103_199, q103_200, q103_201, q103_202, q103_203, q103_204, q103_oth, q103_205, q103_206, q103_207, q103_208, q103_209, q103_210, q103_211, q103_212, q103_213, q103_214, q103_215, q103_216, q103_217, q103_218, q103_219, q103_220, q103_221, q103_222, q103_223, q103223a, q103_224, q103_225, q103_226, q103_227, q103_228, q103_229, q103_230, q103_231, q103_232, q103_233, q103_234, q103_235, q103_236, q103_237, q103_238, q103_239, q103_240, q103_241, q103_242, q103_243, q103_244, q103_245, q103_246, q103_247, q103_248, q103_249, q104_250, q105_251, q105_252, q106_253, q107_254, q108a_5, q108b_6, q108b_7, q108b_8, q108b_9, q108b_10, q108b_11, q108b_12, q108b_13, q108b_14, q108b_15, q108b_16, q108b_17, q108b_18, q108b_19, q108b_20, q108b_21, q108b_22, q108b_23, q108b_24, q108b_25, q108b_26, q108b_27, q108b_28, q108b_29, q108b_30, q108b_31, q108b_32, q108b_33, q108b_34, q108b_35, q108b_36, q108b_37, q109a_5, q109a_6, q109a_7, q109a_8, q109a_9, q109a_10, q109a_ot, q109a_11, q109b_12, q109b_13, q109b_14, q109b_15, q109b_16, q109b_17, q109b_18, q110_19, q111a_20, q111b_21, q112_22, q113_23, q113_24, q113_25, q113_26, q113_27, q114_28, q114_29, q114_30, q114_31, q114_32, q115_33, q115_34, q115_35a, q115_36, q115_37, q113_38, q113_39, q113_40, q113_41, q113_42, q114_43, q114_44, q114_45, q114_46, q114_47, q115_48, q115_49, q115_50, q115_51, q115_52, q116_53, q116b_54, q117a_55, q117b_56, q117c_57, q117d_58, q117d_59, q117d_60, q117d_61, q117e_62, q117f_63, q117g_64, q118_65, q119_66, q120_5, q120_6, q120_7, q120_8, q120_9, q120_10, q120_11, q120_12, q120_13, q120_14, q120_15, q120_16, q120_17, q120_18, q120_19, q120_20, q120_21, q120_22, q121_23, q121_24, q121_25, q122a_5, q122a_6, q122a_7, q122a_8, q122a_9, q122a_10, q122b_11, q122b_12, q122b_13, q122b_14, q122b_15, q122b_16, q122c_17, q122c_18, q122c_19, q122c_20, q122c_21, q122c_22, q122d_23, q122d_24, q122d_25, q122d_26, q122d_27, q122d_28, q123a_29, q123a_30, q123b_31, q123b_32, q123c_33, q123c_34, q123d_35, q123d_36, q124a_37, q124a_38, q124a_39, q124a_40, q124a_41, q124b_42, q124b_43, q124b_44, q124b_45, q124b_46, q125_47, q126a_48, q126b_49, q126b_50, q126b_51, q127a_52, q127b_53, q128a_54, q128b_55, q128c_56, q128d_57, q128e_58, q129_59, q129_60, q130_61, q130_62, q130_63, q130_64, q130_65, q130_66, q131_67, q131_68, q131_69, q131_70, q132_71, q132_72, q132_73, q132_74, q133_75, q133_76, q133_77, q133_78, q133_79, size, dom_for, comq72ex, export, weight`

</details>

<details><summary>datasets/v3/source/Cambodia-2013-full-data.dta </summary>

`idstd, id_6, panel, location_frame, sector_frame, size_frame, location, sector, size, formal, strata, date, w, a5, q1_5, q2_6, q3a_7, q3a_8, q3a_9, q3a_10, q3a_11, q3a_12, q3a_13, q3a_14a, q3a_14, q3b_15, q3b_16, q3b_17, q3b_18, q3b_19, q3b_20, q3b_21, q3b_22, q4_23, q5_24, q5_25, q5_26, q5_27, q6_28, q7_29, q8a_30, q8a_31, q9_32, q10_5, q10_6, q11a_7, q11b_8, q11b_9, q11c_10, q11c_11, q12_12, q13_13, q14_14, q15_5, q16_6, q17_7, q18_8, q19_9, q20_10, q21_11, q22_12, q23_13, q24_14, q25_15, q26_16, q27_5, q27_6, q27_7, q27_8, q27_9a, q27_9, q28_10, q28_11, q28_12, q28_13, q28_14, q28_15, q28_16, q29_17, q30_5, q31_6, q32_7, q33_8, q34a_9, q34b_10, q34c_11, q34d_12, q35_13, q36_14, q37_15, q38_16, q39_17, q40a_18, q40b_19, q41a_5, q41b_6, q42a_7, q42b_8, q42c_9, q43a_5, q44_6, q44_7, q44_8, q44_9, q45a_10, q46_5, q47_6, q48_7, q49_8, q49_9, q49_10, q49_11, q49_12, q49_13, q49_14, q49_15, q49_16, q49_17, q49_18, q50_19, q51_5, q51_6, q51_7a, q51_7, q52_8, q53_9, q54_10, q55_5, q56_6, q57_7, q58_8, q59_9, q60_10, q61_11, q62_12, q63_13, q64_14, q64_15, q64_16, q64_17, q64_18, q64_19, q64_20, q64_21, q64_22, q64_23, q64_24, q64_25, q64_26, q64_27, q64_28, q64_29, q64_30, q64_31, q64_32, q64_33, q65_34, q65_35, q65_36, q65_37, q65_38, q65_39, q65_40, q65_41, q66_42, q67_43, q68_44, q69_45, q70_46, q71_47, q72_48, q73_49, q74_50, q74_51, q74_52, q74_53, q74_54, q74_55, q74_56, q74_57, q74_58, q74_59, q74_60, q75_5, q75_6, q75_7, q76_8, q77_9, q78_10, q78_11, q78_12, q78_13, q78_14, q78_15, q78_16, q78_17, q79_18, q80_19, q80_20, q80_21, q80_22, q80_23a, q80_23, q81_24, q81_25, q81_26, q81_27, q81_28, q81_29, q81_30a, q81_30, q82_31, q83_33, q83_34, q83_35, q83_36, q84_41, q85a_43, q85b_45, q86a_47, q82_32, q83_37, q83_38, q83_39, q83_40, q84_42, q85a_44, q85b_46, q86a_48, q86b_49, q86b_50, q86b_51, q86b_52, q86b_53, q86b_54, q86b_55, q86b_56, q86b_57, q86b_58, q86b_59, q86b_60, q87_61, q87_62, q88_63, q88_64, q88_65, q89_66, q89_67, q89_68, q89_69, q89_70, q89_71, q90_72, q91_73, q92_74, q93a_75, q94_76, q94_77, q95_78, q95_79, q96_80, q96_81, q97_82, q97_83, q98_84, q99_85, q100_86, q101a_87, q101b_88, q102_5, q102_6, q102_7, q102_8, q102_9, q103_10, q104_11, q105_12, q106_13, q106_14, q106_15, q106_16, q106_17, q107_5, q107_6, q107_7, q107_8, q107_9, q107_10, q107_11, q107_12, q107_13, q107_14, q107_15, q107_16a, q107_16, q108a_17, q108a_18, q108a_19, q108a_20, q108a_21, q108a_22, q108a_23, q108a_24, q108a_25, q108a_26, q108a_27, q108a28a, q108a_28, q108b_29, q108b_30, q108b_31, q108b_32, q108b_33, q108b_34, q108b_35, q108b_36, q108b_37, q108b_38, q108b_39, q108b40a, q108b_40, q109_41, q109_42, q109_43, q109_44, q109_45, q109_46, q109_47, q109_48, q109_49, q109_50, q109_51, q109_52, q109_53, q109_54, q109_55, q109_56, q109_57, q109_58, q109_59, q110_60, q110_61, q110_62, q111_63, q112_64, q113_5, q113a_6, q113b_7, q113c_8, q113d_9, q113e_10, q113f_11, q113_12, q113a_13, q113b_14, q113c_15, q113d_16, q113e_17, q113f_18, q113_19, q113a_20, q113b_21, q113c_22, q113d_23, q113e_24, q113f_25, q113_26, q113a_27, q113b_28, q113c_29, q113d_30, q113e_31, q113f_32, q113_33, q113a_34, q113b_35, q113c_36, q113d_37, q113e_38, q113f_39, q113_40, q113a_41, q113b_42, q113c_43, q113d_44, q113e_45, q113f_46, q113_47, q113a_48, q113b_49, q113c_50, q113d_51, q113e_52, q113f_53, q114_5, q114_6, q114_7, q114_8, q114_9, q115_10, q116_11, q117_12, q118_13, q119_14, q120_15, q121_16, q122_17, q122_18, q122_19, q122_20, q122_21, q123_22, q124_23, q125_24, q126_25, q127_26, q128_27, q129_28, q130_29, q131_5, q132_6, q133a_7, q133a_8, q133b_9, q134a_10, q134b_11, q135_12, q135_13, q135_14, q135_15, q135_16, q135_17, q135_18, q135_19, q135_20, q135_21, q135_22, q135_23, q135_24, q135_25, q135_26, q135_27, q135_28, q135_29, q135_30, q135_31, q135_32, q135_33, q135_34, q135_35, q135_36, q135_37, q135a_38, q135b_39, q135c_40, q135d_41, q135e_42, q135f_43, q135g_44, q135h_45, q135_46, q136_47, q137_48, q138a_49, q138a_50, q138a_51, q138a_52, q138a_53, q138b_54, q138b_55, q138b_56, q138b_57, q138b_58, q138c_59, q138c_60, q138c_61, q138c_62, q138c_63, q138d_64, q138d_65, q138d_66, q138d_67, q138d_68, q138e_69, q139_70, q139_71, q139_72, q139_73, q139_74, q139_75, q140a_76, q140a_77, q140a_78, q140a_79, q140a_80, q140b_81, q140b_82, q140b_83, q140b_84, q140b_85, q140c_86, q140c_87, q140c_88, q140c_89, q140c_90, q140d_91, q140d_92, q140d_93, q140d_94, q140d_95, q140e_96, q141_97, q142_98, q143_99, q144_5, q145a_6, q145a_7, q145a_8, q145a_9, q145a_10, q145a_11, q145b_12, q145b_13, q145b_14, q145b_15, q145b_16, q145b_17, q146a_18, q146b_19, q146c_20, q147_21, q148_22, q148_23, q149_24, q150_25, q151_26, q152_27, q152_28, q152_29, q153a_30, q153a_31, q153a_32, q153a_33, q153a_34, q153a_35, q153a_36, q153a37a, q153a_37, q153a_38, q154_39, q155_40, s2_6, s3a_7, s3b_8, s3c_9, s4a_10, s4b_11, s4c_12, s4d_13a, s4d_13, s4d_14a, s4d_14, s4a_15a, s4d_15, s4b_16, s4c_17, s4d_18, s4d_19, s4d_20, s4d_21, s5_5, s5_6, s5_7, s6_5, s7_6, s8_7, s9_8, a1`

</details>

<details><summary>datasets/v3/source/Cambodia-2016-full-data.dta </summary>

`idstd, id, preference, rotation, a0, a1, a1a, a2, a3a, a3a2, a3x, a3b, a3c, a3, a4a, a4b, a5, a6a, a6b, a7, a7a, a8a, a9, a10, a11, a11a, a12, a13, a14d, a14m, a14y, a14h, a14min, eaa3a3w, eaa3a3x, eaa3a3y, eaa3a3z, b1, b1x, b3, b2a, b2b, b2c, b2d, b4, b4a, b5, b6, b6a, b6b, b7, b7a, b8, b8x, c3, c4, c5, c6, c7, c8a, c8b, c9a, c9b, c10, c11, c12, c13, c14, c15, c16, c17, c22a, c22b, c30a, c30b, d1a1x, d1a2, d1a3, d2, d2x, n3, n3x, d3a, d3b, d3c, d4, ead4a, d6, d7, d8, d10, d11, d12a, d12b, d13, d14, d16, d17, d30a, d30b, e1, e2b, e6, e11, e30, h1, h2, eah2x, eah2a, eah4a, eah4b, eah4c, eah10, eah11a, eah11b, h3, h4a, h4b, eah12a, eah12b, eah13, h5, eah14a, eah14b, eah14c, h6, h7, h8, eah15, eah16, f1, f2, g6a, g6b, g6c, g1a, g1b, g1c, g2, g3, g4, g5a, g5b, g5bx, g30a, i1, i2a, i2b, i3, i4a, i4b, i30, k1c, k2c, k3a, k3bc, k3e, k3f, k3hd, k4, n5a, n5b, k5a, k5i, k5bc, k5e, k5f, k5hdj, k5a1, k5i1, k5bc1, k5e1, k5f1, k5hdj1, k6, k7, k8, k9, k10, k11, k13, k14a, k14b, k14c, k14d, k14e, k15a, k15b, k15c, k15d, k16, k17, k20a1, k21, k30, h7a, j2, j3, j4, j5, j6a, j6, j7a, j7b, j10, j11, j12, j13, j14, j15, j30a, j30b, j30c, j30e, j30f, h30, l1, l2, l3a, l3b, l4a, l4b, eal4c, eal4d, eal5a, eal5b, eal5c, eal5d, eal5s, l5a, l5b, l5, eal5a1, eal5a2, eal5b1, eal5b2, l6, l6a, l8, l9a, l9a2, l9b, l10, eal10a, eal10b, eal11a, eal11b, eal11c, eal11d, eal12, eal13, eal14, eal15a, eal16a, eal17a, myal17, myal18a, myal18b, myal18c, myal18d, myal18e, myal18x, myal24, myal25a, myal25b, myal25c, myal25d, myal25e, myal25x, eal15b, eal16b, eal17b, myal32a, myal32b, myal32c, myal32d, myal32e, myal32x, eal15c, eal16c, eal17c, myal39a, myal39b, myal39c, myal39d, myal39e, myal39x, eal15d, eal16d, eal17d, myal46a, myal46b, myal46c, myal46d, myal46e, myal46x, eal18a, eal18b, eal18c, eal18d, eal18e, eal18f, eal18g, eal19, eal20, myal52a1, myal52a2, myal52b, myal52c, myal52d, l30a, l30b, m1a, n2a, n2e, n2f, n2b, n2i, n2p, n6a, n6b, n7a, n7b, a15a1ax, a15a2a, a15a3, a15a1bx, a15a2b, a15b3, a15a1cx, a15a2c, a15c3, a15d, a15m, a15y, a15h, a15min, a16, a17, a17x, a18, a19h, a19m, stratificationregioncode, stratificationsizecode, stratificationsectorcode, panelcode, wstrict, wmedian, wweak, strata, l11a, l11b`

</details>

<details><summary>datasets/v3/source/Cambodia-2023-full-data.dta </summary>

`id, a4a, a6a, a2, a1c, competition_select, tax_select, vat_applicable, a4b_v4, a0, a3a, a6c, a7, panel, a1a, a14d, a14m, a14y, a14h, a14min, ic1, a20y, a20m, a20d, a1, a12, a7a, a7b, a11, a7c, a9, b1, b1x, b3a, b2a, b2b, b2c, b2d, b4, b4a, b5, b6, b6b, b7, b7a, b8, b8x, c3, c4, c5, c31, c32, c6, c7, c8a, c8b, c9a, c9b, c10, c11, c12, c13, c14, c33, c34, c34b, c34bx, c152, c162, c172, c35a, c35b, c22b, c36, c37, c38, c39, c40a, c40b, c41a, c41b, c42, c30a, d1a1a, d1a6a, d1a6b, d1a6c, d1a6cx, d1a3, d2, d2x, d2a1, d2a1x, n3, n3x, d3a, d3b, d3c, d31x, d32, d4a, d4b, d33a, d33b, d34, d35, d36a, d36b, d37, d8, d12a, d12b, d13, d38x, d39, d14a, d14b, d40a, d40b, d41, d30a, d30b, o1, o2, o3a, o3b, r1, r2, r3, r4, r5, r6, r7, r8, r9, r10, r11, e1, e2b, e31a, e31b, e6, e11, e32, e33, e34, e35, e30, h1, h2, h3x, h4x, h5, h6x, h7x, h8, h9, f1, g2, g3, g4, g31, g32, g33, g5a, g5b, g5bx, g30a, ge3, ge3a, ge7, ge8d, k3a, k3bc, k3e, k3f, k3hd, k4, n5a, n5b, k5a, k5a1, k5i, k5i1, k5bc, k5bc1, k5e, k5e1, k5f, k5f1, k5hdj, k5hdj1, k4b, n5c, n5d, k6, k7, k82, k9, k10, k11, k13, k14a, k14b, k14c, k14d, k14e, k15a, k15b, k15c, k15d, k162, k17, k20a1, k31, k32, k21, k33, k34, k35, k36, k37, k38, k39, k40, k30, j31, j2, j3, j4, j5, j32, j33, j34, j35a, j35b, j36, j37, j38, j39, j40, j6a, j41, j42, j43, j7a, j7b, j10, j11, j12, j13, j14, j15, j30a, j30b, j30c, j30e, j30f, h30, i30, j30_taxrate_pos, j30_taxadmin_pos, j30_permit_pos, j30_instability_pos, j30_corruption_pos, j30_courts_pos, j30_crime_pos, l1, l2, l3a, l3b, l4a1, l4a2, l4b, l5a, l5b, l5, l9b, l9b1, l10, l11a, l11a1, l11b, l11b1, l12a, l12a1, l31, l32, l33, l34, l35, l36, l1a, l6, l6a, l8, l37, l38, l39, l40, CMBl1a, CMBl1b, CMBl1c, CMBl1d, CMBl1e, CMBl1f, CMBl2, CMBl3, CMBl4a, CMBl4b, CMBl4c, CMBl4d, l41, l30a, l30b, m1a, m1a_finance_pos, m1a_land_pos, m1a_permit_pos, m1a_corruption_pos, m1a_courts_pos, m1a_crime_pos, m1a_trade_pos, m1a_electricity_pos, m1a_workforce_pos, m1a_labor_pos, m1a_instability_pos, m1a_informal_pos, m1a_taxadmin_pos, m1a_taxrate_pos, m1a_transport_pos, n2a, n2a2, n2b, n2k, n2l, n2e, n2i, n2a1, n2e1, n7a, n11, n12, a15d, a15m, a15y, a15h, a15min, a16, a17, a18, a19h, a19m, a13, a3b, a3c, a3, d1a2_v4, idstd, stratificationregioncode, stratificationsizecode, stratificationsectorcode, stratificationpanelcode, wstrict, wmedian, wweak, strata, a6b`

</details>

<details><summary>datasets/v3/source/Cambodia-2024-ISBS-full-data.dta </summary>

`idstd, id, id_square, id_cluster, status, city, a14d, a14m, a14y, a14h, a14min, a1, a1a, c1a, a41a1, a4m, a4r, a4s, a4x, sc0, sc2, sc3a, lf_select, lf_resp, b0, b1, b2, b2a, b3, b4, b6a, b6b, b6c, b6d, b8, b8a, b9, b10, b11, b12, b14, b15, b16, b17, b18, b19, b20, b21, CMBb1, b22, b23, b24, ir4, k3, c1a1, c1a2, c1a3, c1a4, c1a5, c3, c4, c5, c31, c31a, c31b, c32, c38, c39, c42a, c42c, d4, d6, d7, d8, d9, d10, d11, CMBd1, d13, CMBd2, ir1a, ir1b, ir1c, ir1d, ir1e, ir2, ir3, ir6, ir7, ir8, ir9, ir10, k4a, k4b, k4c, k4d, k4e, k4f, k3b, k3c, k5, k6, k8a, k8b, k8c, k8d, k8e, k10, k11, k11a, k11b, k11c, k11d, k11e, k11f, k12, k13, k16, k17, k18, l1a, l1b, l2, l6, l3, l4, l5, l7a, l7b, l7c, l7d, CMBl1a, CMBl1b, CMBl1c, CMBl2, CMBl3, CMBl4, CMBl5, CMBl6a, CMBl6b, CMBl6c, CMBl6d, r13, r2a, r2f, r2e, r2b, r2c, r2d, r2g, r3, r3_cost_pos, r3_lack_info_pos, r3_nobenefit_pos, r3_tax_pos, r3_inspection_pos, r3_informal_payment_pos, r3_competition_pos, r6a, r6b, r6c, r6d, r10, r5, n2a, n2c, CMBn2a, CMBn2b, n3, n3b, n4, n7, n7a, a15a1a, a15a1ax, a15a2a, a15a4a, a12, a2, a13, a15bx, a15y, a15d, a15m, a15h, a15min, wweak, wmedian, wstrict, stratificationregioncode, stratificationprobabilitycode, strata`

</details>

<details><summary>datasets/v3/source/Cambodia-Informal-2013-full-data.dta </summary>

`idstd, id_6, panel, location_frame, sector_frame, size_frame, formal_frame, location, sector, size, formal, strata, date, w, a5, q1_5, q2_6, q3a_7, q3a_8, q3a_9, q3a_10, q3a_11, q3a_12, q3a_13, q3a_14a, q3a_14, q3b_15, q3b_16, q3b_17, q3b_18, q3b_19, q3b_20, q3b_21, q3b_22, q4_23, q5_24, q5_25, q5_26, q5_27, q6_28, q7_29, q8a_30, q8a_31, q9_32, q10_5, q10_6, q11a_7, q11b_8, q11b_9, q11c_10, q11c_11, q12_12, q13_13, q14_14, q15_5, q16_6, q17_7, q18_8, q19_9, q20_10, q21_11, q22_12, q23_13, q24_14, q25_15, q26_16, q27_5, q27_6, q27_7, q27_8, q27_9a, q27_9, q28_10, q28_11, q28_12, q28_13, q28_14, q28_15, q28_16, q29_17, q30_5, q31_6, q32_7, q33_8, q34a_9, q34b_10, q34c_11, q34d_12, q35_13, q36_14, q37_15, q38_16, q39_17, q40a_18, q40b_19, q41a_5, q41b_6, q42a_7, q42b_8, q42c_9, q43a_5, q44_6, q44_7, q44_8, q44_9, q45a_10, q46_5, q47_6, q48_7, q49_8, q49_9, q49_10, q49_11, q49_12, q49_13, q49_14, q49_15, q49_16, q49_17, q49_18, q50_19, q51_5, q51_6, q51_7a, q51_7, q52_8, q53_9, q54_10, q55_5, q56_6, q57_7, q58_8, q59_9, q60_10, q61_11, q62_12, q63_13, q64_14, q64_15, q64_16, q64_17, q64_18, q64_19, q64_20, q64_21, q64_22, q64_23, q64_24, q64_25, q64_26, q64_27, q64_28, q64_29, q64_30, q64_31, q64_32, q64_33, q65_34, q65_35, q65_36, q65_37, q65_38, q65_39, q65_40, q65_41, q66_42, q67_43, q68_44, q69_45, q70_46, q71_47, q72_48, q73_49, q74_50, q74_51, q74_52, q74_53, q74_54, q74_55, q74_56, q74_57, q74_58, q74_59, q74_60, q75_5, q75_6, q75_7, q76_8, q77_9, q78_10, q78_11, q78_12, q78_13, q78_14, q78_15, q78_16, q78_17, q79_18, q80_19, q80_20, q80_21, q80_22, q80_23a, q80_23, q81_24, q81_25, q81_26, q81_27, q81_28, q81_29, q81_30a, q81_30, q82_31, q83_33, q83_34, q83_35, q83_36, q84_41, q85a_43, q85b_45, q86a_47, q82_32, q83_37, q83_38, q83_39, q83_40, q84_42, q85a_44, q85b_46, q86a_48, q86b_49, q86b_50, q86b_51, q86b_52, q86b_53, q86b_54, q86b_55, q86b_56, q86b_57, q86b_58, q86b_59, q86b_60, q87_61, q87_62, q88_63, q88_64, q88_65, q89_66, q89_67, q89_68, q89_69, q89_70, q89_71, q90_72, q91_73, q92_74, q93a_75, q94_76, q94_77, q95_78, q95_79, q96_80, q96_81, q97_82, q97_83, q98_84, q99_85, q100_86, q101a_87, q101b_88, q102_5, q102_6, q102_7, q102_8, q102_9, q103_10, q104_11, q105_12, q106_13, q106_14, q106_15, q106_16, q106_17, q107_5, q107_6, q107_7, q107_8, q107_9, q107_10, q107_11, q107_12, q107_13, q107_14, q107_15, q107_16a, q107_16, q108a_17, q108a_18, q108a_19, q108a_20, q108a_21, q108a_22, q108a_23, q108a_24, q108a_25, q108a_26, q108a_27, q108a28a, q108a_28, q108b_29, q108b_30, q108b_31, q108b_32, q108b_33, q108b_34, q108b_35, q108b_36, q108b_37, q108b_38, q108b_39, q108b40a, q108b_40, q109_41, q109_42, q109_43, q109_44, q109_45, q109_46, q109_47, q109_48, q109_49, q109_50, q109_51, q109_52, q109_53, q109_54, q109_55, q109_56, q109_57, q109_58, q109_59, q110_60, q110_61, q110_62, q111_63, q112_64, q113_5, q113a_6, q113b_7, q113c_8, q113d_9, q113e_10, q113f_11, q113_12, q113a_13, q113b_14, q113c_15, q113d_16, q113e_17, q113f_18, q113_19, q113a_20, q113b_21, q113c_22, q113d_23, q113e_24, q113f_25, q113_26, q113a_27, q113b_28, q113c_29, q113d_30, q113e_31, q113f_32, q113_33, q113a_34, q113b_35, q113c_36, q113d_37, q113e_38, q113f_39, q113_40, q113a_41, q113b_42, q113c_43, q113d_44, q113e_45, q113f_46, q113_47, q113a_48, q113b_49, q113c_50, q113d_51, q113e_52, q113f_53, q114_5, q114_6, q114_7, q114_8, q114_9, q115_10, q116_11, q117_12, q118_13, q119_14, q120_15, q121_16, q122_17, q122_18, q122_19, q122_20, q122_21, q123_22, q124_23, q125_24, q126_25, q127_26, q128_27, q129_28, q130_29, q131_5, q132_6, q133a_7, q133a_8, q133b_9, q134a_10, q134b_11, q135_12, q135_13, q135_14, q135_15, q135_16, q135_17, q135_18, q135_19, q135_20, q135_21, q135_22, q135_23, q135_24, q135_25, q135_26, q135_27, q135_28, q135_29, q135_30, q135_31, q135_32, q135_33, q135_34, q135_35, q135_36, q135_37, q135a_38, q135b_39, q135c_40, q135d_41, q135e_42, q135f_43, q135g_44, q135h_45, q135_46, q136_47, q137_48, q138a_49, q138a_50, q138a_51, q138a_52, q138a_53, q138b_54, q138b_55, q138b_56, q138b_57, q138b_58, q138c_59, q138c_60, q138c_61, q138c_62, q138c_63, q138d_64, q138d_65, q138d_66, q138d_67, q138d_68, q138e_69, q139_70, q139_71, q139_72, q139_73, q139_74, q139_75, q140a_76, q140a_77, q140a_78, q140a_79, q140a_80, q140b_81, q140b_82, q140b_83, q140b_84, q140b_85, q140c_86, q140c_87, q140c_88, q140c_89, q140c_90, q140d_91, q140d_92, q140d_93, q140d_94, q140d_95, q140e_96, q141_97, q142_98, q143_99, q144_5, q145a_6, q145a_7, q145a_8, q145a_9, q145a_10, q145a_11, q145b_12, q145b_13, q145b_14, q145b_15, q145b_16, q145b_17, q146a_18, q146b_19, q146c_20, q147_21, q148_22, q148_23, q149_24, q150_25, q151_26, q152_27, q152_28, q152_29, q153a_30, q153a_31, q153a_32, q153a_33, q153a_34, q153a_35, q153a_36, q153a37a, q153a_37, q153a_38, q154_39, q155_40, s2_6, s3a_7, s3b_8, s3c_9, s4a_10, s4b_11, s4c_12, s4d_13a, s4d_13, s4d_14a, s4d_14, s4a_15a, s4d_15, s4b_16, s4c_17, s4d_18, s4d_19, s4d_20, s4d_21, s5_5, s5_6, s5_7, s6_5, s7_6, s8_7, s9_8, a1`

</details>

<details><summary>datasets/v3/source/Cambodia_2013_2016.dta </summary>

`idstd2016, id2016, idstd2013, id2013, year, panel, eligibility2016, _2016_preference, _2016_rotation, _2016_a0, a1, _2016_a1a, _2016_a2, _2016_a3a, _2016_a3a2, _2016_a3x, _2016_a3b, _2016_a3c, _2016_a3, a4a, a4b, a5, a6a, a6b, a7, a7a, _2016_a8a, a9, a10, a11, _2016_a11a, _2016_a12, _2016_a13, _2016_a14d, _2016_a14m, _2016_a14y, _2016_a14h, _2016_a14min, _2016_eaa3a3w, _2016_eaa3a3x, _2016_eaa3a3y, _2016_eaa3a3z, b1, _2016_b1x, b3, b2a, b2b, b2c, b2d, _2016_b4, _2016_b4a, b5, b6, _2016_b6a, b6b, _2016_b7, _2016_b7a, b8, _2016_b8x, c3, c4, c5, c6, c7, c8a, _2016_c8b, c9a, _2016_c9b, c10, c11, c12, c13, c14, c15, c16, c17, c22a, c22b, c30a, c30b, _2016_d1a1x, _2016_d1a2, _2016_d1a3, _2016_d2, _2016_d2x, _2016_n3, _2016_n3x, d3a, d3b, d3c, d4, _2016_ead4a, _2016_d6, _2016_d7, d8, _2016_d10, _2016_d11, d12a, _2016_d12b, _2016_d13, d14, d16, _2016_d17, d30a, d30b, _2016_e1, _2016_e2b, e6, _2016_e11, e30, h1, h2, _2016_eah2x, _2016_eah2a, _2016_eah4a, _2016_eah4b, _2016_eah4c, _2016_eah10, _2016_eah11a, _2016_eah11b, h3, _2016_h4a, _2016_h4b, _2016_eah12a, _2016_eah12b, _2016_eah13, h5, _2016_eah14a, _2016_eah14b, _2016_eah14c, h6, h7, _2016_h8, _2016_eah15, _2016_eah16, f1, f2, _2016_g6a, _2016_g6b, _2016_g6c, g1a, g1b, g1c, g2, g3, g4, _2016_g5a, _2016_g5b, _2016_g5bx, g30a, _2016_i1, _2016_i2a, _2016_i2b, _2016_i3, _2016_i4a, i4b, i30, k1c, k2c, k3a, k3bc, k3e, k3f, k3hd, k4, n5a, n5b, k5a, k5i, k5bc, k5e, k5f, k5hdj, _2016_k5a1, _2016_k5i1, _2016_k5bc1, _2016_k5e1, _2016_k5f1, _2016_k5hdj1, k6, k7, k8, k9, k10, k11, k13, k14a, k14b, k14c, k14d, k14e, k15a, k15b, k15c, k15d, k16, k17, _2016_k20a1, k21, k30, _2016_h7a, j2, j3, j4, j5, _2016_j6a, j6, j7a, _2016_j7b, _2016_j10, j11, j12, _2016_j13, _2016_j14, _2016_j15, j30a, j30b, j30c, j30e, j30f, h30, l1, l2, _2016_l3a, _2016_l3b, l4a, l4b, _2016_eal4c, _2016_eal4d, eal5a, eal5b, _2016_eal5c, _2016_eal5d, _2016_eal5s, _2016_l5a, _2016_l5b, l5, _2016_eal5a1, _2016_eal5a2, _2016_eal5b1, _2016_eal5b2, l6, l6a, l8, _2016_l9a, _2016_l9a2, _2016_l9b, l10, _2016_eal10a, _2016_eal10b, _2016_eal11a, _2016_eal11b, _2016_eal11c, _2016_eal11d, _2016_eal12, _2016_eal13, _2016_eal14, _2016_eal15a, _2016_eal16a, _2016_eal17a, _2016_myal17, _2016_myal18a, _2016_myal18b, _2016_myal18c, _2016_myal18d, _2016_myal18e, _2016_myal18x, _2016_myal24, _2016_myal25a, _2016_myal25b, _2016_myal25c, _2016_myal25d, _2016_myal25e, _2016_myal25x, _2016_eal15b, _2016_eal16b, _2016_eal17b, _2016_myal32a, _2016_myal32b, _2016_myal32c, _2016_myal32d, _2016_myal32e, _2016_myal32x, _2016_eal15c, _2016_eal16c, _2016_eal17c, _2016_myal39a, _2016_myal39b, _2016_myal39c, _2016_myal39d, _2016_myal39e, _2016_myal39x, _2016_eal15d, _2016_eal16d, _2016_eal17d, _2016_myal46a, _2016_myal46b, _2016_myal46c, _2016_myal46d, _2016_myal46e, _2016_myal46x, _2016_eal18a, _2016_eal18b, _2016_eal18c, _2016_eal18d, _2016_eal18e, _2016_eal18f, _2016_eal18g, _2016_eal19, _2016_eal20, _2016_myal52a1, _2016_myal52a2, _2016_myal52b, _2016_myal52c, _2016_myal52d, l30a, l30b, m1a, n2a, _2016_n2e, n2f, n2b, _2016_n2i, _2016_n2p, _2016_n6a, _2016_n6b, n7a, n7b, _2016_a15a1ax, _2016_a15a2a, _2016_a15a3, _2016_a15a1bx, _2016_a15a2b, _2016_a15b3, _2016_a15a1cx, _2016_a15a2c, _2016_a15c3, _2016_a15d, _2016_a15m, _2016_a15y, _2016_a15h, _2016_a15min, _2016_a16, _2016_a17, _2016_a17x, _2016_a18, _2016_a19h, _2016_a19m, _2016_stratificationregioncode, _2016_stratificationsizecode, _2016_stratificationsectorcode, _2016_strata, l11a, l11b, _2013_panel, _2013_a2, _2013_a3a, _2013_formal, _2013_strata, _2013_date, _2013_q3a_7, _2013_q3a_8, _2013_q3a_9, _2013_q3a_10, _2013_q3a_11, _2013_q3a_12, _2013_q3a_13, _2013_q3a_14a, _2013_q3a_14, _2013_q3b_16, _2013_q3b_17, _2013_q3b_18, _2013_q3b_19, _2013_q3b_20, _2013_q3b_21, _2013_q3b_22, _2013_q6_28, _2013_q8a_30, _2013_q8a_31, _2013_q10_5, _2013_q11b_8, _2013_q11b_9, _2013_q11c_10, _2013_a8a, _2013_h4, _2013_q25_15, _2013_q26_16, _2013_q27_5, _2013_q27_6, _2013_q27_7, _2013_q27_8, _2013_q27_9a, _2013_q27_9, _2013_q28_10, _2013_q28_11, _2013_q28_12, _2013_q28_13, _2013_q28_14, _2013_q28_15, _2013_q28_16, _2013_q29_17, _2013_q34a_9, _2013_q34b_10, _2013_q38_16, _2013_q39_17, _2013_q41a_5, _2013_q41b_6, _2013_q42b_8, _2013_q42c_9, _2013_q43a_5, _2013_h7a, _2013_q44_7, _2013_q44_8, _2013_q44_9, _2013_q45a_10, _2013_q46_5, _2013_q47_6, _2013_q48_7, _2013_q49_8, _2013_q49_11, _2013_q49_13, _2013_q49_14, _2013_q49_16, _2013_q49_17, _2013_q49_18, _2013_q50_19, _2013_q51_7a, _2013_q62_12, _2013_q63_13, _2013_q64_14, _2013_q64_15, _2013_q64_16, _2013_q64_17, _2013_q64_18, _2013_q64_19, _2013_q64_20, _2013_q64_21, _2013_q64_22, _2013_q64_23, _2013_q64_24, _2013_q64_25, _2013_q64_26, _2013_q64_27, _2013_q64_28, _2013_q64_29, _2013_q64_30, _2013_q64_31, _2013_q64_32, _2013_q64_33, _2013_q65_34, _2013_q65_35, _2013_q65_36, _2013_q65_37, _2013_q65_38, _2013_q65_39, _2013_q65_40, _2013_q65_41, _2013_q66_42, _2013_q68_44, _2013_q73_49, _2013_q74_50, _2013_q74_51, _2013_q74_52, _2013_q74_53, _2013_q74_54, _2013_q74_55, _2013_q74_56, _2013_q74_57, _2013_q74_58, _2013_q74_59, _2013_q74_60, _2013_q78_10, _2013_q78_11, _2013_q78_12, _2013_q78_13, _2013_q78_14, _2013_q78_15, _2013_q78_16, _2013_q78_17, _2013_q80_19, _2013_q80_20, _2013_q80_21, _2013_q80_22, _2013_q80_23a, _2013_q80_23, _2013_q81_24, _2013_q81_25, _2013_q81_26, _2013_q81_27, _2013_q81_28, _2013_q81_29, _2013_q81_30a, _2013_q81_30, _2013_q82_31, _2013_q83_33, _2013_q83_34, _2013_q83_35, _2013_q83_36, _2013_q84_41, _2013_q85a_43, _2013_q85b_45, _2013_q86a_47, _2013_q82_32, _2013_q83_37, _2013_q83_38, _2013_q83_39, _2013_q83_40, _2013_q84_42, _2013_q85a_44, _2013_q85b_46, _2013_q86a_48, _2013_q86b_49, _2013_q86b_50, _2013_q86b_51, _2013_q86b_52, _2013_q86b_53, _2013_q86b_54, _2013_q86b_55, _2013_q86b_56, _2013_q86b_57, _2013_q86b_58, _2013_q86b_59, _2013_q86b_60, _2013_q87_61, _2013_q87_62, _2013_q88_64, _2013_q88_65, _2013_q89_66, _2013_q89_67, _2013_q89_68, _2013_q89_69, _2013_q89_70, _2013_q89_71, _2013_q91_73, _2013_q92_74, _2013_q94_76, _2013_q94_77, _2013_q95_78, _2013_q95_79, _2013_q96_80, _2013_q96_81, _2013_q97_82, _2013_q97_83, _2013_q99_85, _2013_q100_86, _2013_q102_5, _2013_q102_6, _2013_q102_7, _2013_q102_8, _2013_q102_9, _2013_q103_10, _2013_q104_11, _2013_q105_12, _2013_q106_13, _2013_q106_14, _2013_q106_15, _2013_q106_16, _2013_q106_17, _2013_q107_5, _2013_q107_6, _2013_q107_7, _2013_q107_8, _2013_q107_9, _2013_q107_10, _2013_q107_11, _2013_q107_12, _2013_q107_13, _2013_q107_14, _2013_q107_15, _2013_q107_16a, _2013_q107_16, _2013_q108a_17, _2013_q108a_18, _2013_q108a_19, _2013_q108a_20, _2013_q108a_21, _2013_q108a_22, _2013_q108a_23, _2013_q108a_24, _2013_q108a_25, _2013_q108a_26, _2013_q108a_27, _2013_q108a28a, _2013_q108a_28, _2013_q108b_29, _2013_q108b_30, _2013_q108b_31, _2013_q108b_32, _2013_q108b_33, _2013_q108b_34, _2013_q108b_35, _2013_q108b_36, _2013_q108b_37, _2013_q108b_38, _2013_q108b_39, _2013_q108b40a, _2013_q108b_40, _2013_q109_42, _2013_q109_47, _2013_q109_52, _2013_q109_53, _2013_q109_55, _2013_q109_58, _2013_q109_59, _2013_q110_61, _2013_q110_62, _2013_q111_63, _2013_q112_64, _2013_q113_5, _2013_q113a_6, _2013_q113b_7, _2013_q113c_8, _2013_q113d_9, _2013_q113e_10, _2013_q113f_11, _2013_q113_12, _2013_q113a_13, _2013_q113b_14, _2013_q113c_15, _2013_q113d_16, _2013_q113e_17, _2013_q113f_18, _2013_q113_19, _2013_q113a_20, _2013_q113b_21, _2013_q113c_22, _2013_q113d_23, _2013_q113e_24, _2013_q113f_25, _2013_q113_26, _2013_q113a_27, _2013_q113b_28, _2013_q113c_29, _2013_q113d_30, _2013_q113e_31, _2013_q113f_32, _2013_q113_33, _2013_q113a_34, _2013_q113b_35, _2013_q113c_36, _2013_q113d_37, _2013_q113e_38, _2013_q113f_39, _2013_q113_40, _2013_q113a_41, _2013_q113b_42, _2013_q113c_43, _2013_q113d_44, _2013_q113e_45, _2013_q113f_46, _2013_q113_47, _2013_q113a_48, _2013_q113b_49, _2013_q113c_50, _2013_q113d_51, _2013_q113e_52, _2013_q113f_53, _2013_k20a1, _2013_q131_5, _2013_q132_6, _2013_q133a_7, _2013_q133a_8, _2013_q133b_9, _2013_q134a_10, _2013_q134b_11, _2013_q135_12, _2013_q135_13, _2013_q135_14, _2013_q135_15, _2013_q135_16, _2013_q135_17, _2013_q135_18, _2013_q135_19, _2013_q135_20, _2013_q135_21, _2013_q135_22, _2013_q135_23, _2013_q135_24, _2013_q135_25, _2013_q135_26, _2013_q135_27, _2013_q135_28, _2013_q135_29, _2013_q135_30, _2013_q135_31, _2013_q135_32, _2013_q135_33, _2013_q135_34, _2013_q135_35, _2013_q135_36, _2013_q135_37, _2013_q135a_38, _2013_q135b_39, _2013_q135c_40, _2013_q135g_44, _2013_q135h_45, _2013_q135_46, _2013_q138a_49, _2013_q138a_50, _2013_q138a_51, _2013_q138a_52, _2013_q138a_53, _2013_q138b_54, _2013_q138b_55, _2013_q138b_56, _2013_q138b_57, _2013_q138b_58, _2013_q138c_59, _2013_q138c_60, _2013_q138c_61, _2013_q138c_62, _2013_q138c_63, _2013_q138d_64, _2013_q138d_65, _2013_q138d_66, _2013_q138d_67, _2013_q138d_68, _2013_q140a_76, _2013_q140a_77, _2013_q140a_78, _2013_q140a_79, _2013_q140a_80, _2013_q140b_81, _2013_q140b_82, _2013_q140b_83, _2013_q140b_84, _2013_q140b_85, _2013_q140c_86, _2013_q140c_87, _2013_q140c_88, _2013_q140c_89, _2013_q140c_90, _2013_q140d_91, _2013_q140d_92, _2013_q140d_93, _2013_q140d_94, _2013_q140d_95, _2013_q142_98, _2013_q143_99, _2013_q145a_6, _2013_q145a_7, _2013_q145a_10, _2013_q145b_12, _2013_q145b_13, _2013_q145b_16, _2013_q149_24, _2013_q150_25, _2013_q151_26, _2013_q152_27, _2013_q152_28, _2013_q152_29, _2013_q153a_30, _2013_q153a_31, _2013_q153a_32, _2013_q153a_33, _2013_q153a_34, _2013_q153a_35, _2013_q153a_36, _2013_q153a37a, _2013_q153a_37, _2013_q153a_38, _2013_q154_39, _2013_q155_40, _2013_s2_6, _2013_s3a_7, _2013_s3b_8, _2013_s3c_9, _2013_s4a_10, _2013_s4b_11, _2013_s4c_12, _2013_s4d_13a, _2013_s4d_13, _2013_s4d_14a, _2013_s4d_14, _2013_s4a_15a, _2013_s4d_15, _2013_s4b_16, _2013_s4c_17, _2013_s4d_18, _2013_s4d_19, _2013_s4d_20, _2013_s4d_21, _2013_s5_5, _2013_s5_6, _2013_s5_7, _2013_s6_5, _2013_s7_6, _2013_s8_7, _2013_s9_8`

</details>

<details><summary>datasets/v3/source/economic_census_2022 (1).sqlite economic</summary>

`ogc_fid, pro_code, province, province_k, bos_est, male_est, fema_est, p_bos, p_male, p_female, t_cam_no, cam, foreign, p_t_cam_no, p_cam, p_foreign, t_na_own, cam_na, chinese, south_kore, vietnam, other_asi, north_amer, other, p_t_na_own, p_cam_na, p_chinese, p_south_ko, p_vietnam, p_other_as, p_north_am, p_other, t_reg_n, reg, not_reg, p_reg_n, p_reg, p_not_reg, t_reg_n_1, reg_1, not_reg_1, p_t_reg_n, p_reg_1, p_not_reg_1, t_own, s_p_not_re, s_p_reg, ge_part, li_part, si_pri_com, pri_com, pub_com, in_ven, pub_en, state_en, state_ven, sub_com, bra_com, rep_off, coo_tive, non_org, oth, p_t_own, p_sp_n_reg, p_sp_w_reg, p_ge_part, p_li_part, p_sing_com, p_pri_com, p_pub_com, p_in_ven, p_pub_en, p_sta_en, p_sta_ven, p_sub_com, p_bra_com, p_rep_off, p_coo_tive, p_non_org, p_other_1, t_he_br, sin_un, head_off, br_ch, p_t_cam, p_si_un, p_head_un, p_br_ch, t_ten_bu, own, ren, oth_1, p_t_ten_bu, p_own, p_ren, p_oth, t_ty_bu, st_bu, ho_me, a_ment, tra_ma, mo_mall, ex_buil, oth_2, p_t_ty_bu, p_st_bu, p_ho_me, p_a_ment, p_tra_ma, p_mo_mall, p_ex_buil, p_other_2, t_ar_bu, ar_<0.5, ar_0.5_1, ar_1_3, ar_3_5, ar_5_10, ar_10_20, ar_20_50, ar_50_100, ar_>100, p_t_ar_bu, p_ar_<0.5, p_ar_0.5_1, p_ar_1_3, p_ar_3_5, p_ar_5_10, p_ar_10_20, p_ar_20_50, p_ar_50_100, p_ar_>100, t_y_bu, y_2022, y_2021, y_2020, y_15_19, y_10_14, y_00_09, y_99_be_1, p_t_y_bu, p_y_2022, p_y_2021, p_y_2020, p_y_15_19, p_y_10_14, p_y_00_09, p_y_99_be_1, bos_eng, male_eng, fema_eng, p_bos_eng, p_male_eng, p_fema_eng, bos_rep, male_rep, fema_rep, p_bos_rep, p_male_rep, p_fema_rep, t_cam_eng, cam_eng, for_eng, p_t_ca_eng, p_cam_eng, p_for_eng, t_own_eng, cam_eng_1, chi_eng, south_eng, viet_eng, oth_a_eng, north_eng, oth_eng, p_t_own_eng, p_cam_own_eng, p_chi_own_eng, p_south_own_eng, p_viet_own_eng, p_oth_asia_own_eng, p_north_own_eng, p_oth_own_eng, t_reg_n_2, reg_eng, n_reg_eng, p_t_reg_n_1, p_reg_eng, p_n_re_eng, person_total, s_p_not_reg, s_p_with_reg, gen_par, lim_par, s_me_pri, pr_li_com, pu_li_com, i_jo_ven, pu_ent, st_ent, s_jo_ven, s_fo_com, b_fo_com, r_at_off, c_at_own, n_g_o, by_other, p_person_total, p_s_p_not_reg, p_s_p_with_reg, p_gen_par, p_lim_par, p_s_me_pri, p_pr_li_com, p_pu_li_com, p_i_jo_ven, p_pu_ent, p_st_ent, p_s_jo_ven, p_s_fo_com, p_b_fo_com, p_r_at_off, p_c_at_own, p_n_g_o, p_by_other, h_of_br, sin_uni, h_office, branch, p_h_of_br, p_sin_uni, p_h_office, p_branch, t_bu_pl, owned, rented, other_1, p_t_bu_pl, p_owned, p_rented, p_other_3, t_bu_pla, st_bus, ho_bus, apart, tra_mar, m_sh_mal, e_bl_bui, other_2, p_t_bu_pla, p_st_bus, p_ho_bus, p_apart, p_tra_mar, p_m_sh_mal, p_e_bl_bui, p_other_4, t_ar_b, a<5m2, 5_10m2, 10_30m2, 30_50m2, 50_100m2, 100_200m2, 200_500m2, 500_1000m2, >1000m2, p_ar_b, p_<5m2, p_5_10m2, p_10_30m2, p_30_50m2, p_50_100m2, 100_200m2_1, p_200_500m2, p_500_1000m2, p_>1000m2, y_bu_sta, in_22, in_21, in_20, in15_19, in10_14, in_0_9, in_99, p_y_bu_sta, p_in_22, p_in_21, p_in_20, pin15_19, p_in10_14, p_in_0_9, p_in_99, a_sa_b, a_sa_m, a_sa_f, p_a_sa_b, p_a_sa_m, p_a_sa_f, a_e_b, a_e_m, a_e_f, p_a_e_b, p_a_e_m, p_a_e_f, a_p_b, a_p_m, a_p_f, p_a_p_b, p_a_p_m, p_a_p_f, e_e_co, no_eff, ge_bet, de_rev, de_mar, in_ex, in_pri, l_raw, l_sta, l_wor, d_a_cr, h_in, pro_su, red_nu, other_3, p_e_e_co, p_no_eff, p_ge_bet, p_de_rev, p_de_mar, p_in_ex, p_in_pri, p_l_raw, p_l_sta, p_di_wor, p_d_a_cr, p_h_in, p_pro_su, p_red_nu, p_other_5, reference, GEOMETRY`

</details>
