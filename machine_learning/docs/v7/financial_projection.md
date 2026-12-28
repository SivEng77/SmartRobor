# SmartRobor AI V7 — Deterministic Financial Projection Methodology

## 1. Core Accounting & Arithmetic Guarantees (`src/v7/financial/engine.py`)

- **Decimal precision:** All monetary arithmetic runs on Python `Decimal` (`ROUND_HALF_UP` for display, `ROUND_CEILING` for break-even units). LLMs never compute or alter numbers.
- **Zero double-counting:**
  - `total_startup_investment = direct_startup_costs (equipment + initial_inventory + renovation + setup + deposit + marketing_launch + other) + contingency`
  - `working_capital_reserve = monthly_fixed_expenses × working_capital_months`
  - `total_required_capital = total_startup_investment + working_capital_reserve`
  - `available_investment_capital = investment_budget - emergency_reserve` (personal emergency reserve stays outside business cash)
  - `opening_cash_m1 = available_investment_capital + initial_financing - total_startup_investment`
- **Accounting profit vs Cash flow separation:**
  - `gross_profit[t] = revenue[t] - cogs[t]`
  - `operating_profit[t] = gross_profit[t] - operating_expenses[t]` (Accounting operating profit)
  - `net_cash_movement[t] = operating_profit[t] - tax_interest - capex[t] + financing_cash_flow[t]`
  - `closing_cash[t] = opening_cash[t] + net_cash_movement[t]`, with `opening_cash[t+1] = closing_cash[t]`
  - Verified exact cent-level reconciliation (`reconciliation_difference == 0.00`) across 100% of tested scenarios.
- **Personal vs business separation:** Optional `personal_monthly_income` and `personal_living_expenses` are reported strictly in `personal_finances` and never mixed into business cash balances.

## 2. Multi-Product Revenue, Scenarios & Stress Tests

- **Multi-product revenue:** Supports up to 30 products/services per project, rejecting any product with `unit_cost >= selling_price` (HTTP 422).
- **Scenarios:** Conservative (`0.80×`), Base (`1.00×`), Optimistic (`1.20×`) over 12 calendar months with optional seasonal factors.
- **Stress Testing:** Revenue `-10%`, `-20%`, `-30%`; Rent `+20%`; Salary `+20%`; Product COGS `+20%`; `3 months zero sales`; and `combined adverse` shock (`-20% rev, +15% rent, +10% salary, +15% COGS`).
- **Disclaimer:** All projections are deterministic scenario simulations from user-provided or simulated assumptions—never profitability predictions.
