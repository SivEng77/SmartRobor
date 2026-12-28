# SmartRobor AI V7.6.0 — Conversational AI, Khmer NLP & Hybrid RAG Research Report
# របាយការណ៍ស្រាវជ្រាវប្រព័ន្ធសន្ទនា AI ភាសាខ្មែរ និង Hybrid RAG (V7.6.0)

**Generated:** 2026-12-26T15:35:29.670886+00:00
**Engine:** SmartRobor AI `7.6.0` (Runtime baseline: V7.5.1 | Research baseline: V7.4.1)
**Profitability Prediction:** **DISABLED** (`profitability_prediction_enabled = False`)
**Human Khmer Naturalness & User Satisfaction Rating:** **NOT EVALUATED** (blank instrument provided in `human_khmer_evaluation_template.xlsx`)

---

## 1. Executive Summary (សង្ខេបលទ្ធផលសំខាន់ៗ)

SmartRobor AI V7.6.0 upgrades the conversational intelligence, Khmer NLP, hybrid RAG retrieval, claim-level verification, and financial calculation trustworthiness of the thesis system while preserving all 217 legacy API paths (221 total), all 85 original datasets, all 44 original trained models, and all 164 prior notebooks (167 total after adding notebooks 165–167).

### Phase 1 Verified Fixes (V7.5.1 Audit Closure)
- **Issue A (Additional Capital Guidance):** Fixed in `src/v7_5/engine.py`. Across all **510** V7.5.1 regression + frozen holdout profiles (`422/510` covered = **82.75%**, `2007` total recommendations, **0** budget violations), `issue_a_min_additional_capital_violations = 0`. Eligible cases (`$100` → 5 eligible, `$300 + laptop` → 15 eligible) now cleanly report `$0.00` overall additional capital while conditional alternatives keep individual funding gaps.
- **Issue B (Zero-Import Independent Financial Oracle):** Built in `src/v7_6/independent_finance_ref.py` using pure Python `Decimal` with **zero imports** from production financial code. Passed **18/18 (100.0%)** scenarios (USD, KHR, owned equipment, home-based, unit-price × volume revenue). Shared-logic feasibility screening in V7.5.1 is now explicitly labeled `rule_based_feasibility_agreement`.
- **Issue C (Content-Inspecting Claim Verification):** Built in `src/v7_6/claim_verifier.py` and wired into `src/v7_5/evidence.py`. Inspects exact Census 2022 counts, MoC/OSM counts, Decimal values, and forbidden over-claims (e.g., MoC profitability/GPS, OSM guaranteed demand). Verification test suite: **12/12 (100.0%)**.

---

## 2. Conversational AI & Khmer NLP Evaluation (`n = 495`)

- **Dataset SHA-256:** `4068b2d227d849067ba5868d78c529080198cb6ee718e24b6f0ef56db3842c6d`
- **Split:** `347` dev / `148` frozen holdout (30%)
- **Overall 36-Intent Accuracy:** **99.8%** (Dev: **99.71%** | Frozen Holdout: **100.0%** | Macro F1: **99.81%**)
- **NLU Latency:** Mean `0.27 ms`, P95 `0.38 ms`

| Evaluation Bucket | Intent Accuracy |
|---|---:|
| `natural_khmer` | 100.00% |
| `informal_khmer` | 100.00% |
| `mixed_km_en` | 100.00% |
| `english` | 100.00% |
| `contextual_followup` | 98.00% |
| `ambiguous_contradictory` | 100.00% |

### Structured Entity & Negation Extraction

| Entity Group | TP | FP | FN | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|
| `investment_budget_numeric` | 298 | 4 | 0 | 98.7% | 100.0% | 99.3% |
| `currency_recognition` | 263 | 0 | 0 | 100.0% | 100.0% | 100.0% |
| `province_resolution` | 313 | 0 | 0 | 100.0% | 100.0% | 100.0% |
| `emergency_reserve` | 2 | 0 | 0 | 100.0% | 100.0% | 100.0% |
| `negation_exclusion` | 15 | 0 | 0 | 100.0% | 100.0% | 100.0% |
| `missing_currency_clarification` | 45 | 0 | 0 | 100.0% | 100.0% | 100.0% |

