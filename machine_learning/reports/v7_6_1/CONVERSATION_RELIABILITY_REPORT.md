# SmartRobor AI V7.6.1 — Conversational Reliability, Corrected RAG & Live Qwen3 Evaluation Report
# របាយការណ៍ផ្ទៀងផ្ទាត់ភាពជឿជាក់នៃប្រព័ន្ធសន្ទនា AI ភាសាខ្មែរ RAG និង Qwen3 ផ្ទាល់ (V7.6.1)

**Generated:** 2026-12-26T16:27:18.538789+00:00  
**Version:** `V7.6.1` (V7.6.0, V7.5.1, V7.5.0, V7.4.1 & V7.3.1 baselines preserved)  
**Startup Profitability Prediction:** **DISABLED** (`profitability_prediction_enabled = False`)  
**Human Evaluation (Khmer Naturalness / Usefulness / Satisfaction):** **NOT EVALUATED**

---

## 1. Confirmed V7.6.0 Audit Problems & Verified Corrections (បញ្ហាដែលរកឃើញ និងការកែតម្រូវ)

1. **Khmer Financial Range & Compound Magnitude Parsing:** Fixed `"ខ្ញុំមានដើមទុនចន្លោះ ៥០០ និង ៨០០ ដុល្លារ"` (was `investment_budget=800, qualifier="exact"` → now `budget_min=500, budget_max=800, qualifier="range", currency="USD"`, lower bound conservative floor `500`, upper bound NEVER assumed confirmed) and compound magnitudes (`"ខ្ញុំមាន ២លាន ៥សែនរៀល"` → `2,500,000 KHR`, `"$1.5k"` → `1,500 USD`, `"2.5M KHR"` → `2,500,000 KHR`). Range benchmark: **`22/22 (100.0%)`**.
2. **Negations, Contrasts, Historical Statements & Corrections:** Fixed negated corrections (`មិនមែន៣០០០ទេ គឺ៣០០` → `300`, `មិនមែនភ្នំពេញទេ ខ្ញុំនៅសៀមរាប` → `Siem Reap`), contrast clauses (`តែមិនចង់ជួលផ្ទះទេ`, `មិនមានម៉ូតូទេ តែមានកង់`), historical stopped ventures (`ធ្លាប់លក់អនឡាញ តែឥឡូវឈប់ហើយ`), and explicit return to confirmed profile (`ត្រឡប់ទៅគម្រោងនៅភ្នំពេញវិញ`).
3. **7-Layer Conversation Memory & 80 Distinct Long Scenarios:** Upgraded to 7 explicit layers with per-field metadata (`value`, `source_message`, `updated_at`, `confirmation_status`, `is_hypothetical`, `previous_value`). Replaced 25 repeated combos with **`80` genuinely distinct scenarios** (`593` total turns, `24` with `10+` turns, `5` with `20` turns): **`77/80 (96.25%)`** (100% on 20-turn marathons, profile corrections, hypotheticals, comparisons, planning, ambiguous, and reset/isolation).
4. **Conversation Dataset Expansion & Exact Count Integrity:** Preserved all `495` V7.6.0 cases + added `239` genuinely diverse new cases = **`734` unique cases** (`0` exact duplicates, `0` dev/holdout overlap, all `36/36` intents covered, SHA-256 `e296f96808508810...`).
5. **Corrected Entity Annotation Audit, Strict FP Metrics & Real Substring Bug Fixed:** Audited all `25` V7.6.0 discrepancies (`19` province, `4` currency, `2` reserve) against raw messages in `entity_annotation_audit.csv` and enforced strict `PRESENT` / `ABSENT` / `NOT_ANNOTATED` scoring (unexpected extractions on `ABSENT` rows counted strictly as False Positives) with 95% Wilson CIs. This strict audit directly uncovered and fixed a genuine Khmer substring bug in `src/v6_6/khmer_nlu.py` where `កែប` (`Kep`) falsely matched inside `កែប្រែ` (`modify/correct`) on `CONV_0107` — raising `province` extraction to **`406/406` (`100.0%` Precision, `100.0%` Recall, `0` FP, `0` FN)**!
6. **Corrected RAG Evaluation (Keyword Hit@5 vs True Document-ID Recall@5 & Graded NDCG@5):** Expanded `150 → 260` queries (`220` answerable + `40` out-of-scope abstention) with independent catalog-derived Document-ID grades (`0`–`3`).
7. **Real Live Ollama `qwen3:4b` Evaluation (`n = 100`):** Executed `100` live representative questions (`40` KM, `20` mixed, `15` EN, `15` financial, `10` unanswerable) on local **NVIDIA GeForce GTX 1660 Ti (`6,144 MB` VRAM)**: **`99/100 (99.0%)` `LLM_GENERATED`**, mean TTFT **`641.2 ms`** (P50 `619.19 ms`), mean total **`2276.22 ms`**, **`58.85 tok/s`**.

