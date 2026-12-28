"""Phase 11: Deterministic Financial What-If Intelligence & Canonical Monetary Serialization Contract.

Supports:
- Consistent monetary serialization contract (decimal string + exact rounded float pair).
- Deterministic Decimal scenario analysis: optimistic, expected, pessimistic, sales decrease,
  rent increase, supplier cost increase, unexpected expense, delayed opening.
- Deterministic answers to natural-language entrepreneur what-if questions:
  1. What happens if sales decrease by X%?
  2. What if my rent increases by $X?
  3. How many products must I sell per day?
  4. How much revenue is needed to earn $X profit?
  5. Can I operate for N months without revenue?
"""

from __future__ import annotations

from decimal import Decimal as D, ROUND_HALF_UP
from typing import Any

from src.v6.engine import catalog as SIMULATED_CATALOG
from src.v7.financial.engine import compute_financial_plan
from src.v7.validation.schemas import FinancialAssumptionsV7, ProductItemV7


def serialize_money(value: D | float | int | None, currency: str = "USD") -> dict[str, Any] | None:
    """Canonical V7.3 monetary serialization contract (exact Decimal string + quantized float)."""
    if value is None:
        return None
    dec = D(str(value))
    q = D("1") if currency == "KHR" else D("0.01")
    qd = dec.quantize(q, rounding=ROUND_HALF_UP)
    return {
        "amount": float(qd),
        "decimal": str(qd),
        "currency": currency,
    }


def build_default_assumptions_for_category(
    *,
    business_id: str = "cafe",
    premises: str | None = "rent",
    currency: str = "USD",
) -> FinancialAssumptionsV7:
    """Construct transparent FinancialAssumptionsV7 from simulated template (clearly labeled SIMULATED)."""
    sim = SIMULATED_CATALOG.get(business_id) or SIMULATED_CATALOG["cafe"]
    rent = D("0") if premises == "own" else D(str(sim["monthly_rent"]))
    price = D("3.50") if business_id in ("cafe", "fast_food") else D("12.00")
    unit_cost = D("1.40") if business_id in ("cafe", "fast_food") else D("6.00")
    daily_sales = 28 if business_id in ("cafe", "fast_food") else 8
    return FinancialAssumptionsV7(
        currency=currency if currency in ("USD", "KHR") else "USD",
        equipment=D(str(sim["equipment_cost"])),
        initial_inventory=D(str(sim["initial_inventory"])),
        renovation=D("0"),
        setup_expenses=D(str(sim["setup_cost"])),
        rental_deposit=D("0"),
        marketing_launch=D("100"),
        other_startup=D("0"),
        working_capital_months=3,
        contingency_pct=D("0"),
        rent=rent,
        salaries=D(str(sim["monthly_salary"])),
        electricity=D(str(sim["monthly_utilities"])),
        water=D("15"),
        internet=D("20"),
        transportation=D("20"),
        marketing=D("40"),
        maintenance=D("15"),
        other_fixed=D("0"),
        products=[
            ProductItemV7(
                name=f"{business_id.replace('_', ' ').title()} Standard Offering",
                selling_price=price,
                unit_cost=unit_cost,
                expected_daily_sales=daily_sales,
                operating_days=26,
            )
        ],
    )


def _run_v7_plan(
    assumptions: FinancialAssumptionsV7,
    investment_budget: float = 5000.0,
    emergency_reserve: float = 1000.0,
    premises: str = "rent",
) -> dict[str, Any]:
    return compute_financial_plan(
        {
            "investment_budget": investment_budget,
            "emergency_reserve": emergency_reserve,
            "available_premises": premises,
            "financial_template_origin": "USER_PROVIDED",
            "financial_assumptions": assumptions.model_dump(mode="json"),
        }
    )


