# SmartRobor AI V7.3 — Financial Intelligence & Validation Report

## 1. Canonical Monetary Serialization Contract
Defined in `config/v73.json` and `src/v7_3/financial_qa.py` (`serialize_money`):
- Every monetary output pairs exact quantized `Decimal` strings (`decimal`, e.g. `"5000.00"` for USD, `"5000000"` for KHR) with its rounded numeric counterpart (`amount`) and explicit `currency` (`"USD"` or `"KHR"`).
- Arithmetic uses Python `Decimal` with `ROUND_HALF_UP` throughout; LLMs never compute or alter numbers.

## 2. Deterministic What-If Questions Verified (`POST /api/v7_3/financial/what-if` & `/api/v7_3/chat`)
All 5 required entrepreneur what-if questions are computed deterministically via `compute_financial_plan()` and `Decimal` formulas:
1. **Sales decrease by X%** (`"What happens if sales decrease by 20%?"`) — recalculates monthly revenue, COGS, operating profit, and delta.
2. **Rent increase by $X** (`"What if my rent increases by $100?"`) — recalculates monthly fixed expenses, operating profit, and new break-even revenue & daily units.
3. **Daily break-even units** (`"How many products must I sell per day?"`) — computes exact break-even daily units, monthly units, and revenue showing fixed costs & operating days.
4. **Target-profit required revenue** (`"How much revenue is needed to earn $500 profit?"`) — computes $(\text{Fixed Costs} + \text{Target Profit}) / \text{Contribution Margin Ratio}$ with explicit disclaimer that this is a formula, not a profit guarantee.
5. **Zero-revenue cash runway** (`"Can I operate for three months without revenue?"`) — compares post-startup operating cash against $N \times \text{Monthly Fixed Costs}$ while keeping the entrepreneur's personal emergency reserve 100% untouched.

## 3. 8-Scenario Suite & 10 Business-Model Structures
- `POST /api/v7_3/financial/scenarios` computes all 8 scenarios (`optimistic`, `expected`, `pessimistic`, `sales_decrease_20pct`, `rent_increase_100`, `supplier_cost_increase_15pct`, `unexpected_expense_500`, `delayed_opening_2m`) with verified 12-month cash flow reconciliation (`cash_flow_reconciled = true`).
- `POST /api/v7_3/catalog/calculate` provides reusable deterministic structures for all 10 business models (`Retail`, `Food and beverage`, `Service`, `Manufacturing`, `Agriculture`, `Online business`, `Subscription`, `Rental`, `Wholesale`, `Repair services`), strictly tagged `USER_PROVIDED`.

## 4. Cross-Layer Consistency & 2,000-Profile Invariants
- All 2,000 synthetic profiles across all 25 Cambodian jurisdictions recorded **`0`** over-budget, reserve-violation, or negative-available-capital errors.
- Earlier V7.1 Microsoft Excel 16.0 COM recalculation checks (`12/12` suites, `658` live formulas, `0.0000` max diff) remain green inside the 444-test suite.
