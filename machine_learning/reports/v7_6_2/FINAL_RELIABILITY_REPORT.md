# SmartRobor AI V7.6.2 — Authoritative Reliability, Bug-Fix & End-to-End Evaluation Report
# របាយការណ៍ផ្ទៀងផ្ទាត់ភាពជឿជាក់ ការជួសជុលកំហុស និងការសាកល្បងពេញលេញ (V7.6.2)

**Run ID:** `v762-20261227T051524Z-4118a3`  
**Timestamp (UTC):** `2026-12-27T05:15:24.905435+00:00`  
**Application Version:** `V7.6.2` (`V7.6.1`, `V7.6.0`, `V7.5.1`, `V7.5.0`, `V7.4.1`, `V7.3.1` preserved)  
**Model Version:** `qwen3:4b` (Local Ollama GPU) + `multilingual-e5-small` (CPU)  
**Config SHA-256:** `a2c046123bb16b4d...` · **Random Seed:** `42`  
**Startup Profitability Prediction:** **DISABLED** (`profitability_prediction_enabled = False`)  
**Human Evaluation (Khmer Naturalness / Answer Usefulness / User Satisfaction):** **NOT EVALUATED**

---

## 1. Confirmed Bugs Reproduced & Fixed (កំហុសពិតប្រាកដដែលរកឃើញ និងបានជួសជុល)

| Bug ID | Confirmed Issue | Root Cause | V7.6.1 Before | V7.6.2 Verified After |
|---|---|---|---|---|
| **BUG_V762_01** | `"I never want to run a bar or nightlife venue."` flipped into `preferred=["bar"]` | `_NEG_BEFORE_RE` omitted `"never want to run"` & multi-item negative clauses | `preferred=['bar'], excluded=[]` | `excluded=['bar'], preferred=[]` (**25/25 = 100.0%** negation & end-to-end exclusion compliance) |
| **BUG_V762_02** | `"I have between $650 and $950, keep $100 in reserve."` dropped `$100` reserve | `after` regex omitted `"in reserve"` & lacked `available_capital_min/max` | `reserve=0, avail=650` | `min=650, max=950, reserve=100, avail_min=550, avail_max=850` (**22/22 = 100.0%** financial edge cases) |
| **BUG_V762_03** | `REC_12` failed `skill_missing:mechanic` on `"motorcycle maintenance"` | `SKILL_PATTERNS_V76["mechanic"]` omitted `"motorcycle maintenance"` | `FAIL` | `PASS` (`skills=['mechanic']`, `eq=['motorbike']`) |
| **BUG_V762_04** | `REC_16` failed `eq_missing:laptop` on `"មានlaptopស្រាប់"` | `\blaptop\b` failed against Khmer letters (`\w`) | `FAIL` | `PASS` (Khmer+ASCII boundary-safe regex `(?<![A-Za-z])laptop(?![A-Za-z])`) |
| **BUG_V762_05** | `FIN_03` missed `$2.5 per cup` revenue (`$2,600`) & saved `2.5` as budget | `_UNIT_PRICE_RE` only matched number AFTER `"per cup"` | `FAIL (rev_missing:2600.0)` | `PASS` (`monthly_revenue=2600.0`, full unit-cost & fixed-cost P&L cascade verified) |
| **BUG_V762_06** | Stale report mismatch: `multi_turn_scenarios` had 3 fails vs `failed_cases.csv` had 4 | Partial refresh after Kep fix skipped regenerating `failed_cases.csv` | Inconsistent files | **Single authoritative run `v762-20261227T051524Z-4118a3`** (`Passed + Failed + Skipped == Total` verified across all 7 modules) |
| **BUG_V762_07** | RAG 15 misses & 4 failed abstentions (`Recall@5=88.86%`, `Abst=90.0%`) | Missing catalog bilingual synonyms, Khmer 3-gram noise, missing PII/foreign scope guard | `Orig260 Recall@5=88.86%`, `Abst=90.0%` | **`Orig260 Recall@5=95.15%`, `Abst=100.00%`** · **`Unseen Frozen 60 Recall@5=87.78%`, `Abst=100.00%`** |
| **BUG_V762_08** | `CLM_13` honest abstention misclassified as `UNSUPPORTED` | Disclaimer regex omitted `"unavailable"` | `17/18 (94.44%)` | **`24/24 (100.0%)`** (`CLM_13 = INSUFFICIENT_EVIDENCE`, 7 canonical classes verified) |