def run_v73_scenario_suite(
    assumptions: FinancialAssumptionsV7,
    *,
    investment_budget: float = 5000.0,
    emergency_reserve: float = 1000.0,
    premises: str = "rent",
) -> dict[str, Any]:
    """Run all 8 Phase 11 deterministic financial scenarios (Decimal arithmetic, 12-month reconciliation)."""
    base_plan = _run_v7_plan(assumptions, investment_budget, emergency_reserve, premises)
    cap = base_plan["capital_summary"]
    bm = base_plan["base_metrics"]
    b_sc = base_plan["scenarios"]["base"]
    cur = assumptions.currency

    def _eval(mod: FinancialAssumptionsV7, label: str, extra_one_time_cost: D = D("0"), delay_months: int = 0) -> dict[str, Any]:
        p = _run_v7_plan(mod, investment_budget, emergency_reserve, premises)
        bm_i = p["base_metrics"]
        sc_i = p["scenarios"]["base"]
        rev_m = D(str(bm_i["monthly_revenue_steady"]))
        cogs_m = D(str(bm_i["monthly_cogs_steady"]))
        fixed_m = D(str(bm_i["monthly_fixed_expenses"]))
        op_m = rev_m - cogs_m - fixed_m
        closing_12 = D(str(sc_i["ending_cash_month_12"])) - extra_one_time_cost
        if delay_months > 0:
            closing_12 -= (rev_m - cogs_m) * D(delay_months)
        return {
            "scenario": label,
            "monthly_revenue": serialize_money(rev_m, cur),
            "monthly_operating_profit": serialize_money(op_m, cur),
            "break_even_revenue": serialize_money(bm_i["break_even_revenue"], cur),
            "break_even_units": bm_i["break_even_units"],
            "required_daily_sales": bm_i["required_daily_sales"],
            "closing_cash_month_12": serialize_money(closing_12, cur),
            "cash_runway_months": bm_i["cash_runway_months"],
        }

    def _scale_sales(factor: D) -> FinancialAssumptionsV7:
        return assumptions.model_copy(
            update={
                "products": [
                    pr.model_copy(update={"expected_daily_sales": max(0, int(round(float(pr.expected_daily_sales) * float(factor))))})
                    for pr in assumptions.products
                ]
            }
        )

    def _scale_cost(factor: D) -> FinancialAssumptionsV7:
        return assumptions.model_copy(
            update={
                "products": [
                    pr.model_copy(update={"unit_cost": (pr.unit_cost * factor).quantize(D("0.01"))})
                    for pr in assumptions.products
                ]
            }
        )

    scenarios = {
        "optimistic": _eval(_scale_sales(D("1.20")), "Optimistic (+20% sales)"),
        "expected": _eval(assumptions, "Expected (Base)"),
        "pessimistic": _eval(_scale_sales(D("0.75")), "Pessimistic (-25% sales)"),
        "sales_decrease_20pct": _eval(_scale_sales(D("0.80")), "Sales Decrease (-20%)"),
        "rent_increase_100": _eval(assumptions.model_copy(update={"rent": assumptions.rent + D("100")}), "Rent Increase (+$100/mo)"),
        "supplier_cost_increase_15pct": _eval(_scale_cost(D("1.15")), "Supplier Cost Increase (+15% COGS)"),
        "unexpected_expense_500": _eval(assumptions, "Unexpected Expense ($500 one-time)", extra_one_time_cost=D("500")),
        "delayed_opening_2m": _eval(assumptions, "Delayed Opening (2 months zero sales)", delay_months=2),
    }

    op_steady = D(str(bm["monthly_gross_profit_steady"])) - D(str(bm["monthly_fixed_expenses"]))
    return {
        "currency": cur,
        "evidence_status": "USER_PROVIDED_OR_SIMULATED",
        "monetary_contract": "decimal_string_and_numeric_pair",
        "base_metrics": {
            "startup_investment": serialize_money(cap["total_startup_investment"], cur),
            "working_capital": serialize_money(cap["working_capital_reserve"], cur),
            "required_capital": serialize_money(cap["total_required_capital"], cur),
            "available_capital": serialize_money(cap["available_investment_capital"], cur),
            "emergency_reserve": serialize_money(cap["emergency_reserve_protected"], cur),
            "funding_gap": serialize_money(cap["funding_gap"], cur),
            "monthly_revenue": serialize_money(bm["monthly_revenue_steady"], cur),
            "monthly_fixed_expenses": serialize_money(bm["monthly_fixed_expenses"], cur),
            "monthly_variable_costs": serialize_money(bm["monthly_cogs_steady"], cur),
            "gross_profit": serialize_money(bm["monthly_gross_profit_steady"], cur),
            "operating_profit": serialize_money(op_steady, cur),
            "annual_net_profit": serialize_money(b_sc["annual_net_profit"], cur),
            "contribution_margin_pct": round(float(bm["blended_contribution_margin"]) * 100, 2),
            "break_even_revenue": serialize_money(bm["break_even_revenue"], cur),
            "break_even_units": bm["break_even_units"],
            "required_daily_sales": bm["required_daily_sales"],
            "roi_annual_pct": bm["roi_annual_pct"],
            "payback_months": bm["payback_period_months"],
            "cash_runway_months": bm["cash_runway_months"],
        },
        "scenarios": scenarios,
        "projection_12m": b_sc["months"],
        "cash_flow_reconciled": b_sc["cash_flow_reconciled"],
    }


