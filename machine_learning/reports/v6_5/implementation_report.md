# SmartRobor AI V6.5 · 24 December 2026

**Release decision.** Keep profitability prediction disabled. Use the application for scenario exploration and evidence collection.

## 1. Existing system

V1–V6 and notebooks 01–80 were retained. See project_manifest.csv and backups/pre-v6_5 for the baseline. Python 3.12 uses the existing .venv. Ports 8000 and 8166 remained occupied and were left running.

## 2. Implementation

FastAPI serves web/index65.html at /ui. The browser loads the V6.5 module only for that entry page. The V6 advisor accepts a ranking function and shares its anonymous session cookie under /api. Feedback records the producing engine. Legacy endpoints retain their own contracts.

src/v6_5/data.py validates local entities and describes the storage interface. Offline scripts derive coverage and statistics. At request time api/v65.py combines those snapshots with the SQLite directory, knowledge index and isolated survey store. PostgreSQL remains an interface option. No live migration was performed.

Planning uses deterministic rules. The model selector tests local routing. It cannot modify costs or publish research models. A failed model probe leaves the calculator and advisor usable. Refresh derived data offline before restarting the service. Keep private records outside the web asset tree.

New files include src/v6_5, api/v65.py, config/v65.json, scripts/v65_*.py, web/index65.html, web/js/v65.js, web/css/v65.css, tests/test_v65.py, notebooks 81–95, datasets/processed/v6_5, both workbooks and the V6.5 docs and reports. Changes include api/main.py, api/dashboard.py, api/v6.py, src/v6/advisor.py, src/v6/memory.py, web/js/app.js, web/js/v6.js, README, progress, environment, dependencies and Postman.

## 3. Dataset discovery

Run scripts.v65_audit, scripts.v65_extract and scripts.v65_quality as Python modules from the repository root. The inventory distinguishes file hashes from logical records. A directory entry, registered activity, enterprise interview and province aggregate have different denominators. Never join firms by province alone.

The audit found 73 persistent files, excluding a transient lock. Seven inputs support the release. Their roles include scenario costs, census context, places, survey fields, retrospective labels, directory search and document retrieval.

- datasets/processed/business_market_analysis_simulated.csv
- datasets/processed/economic_census_clean.csv
- datasets/processed/poi_clean.csv
- datasets/raw/Cambodia-2024-ISBS-full-data.dta
- datasets/v2/analytic.csv
- datasets/v4/directory.sqlite
- datasets/v5/index-v1/records.json

Inspect dataset_audit.csv for file coverage and table_audit.csv for individual tables. Container totals may include index rows. Missing raw values exclude numeric nonresponse codes until field-specific cleaning. Static references provide evidence of use but cannot prove a dynamic path is unreachable.

## 4. Integrated inputs and quality

The survey has 1,759 distinct interviews and no duplicate firm IDs. Across selected financial fields 2,762 negative codes required exclusion. For 21 multiple activity answers the primary sector selects the activity field. Preserve the original survey for review.

The directory contains 30,874 MoC and 18,134 OSM entries. Four province entries and 30,874 coordinate pairs are missing. No supplied coordinate failed range checks. Review 41 possible duplicates manually. There are 126 codes with multiple descriptions and 149 descriptions linked to multiple codes. Neither names nor code labels guarantee entity identity.

Four virtual spatial tables in two database copies could not be read with standard SQLite. The 25 × 342 economic table was accessible. Compare validation.json, version_history.csv and table_audit.csv for exceptions. No byte-size changes were detected in matched baseline files. Equal lengths alone do not prove identity.

## 5. Remaining inputs

22 research dependencies, 8 duplicate copies, 7 dictionary audits, 5 references, 2 legacy indexes, 1 unit document and 21 unresolved files. See [file-level decisions](unused_dataset_analysis.md).

## 6. Financial coverage

Verified startup coverage stayed at zero. Extraction added a separate operating survey dataset.

## 7. Observed financial fields