---

## 2. Intent Classification 3-Mode Comparison (`n = 734` Unique Cases)

| Mode | All Acc (Strict) | All Acc (Context-Valid) | Frozen Holdout Acc (`n=232`) | Macro F1 | Weighted F1 |
|---|---:|---:|---:|---:|---:|
| **A: Deterministic Rules** | 96.73% | 96.87% | 96.12% | 93.65% | 96.93% |
| **B: Dense E5 Semantic Only** | 44.01% | 44.01% | 43.1% | 10.27% | 32.75% |
| **C: Hybrid Rules + E5 Fallback** | 95.91% | 96.05% | 96.12% | 90.5% | 95.52% |

---

## 3. Corrected Entity Extraction Metrics (Strict FP Counting & 95% Wilson CIs)

| Entity Field | Present | Explicit Absent | Excluded (Unannotated) | TP | FP | FN | Precision | Recall | F1 | Recall 95% CI |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `investment_budget` | 368 | 169 | 197 | 366 | 7 | 2 | 98.12 | 99.46 | 98.79 | [98.04, 99.85] |
| `budget_min` | 11 | 228 | 495 | 11 | 0 | 0 | 100.0 | 100.0 | 100.0 | [74.12, 100.0] |
| `budget_max` | 14 | 225 | 495 | 14 | 0 | 0 | 100.0 | 100.0 | 100.0 | [78.47, 100.0] |
| `currency` | 346 | 388 | 0 | 346 | 1 | 0 | 99.71 | 100.0 | 99.86 | [98.9, 100.0] |
| `emergency_reserve` | 15 | 719 | 0 | 14 | 0 | 1 | 100.0 | 93.33 | 96.55 | [70.18, 98.81] |
| `province` | 406 | 328 | 0 | 406 | 0 | 0 | 100.0 | 100.0 | 100.0 | [99.06, 100.0] |
| `district` | 0 | 0 | 734 | 0 | 0 | 0 | NOT_APPLICABLE | NOT_APPLICABLE | NOT_APPLICABLE | SMALL_N_OR_UNANNOTATED |
| `business_interest` | 0 | 0 | 734 | 0 | 0 | 0 | NOT_APPLICABLE | NOT_APPLICABLE | NOT_APPLICABLE | SMALL_N_OR_UNANNOTATED |
| `existing_equipment` | 15 | 0 | 719 | 14 | 0 | 1 | 100.0 | 93.33 | 96.55 | [70.18, 98.81] |
| `unavailable_equipment` | 11 | 233 | 490 | 11 | 0 | 0 | 100.0 | 100.0 | 100.0 | [74.12, 100.0] |
| `existing_skills` | 11 | 0 | 723 | 11 | 0 | 0 | 100.0 | 100.0 | 100.0 | [74.12, 100.0] |
| `missing_skills` | 9 | 235 | 490 | 9 | 1 | 0 | 90.0 | 100.0 | 94.74 | [70.09, 100.0] |
| `business_exclusions` | 13 | 231 | 490 | 11 | 0 | 2 | 100.0 | 84.62 | 91.67 | [57.77, 95.67] |
| `time_availability` | 0 | 0 | 734 | 0 | 0 | 0 | NOT_APPLICABLE | NOT_APPLICABLE | NOT_APPLICABLE | SMALL_N_OR_UNANNOTATED |
| `operating_mode` | 7 | 0 | 727 | 6 | 1 | 1 | 85.71 | 85.71 | 85.71 | [48.69, 97.43] |

