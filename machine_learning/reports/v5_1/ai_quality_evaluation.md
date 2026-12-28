# SmartRobor AI V5.1 · local quality evaluation

## Design
The [36 live observations](live.jsonl) include the exact reproduction, the ten supplied questions and one additional Khmer prompt per province or capital. Questions 9 and 10 continue the Battambang conversation. The scenario order and expected fields are recorded in scripts/v51_eval.py. This is a development suite. It reuses wording from the bug report. No independent human scores were assigned.

The test used FastAPI TestClient and the local Ollama qwen3:4b model on the GTX 1660 Ti with 6 GiB VRAM. All 36 responses contained an accepted Ollama selection. Structured parsing determines the allowed route before the model call. Qwen chooses from approved wording and eligible sources. The routing results measure the whole application. They cannot be attributed to the language model alone.

| Check | Observed result |
|---|---:|
| Primary intent | 36/36 |
| Budget and currency, including absent or inherited amounts | 36/36 |
| Province and absence of unintended district or commune | 36/36 |
| Tool routing including four cases without a complete profile or calculation | 36/36 |
| Response language flag | 36/36 |
| Output count bounds and requested triples | 30/30 |
| Financial field checks | 354/354 |
| Evidence and provenance checks | 380/380 |
| Median latency | 1,244.31 ms |
| Nearest-rank p95 | 1,439.25 ms |
| First request, including initialization | 19,681.37 ms |

The timer covers each local API call through response construction. It excludes browser rendering. The initial request is included in the sample. One slow first call sits above the p95 statistic. The 348 ranking checks recompute required investment, remaining funds, monthly fixed costs and break-even revenue from the same simulation inputs. Six further fields for the comparison are checked against the catalog. These checks measure consistency, not real-world cost validity. The comparison without a budget uses standard profiles and does not certify eligibility.

## Evidence quality
For each ranked option the evaluator re-queries mapped and registered counts, checks census scope and checks the simulated source. It also compares the source set, checks returned directory rows and checks comparison attribution. These checks share the project's data and some query logic. The 380 assertions are not 380 independently judged citations.

An additional [retrieval experiment](retrieval.json) uses eight labeled bilingual guide lookups. The intended entry ranked first in 8/8 hybrid searches, 8/8 keyword searches and 7/8 vector searches. All 24 lists had unique document IDs. A reserved-funds query placed the intended vector result second. Exact filters run before ranking, hybrid retrieval requires token overlap and scores rerank by overlap after rank fusion. The local evaluation copy had the same record-file checksum as the main index. The evidence remains too sparse to claim broad citation relevance or an advantage over keyword retrieval. Independent claim-level relevance and Khmer fluency remain unscored.

## Qwen3 4B and Khmer
In [six separate direct model probes](qwen_khmer.json), the local model was asked for a short Khmer JSON answer without tool results. All six replies in the recorded final sample parsed and contained Khmer script. The café and construction-company replies copied the question verbatim. The opening response repeated the request for three businesses without listing them. Script presence and valid JSON therefore do not establish useful Khmer answers. This diagnostic does not establish the model's best possible performance. A fluent reviewer should check clarity, factual support, actionability and local wording blind to model identity.

Keep deterministic amounts, source-based company names and reviewed Khmer templates for the current hardware. If another model is approved, compare [Gemma 3 4B](https://ollama.com/library/gemma3:4b) at short context with Qwen unloaded. It is a multilingual candidate of similar scale. Measure memory use, startup time and native-speaker judgments on unseen questions before choosing it. No additional model was downloaded or benchmarked.

## Reproduction
Start the installed local runtime as described in docs/v5/installation.md. Stop other processes using the main Qdrant directory before replaying. Archive reports/v5_1/live.jsonl to start a fresh benchmark because scripts.v51_eval resumes records already present. Run python -m scripts.v51_eval followed by python -m scripts.v51_retrieval using the project interpreter. Use V5_LIVE=1 for the opt-in pytest check. Run tests/browser/verify_local_assistant_v5_1.py against a local Uvicorn instance on port 8135. The browser scripts use installed Chrome. Test observations and API timing are local and may vary.