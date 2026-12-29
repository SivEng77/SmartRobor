# SmartRobor AI V7.2 — RAG Grounding & Anti-Prompt-Injection Evaluation

## 1. Retrieval Architecture & Operational Verification

- **Embedding Model:** `intfloat/multilingual-e5-small` (384-dim, local `models/v5/e5/model.safetensors`, zero paid APIs).
- **Lexical + Semantic Hybrid Reranking:** BM25Okapi + E5 cosine matrix + bilingual Khmer/English query expansion + lexical overlap reranker with explicit minimum relevance thresholds (`min_vector=0.80`, `min_hybrid=0.35`, `min_overlap=0.15`).
- **Measured Latency:** Cold first query `7,338.75 ms` (model load) → warm **P50 `5.13 ms`**, **P95 `26.57 ms`**, **P99 `28.01 ms`**.
- **Deduplication & Off-Topic Gating:** Deduplicates by `document_id` and normalized text prefix; out-of-domain queries (e.g., sports/football) cleanly return `insufficient_evidence: True` with `0` irrelevant citations.

## 2. V7.2 Security & Anti-Hallucination Hardening

1. **Prompt Injection Neutralization (`src/v6_6/rag.py::sanitize_retrieved_text`):** Strips embedded adversarial override patterns (`ignore previous instructions`, `disregard rules`, `system: override`, `<|im_start|>`, `<think>...</think>`) from retrieved text and untrusted user instructions before LLM prompting (`4/4` adversarial attacks neutralized in Notebook 137 & `test_bug09_prompt_injection_and_think_tags_neutralized`).
2. **Internal Reasoning Strip:** `<think>...</think>` reasoning blocks are stripped unconditionally before validation and never surfaced in UI/API outputs.
3. **Tenant- and Version-Scoped Caching (`BUG-12`):** `section_cache_key()` includes `owner_id`, `project_id`, and `project_version`, eliminating cross-user or stale-profile cache reuse.
4. **MoC vs OSM Separation:** Registered MoC companies (`30,874`, zero GPS) are never mixed with OSM mapped locations (`18,134`) and never assigned synthetic coordinates or distances.