---

## 2. Single-Run Accounting Verification (`Passed + Failed + Skipped == Total`)

| Evaluation Module | Total | Passed | Failed | Skipped | Pass Rate |
|---|---:|---:|---:|---:|---:|
| Negation & End-to-End Exclusion (`negation_evaluation.csv`) | 25 | 25 | 0 | 0 | 100.0% |
| Financial Edge Cases (`financial_edge_cases.csv`) | 22 | 22 | 0 | 0 | 100.0% |
| Independent Zero-Import Financial Oracle (22 Scenarios) | 22 | 22 | 0 | 0 | 100.0% |
| Frozen Independent Challenge Set (`conversation_challenge_results.csv`) | 150 | 143 | 7 | 0 | 95.33% |
| 100 Distinct Multi-Turn Scenarios (`multi_turn_state_validation.csv`) | 100 | 99 | 1 | 0 | 99.0% |
| 24-Check Claim Verification (`claim_verification.csv`) | 24 | 24 | 0 | 0 | 100.0% |
| 510-Profile Recommendation Regression (`recommendation_regression.csv`) | 510 | 510 | 0 | 0 | 100.0% (`82.75%` coverage, `0` violations) |
| Real End-to-End API + Live Ollama (`live_end_to_end_evaluation.csv`) | 100 | 100 | 0 | 0 | 100.0% |

---

## 3. Conversation Benchmarks: Historical 734 vs Frozen Unseen 150 Challenge Set

- **Historical 734 Cases (Rules-Only):** Strict Accuracy **`96.59%`** (`95% CI [95.02, 97.68]`), Frozen Holdout (`n=232`) **`96.12%`**, Macro F1 **`93.56%`**.
- **Frozen Independent 150-Case Challenge Set (`SHA-256 3080105bdb6089e5...`, `0` overlap with V7.6.1):**
  - Overall Pass Rate: **`143/150 (95.33%)`**
  - Intent Accuracy: **`97.33%`** · Entity Assertion Accuracy: **`98.56%`**
  - By Category: {"ambiguous_context": 100.0, "financial_calculation": 90.0, "financial_range_reserve": 96.67, "geographic_correction": 100.0, "insufficient_evidence": 90.0, "negation_exclusion": 96.0, "profile_correction": 100.0, "skill_equipment": 90.0}

---

## 4. Corrected 6-Retriever RAG Evaluation (Original 260 vs Frozen Challenge 60)

*(All relevance judgments are `AUTOMATED_CATALOG_DERIVED`; human-reviewed relevance judgments remain `NOT EVALUATED`.)*

