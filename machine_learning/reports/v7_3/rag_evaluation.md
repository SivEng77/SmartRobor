# SmartRobor AI V7.3 — Hybrid RAG & Grounding Evaluation

## 1. Pipeline Upgrades
- **Query Normalization:** Applies Khmer Unicode NFC normalization, zero-width character removal, spelling normalization, and bilingual Khmer/English term expansion before BM25 + Multilingual E5-Small (`384`-dim) hybrid retrieval and reranking.
- **Readable Citations (`100%` Developer Path Hygiene):** Scrubs raw repository paths (`datasets/v4/directory.sqlite`, `docs/v5/guide.json`, `src/...`) into clean human-readable Cambodian source titles with observation dates and explicit limitations.
- **Layer Separation & Conflict Notices:** Strictly separates MoC administrative registrations from OSM mapped physical storefronts and surfaces explicit notices when both layers appear.

## 2. Measured Retrieval Metrics (`reports/v7_3/rag_eval_summary.json`)
Evaluated on 12 traceable project-grounded queries (10 bilingual relevant EN/KM queries + 2 out-of-domain irrelevant queries; `K = 5`):
- **Recall@5:** `1.0000` (`100.0%`)
- **Precision@5:** `0.3767` (`37.7%`)
- **MRR:** `0.8700`
- **NDCG@5:** `0.8821`
- **Citation Hygiene Rate (zero leaked dev paths):** `1.0000` (`100.0%`)
- **Irrelevant Query Rejection Rate:** `0.5000` (`1/2` rejected; documented honestly as an open threshold tuning item requiring human relevance labels)
- **Measured Latency (Uvicorn `8172`):** Cold `6,403.90 ms` (first E5 load) → Warm P50 **`8.87 ms`**, Warm P95 **`9.35 ms`**, Warm P99 **`9.38 ms`**.

## 3. Honesty Note
These scores reflect traceable corpus-keyword grounding checks, **not** independent human relevance judgments. Independent human relevance annotation remains future research work.
