# SmartRobor AI V7.1 — Financial Accuracy & Cross-Layer Audit

## 1. Deterministic Decimal Accounting Rules

All monetary calculations in `src/v7/financial/engine.py` execute in exact Python `Decimal` (`ROUND_HALF_UP` to `$0.01`, `ROUND_CEILING` for discrete break-even units/daily sales):

- **Emergency Reserve Separation:** `available_capital = investment_budget - emergency_reserve`. If `emergency_reserve > investment_budget`, FastAPI raises **HTTP 422**. Personal household income and living expenses are tracked in a separate `personal_finances` object and never mixed into business cash.
- **Zero Double-Counting:**
  - Startup items (`equipment`, `initial_inventory`, `renovation`, `setup_expenses`, `rental_deposit`, `marketing_launch`, `other_startup`) + `contingency` form `total_startup_investment`.
  - `working_capital_reserve = monthly_fixed_expenses × working_capital_months` is added to `total_required_capital` for capital-adequacy screening, and is **NOT** subtracted a second time from monthly operating cash flows.
  - Premises set to `own`, `home`, or `online` automatically zero both `rental_deposit` and monthly `rent`.
- **Accounting Profit vs Cash Flow Separation:**
  - `Gross Profit = Revenue - COGS`
  - `Operating Profit = Gross Profit - (Fixed OpEx + Variable OpEx)`
  - External loan inflows (`initial_financing`) enter Month-1 opening cash ONLY — **never** recorded as revenue.
  - Principal repayments (`monthly_financing_repayment`) enter `financing_cash_flow` ONLY — **never** recorded as operating expense.
  - `Net Cash Movement = Operating Profit - Tax & Interest - CapEx + Financing CF`
  - **Monthly Cash Reconciliation Invariant:** Every month `t ∈ {1..12}` satisfies `ClosingCash[t] = OpeningCash[t] + NetCashMovement[t]` and `OpeningCash[t] = ClosingCash[t-1]`, with `ClosingCash[12] - (OpeningCash[1] + Σ NetCashMovement) == 0.00`.

## 2. Stress Testing Coverage (9 Deterministic Cases)

Both Python (`compute_financial_plan`) and Excel (`Stress Testing` sheet) evaluate identical 9 adverse cases:
1. Revenue `-10%`
2. Revenue `-20%`
3. Revenue `-30%`
4. Rent `+10%` *(added in V7.1 for full parity)*
5. Rent `+20%`
6. Salary `+20%`
7. Product Cost (COGS) `+20%`
8. Three Months Zero Sales (`M1..M3 = 0`)
9. Combined Adverse (`Revenue -20%`, `Rent +15%`, `Salary +10%`, `COGS +15%`)

## 3. Cross-Layer Consistency Verification

Automated tests (`tests/test_v71.py::test_v71_financial_accuracy_accounting_vs_cashflow_and_cross_layer` and `test_v71_real_excel_com_recalculation_and_mutations`) confirm identical penny-level totals across:
- FastAPI JSON (`/api/v7/projects/{id}/financial-projection`)
- 17-Section Business Plan JSON (`financial_plan` section)
- A4 PDF export (extracted text check)
- Editable Word DOCX export (table cell extraction check)
- 13-Sheet Excel Workbook recalculated live in Microsoft Excel 16.0 COM (`372/372` checks, `0.0000` max difference).