The July–October 2024 ISBS sample contains 1,759 enterprises across four cities. Of these, 1,448 have at least one usable nonnegative monetary field. The extract preserves interview linkage via hashed identifiers. Counts overlap.

|Variable|Measure|Available|
|---|---|---:|
|d4|Sales|1277|
|n2a|Labor|1145|
|n2c|Electricity|1057|
|CMBn2a|Materials|10|
|CMBn2b|Resale purchases|694|
|n7a|Reported result magnitude|591|

Keep the loss indicator separate. Missing amounts stay missing. The local ISBS Implementation Report specifies KHR, yet raw median revenue ranges from 4,000 in Battambang to 1,500,000 in Phnom Penh, 800,000 in Siem Reap and 2,000,000 in Sihanoukville. Verify units with source documentation and field staff before comparing levels. No automatic rescaling was applied.

Use datasets/processed/v6_5/financial_statistics.csv for unweighted city, activity and month summaries. The 25 observed groups cannot establish opening capital. Before and after extraction there are 12 simulated templates and zero verified startup estimates. The wider taxonomy leaves 103 entries without cost templates.

## 8. Simulated inputs

12 templates remain simulated. No live survey responses were present at verification. The bilingual survey and expert workbooks are in outputs/v6_5. See [UAT](../../docs/v6_5/UAT.md).

## 9. Taxonomy

The 115 entries combine 62 specific tags and 53 broader codes. Groups can overlap. English and Khmer aliases canonicalize preferences and exclusions. A broad code cannot silently inherit a narrower business cost.

Ten prefix rules identify 72 candidate codes covering 18,884 of 120,009 activity rows. The other 935 codes cover 101,125 rows. Review activity_mapping.csv by code and description, including ambiguous cases. Store reviewer decisions separately and validate changes before promoting a revised taxonomy. Counts refer to activities, which may repeat within a firm.

## 10. Machine learning

Use scripts.v65_ml on datasets/v2/analytic.csv. The n7 target distinguishes reported profit from loss or break-even. Exclude 244 unknowns. The remaining 1,515 labels describe existing businesses. Compare activity, b10, age and b1 with and without city. Keep imputation, scaling and categorical encoding inside fitted pipelines.

Reserve 303 stratified examples with seed 65 for the prior and tuned logistic model. Use five development folds for algorithm comparison, nested tuning and sigmoid calibration for the tuned model. Separate two-fold group and leave-one-city-out diagnostics use all labels. They overlap the random split and cannot serve as additional independent tests. Consult model_comparison.csv, calibration.csv, feature_importance.csv and shap_tree.csv. Associations do not identify causal effects.

## 11. Geographic holdouts

Random holdout AUC reached 0.8395 with city (interval 0.7915–0.8827, Brier 0.1188, accuracy 85.8%). Without city AUC fell to 0.5586 (0.489–0.6232). The constant prior scored 0.5 AUC. Permuting location reduced AUC by about 0.379.

|Omitted city|Positive / total|AUC with city|
|---|---:|---:|
|Battambang|226 / 263|0.4214|
|Phnom Penh|492 / 679|0.4182|
|Siem Reap|29 / 331|0.4117|
|Sihanoukville|231 / 242|0.5100|

Pooled out-of-city AUC was 0.246 with city and 0.200 without. Each omitted location is unseen during fitting. Training prevalence changes sharply as a city leaves the sample. Scores from different fits may reverse order across cities. The individual results also show little discrimination. Keep profitability inference disabled and validate on independently collected geographic and temporal cohorts.

## 12. Ranking comparison

Normalize aliases, enforce exclusions and protect the reserve before scoring. config/v65.json assigns 20 points to budget, 15 each to skills, sustainability and preferences, 10 each to location, competition and market, and 5 to time. Diverse mode prioritizes the first result in each category. Each result exposes simulated provenance. A missing cost blocks screening for that business.

For each month multiply customers by days, scenario factor and seasonal volume factor. Multiply transactions by price minus unit cost, subtract fixed costs and supplied tax and interest, then add the net to prior cash. Opening cash subtracts startup from available budget. The largest negative balance gives the shortage. Flat monthly summaries and the seasonal series answer different questions.

