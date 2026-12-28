# SmartRobor AI V7.2 — Financial Engine Validation Report

## 1. Accounting & Decimal Arithmetic Verification

All monetary calculations in `src/v7/financial/engine.py`, `src/v6_6/finance.py`, and `src/financial_engine.py` use exact Python `Decimal`:
- **Startup Capital:** Equipment + Initial Inventory + Renovation + Setup + Rental Deposit (`0` if `own/home/online`) + Marketing Launch + Other + Contingency.
- **Working Capital:** `Monthly Fixed Expenses × Working Capital Months` (never double-counted in monthly operating outflows).
- **Emergency Reserve Separation:** Strictly subtracted from `investment_budget` to form `available_investment_capital`; `reserve > budget` raises **HTTP 422** across all V6.6, V7, V7.1, and V7.2 endpoints; `reserve == budget` is handled cleanly as a valid `$0` available-capital constrained scenario.
- **V7.2 Straight-Line Depreciation & Loan Interest Separation:**
  - `monthly_depreciation = equipment / (depreciation_years × 12)` (when `depreciation_years > 0`). Deducted from accounting `net_profit`, **never** deducted from `net_cash_movement`.
  - `monthly_loan_interest = initial_financing × annual_interest_rate_pct / 1200`. Deducted from both accounting `net_profit` and cash flow, strictly separated from `monthly_financing_repayment` (principal outflow in `financing_cash_flow`) and `initial_financing` (Month-1 opening cash inflow, **never** revenue).
- **Monthly Cash Flow Reconciliation:** Verified to exact `$0.00` discrepancy across all 12 months, all 3 scenarios (`Conservative`, `Base`, `Optimistic`), and all 9 stress tests.

## 2. Verified Financial Edge Cases (`tests/test_v72.py`)

| Edge Case | Verified Behavior |
|---|---|
| Zero budget / Reserve == Budget | Valid constrained `$0` available capital, `cash_flow_reconciled=True` |
| Negative budget / cost | Rejected with **HTTP 422** |
| Reserve > Budget (`5001 > 5000`) | Rejected with **HTTP 422** |
| Missing currency on budget | Explicit `CURRENCY_CLARIFICATION_REQUIRED` (never silent 0 under generic filter) |
| Missing exchange rate for KHR conversion | Rejected with **HTTP 422** (`validate`) / explicit prompt (`chat`) |
| Zero sales (`daily_sales = 0`) | Valid `$0` revenue, break-even & cash runway computed without division-by-zero |
| Zero contribution margin (`unit_cost == selling_price`) | Rejected with **HTTP 422** |
| Non-finite / invalid decimal (`NaN`, `"abc123"`) | Rejected with `ValueError` / **HTTP 422** |
| Cross-layer consistency (API vs PDF vs DOCX vs Excel COM) | Verified exact `$0.0000` parity (372/372 Excel COM checks + PDF/DOCX extraction tests) |
