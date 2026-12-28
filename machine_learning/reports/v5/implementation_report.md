# SmartRobor V5 · local verification
24 December 2026 · Windows · D:/AI-Research

## Scope and preservation
The [audit](existing_system_audit.md) describes the inspected code, data and earlier tests. See [file inventory](files.csv) and [source usage](dataset_usage_inventory.csv). The pre-V5 snapshots are in backups/pre-v5-20261224. Of 277 paths on the earlier protected-file list, only api/main.py and api/dashboard.py changed. All 70 existing notebook copies matched the original cells, including stored outputs. Eight active notebook kernel names had reverted to python3 and were restored. The 48 previous active notebooks and 22 archived copies passed their earlier isolated kernel verification after retries. The new series 49–65 ran on the registered smartrobor-ai-research kernel using Python 3.12.10. There are 65 active notebooks.

## Runtime and coverage
[Hardware audit](hardware_analysis.md) records the tested configuration. Local Qwen3 4B ran on the GTX 1660 Ti. CPU intfloat/multilingual-e5-small produced 384-dimensional embeddings for 163 document IDs and 211 chunks. The persistent index combines Qdrant and BM25. Registration and mapped locations remain separate. The model selects approved wording, evidence and an allowed tool. Financial quantities come from Python.

The 226-test baseline expanded to 252 passing tests with one pandas Excel-engine warning. All 18 V5 routes received API checks. The two protected routes also completed two full builds and one unchanged refresh on a separate index, as recorded in [admin checks](admin_checks.json). Chrome at 1440 and 390 pixels exercised V4 pages, V5 pages, streamed chat, new and cleared conversations, report previews and JSON downloads. HTML, JSON and PDF passed API tests. The Khmer PDF received a first-page visual check. Remaining controls have partial coverage.

## Generated diagnostics
Each arm received 114 scenario IDs. A is structured V4 with no native chat for 104 cases. B is Qwen alone. C adds retrieved text. D combines deterministic tools, V4 ranking, neural retrieval and constrained explanation selection. The research classifier is excluded from startup decisions.

| Arm | Executed | Errors | Median ms | P95 ms | Sampled RSS MB | Parsed intent accuracy |
|---|---:|---:|---:|---:|---:|---:|
| A | 10 | 0 | 44.75 | 193.88 | 850.3 | N/A |
| B | 112 | 2 | 738.35 | 1397.81 | 855.2 | 0.2946 |
| C | 101 | 13 | 870.94 | 1899.37 | 815.1 | 0.297 |
| D | 114 | 0 | 1427.62 | 1917.31 | 857.3 | 1.0 |

B and C produced 15 invalid JSON responses in total. Those failures remain in the logs. D recorded 56 successful model selections, 86/86 correct tool routes, 56/56 resolvable selected citation IDs and 6/6 matching financial results. Remaining turns include clarifications and refusals. The first run included two irrelevant answers for unknown identifiers. The follow-up run uses stricter evidence matching. All timing figures are local observations on successful calls with variable background activity.

In eight bilingual target lookups, keyword and hybrid retrieval placed the intended passage first eight times each. Vector search placed it first seven times and second once. No exhaustive relevance labels or independent expert ratings exist. See [protocol](../../docs/v5/evaluation_methodology.md), [results](evaluation.json), [ML table](ml.csv) and [research discussion](../../docs/v5/thesis_results_english.md). Geographic transfer deteriorated sharply. Pre-launch profitability prediction remains disabled.

In the full hybrid run, 30 of 86 tool responses used deterministic fallback. We subsequently corrected the selection prompt to illustrate a valid single-option response. All 30 [targeted retries](prompt_followup.jsonl) used Ollama. This selected retest remains separate from the full benchmark, workbook and timings. Optional document citations may be null. Company counts still require the directory source.

## Reuse
Follow the [exact PowerShell commands](../../docs/v5/installation.md). Use a single API process. Preserve .workbook/v5/local and models/v5. The local service requires no cloud key. Optional Gemini, deployment security, production database, Spring and Flutter integration and external review require further setup. See [limitations](../../docs/v5/limitations.md) and [API contract](../../docs/v5/api_contract.md).
