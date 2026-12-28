# SmartRobor AI V7.5.0 — Recommendation & Decision-Support Research Report

**Version:** `V7.5.0` (Baseline Runtime Preserved: `V7.3.1` · ML Research Baseline Preserved: `V7.4.1`)  
**Profitability Prediction Status:** `DISABLED` (historical ISBS 2024 models remain research-only after geographic holdout failure)  
**Evaluation Dataset Label:** `SYNTHETIC_EVALUATION` (`250` profiles across all `25` Cambodian jurisdictions and 10 budget tiers)

---

## 1. Executive Summary (English & ភាសាខ្មែរ)

SmartRobor AI V7.5.0 upgrades the platform into an explainable, 10-stage, 15-factor business recommendation and financial decision-support system tailored to Cambodian entrepreneurs. Rather than predicting unverified business profitability, V7.5 strictly enforces hard financial and operational eligibility constraints, computes transparent factor contributions over **29 documented Cambodian business opportunity profiles** (anchored in the preserved **115-category taxonomy**), grounds location context in **18,134 OpenStreetMap POIs**, **30,874 Ministry of Commerce registered companies** (`120,009` activities, strictly without fabricated GPS), and **NIS Economic Census 2022** (`753,670` establishments across 25 jurisdictions), and runs deterministic `Decimal` financial stress tests.

**សេចក្តីសង្ខេបជាភាសាខ្មែរ៖** SmartRobor AI V7.5.0 គឺជាប្រព័ន្ធជំនួយការសម្រេចចិត្ត និងណែនាំអាជីវកម្ម ១០ ដំណាក់កាល ដែលវាយតម្លៃលើកត្តា ១៥ ដោយតម្លាភាព ដោយគោរពលក្ខខណ្ឌហិរញ្ញវត្ថុជាអាទិភាព ការពារប្រាក់បម្រុងគ្រាអាសន្ន និងមិនបង្ហាញពិន្ទុភាពសមស្របជាប្រូបាប៊ីលីតេជោគជ័យ ឬធានាប្រាក់ចំណេញឡើយ។

---

## 2. 10-Stage Recommendation Pipeline & 15-Factor Formula

```
Stage 1: Profile Validation & Provenance (USER_PROVIDED / USER_CONFIRMED / DERIVED / SYSTEM_ASSUMPTION / UNKNOWN)
  -> Stage 2: Candidate Retrieval (29 documented profiles within 115-category taxonomy)
  -> Stage 3: Hard Eligibility Constraints (ELIGIBLE / CONDITIONALLY_ELIGIBLE / INSUFFICIENT_INFORMATION / INELIGIBLE)
  -> Stage 4: 15-Factor Explainable Suitability Scoring (normalized [0,1], zero inflation for missing inputs)
  -> Stage 5: Market & Geographic Evidence (25 provinces + 500m/1km/3km/5km/10km GPS radius)
  -> Stage 6: Deterministic Decimal Financial Feasibility (Conservative / Base / Optimistic + 7 What-Ifs)
  -> Stage 7: 12-Category Explainable Risk Assessment (BUSINESS_RISK vs DATA_UNCERTAINTY)
  -> Stage 8: Diversity-Aware Top-N Ranking (0% duplicate rate)
  -> Stage 9: Bilingual Explanation & RAG Source Attribution
  -> Stage 10: Final Factual & Financial Validation Gate
```

### Formula

$$
\text{Suitability Score} = 100 \times \frac{\sum_{i \in A} w_i \cdot s_i}{\sum_{i \in A} w_i}, \quad s_i \in [0, 1], \quad \sum_{i=1}^{15} w_i = 100
$$

Where $A$ is the set of factors backed by available user or observed data. Unavailable factors contribute $0$ weight (never imputed upward), while `evidence_coverage_pct` $= \sum_{i \in A} w_i$ explicitly reports what share of the model is evidenced.

### Orthogonal Financial Dimensions (Zero Double Counting)
- **`budget_compatibility` (14%):** Initial startup capital coverage (`available_capital / startup_cost`).
- **`working_capital_adequacy` (8%):** Post-launch operating runway (`post_startup_cash / recommended_working_capital`).
- **`financial_resilience` (6%):** Emergency reserve protection, maximum acceptable loss alignment, and monthly operating budget cushion.

