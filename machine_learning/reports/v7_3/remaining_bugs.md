# SmartRobor AI V7.3 — Remaining Unresolved Bugs & Known Edge Gaps

Passing all 444 automated tests and 2,000 synthetic profile checks does **not** prove the software is bug-free. The following verified edge gaps remain intentionally open or deferred beyond V7.3:

1. **Out-of-Domain RAG Irrelevant Query Rejection (`50%` on 2 adversarial queries):** In `reports/v7_3/rag_eval_summary.json`, one of two out-of-domain English queries still returned a low-confidence lexical/semantic match above the current threshold (`irrelevant_rejection_rate = 0.50`, `precision_at_5 = 0.3767`). Tightening the reranked cutoff requires an independently judged human relevance set to avoid hurting Khmer Recall@5 (`1.000`).
2. **Complex Khmer Double-Negations & Rare Colloquial Slang:** Although all 16 Phase 3 utterances and 520 synthetic evaluation utterances achieved `100%` on automated rules, unseen colloquial double-negations or regional dialect abbreviations outside the benchmark can still misparse.
3. **Cold First-Query RAG Embedding Latency (`6,403.90 ms`):** First `reranked` query lazily loads `intfloat/multilingual-e5-small` into CPU RAM (`6.40 s` cold → `8.87 ms` warm P50). Background pre-warming on startup is optional to keep local dev server boot fast.
4. **Live `qwen3:4b` Khmer Fluency Nuance:** Structured JSON eliminates English CoT leaks, but a 4B quantized local model occasionally produces slightly formal or wordy Khmer phrasing; independent native-Khmer human grading has not yet been executed.
5. **Zero Independently Verified Startup Cost Templates (`0 / 115`):** `12` categories use illustrative `SIMULATED` USD templates and `103` remain `UNKNOWN` (supported via the 10 reusable `USER_PROVIDED` business-model calculators) until real Cambodian field surveys are collected.
6. **166 Pending MoC ↔ OSM Entity-Matching Pairs:** All 166 pairs remain `pending` independent human review (`auto_approvals_performed = 0`).
7. **Startup Profitability Prediction Remains Disabled:** Deduplicated 4-city ISBS LOCO validation still fails due to geographic base-rate confounding; real longitudinal startup outcome data does not yet exist.
8. **Legacy V7.2 Server Process on Port `8171`:** Port `8171` was left running untouched per project continuity rules; V7.3 runs live on port `8172`.
