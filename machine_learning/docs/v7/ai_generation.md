# SmartRobor AI V7 — Grounded AI Generation (Ollama Qwen3 4B + Hybrid RAG)

## 1. Division of Responsibility

| Deterministic Python Engine | Local Ollama `qwen3:4b` (Optional Narrative Polish) |
|---|---|
| Financial calculations, cash flow reconciliation, stress tests | Executive summary phrasing |
| Budget & reserve HTTP 422 validation | Business description & value proposition prose |
| Geographic Haversine distances (OSM only) | Problem & solution narrative |
| MoC / OSM / Census company counts | Marketing strategy summary |
| Recommendation ordering & SWOT evidence items | Conclusion & bilingual rewriting (EN/KH) |

## 2. Output Validation & Hallucination Prevention (`src/v7/services/llm_rag.py`)

Before any `qwen3:4b` output is accepted into a business plan section, `validate_narrative_output()` verifies:
1. Minimum length and non-empty response.
2. Zero prohibited phrases (`guaranteed profit`, `100% success`, `ធានាថា...ចំណេញ`, local file paths `D:\`, `datasets/`, `.sqlite`).
3. **Monetary number whitelist check:** Any `$`/`USD`/`KHR`/`៛` numeric figure emitted by the LLM must exist in the deterministic financial/census facts whitelist; invented numbers trigger immediate rejection and safe deterministic fallback.

## 3. Honest Telemetry & Offline Safety

Every section explicitly records `provider` (`"ollama"` or `"deterministic"`), `model` (`"qwen3:4b"` or `null`), `generation_mode` (`"llm"` or `"deterministic_fallback"`), `fallback_reason`, and `latency_ms`. SmartRobor never claims an LLM generated a deterministic template and operates fully offline when Ollama is unreachable.