---

## 3. Automated Evaluation Results (`250` Synthetic Profiles)

| Automated Metric | Target | Measured Result (V7.5.0) | Status |
|---|---|---|---|
| Distinct Synthetic Test Profiles | >= 200 | **250** (25 provinces × 10 budgets) | Verified |
| Budget Constraint Compliance | 100% | **100.0%** | Passed |
| Hard Constraint Compliance | 100% | **100.0%** | Passed |
| Duplicate Recommendation Rate | 0% | **0.0%** | Passed |
| Deterministic Ranking Stability (50 re-runs) | 100% | **100.0%** | Passed |
| Financial Calculation Consistency | 100% | **100.0%** (26/26 suite passed) | Passed |
| Missing Evidence Handling | 100% | **100.0%** | Passed |
| Explanation Consistency (Non-Probability) | 100% | **100.0%** | Passed |
| Source Attribution for Factual Claims | 100% | **100.0%** | Passed |
| Geographic Fallback Validity | 100% | **100.0%** | Passed |
| Mean Distinct Sectors in Non-Empty Top-5 | Diverse | **3.167** | Measured |
| Mean / Median / P95 Recommendation Latency | Low | **358.33 / 289.14 / 441.26 ms** | Measured |
| Weight Sensitivity (+/-20% Mean Top-5 Jaccard) | Stable | **1.0000** (Top-1 stability: 83.3%) | Measured |

> **Important Methodological Note:** Automated rule compliance measures engineering correctness and constraint integrity — it is **NOT** independent human relevance validation.

---

## 4. Independent Human Evaluation Status (Unfabricated)

| Human Evaluation Metric | Target | Current Status | Instrument |
|---|---|---|---|
| Precision@5 | >= 80% | **NOT EVALUATED** | `reports/v7_5/human_evaluation_template.xlsx` |
| Recall@5 | Complete judgments | **NOT EVALUATED** | `reports/v7_5/human_evaluation_template.xlsx` |
| NDCG@5 | >= 0.80 | **NOT EVALUATED** | `reports/v7_5/human_evaluation_template.xlsx` |
| Business Suitability (1–5) | >= 4.0 | **NOT EVALUATED** | `reports/v7_5/human_evaluation_template.xlsx` |
| Explanation Usefulness (1–5) | >= 4.0 | **NOT EVALUATED** | `reports/v7_5/human_evaluation_template.xlsx` |
| Khmer Language Quality (1–5) | >= 4.0 | **NOT EVALUATED** | `reports/v7_5/human_evaluation_template.xlsx` |
| User Satisfaction (1–5) | >= 4.0 | **NOT EVALUATED** | `reports/v7_5/human_evaluation_template.xlsx` |

---

## 5. Verified Cambodian Dataset Coverage & Limitations

- **MoC Company Registry (`datasets/v4/directory.sqlite`):** `30,874` registered companies, `120,009` activities, 25 provinces, `has_gps = False`, operating status unverified.
- **OpenStreetMap Cambodia (`datasets/v4/directory.sqlite`):** `18,134` mapped POIs with GPS across 25 provinces (urban-skewed; sparse in rural provinces such as Mondul Kiri, Ratanak Kiri, Oddar Meanchey).
- **NIS Economic Census 2022:** `753,670` establishments across all 25 provinces (macro context only — never local customer demand).
- **World Bank ISBS 2024:** `1,515` valid interviews across 4 cities (operating enterprises; profitability ML prediction remains **DISABLED** per V7.4.1 LOCO verification).
- **Startup Financial Templates:** `12` V2/V6 simulated USD templates + `17` Phase-3 documented illustrative assumptions = `29` structured profiles (`0` independently field-verified startup price surveys).

---

## 6. Generated Figures
- `reports/v7_5/figures/fig01_15_factor_weights.png` (and `.svg`)
- `reports/v7_5/figures/fig02_eligibility_and_diversity_by_budget.png` (and `.svg`)
- `reports/v7_5/figures/fig03_geographic_coverage_osm_vs_moc.png` (and `.svg`)
- `reports/v7_5/figures/fig04_weight_sensitivity_stability.png` (and `.svg`)
- `reports/v7_5/figures/fig05_financial_what_if_impact.png` (and `.svg`)