scripts.v65_rank separates 350 development and 150 held-out synthetic profiles across 25 jurisdictions. On the full lists, preferred top-five matches were 42/150 for V4 and V5.1, 44 for V6 and 45 for V6.5. The shared candidate comparison tied at 42. V6.5 reached 22% top-one, 29.3% top-three and 30% top-five, with 45/46 eligible matches, 78% coverage and zero observed budget or reserve violations. The one-case gain over V6 is weak evidence. Preference agreement measures software behavior. It cannot establish business success.

## 13. Khmer benchmark

Run python -m src.v6_5.bench with Ollama online. The 200 live Qwen3 4B requests pair 100 Khmer and 100 English prompts across ten patterns and 25 jurisdictions. All returned JSON. Correct tool selection was 35/100 in Khmer and 54/100 in English. Exact canonical province agreement was 9/100 and 94/100 respectively. Transliteration affects this strict criterion. Amount or null matched in all cases.

Median latency was 0.921 s Khmer and 0.919 s English. Mean first-token times were 0.444 and 0.506 s. Throughput was approximately 58 tokens/s with 3,178,149,969 resident bytes. No complete echoes or unsupported citations appeared under a null citation instruction. Free-form reliability and human fluency remain unmeasured. Gemma 3 4B and Qwen3 8B were unavailable. Only the installed model was tested. Keep province and tool confirmation explicit.

## 14. Retrieval

Run python -m src.v6_5.knowledge. The independent E5 matrix represents 211 documents with 384 dimensions. Metadata filtering, expansion and deduplication support search. Directory SQL can include companies without coordinates. Rebuild the matrix when the source or ordering changes.

Eight queries across five modes yielded median milliseconds and total returned hits of keyword 4.13 / 39, BM25 4.19 / 39, vector 18.83 / 36, hybrid 18.05 / 39 and rerank 18.11 / 39. See retrieval_evaluation.csv for actual modes and IDs. Counts measure availability. Pool results per query, blind mode labels, collect independent relevance judgments and adjudicate disagreements before computing precision, recall or nDCG.

## 15. Automated tests

353 passed, zero skipped or failed, including 317 existing and 36 new tests. One pandas Excel engine warning. V5_LIVE=1 enabled the live test. Simulated model failures and availability responses exercise fallback separately. See suite.xml and test_results.json.

## 16. Chrome verification

23 views at 1440 and 390 pixels passed. The isolated survey workflow used a disposable store. An additional 28 older screens at both widths and advisor smoke checks on two existing servers returned content without page exceptions or horizontal overflow. See browser.json and legacy_browser.json. These are emulated layouts.

## 17. Notebooks

All 15 notebooks 81–95 ran in smartrobor-ai-research with saved outputs and 300 DPI figures. See notebook_results.json.

## 18. HTTP contract

82 HTTP 200 responses across 32 V6.5 routes with a disposable store and local probe. See api_performance.csv, api_examples.json and [contract](../../docs/v6_5/api_contract.md).

## 19. Local medians

health 2.303 ms, datasets/coverage 4.518 ms, recommend 4.286 ms, financial/simulate 4.902 ms, knowledge/search 7.203 ms. Sequential loopback measurements include startup effects and provide no concurrency guarantee.

## 20. Outstanding research

No new field responses or expert ratings were collected. The workbooks were exported and reopened programmatically. Native Excel and field usability remain unverified. The shared research token is suitable for local trials only. Some dashboard controls use English. No live PostgreSQL deployment was attempted.

Unknown firm overlap, unresolved activity codes, unverified monetary scale, geographic confounding and absent longitudinal labels limit inference. New model downloads were excluded. The local selector tests routing only. Expert relevance, prose quality and business outcomes remain unmeasured. Retain deterministic screening and collect consented evidence before considering model deployment.

## 21. PowerShell startup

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

## 22. Dashboard

[Open SmartRobor V6.5](http://127.0.0.1:8167/ui#overview65)
