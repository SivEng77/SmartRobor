# SmartRobor AI V6.6 — Financial Validation & Data Expansion

## 1. Strict Financial Validation (`src/v6_6/finance.py`)

V6.5 returned HTTP 200 with an empty list when `emergency_reserve > investment_budget` (e.g., `$5,001 > $5,000`). All V6.6 endpoints enforce strict `Decimal` Pydantic v2 validation returning **HTTP 422**:

- Negative investment budget, reserve, monthly income, operating expenses, equipment, setup, or inventory -> **HTTP 422**
- `emergency_reserve > investment_budget` -> **HTTP 422** with bilingual English/Khmer explanation
- `equipment_credit > equipment` -> **HTTP 422**
- Invalid contribution margin (`variable_cost_per_sale >= selling_price`) -> **HTTP 422** (prevents division by zero and non-positive break-even units)
- Invalid operating days (outside `1..31`), negative customers, invalid currency, non-finite numbers (`NaN`/`Inf`) -> **HTTP 422**
- `currency == "KHR"` for USD catalog screening without a dated `exchange_rate` -> **HTTP 422**
- **Zero available capital (`budget == reserve`):** Accepted as a valid financially constrained scenario (`available_capital = 0`, 0 affordable physical templates, explicit advisory guidance).

## 2. Bilingual Monetary Parsing

`parse_money_amount()` supports USD (`$`, `USD`, `ដុល្លារ`), KHR (`៛`, `KHR`, `រៀល`), Khmer digits (`០–៩`), and thousands separators (`10,000`, `១០,០០០`). All arithmetic executes deterministically in Python `Decimal`; LLMs never compute or alter numbers.

## 3. Financial Evidence Separation (ISBS 2024 vs Templates vs User Builder)

| Evidence Class | Coverage | Provenance & Limitations |
|---|---|---|
| `OBSERVED` | **1,448 / 1,759** ISBS 2024 interviews | Existing enterprises across 4 cities (monthly sales, labor, electricity, materials, resale purchases, net magnitude). Documented KHR; cross-city raw median sales differ sharply (4,000 Battambang vs 1,500,000 Phnom Penh) — **never auto-rescaled**. Contains **0** startup capital or rent fields. |
| `VERIFIED` | **0** categories | Requires consented field cost collection via the survey module. |
| `SIMULATED` | **12 / 115** categories | Illustrative physical USD templates (`datasets/processed/business_market_analysis_simulated.csv`). |
| `UNAVAILABLE` | **103 / 115** categories | No pre-filled startup cost template; costs are **never invented**. |
| `USER_PROVIDED` | **115 / 115** categories | Interactive Financial Assumption Builder (`/api/v6_6/financial/simulate`) computes deterministic conservative/base/optimistic 12-month & seasonal cash flows from user inputs. |