---

## 4. Corrected 5-Method Bilingual RAG Metrics (`n = 260`, Keyword Hit@5 vs True Doc-ID Recall@5 & Graded NDCG@5)

| Retriever Method | Keyword Hit@5 (Legacy) | Doc Hit@1 | Doc Hit@5 | Precision@5 (K=5) | True Doc-ID Recall@5 | MRR | Graded NDCG@5 | Correct Abstention | Mean Latency |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `bm25_only` | 98.2% | 88.2% | 96.8% | 22.4% | 85.5% | 91.8% | 84.4% | 15.0% | 1.28 ms |
| `dense_only` | 87.7% | 73.6% | 87.3% | 19.8% | 77.1% | 79.1% | 74.2% | 7.5% | 16.36 ms |
| `existing_hybrid` | 98.6% | 92.3% | 98.6% | 23.1% | 87.7% | 94.7% | 87.2% | 15.0% | 1.32 ms |
| `rrf_hybrid` | 92.7% | 79.5% | 93.2% | 20.4% | 78.6% | 84.7% | 76.3% | 90.0% | 20.47 ms |
| `rrf_filtered` | 92.7% | 80.5% | 93.2% | 24.4% | 88.9% | 85.3% | 84.6% | 90.0% | 9.76 ms |

---

## 5. Independent Financial Oracle, Claim Validation & 510-Profile Regression

- **Independent Zero-Import Financial Reference Oracle (`financial_reference_validation.csv`):** **`22/22 (100.0%)`** (`oracle_imports_production_code = False`).
- **12-Category Claim & Hallucination Validation (`claim_level_validation.csv`):** **`17/18 (94.44%)`**.
- **510-Profile V7.5.1 Recommendation Regression:** **`422/510 (82.75%)`**, `2007` recs, **`0`** budget violations, **`0`** Issue A violations.
- **Transparent Failed Cases (`failed_cases.csv`):** `48` total imperfect/fallback rows logged without omission.

---

## 6. Honest Remaining Limitations (ដែនកំណត់ស្រាវជ្រាវ)

1. **Human Evaluation (`NOT EVALUATED`):** Khmer naturalness, answer usefulness, and user satisfaction require independent Cambodian human reviewers (`reports/v7_6/human_khmer_evaluation_template.xlsx`).
2. **Synthetic & Catalog-Derived Benchmarks:** Automated evaluation scores on synthetic/authored benchmarks demonstrate engineering reliability, not real-world wild user accuracy.
3. **Zero Verified Field Cost Templates:** Startup cost estimates remain `12` `SIMULATED` + `40` `ILLUSTRATIVE_ASSUMPTION` (`0` independently verified Cambodian market surveys).
4. **Startup Profitability Prediction Remains Disabled:** Per V7.4.1 cross-city LOCO failure (`0.2415` pooled ROC-AUC).
5. **Honest Unmet Aspirational Targets:** On the harder `260`-query graded Document-ID RAG benchmark, `rrf_filtered` achieves **`88.86%`** True Document-ID `Recall@5` (`1.14%` below a `90%` aspirational target; `Doc Hit@5 = 93.18%`, `Correct Abstention = 90.0%`), and `claim_level_validation` achieves `17/18` (`94.44%`). No benchmark questions or labels were altered to chase targets.