def answer_financial_what_if(
    *,
    what_if: dict[str, Any],
    assumptions: FinancialAssumptionsV7,
    investment_budget: float = 5000.0,
    emergency_reserve: float = 1000.0,
    premises: str = "rent",
    language: str = "en",
    business_label: str = "Business",
) -> dict[str, Any]:
    """Answer Phase 11 entrepreneur financial what-if questions deterministically with Decimal math."""
    base = _run_v7_plan(assumptions, investment_budget, emergency_reserve, premises)
    cap = base["capital_summary"]
    bm = base["base_metrics"]
    cur = assumptions.currency
    sym = "$" if cur == "USD" else "KHR "
    km = language == "km"

    rev_base = D(str(bm["monthly_revenue_steady"]))
    cogs_base = D(str(bm["monthly_cogs_steady"]))
    fixed_base = D(str(bm["monthly_fixed_expenses"]))
    op_base = rev_base - cogs_base - fixed_base
    cm_ratio = D(str(bm["blended_contribution_margin"]))
    avail = D(str(cap["available_investment_capital"]))
    startup = D(str(cap["total_startup_investment"]))
    reserve_dec = D(str(cap["emergency_reserve_protected"]))
    operating_cash = max(D("0"), avail - startup)

    kind = what_if["kind"]
    details: dict[str, Any] = {
        "kind": kind,
        "currency": cur,
        "business": business_label,
        "evidence_status": "SIMULATED_OR_USER_PROVIDED",
    }

    if kind == "sales_decrease_pct":
        pct = D(str(what_if.get("pct", 20)))
        factor = max(D("0"), D("1") - pct / D("100"))
        mod = assumptions.model_copy(
            update={
                "products": [
                    pr.model_copy(update={"expected_daily_sales": max(0, int(round(float(pr.expected_daily_sales) * float(factor))))})
                    for pr in assumptions.products
                ]
            }
        )
        sb = _run_v7_plan(mod, investment_budget, emergency_reserve, premises)["base_metrics"]
        new_rev = D(str(sb["monthly_revenue_steady"]))
        new_op = new_rev - D(str(sb["monthly_cogs_steady"])) - D(str(sb["monthly_fixed_expenses"]))
        delta_op = new_op - op_base
        details |= {
            "sales_decrease_pct": float(pct),
            "base_monthly_revenue": serialize_money(rev_base, cur),
            "stressed_monthly_revenue": serialize_money(new_rev, cur),
            "base_operating_profit": serialize_money(op_base, cur),
            "stressed_operating_profit": serialize_money(new_op, cur),
            "profit_change": serialize_money(delta_op, cur),
        }
        ans = (
            f"បើការលក់សម្រាប់ {business_label} ថយចុះ {pct}% (ផ្អែកលើការសន្មតបច្ចុប្បន្ន)៖ "
            f"ចំណូលប្រចាំខែធ្លាក់ពី {sym}{rev_base:,.2f} មក {sym}{new_rev:,.2f} ហើយប្រាក់ចំណេញប្រតិបត្តិការផ្លាស់ប្តូរពី "
            f"{sym}{op_base:,.2f} មក {sym}{new_op:,.2f} (ប្រែប្រួល {sym}{delta_op:,.2f}/ខែ)។"
            if km
            else f"If sales for {business_label} decrease by {pct}% (based on current assumptions): "
            f"monthly revenue drops from {sym}{rev_base:,.2f} to {sym}{new_rev:,.2f}, and monthly operating profit changes from "
            f"{sym}{op_base:,.2f} to {sym}{new_op:,.2f} (change: {sym}{delta_op:,.2f}/month)."
        )

    elif kind in ("rent_increase_usd", "rent_increase_pct"):
        if kind == "rent_increase_pct":
            pct = D(str(what_if.get("pct", 20)))
            inc = (assumptions.rent * pct / D("100")).quantize(D("0.01"), rounding=ROUND_HALF_UP)
        else:
            inc = D(str(what_if.get("amount", 100)))
        mod = assumptions.model_copy(update={"rent": assumptions.rent + inc})
        sb = _run_v7_plan(mod, investment_budget, emergency_reserve, premises)["base_metrics"]
        new_fixed = D(str(sb["monthly_fixed_expenses"]))
        new_op = D(str(sb["monthly_gross_profit_steady"])) - new_fixed
        new_be_rev = sb["break_even_revenue"]
        details |= {
            "rent_increase": serialize_money(inc, cur),
            "new_monthly_fixed_expenses": serialize_money(new_fixed, cur),
            "base_operating_profit": serialize_money(op_base, cur),
            "stressed_operating_profit": serialize_money(new_op, cur),
            "new_break_even_revenue": serialize_money(new_be_rev, cur),
            "new_required_daily_sales": sb["required_daily_sales"],
        }
        ans = (
            f"បើថ្លៃជួលកើនឡើង {sym}{inc:,.2f}/ខែ៖ ចំណាយថេរប្រចាំខែកើនដល់ {sym}{new_fixed:,.2f} "
            f"ប្រាក់ចំណេញប្រតិបត្តិការថយពី {sym}{op_base:,.2f} មក {sym}{new_op:,.2f} "
            f"ហើយចំណូលចំណុចរួចថ្លៃដើមថ្មីគឺ {sym}{float(new_be_rev or 0):,.2f}/ខែ។"
            if km
            else f"If monthly rent increases by {sym}{inc:,.2f}: fixed expenses rise to {sym}{new_fixed:,.2f}/month, "
            f"operating profit changes from {sym}{op_base:,.2f} to {sym}{new_op:,.2f}/month, "
            f"and break-even revenue rises to {sym}{float(new_be_rev or 0):,.2f}/month ({sb['required_daily_sales']} units/day)."
        )

    elif kind == "payback_period":
        pb = bm.get("payback_period_months")
        req_cap = D(str(cap["total_required_capital"]))
        details |= {
            "total_required_capital": serialize_money(req_cap, cur),
            "monthly_operating_profit": serialize_money(op_base, cur),
            "payback_period_months": pb,
        }
        if pb is not None:
            ans = (
                f"ផ្អែកលើការសន្មតបច្ចុប្បន្នសម្រាប់ {business_label} (ដើមទុនត្រូវការ {sym}{req_cap:,.2f} · ប្រាក់ចំណេញប្រតិបត្តិការសន្មត {sym}{op_base:,.2f}/ខែ)៖ "
                f"រយៈពេលរួចដើមប៉ាន់ស្មានគឺប្រហែល {pb} ខែ។ នេះជាការគណនាពីការសន្មត មិនមែនជាការធានាប្រាក់ចំណេញទេ។"
                if km
                else f"Under current assumptions for {business_label} (required capital {sym}{req_cap:,.2f}, modeled operating profit {sym}{op_base:,.2f}/month): "
                f"estimated payback period is approximately {pb} months. This is a deterministic scenario calculation, not a profit guarantee."
            )
        else:
            ans = (
                f"ក្រោមការសន្មតបច្ចុប្បន្នសម្រាប់ {business_label} ប្រាក់ចំណេញប្រតិបត្តិការមិនទាន់វិជ្ជមានទេ ({sym}{op_base:,.2f}/ខែ) ដូច្នេះមិនអាចកំណត់រយៈពេលរួចដើមបានទេ។"
                if km
                else f"Under current assumptions for {business_label}, modeled operating profit is non-positive ({sym}{op_base:,.2f}/month), so payback period is undefined."
            )

    elif kind == "daily_break_even_units":
        be_units = bm["break_even_units"]
        be_daily = bm["required_daily_sales"]
        be_rev = bm["break_even_revenue"]
        op_days = assumptions.products[0].operating_days if assumptions.products else 26
        details |= {
            "break_even_units_per_month": be_units,
            "required_daily_sales": be_daily,
            "operating_days_per_month": op_days,
            "break_even_revenue": serialize_money(be_rev, cur),
            "monthly_fixed_expenses": serialize_money(fixed_base, cur),
        }
        ans = (
            f"ដើម្បីឈានដល់ចំណុចរួចថ្លៃដើមសម្រាប់ {business_label} (ចំណាយថេរ {sym}{fixed_base:,.2f}/ខែ · ដំណើរការ {op_days} ថ្ងៃ/ខែ)៖ "
            f"អ្នកត្រូវលក់ប្រហែល {be_daily} ឯកតា/ថ្ងៃ ({be_units} ឯកតា/ខែ ឬចំណូល {sym}{float(be_rev or 0):,.2f}/ខែ)។"
            if km
            else f"To break even for {business_label} (fixed costs {sym}{fixed_base:,.2f}/month over {op_days} operating days/month): "
            f"you must sell approximately {be_daily} units/day ({be_units} units/month, or {sym}{float(be_rev or 0):,.2f}/month revenue)."
        )

    elif kind == "revenue_for_target_profit":
        target = D(str(what_if.get("target_profit", 500)))
        req_rev = ((fixed_base + target) / cm_ratio).quantize(D("0.01"), rounding=ROUND_HALF_UP) if cm_ratio > 0 else None
        avg_price = assumptions.products[0].selling_price if assumptions.products else D("1")
        op_days = assumptions.products[0].operating_days if assumptions.products else 26
        req_daily = (req_rev / avg_price / D(op_days)).quantize(D("0.1"), rounding=ROUND_HALF_UP) if (req_rev and avg_price > 0) else None
        details |= {
            "target_monthly_profit": serialize_money(target, cur),
            "monthly_fixed_expenses": serialize_money(fixed_base, cur),
            "contribution_margin_pct": round(float(cm_ratio * 100), 2),
            "required_monthly_revenue": serialize_money(req_rev, cur),
            "required_daily_units": float(req_daily) if req_daily is not None else None,
        }
        if req_rev is not None:
            ans = (
                f"ដើម្បីទទួលបានប្រាក់ចំណេញប្រតិបត្តិការ {sym}{target:,.2f}/ខែ (ចំណាយថេរ {sym}{fixed_base:,.2f}/ខែ · អត្រាប្រាក់ចំណេញរួម {float(cm_ratio*100):.1f}%)៖ "
                f"អ្នកត្រូវការចំណូលប្រចាំខែ {sym}{req_rev:,.2f} (ប្រហែល {req_daily} ឯកតា/ថ្ងៃ)។ នេះជាការគណនាតាមរូបមន្ត មិនមែនជាការធានាចំណេញទេ។"
                if km
                else f"To achieve {sym}{target:,.2f}/month operating profit (fixed costs {sym}{fixed_base:,.2f}/month, contribution margin {float(cm_ratio*100):.1f}%): "
                f"required monthly revenue is {sym}{req_rev:,.2f} (~{req_daily} units/day). This is a deterministic formula, not a profit guarantee."
            )
        else:
            ans = (
                "មិនអាចគណនាចំណូលគោលដៅបានទេ ព្រោះអត្រាប្រាក់ចំណេញរួម <= 0%។"
                if km
                else "Cannot compute target-profit revenue because contribution margin is <= 0%."
            )

    else:  # zero_revenue_runway
        months = int(what_if.get("months", 3))
        needed_cash = (fixed_base * D(months)).quantize(D("0.01"), rounding=ROUND_HALF_UP)
        runway_m = (operating_cash / fixed_base).quantize(D("0.1"), rounding=ROUND_HALF_UP) if fixed_base > 0 else D("0")
        can_survive = operating_cash >= needed_cash
        shortfall = max(D("0"), needed_cash - operating_cash)
        details |= {
            "requested_zero_revenue_months": months,
            "monthly_fixed_expenses": serialize_money(fixed_base, cur),
            "required_cash_for_months": serialize_money(needed_cash, cur),
            "operating_cash_after_startup": serialize_money(operating_cash, cur),
            "emergency_reserve_kept_untouched": serialize_money(reserve_dec, cur),
            "estimated_runway_months": float(runway_m),
            "can_operate_without_revenue": can_survive,
            "cash_shortfall": serialize_money(shortfall, cur),
        }
        ans = (
            f"សម្រាប់ការដំណើរការ {months} ខែដោយគ្មានចំណូល (រក្សាប្រាក់បម្រុងផ្ទាល់ខ្លួន {sym}{reserve_dec:,.2f} ទុកដាច់ដោយឡែក)៖ "
            f"ត្រូវការសាច់ប្រាក់ {sym}{needed_cash:,.2f} (ចំណាយថេរ {sym}{fixed_base:,.2f}/ខែ)។ "
            f"សាច់ប្រាក់ប្រតិបត្តិការក្រោយចាប់ផ្តើមមាន {sym}{operating_cash:,.2f} (~{runway_m} ខែ) -> "
            f"{'អាចទ្រាំទ្របាន' if can_survive else f'មិនគ្រប់គ្រាន់ទេ (ខ្វះ {sym}{shortfall:,.2f})'}។"
            if km
            else f"To operate {months} month(s) with zero revenue (keeping personal emergency reserve of {sym}{reserve_dec:,.2f} untouched): "
            f"you need {sym}{needed_cash:,.2f} ({sym}{fixed_base:,.2f}/month fixed expenses). "
            f"Available operating cash after startup costs is {sym}{operating_cash:,.2f} (~{runway_m} months runway) -> "
            f"{'YES, sufficient operating cash.' if can_survive else f'NO, shortfall of {sym}{shortfall:,.2f}.'}"
        )

    return {
        "answer": ans,
        "calculation": details,
        "provider": "deterministic",
        "model": None,
        "generation_mode": "deterministic_fallback",
    }