---

## 3. Multi-Turn Memory & HTTP Session Isolation (`50 Scenarios × 5 Turns = 250 Turns`)

- **Context Retention Rate:** **100.0%**
- **Hypothetical Non-Overwrite Preservation:** **100.0%**
- **Short Khmer/English Follow-Up Resolution:** **100.0%**
- **Explicit Correction Handling:** **100.0%**
- **End-to-End 5-Turn Task Completion:** **100.0%** (Mean 5-turn latency: `427.51 ms`)
- **HTTP FastAPI Session Isolation (`session_isolation_results.csv`):** **3/3** passed, **0** cross-session leaks (sequential, reset isolation, and 6-thread concurrent isolation).

---

## 4. Five-Method Bilingual Hybrid RAG Benchmark (`n = 150` Traceable Questions)

- **Structured Knowledge Base:** `278` deduplicated documents with full Phase-10 metadata, Multilingual E5-Small (`query:` / `passage:` prefixes), BM25Okapi, Reciprocal Rank Fusion (RRF), bilingual query expansion, and zero private microdata/credentials/backups.
- **Questions SHA-256:** `b62aac01470e6e9c4edbafe946da85b588631389aeb0f11681c063550acaea8d`

| Retrieval Method | Recall@1 | Recall@3 | Recall@5 | Precision@5 | MRR | NDCG@5 | Abstention Acc | Citation Hygiene | Mean Latency |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `bm25_only` | 96.2% | 99.2% | 99.2% | 55.6% | 97.7% | 97.0% | 20.0% | 100.0% | 1.15 ms |
| `dense_only` | 80.0% | 84.6% | 85.4% | 46.2% | 82.1% | 82.1% | 10.0% | 100.0% | 16.48 ms |
| `existing_hybrid` | 97.7% | 99.2% | 99.2% | 56.1% | 98.5% | 97.4% | 20.0% | 100.0% | 1.21 ms |
| `rrf_hybrid` | 89.2% | 93.8% | 95.4% | 56.5% | 91.2% | 90.8% | 100.0% | 100.0% | 20.61 ms |
| `rrf_filtered` | 89.2% | 93.8% | 95.4% | 47.7% | 91.2% | 90.5% | 100.0% | 100.0% | 9.88 ms |

---

## 5. Hardware Profile & Live Local Ollama (`qwen3:4b`) Performance

- **OS / Python:** `Windows-11-10.0.26300-SP0` / Python `3.12.10`
- **CPU / RAM:** `16` logical cores | `15.84 GB` RAM
- **GPU / VRAM:** `NVIDIA GeForce GTX 1660 Ti` (`6144 MB` total VRAM, `13 MB` used at benchmark time)
- Detailed TTFT, total latency, and tokens/sec measurements are saved in `performance_benchmark.csv`.

---

## 6. Honest Limitations & Future Work (ដែនកំណត់ និងការងារបន្ត)

1. **Human Khmer Evaluation (`NOT EVALUATED`):** Automated benchmarks cannot replace independent Cambodian human evaluation of Khmer phrasing naturalness, tone, and user satisfaction. A blank Excel instrument (`human_khmer_evaluation_template.xlsx`) is ready for thesis committee / student / entrepreneur grading.
2. **Startup Cost Evidence:** The catalog contains 12 simulated V6 templates (`SIMULATED`) and 40 documented illustrative profiles (`ILLUSTRATIVE_ASSUMPTION`), with **0 independently verified** Cambodian startup cost surveys.
3. **Startup Profitability Prediction Remains Disabled:** Per V7.4.1 cross-city validation (`LOCO pooled ROC-AUC = 0.2415`), SmartRobor never predicts or guarantees startup profit.
4. **Failed Cases Audit:** `7` total imperfect/failed cases across the 520 conversational cases and 150 `rrf_filtered` RAG queries are logged transparently in `failed_cases.csv`.
