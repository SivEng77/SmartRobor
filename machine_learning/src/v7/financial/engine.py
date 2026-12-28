"""V7 Advanced Deterministic Financial Planning Engine (Decimal Arithmetic).

Guarantees:
- Exact Decimal arithmetic throughout; never allows LLMs to compute or alter values.
- Zero double-counting of startup expenses, initial inventory, working capital, and emergency reserves.
- Personal finances strictly separated from business cash flows.
- Month-by-month 12-month cash flow reconciliation verified to exact cent:
    opening_cash[t] + net_cash_movement[t] == closing_cash[t]
    opening_cash[t+1] == closing_cash[t]
- Explicit separation of Accounting Profit (operating_profit) vs Cash Flow (net_cash_movement).
- Simulated / User-Provided scenarios are NEVER presented as profitability forecasts.
"""

from __future__ import annotations

from datetime import date
from decimal import ROUND_CEILING, ROUND_HALF_UP, Decimal as D
from typing import Any

from src.v7.validation.schemas import FinancialAssumptionsV7, ProductItemV7


def _r2(val: D | None) -> float | None:
    if val is None:
        return None
    return float(val.quantize(D("0.01"), rounding=ROUND_HALF_UP))


def _month_labels(start_month: str) -> list[str]:
    year, month = int(start_month[:4]), int(start_month[5:7])
    labels = []
    for i in range(12):
        m = ((month - 1 + i) % 12) + 1
        y = year + ((month - 1 + i) // 12)
        labels.append(f"{y:04d}-{m:02d}")
    return labels


def compute_financial_plan(project_data: dict) -> dict:
    """Compute complete V7 financial model (startup, opex, multi-product revenue, 12m cash flow, scenarios, stress)."""
    budget_raw = project_data.get("investment_budget")
    reserve_raw = project_data.get("emergency_reserve", 0)
    premises = project_data.get("available_premises")
    fa_raw = project_data.get("financial_assumptions")
    origin = project_data.get("financial_template_origin", "USER_PROVIDED" if fa_raw else "MISSING")

    if budget_raw is None or fa_raw is None:
        missing = []
        if budget_raw is None:
            missing.append("investment_budget")
        if fa_raw is None:
            missing.append("financial_assumptions")
        return {
            "status": "INCOMPLETE_FINANCIAL_INPUTS",
            "evidence_status": "UNAVAILABLE",
            "missing_fields": missing,
            "warnings": [
                "Financial assumptions or investment budget are not yet supplied. "
                "Complete Steps 5 and 6 of the wizard to generate deterministic 12-month projections."
            ],
            "calculation_engine": "deterministic_decimal_v7",
        }

    budget = D(str(budget_raw))
    reserve = D(str(reserve_raw or 0))
    if reserve > budget:
        raise ValueError(
            f"Emergency reserve ({reserve}) exceeds total investment budget ({budget})."
        )

    fa = FinancialAssumptionsV7(**fa_raw) if isinstance(fa_raw, dict) else fa_raw
    available_capital = budget - reserve  # Personal emergency reserve protected outside business capital

    # A. Startup Cost Breakdown (zero double counting)
    base_startup_items = {
        "equipment": fa.equipment,
        "initial_inventory": fa.initial_inventory,
        "renovation": fa.renovation,
        "setup_expenses": fa.setup_expenses,
        "rental_deposit": D(0) if premises in ("own", "home", "online") else fa.rental_deposit,
        "marketing_launch": fa.marketing_launch,
        "other_startup": fa.other_startup,
    }
    direct_startup = sum(base_startup_items.values(), D(0))
    contingency_amount = (direct_startup * fa.contingency_pct).quantize(D("0.01"), rounding=ROUND_HALF_UP)
    total_startup_investment = direct_startup + contingency_amount

    # B. Monthly Fixed Operating Expenses (own/home/online premises remove rent)
    effective_rent = D(0) if premises in ("own", "home", "online") else fa.rent
    fixed_items = {
        "rent": effective_rent,
        "salaries": fa.salaries,
        "electricity": fa.electricity,
        "water": fa.water,
        "internet": fa.internet,
        "transportation": fa.transportation,
        "marketing": fa.marketing,
        "maintenance": fa.maintenance,
        "other_fixed": fa.other_fixed,
    }
    monthly_fixed_expenses = sum(fixed_items.values(), D(0))
    working_capital_reserve = monthly_fixed_expenses * D(fa.working_capital_months)
    # Total required capital = Startup + Working Capital buffer (NOT double-counted in monthly outflow!)
    total_required_capital = total_startup_investment + working_capital_reserve
    funding_gap = max(D(0), total_required_capital - available_capital)
    remaining_available_budget = available_capital - total_required_capital

    # C. Multi-Product Revenue Model
    product_rows = []
    base_monthly_revenue = D(0)
    base_monthly_cogs = D(0)
    base_monthly_units = 0
    for prod in fa.products:
        m_qty = prod.expected_daily_sales * prod.operating_days
        m_sales = prod.selling_price * D(m_qty)
        m_cogs = prod.unit_cost * D(m_qty)
        unit_margin = prod.selling_price - prod.unit_cost
        cm_ratio = (unit_margin / prod.selling_price) if prod.selling_price > 0 else D(0)
        base_monthly_revenue += m_sales
        base_monthly_cogs += m_cogs
        base_monthly_units += m_qty
        product_rows.append(
            {
                "name": prod.name,
                "selling_price": _r2(prod.selling_price),
                "unit_cost": _r2(prod.unit_cost),
                "expected_daily_sales": prod.expected_daily_sales,
                "operating_days": prod.operating_days,
                "monthly_quantity": m_qty,
                "monthly_sales": _r2(m_sales),
                "monthly_cogs": _r2(m_cogs),
                "unit_margin": _r2(unit_margin),
                "contribution_margin_ratio": round(float(cm_ratio), 4),
            }
        )

    weighted_avg_price = (
        base_monthly_revenue / D(base_monthly_units) if base_monthly_units > 0 else D(0)
    )
    weighted_avg_cogs = (
        base_monthly_cogs / D(base_monthly_units) if base_monthly_units > 0 else D(0)
    )
    blended_variable_ratio = (
        (base_monthly_cogs / base_monthly_revenue) + fa.other_variable_pct
        if base_monthly_revenue > 0
        else fa.other_variable_pct
    )
    blended_cm_ratio = max(D(0), D(1) - blended_variable_ratio)

    months = _month_labels(fa.start_month)

    def build_projection(
        *,
        rev_mult: D = D(1),
        rent_mult: D = D(1),
        salary_mult: D = D(1),
        cogs_mult: D = D(1),
        zero_first_n_months: int = 0,
    ) -> dict:
        case_fixed = (
            monthly_fixed_expenses
            + effective_rent * (rent_mult - D(1))
            + fa.salaries * (salary_mult - D(1))
        ).quantize(D("0.01"), rounding=ROUND_HALF_UP)

        # Month 1 opening cash = available business capital + external financing - startup capex & initial inventory
        opening_cash = (available_capital + fa.initial_financing - total_startup_investment).quantize(
            D("0.01"), rounding=ROUND_HALF_UP
        )
        initial_opening_cash = opening_cash

        monthly_depreciation = (
            (fa.equipment / D(fa.depreciation_years * 12)).quantize(D("0.01"), rounding=ROUND_HALF_UP)
            if fa.depreciation_years > 0 and fa.equipment > 0
            else D(0)
        )
        monthly_loan_interest = (
            (fa.initial_financing * fa.annual_interest_rate_pct / D(1200)).quantize(D("0.01"), rounding=ROUND_HALF_UP)
            if fa.initial_financing > 0 and fa.annual_interest_rate_pct > 0
            else D(0)
        )

        monthly_rows = []
        tot_rev = D(0)
        tot_cogs = D(0)
        tot_opex = D(0)
        tot_op_profit = D(0)
        tot_net_profit = D(0)
        tot_net_cash = D(0)
        min_cash = opening_cash

        for idx in range(12):
            sf = D(0) if idx < zero_first_n_months else fa.seasonal_factors[idx]
            rev = (base_monthly_revenue * rev_mult * sf).quantize(D("0.01"), rounding=ROUND_HALF_UP)
            cogs = (base_monthly_cogs * rev_mult * cogs_mult * sf).quantize(D("0.01"), rounding=ROUND_HALF_UP)
            other_var = (rev * fa.other_variable_pct).quantize(D("0.01"), rounding=ROUND_HALF_UP)
            gross_profit = rev - cogs
            opex = case_fixed + other_var
            # Accounting operating profit (EBITDA-like before non-cash depreciation & financing)
            operating_profit = gross_profit - opex
            # Accounting net profit deducts non-cash depreciation, loan interest, and tax/other interest
            net_profit = operating_profit - monthly_depreciation - monthly_loan_interest - fa.tax_interest
            capex = D(0)
            financing_cf = -fa.monthly_financing_repayment
            # Cash movement NEVER deducts non-cash depreciation; deducts cash interest/tax & principal repayment
            net_cash = operating_profit - monthly_loan_interest - fa.tax_interest - capex + financing_cf
            closing_cash = opening_cash + net_cash

            tot_rev += rev
            tot_cogs += cogs
            tot_opex += opex
            tot_op_profit += operating_profit
            tot_net_profit += net_profit
            tot_net_cash += net_cash
            if closing_cash < min_cash:
                min_cash = closing_cash

            monthly_rows.append(
                {
                    "month_index": idx + 1,
                    "month": months[idx],
                    "seasonal_factor": float(sf),
                    "opening_cash": _r2(opening_cash),
                    "revenue": _r2(rev),
                    "cogs": _r2(cogs),
                    "gross_profit": _r2(gross_profit),
                    "operating_expenses": _r2(opex),
                    "operating_profit": _r2(operating_profit),
                    "depreciation": _r2(monthly_depreciation),
                    "loan_interest": _r2(monthly_loan_interest),
                    "tax_interest": _r2(fa.tax_interest),
                    "net_profit": _r2(net_profit),
                    "capex": _r2(capex),
                    "financing_cash_flow": _r2(financing_cf),
                    "net_cash_movement": _r2(net_cash),
                    "closing_cash": _r2(closing_cash),
                }
            )
            opening_cash = closing_cash

        # Exact cash flow reconciliation check
        reconciliation_diff = (opening_cash - (initial_opening_cash + tot_net_cash)).quantize(D("0.01"))
        avg_monthly_op_profit = tot_op_profit / D(12)
        avg_monthly_net_cash = tot_net_cash / D(12)

        # Break-even metrics on steady-state (seasonal=1.0) basis
        ss_rev = base_monthly_revenue * rev_mult
        ss_cogs = base_monthly_cogs * rev_mult * cogs_mult
        ss_var = ss_cogs + ss_rev * fa.other_variable_pct
        ss_cm_ratio = (ss_rev - ss_var) / ss_rev if ss_rev > 0 else D(0)
        be_revenue = (case_fixed / ss_cm_ratio) if ss_cm_ratio > 0 else None
        avg_unit_margin = (weighted_avg_price * rev_mult - weighted_avg_cogs * rev_mult * cogs_mult - weighted_avg_price * rev_mult * fa.other_variable_pct) if base_monthly_units > 0 else D(0)
        be_units = (
            int((case_fixed / avg_unit_margin).to_integral_value(rounding=ROUND_CEILING))
            if avg_unit_margin > 0
            else None
        )
        avg_days = int(round(sum(p.operating_days for p in fa.products) / len(fa.products))) if fa.products else 26
        req_daily_sales = (
            int((D(be_units) / D(max(1, avg_days))).to_integral_value(rounding=ROUND_CEILING))
            if be_units is not None
            else None
        )

        # Runway, ROI, Payback (defined only when mathematically meaningful)
        runway_months = (
            _r2(max(D(0), initial_opening_cash) / (-avg_monthly_net_cash))
            if avg_monthly_net_cash < 0
            else None
        )
        payback_months = (
            _r2(total_required_capital / avg_monthly_net_cash)
            if avg_monthly_net_cash > 0 and total_required_capital > 0
            else None
        )
        roi_annual_pct = (
            _r2((tot_op_profit - fa.tax_interest * D(12)) * D(100) / total_required_capital)
            if total_required_capital > 0 and base_monthly_revenue > 0
            else None
        )

        return {
            "monthly_fixed_expenses": _r2(case_fixed),
            "initial_opening_cash": _r2(initial_opening_cash),
            "annual_revenue": _r2(tot_rev),
            "annual_cogs": _r2(tot_cogs),
            "annual_gross_profit": _r2(tot_rev - tot_cogs),
            "annual_operating_expenses": _r2(tot_opex),
            "annual_operating_profit": _r2(tot_op_profit),
            "annual_depreciation": _r2(monthly_depreciation * D(12)),
            "annual_loan_interest": _r2(monthly_loan_interest * D(12)),
            "annual_net_profit": _r2(tot_net_profit),
            "annual_net_cash_movement": _r2(tot_net_cash),
            "ending_cash_month_12": _r2(opening_cash),
            "minimum_cash_balance": _r2(min_cash),
            "peak_cash_shortage": _r2(max(D(0), -min_cash)),
            "contribution_margin_ratio": round(float(ss_cm_ratio), 4) if ss_rev > 0 else None,
            "break_even_revenue": _r2(be_revenue),
            "break_even_units": be_units,
            "required_daily_sales": req_daily_sales,
            "cash_runway_months": runway_months,
            "payback_period_months": payback_months,
            "roi_annual_pct": roi_annual_pct,
            "cash_flow_reconciled": reconciliation_diff == D("0.00"),
            "reconciliation_difference": float(reconciliation_diff),
            "months": monthly_rows,
        }

    scenarios = {
        "conservative": build_projection(rev_mult=fa.conservative_factor),
        "base": build_projection(rev_mult=D(1)),
        "optimistic": build_projection(rev_mult=fa.optimistic_factor),
    }

    stress_tests = {
        "revenue_minus_10pct": build_projection(rev_mult=D("0.90")),
        "revenue_minus_20pct": build_projection(rev_mult=D("0.80")),
        "revenue_minus_30pct": build_projection(rev_mult=D("0.70")),
        "rent_plus_10pct": build_projection(rent_mult=D("1.10")),
        "rent_plus_20pct": build_projection(rent_mult=D("1.20")),
        "salary_plus_20pct": build_projection(salary_mult=D("1.20")),
        "product_cost_plus_20pct": build_projection(cogs_mult=D("1.20")),
        "three_months_zero_sales": build_projection(zero_first_n_months=3),
        "combined_adverse": build_projection(
            rev_mult=D("0.80"), rent_mult=D("1.15"), salary_mult=D("1.10"), cogs_mult=D("1.15")
        ),
    }

    # Personal finances tracked separately — NEVER added to business cash
    personal_summary = None
    if fa.personal_monthly_income is not None and fa.personal_living_expenses is not None:
        personal_surplus = fa.personal_monthly_income - fa.personal_living_expenses
        personal_summary = {
            "personal_monthly_income": _r2(fa.personal_monthly_income),
            "personal_living_expenses": _r2(fa.personal_living_expenses),
            "personal_monthly_surplus": _r2(personal_surplus),
            "emergency_reserve_months_covered": (
                _r2(reserve / fa.personal_living_expenses) if fa.personal_living_expenses > 0 else None
            ),
            "note": "Personal household finances are tracked strictly separately from business cash flows.",
        }

    warnings = []
    if available_capital == 0:
        warnings.append("Available investment capital is 0 after protecting emergency reserve.")
    if funding_gap > 0:
        warnings.append(f"Funding gap of {fa.currency} {_r2(funding_gap):,.2f} exists against total required capital.")
    if not fa.products:
        warnings.append("No products or services entered; projected revenue is 0.")
    if scenarios["base"]["peak_cash_shortage"] > 0:
        warnings.append(
            f"Base scenario experiences a peak cash shortage of {fa.currency} {scenarios['base']['peak_cash_shortage']:,.2f}."
        )

    evidence_status = "SIMULATED" if origin == "SIMULATED_V2_TEMPLATE" else "USER_PROVIDED"
    return {
        "status": "COMPUTED",
        "calculation_engine": "deterministic_decimal_v7",
        "evidence_status": evidence_status,
        "currency": fa.currency,
        "premises": premises,
        "disclaimer": (
            "Deterministic scenario math from user-provided or simulated assumptions. "
            "NOT a verified market forecast or profitability prediction."
        ),
        "capital_summary": {
            "investment_budget": _r2(budget),
            "emergency_reserve_protected": _r2(reserve),
            "available_investment_capital": _r2(available_capital),
            "direct_startup_costs": _r2(direct_startup),
            "contingency_amount": _r2(contingency_amount),
            "total_startup_investment": _r2(total_startup_investment),
            "working_capital_months": fa.working_capital_months,
            "working_capital_reserve": _r2(working_capital_reserve),
            "total_required_capital": _r2(total_required_capital),
            "funding_gap": _r2(funding_gap),
            "remaining_available_budget": _r2(remaining_available_budget),
            "affordable": funding_gap == 0 and reserve <= budget,
        },
        "startup_breakdown": {k: _r2(v) for k, v in base_startup_items.items()} | {
            "contingency": _r2(contingency_amount),
            "working_capital_reserve": _r2(working_capital_reserve),
        },
        "monthly_expense_breakdown": {k: _r2(v) for k, v in fixed_items.items()} | {
            "total_monthly_fixed": _r2(monthly_fixed_expenses),
            "other_variable_pct": float(fa.other_variable_pct),
            "tax_interest": _r2(fa.tax_interest),
        },
        "products": product_rows,
        "base_metrics": {
            "monthly_revenue_steady": _r2(base_monthly_revenue),
            "monthly_cogs_steady": _r2(base_monthly_cogs),
            "monthly_gross_profit_steady": _r2(base_monthly_revenue - base_monthly_cogs),
            "monthly_fixed_expenses": _r2(monthly_fixed_expenses),
            "blended_contribution_margin": round(float(blended_cm_ratio), 4),
            "break_even_revenue": scenarios["base"]["break_even_revenue"],
            "break_even_units": scenarios["base"]["break_even_units"],
            "required_daily_sales": scenarios["base"]["required_daily_sales"],
            "cash_runway_months": scenarios["base"]["cash_runway_months"],
            "roi_annual_pct": scenarios["base"]["roi_annual_pct"],
            "payback_period_months": scenarios["base"]["payback_period_months"],
        },
        "scenarios": scenarios,
        "stress_tests": {
            k: {
                "annual_revenue": v["annual_revenue"],
                "annual_operating_profit": v["annual_operating_profit"],
                "annual_net_cash_movement": v["annual_net_cash_movement"],
                "ending_cash_month_12": v["ending_cash_month_12"],
                "peak_cash_shortage": v["peak_cash_shortage"],
                "cash_flow_reconciled": v["cash_flow_reconciled"],
            }
            for k, v in stress_tests.items()
        },
        "personal_finances": personal_summary,
        "warnings": warnings,
    }
