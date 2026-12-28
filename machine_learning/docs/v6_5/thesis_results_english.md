# Findings and interpretation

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

## Geographic validity

Random holdout AUC reached 0.8395 with city (interval 0.7915–0.8827, Brier 0.1188, accuracy 85.8%). Without city AUC fell to 0.5586 (0.489–0.6232). The constant prior scored 0.5 AUC. Permuting location reduced AUC by about 0.379.

|Omitted city|Positive / total|AUC with city|
|---|---:|---:|
|Battambang|226 / 263|0.4214|
|Phnom Penh|492 / 679|0.4182|
|Siem Reap|29 / 331|0.4117|
|Sihanoukville|231 / 242|0.5100|

Pooled out-of-city AUC was 0.246 with city and 0.200 without. Each omitted location is unseen during fitting. Training prevalence changes sharply as a city leaves the sample. Scores from different fits may reverse order across cities. The individual results also show little discrimination. Keep profitability inference disabled and validate on independently collected geographic and temporal cohorts.

## Decision support

Normalize aliases, enforce exclusions and protect the reserve before scoring. config/v65.json assigns 20 points to budget, 15 each to skills, sustainability and preferences, 10 each to location, competition and market, and 5 to time. Diverse mode prioritizes the first result in each category. Each result exposes simulated provenance. A missing cost blocks screening for that business.

For each month multiply customers by days, scenario factor and seasonal volume factor. Multiply transactions by price minus unit cost, subtract fixed costs and supplied tax and interest, then add the net to prior cash. Opening cash subtracts startup from available budget. The largest negative balance gives the shortage. Flat monthly summaries and the seasonal series answer different questions.

scripts.v6_5_financial_analysis.evaluate_ranking separates 350 development and 150 held-out synthetic profiles across 25 jurisdictions. On the full lists, preferred top-five matches were 42/150 for V4 and V5.1, 44 for V6 and 45 for V6.5. The shared candidate comparison tied at 42. V6.5 reached 22% top-one, 29.3% top-three and 30% top-five, with 45/46 eligible matches, 78% coverage and zero observed budget or reserve violations. The one-case gain over V6 is weak evidence. Preference agreement measures software behavior. It cannot establish business success.

## Language and evidence

Run python -m src.v6_5.bench with Ollama online. The 200 live Qwen3 4B requests pair 100 Khmer and 100 English prompts across ten patterns and 25 jurisdictions. All returned JSON. Correct tool selection was 35/100 in Khmer and 54/100 in English. Exact canonical province agreement was 9/100 and 94/100 respectively. Transliteration affects this strict criterion. Amount or null matched in all cases.

Median latency was 0.921 s Khmer and 0.919 s English. Mean first-token times were 0.444 and 0.506 s. Throughput was approximately 58 tokens/s with 3,178,149,969 resident bytes. No complete echoes or unsupported citations appeared under a null citation instruction. Free-form reliability and human fluency remain unmeasured. Gemma 3 4B and Qwen3 8B were unavailable. Only the installed model was tested. Keep province and tool confirmation explicit.

Run python -m src.v6_5.knowledge. The independent E5 matrix represents 211 documents with 384 dimensions. Metadata filtering, expansion and deduplication support search. Directory SQL can include companies without coordinates. Rebuild the matrix when the source or ordering changes.

Eight queries across five modes yielded median milliseconds and total returned hits of keyword 4.13 / 39, BM25 4.19 / 39, vector 18.83 / 36, hybrid 18.05 / 39 and rerank 18.11 / 39. See retrieval_evaluation.csv for actual modes and IDs. Counts measure availability. Pool results per query, blind mode labels, collect independent relevance judgments and adjudicate disagreements before computing precision, recall or nDCG.

[Release report and replication evidence](../../reports/v6_5/implementation_report.md)