| Dataset | Method | Hit@1 | Hit@3 | Hit@5 | Precision@5 | True Recall@5 | MRR | Graded NDCG@5 | Correct Abstention | Mean ms |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `original_260` | `bm25_only` | 88.2% | 94.5% | 96.8% | 22.4% | **85.45%** | 91.8% | 84.4% | **15.0%** | 1.25 |
| `original_260` | `dense_only` | 73.6% | 84.5% | 87.3% | 19.8% | **77.12%** | 79.1% | 74.2% | **7.5%** | 16.9 |
| `original_260` | `existing_hybrid` | 92.3% | 95.9% | 98.6% | 23.1% | **87.73%** | 94.7% | 87.2% | **15.0%** | 1.55 |
| `original_260` | `rrf_hybrid` | 86.4% | 95.9% | 99.1% | 21.6% | **84.39%** | 91.2% | 82.7% | **90.0%** | 22.77 |
| `original_260` | `rrf_filtered` | 92.7% | 96.8% | 100.0% | 25.7% | **95.15%** | 95.4% | 93.7% | **100.0%** | 10.78 |
| `original_260` | `rrf_v762` | 92.7% | 96.8% | 100.0% | 25.7% | **95.15%** | 95.4% | 93.7% | **100.0%** | 10.55 |
| `frozen_challenge_60` | `bm25_only` | 82.2% | 86.7% | 88.9% | 20.9% | **77.78%** | 85.0% | 73.0% | **0.0%** | 1.23 |
| `frozen_challenge_60` | `dense_only` | 64.4% | 71.1% | 75.6% | 17.3% | **65.56%** | 68.9% | 60.2% | **6.7%** | 17.37 |
| `frozen_challenge_60` | `existing_hybrid` | 84.4% | 88.9% | 88.9% | 20.4% | **76.67%** | 86.7% | 73.6% | **0.0%** | 1.33 |
| `frozen_challenge_60` | `rrf_hybrid` | 80.0% | 88.9% | 88.9% | 18.2% | **71.11%** | 84.1% | 71.3% | **80.0%** | 21.31 |
| `frozen_challenge_60` | `rrf_filtered` | 84.4% | 88.9% | 88.9% | 24.9% | **87.78%** | 86.7% | 83.3% | **100.0%** | 8.4 |
| `frozen_challenge_60` | `rrf_v762` | 84.4% | 88.9% | 88.9% | 24.9% | **87.78%** | 86.7% | 83.3% | **100.0%** | 8.2 |

---

## 5. Real End-to-End FastAPI + Local Ollama `qwen3:4b` Evaluation (`n = 100` New Questions)

Executed through the exact dashboard API endpoint `POST /api/v7_6/chat`:
- **Pipeline Correctness (end-to-end intent + entities + memory + tools + validation):** **`100/100 (100.0%)`**
- **Generation Mode Breakdown (fallbacks NEVER counted as LLM successes):**
  - `LLM_GENERATED`: **`61`** / `80` LLM-invoked questions (**`76.25%`**)
  - `FALLBACK_RESPONSE`: **`2`**
  - `DETERMINISTIC_GROUNDED` (pure arithmetic / clarification / multi-turn state turns): **`37`**
- **Latency & Hardware (`NVIDIA GeForce GTX 1660 Ti`, VRAM `2760/6144 MB`):**
  - Streaming TTFT: mean **`163.15 ms`** (P95 **`181.76 ms`**)
  - Full E2E API + Ollama latency: mean **`5916.49 ms`** (P50 `6267.61 ms`, P95 `9894.03 ms`)
  - Deterministic E2E API latency: mean **`21.75 ms`** (P95 `77.93 ms`)
  - Tokens recorded: `41,003` prompt / `15,880` completion

---

## 6. Honest Remaining Limitations & Readiness Decision

1. **Human Evaluation (`NOT EVALUATED`):** Independent Cambodian human evaluation of Khmer naturalness, answer usefulness, and user satisfaction has not been conducted yet.
2. **Unseen Retrieval Challenge Recall@5:** While `rrf_v762` reaches **`95.15%`** Recall@5 (`100%` abstention) on the original 260 benchmark, on the genuinely unseen frozen 60-query challenge set it achieves **`87.78%`** Recall@5 (`100.0%` abstention) — transparently reported `2.22%` below the `90%` aspirational target without modifying any reference labels.
3. **Zero Verified Field Cost Templates & Disabled Profitability ML:** All 52 business opportunities remain `12` `SIMULATED` + `40` `ILLUSTRATIVE_ASSUMPTION`; startup profitability prediction stays **DISABLED**.
4. **Readiness Decision:** **READY FOR CONTROLLED HUMAN EVALUATION** (NOT declared production-ready until controlled Cambodian human evaluation and field startup-cost verification are completed).
