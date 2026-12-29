# SmartRobor AI V6.6 — Recommendation Methodology

## 1. Problems Identified in V6 / V6.5

1. **Recommendation count truncation bug:** `src/v6/advisor.py` iterated `for r in rows[:2]`, explaining only two businesses even when 3+ cards were rendered. `Choice.top_n` omitted `1` and `2`.
2. **Scoring collapse to capital surplus:** In `src/v6/engine.py`, four of eight weight keys (`location`, `competition`, `market`, `time`) were left `None`. For a profile with `$5,000` budget, `$1,000` reserve, and province `Battambang`, only `factors["budget"] = spare / available` was non-null, yielding scores equal to exact remaining budget percentage: Fast Food `19.25/100`, Clothing Shop `18.50/100`, Coffee Shop `5.50/100`.

## 2. Five-Layer V6.6 Decision Architecture (`src/v6_6/scoring.py`)

V6.6 strictly separates:
1. **Hard Eligibility Rules:** Reserve protection (`reserve <= budget`, enforced at HTTP 422), capital adequacy (`funding_gap == 0`), user exclusions (including Khmer/English sector expansion such as `មិនចង់លក់ម្ហូបអាហារ`), business type compatibility, rent limit, minimum space, and operating capacity.
2. **Multi-Factor Suitability Score (0–100):** Weighted normalized sum across *available* non-double-counted factors (`config/v66.json`):

| Factor | Weight | Behavior |
|---|---:|---|
| `financial_feasibility` | 18 | Smooth concave sufficiency curve `0.50 + 0.50*(1 - exp(-2.2 * (avail/req - 1)))` |
| `preferences` | 14 | Direct match (1.0), same sector (0.65), mismatch (0.20), or `None` if unstated |
| `skills` | 12 | Bilingual skill/synonym overlap (IT, barista, cooking, retail, mechanic, etc.) |
| `experience` | 8 | Experience years vs category complexity benchmark |
| `working_hours` | 8 | Weekly hours + schedule (`part-time`, `evening`, `student`) compatibility |
| `business_complexity` | 6 | Complexity tier vs team size, risk tolerance & stated complexity (orthogonal to raw years) |
| `equipment_premises` | 8 | Owned property lease-risk reduction + existing equipment overlap |
| `location_compatibility` | 8 | Administrative province scale fit & coordinate precision (NOT demand) |
| `market_evidence` | 6 | Neutral context presence capped at `0.55` (never treats unknown demand as high) |
| `competition_evidence` | 6 | Balanced inverted-U OSM presence (0 mapped peers = `0.45`, NOT `1.0`) |
| `financial_sustainability` | 6 | Household disposable income + spare capital vs fixed-cost horizon |

3. **Evidence Coverage (%):** Sum of weights of non-null factors, paired with explicit `available_factors` and `unavailable_factors` arrays.
4. **Data Confidence (`LOW` / `PRELIMINARY` / `MODERATE`):** Numerically capped at `65%` while startup cost templates remain `SIMULATED`.
5. **Risk Assessment:** Structured per-business risks (`capital`, `reserve`, `fixed burden`, `working capital`, `experience`, `demand`, `concentration`, `location`).

## 3. Empirical Results (525 Synthetic Profiles & Sensitivity)

- **Battambang `$5,000` / `$1,000` (Top 3):** Fast Food `67.82/100`, Clothing Shop `67.02/100`, Coffee Shop `59.37/100`, each explicitly displaying `38%` evidence coverage and `LOW (37.1%)` confidence.
- **525 synthetic profiles across 25 jurisdictions:** Top-1 ranking changed in `115/525` cases vs V6.5 with **0 budget/reserve violations**.
- **Weight sensitivity (150 held-out profiles):** `96.0%–98.0%` Top-1 stability under finance-heavy, skills/hours-heavy, and location-heavy weight perturbations.
