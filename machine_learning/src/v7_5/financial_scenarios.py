"""Phase 8: Deterministic Financial Scenario Intelligence & 7 Interactive What-If Handlers (Decimal Arithmetic).

Guarantees:
- Exact Decimal arithmetic throughout; LLMs NEVER compute or overwrite financial figures.
- Supports Conservative (0.75x), Base (1.00x), and Optimistic (1.20x) scenarios.
- Supports USD and KHR with configurable exchange rate + documented source & date.
- Zero division protection; finite payback period is NEVER shown when monthly cash flow <= 0 (returns None).
- Documents the provenance/source of every financial input (USER_PROVIDED, SIMULATED, ILLUSTRATIVE_ASSUMPTION).
- Supports all 7 interactive Phase-8 what-if scenarios:
  1. rent_increase_pct (+20% rent)
  2. sales_decrease_pct (-30% sales)
  3. hire_employee (add an employee salary)
  4. reduce_starting_capital (lower starting investment budget)
  5. own_equipment (already own required equipment -> $0 equipment outlay)
  6. start_from_home (eliminate rent & rental deposit)
  7. change_location (re-evaluate province context without fabricating local rent)
"""

from __future__ import annotations

import json
from decimal import Decimal as D, ROUND_HALF_UP
from typing import Any

from src.core.paths import resolve_project_root
from src.v7.financial.engine import compute_financial_plan
from src.v7.validation.schemas import FinancialAssumptionsV7, ProductItemV7
from src.v7_3.financial_qa import serialize_money
from src.v7_5.catalog import get_opportunity_by_id
from src.v7_5.location_market import analyze_location_market
from src.v7_5.profiling import resolve_province

ROOT = resolve_project_root()
V75_CFG = json.loads((ROOT / "config/v75.json").read_text(encoding="utf-8"))


def _q(val: D, currency: str) -> D:
    step = D("1") if currency == "KHR" else D("0.01")
    return val.quantize(step, rounding=ROUND_HALF_UP)


def build_v75_assumptions(
    *,
    business_id: str = "cafe",
    premises: str | None = "rent",
    currency: str = "USD",
    exchange_rate: dict[str, Any] | None = None,
    overrides: dict[str, Any] | None = None,
) -> tuple[FinancialAssumptionsV7, dict[str, Any]]:
    """Build deterministic FinancialAssumptionsV7 with full per-input source provenance."""
    opp = get_opportunity_by_id(business_id) or get_opportunity_by_id("cafe")
    assert opp is not None

    rate_info = exchange_rate or dict(V75_CFG["exchange_rate_default"])
    fx = D(str(rate_info["khr_per_usd"])) if currency == "KHR" else D("1")
    scale = lambda x: _q(D(str(x)) * fx, currency)

    st_base = D(str(opp["startup_cost_range_usd"]["base"]))
    # Split startup cleanly without double counting: 55% equipment, 25% initial inventory, 20% setup
    eq_def = scale(st_base * D("0.55"))
    inv_def = scale(st_base * D("0.25"))
    setup_def = scale(st_base * D("0.20"))
    no_rent = premises in ("own", "home", "online")

    me = opp["monthly_expense_assumptions_usd"]
    rent_def = D("0") if no_rent else scale(me["rent"])
    dep_def = D("0") if no_rent else rent_def  # Standard 1-month illustrative deposit when renting
    sal_def = scale(me["salaries"])
    util_def = scale(me["utilities"])
    oth_def = scale(me["other_fixed"])

    ue = opp["unit_economics_assumptions_usd"]
    price_def = scale(ue["selling_price"])
    ucost_def = scale(ue["unit_cost"])
    daily_def = int(ue["expected_daily_units"])
    op_days_def = int(ue["operating_days_per_month"])
    wc_m_def = int(opp["working_capital_requirements"]["recommended_months"])

    ov = overrides or {}
    origin_tag = opp["evidence_quality"]  # SIMULATED or ILLUSTRATIVE_ASSUMPTION
    sources: dict[str, str] = {}

    def _pick(key: str, default_val: D) -> D:
        if key in ov and ov[key] is not None:
            v = D(str(ov[key]))
            if v < 0:
                raise ValueError(f"Financial input '{key}' cannot be negative.")
            sources[key] = "USER_PROVIDED"
            return _q(v, currency)
        sources[key] = origin_tag
        return default_val

    equipment = _pick("equipment", eq_def)
    initial_inventory = _pick("initial_inventory", inv_def)
    setup_expenses = _pick("setup_expenses", setup_def)
    rental_deposit = _pick("rental_deposit", dep_def)
    rent = _pick("rent", rent_def)
    salaries = _pick("salaries", sal_def)
    electricity = _pick("electricity", util_def)
    other_fixed = _pick("other_fixed", oth_def)
    selling_price = _pick("selling_price", price_def)
    unit_cost = _pick("unit_cost", ucost_def)

    daily_units = int(ov["expected_daily_sales"]) if ov.get("expected_daily_sales") is not None else daily_def
    if daily_units < 0:
        raise ValueError("expected_daily_sales cannot be negative.")
    sources["expected_daily_sales"] = "USER_PROVIDED" if ov.get("expected_daily_sales") is not None else origin_tag

    op_days = int(ov["operating_days"]) if ov.get("operating_days") is not None else op_days_def
    if not (1 <= op_days <= 31):
        raise ValueError("operating_days must be between 1 and 31.")
    sources["operating_days"] = "USER_PROVIDED" if ov.get("operating_days") is not None else origin_tag

    wc_months = int(ov["working_capital_months"]) if ov.get("working_capital_months") is not None else wc_m_def
    if not (0 <= wc_months <= 60):
        raise ValueError("working_capital_months must be between 0 and 60.")
    sources["working_capital_months"] = "USER_PROVIDED" if ov.get("working_capital_months") is not None else origin_tag

    fa = FinancialAssumptionsV7(
        currency=currency if currency in ("USD", "KHR") else "USD",
        equipment=equipment,
        initial_inventory=initial_inventory,
        renovation=D("0"),
        setup_expenses=setup_expenses,
        rental_deposit=rental_deposit,
        marketing_launch=D("0"),
        other_startup=D("0"),
        working_capital_months=wc_months,
        contingency_pct=D("0"),
        rent=rent,
        salaries=salaries,
        electricity=electricity,
        water=D("0"),
        internet=D("0"),
        transportation=D("0"),
        marketing=D("0"),
        maintenance=D("0"),
        other_fixed=other_fixed,
        products=[
            ProductItemV7(
                name=f"{opp['name_en']} Primary Offering",
                selling_price=selling_price,
                unit_cost=unit_cost,
                expected_daily_sales=daily_units,
                operating_days=op_days,
            )
        ],
    )
    meta = {
        "business_id": opp["business_id"],
        "business_name": opp["name_en"],
        "business_name_km": opp["name_km"],
        "evidence_status": "USER_PROVIDED" if all(v == "USER_PROVIDED" for v in sources.values()) else origin_tag,
        "input_sources": sources,
        "exchange_rate_applied": rate_info if currency == "KHR" else None,
        "disclaimer": (
            "Deterministic scenario calculation using Decimal arithmetic. "
            "Illustrative/simulated assumptions are NOT verified local market prices or profit forecasts."
        ),
    }
    return fa, meta


def _compute_single_scenario(
    fa: FinancialAssumptionsV7,
    *,
    investment_budget: D,
    emergency_reserve: D,
    premises: str,
    sales_multiplier: D,
    label: str,
) -> dict[str, Any]:
    cur = fa.currency
    scaled_products = [
        pr.model_copy(
            update={"expected_daily_sales": max(0, int((D(pr.expected_daily_sales) * sales_multiplier).quantize(D("1"), rounding=ROUND_HALF_UP)))}
        )
        for pr in fa.products
    ]
    mod_fa = fa.model_copy(update={"products": scaled_products})
    plan = compute_financial_plan(
        {
            "investment_budget": float(investment_budget),
            "emergency_reserve": float(emergency_reserve),
            "available_premises": premises,
            "financial_template_origin": "USER_PROVIDED",
            "financial_assumptions": mod_fa.model_dump(mode="json"),
        }
    )
    cap = plan["capital_summary"]
    bm = plan["base_metrics"]
    b12 = plan["scenarios"]["base"]

    rev = D(str(bm["monthly_revenue_steady"]))
    cogs = D(str(bm["monthly_cogs_steady"]))
    fixed = D(str(bm["monthly_fixed_expenses"]))
    gross = rev - cogs
    net_op = gross - fixed
    req_cap = D(str(cap["total_required_capital"]))
    startup = D(str(cap["total_startup_investment"]))

    # Strict Phase 8 rule: NEVER display a finite payback period when monthly operating cash flow <= 0!
    payback_months: float | None = None
    if net_op > 0 and req_cap > 0:
        payback_months = float((req_cap / net_op).quantize(D("0.1"), rounding=ROUND_HALF_UP))

    annual_op_profit = net_op * D("12")
    simple_roi_pct: float | None = None
    if req_cap > 0:
        simple_roi_pct = float(((annual_op_profit / req_cap) * D("100")).quantize(D("0.1"), rounding=ROUND_HALF_UP))

    avail = D(str(cap["available_investment_capital"]))
    operating_cash_after_startup = max(D("0"), avail - startup)
    # Runway = how many months business can survive at 0 revenue (or cover monthly net deficit)
    zero_rev_runway = (
        float((operating_cash_after_startup / fixed).quantize(D("0.1"), rounding=ROUND_HALF_UP))
        if fixed > 0
        else None
    )

    return {
        "scenario": label,
        "sales_multiplier": float(sales_multiplier),
        "monthly_revenue": serialize_money(rev, cur),
        "monthly_variable_costs": serialize_money(cogs, cur),
        "monthly_fixed_costs": serialize_money(fixed, cur),
        "gross_profit": serialize_money(gross, cur),
        "net_operating_profit": serialize_money(net_op, cur),
        "break_even_sales": serialize_money(bm["break_even_revenue"], cur),
        "break_even_units_per_month": bm["break_even_units"],
        "break_even_units_per_day": bm["required_daily_sales"],
        "payback_period_months": payback_months,
        "payback_note": (
            f"Estimated ~{payback_months} months under this scenario's assumptions (not a profit guarantee)."
            if payback_months is not None
            else "Undefined (non-positive operating cash flow under this scenario)."
        ),
        "simple_annual_roi_pct": simple_roi_pct,
        "zero_revenue_cash_runway_months": zero_rev_runway,
        "ending_cash_month_12": serialize_money(b12["ending_cash_month_12"], cur),
        "cash_flow_reconciled": bool(b12["cash_flow_reconciled"]),
        "months_12": b12["months"],
    }


def compute_fast_screening_metrics(
    *,
    opp: dict[str, Any],
    investment_budget_usd: float | None,
    emergency_reserve_usd: float,
    premises_effective: str,
    rent_factor: float = 1.0,
    deposit_factor: float = 1.0,
    equipment_deduction_usd: float = 0.0,
    operating_configuration: str = "rented_physical_shop",
) -> dict[str, Any]:
    """Phase 14: Exact Decimal fast screening calculator (avoids 4x12-month loops per candidate while matching full engine)."""
    st_base = D(str(opp["startup_cost_range_usd"]["base"]))
    ded_d = min(st_base, max(D("0"), D(str(equipment_deduction_usd))))
    no_rent = premises_effective in ("own", "home", "online")
    me = opp["monthly_expense_assumptions_usd"]
    raw_rent = D(str(me["rent"]))
    eff_rent = D("0") if no_rent else _q(raw_rent * D(str(rent_factor)), "USD")
    eff_deposit = D("0") if no_rent else _q(raw_rent * D(str(deposit_factor)), "USD")

    startup_after_ded = max(D("0"), st_base - ded_d) + eff_deposit
    m_fixed = eff_rent + D(str(me["salaries"])) + D(str(me["utilities"])) + D(str(me["other_fixed"]))
    wc_months = int(opp["working_capital_requirements"]["recommended_months"])
    wc = _q(m_fixed * D(wc_months), "USD")
    total_req = _q(startup_after_ded + wc, "USD")

    avail: D | None = None
    gap: D | None = None
    rem: D | None = None
    runway: float | None = None
    if investment_budget_usd is not None:
        avail = max(D("0"), _q(D(str(investment_budget_usd)) - D(str(emergency_reserve_usd)), "USD"))
        gap = max(D("0"), total_req - avail)
        rem = _q(avail - total_req, "USD")
        op_cash = max(D("0"), avail - startup_after_ded)
        runway = float((op_cash / m_fixed).quantize(D("0.1"), rounding=ROUND_HALF_UP)) if m_fixed > 0 else None

    ue = opp["unit_economics_assumptions_usd"]
    price = D(str(ue["selling_price"]))
    ucost = D(str(ue["unit_cost"]))
    daily_u = D(str(ue["expected_daily_units"]))
    op_days = D(str(ue["operating_days_per_month"]))
    cm_ratio = ((price - ucost) / price) if price > 0 else D("0")
    be_sales = _q(m_fixed / cm_ratio, "USD") if cm_ratio > 0 else None

    def _sc_profit_payback(mult: D) -> tuple[float, float | None]:
        units_m = _q(daily_u * mult, "KHR") * op_days
        rev = units_m * price
        var = units_m * ucost
        op = _q(rev - var - m_fixed, "USD")
        pb = float((total_req / op).quantize(D("0.1"), rounding=ROUND_HALF_UP)) if (op > 0 and total_req > 0) else None
        return float(op), pb

    cons_op, cons_pb = _sc_profit_payback(D("0.75"))
    base_op, base_pb = _sc_profit_payback(D("1.00"))
    opt_op, opt_pb = _sc_profit_payback(D("1.20"))

    return {
        "evidence_status": opp["evidence_quality"],
        "operating_configuration": operating_configuration,
        "effective_premises": premises_effective,
        "base_startup_before_deduction_usd": float(_q(st_base + eff_deposit, "USD")),
        "existing_equipment_deduction_usd": float(_q(ded_d, "USD")),
        "startup_cost_usd": float(_q(startup_after_ded, "USD")),
        "working_capital_usd": float(wc),
        "total_required_capital_usd": float(total_req),
        "available_capital_usd": float(avail) if avail is not None else None,
        "funding_gap_usd": float(gap) if gap is not None else None,
        "remaining_buffer_usd": float(rem) if rem is not None else None,
        "monthly_fixed_expenses_usd": float(_q(m_fixed, "USD")),
        "break_even_sales_usd": float(be_sales) if be_sales is not None else None,
        "conservative_operating_profit_usd": cons_op,
        "base_operating_profit_usd": base_op,
        "optimistic_operating_profit_usd": opt_op,
        "payback_scenarios_months": {
            "conservative": cons_pb,
            "base": base_pb,
            "optimistic": opt_pb,
        },
        "cash_runway_months": runway,
    }


def compute_v75_financial_scenarios(
    *,
    business_id: str = "cafe",
    investment_budget: float = 5000.0,
    emergency_reserve: float = 1000.0,
    premises: str = "rent",
    currency: str = "USD",
    exchange_rate: dict[str, Any] | None = None,
    overrides: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Phase 8 3-scenario (Conservative, Base, Optimistic) deterministic Decimal financial suite."""
    budget_d = D(str(investment_budget))
    reserve_d = D(str(emergency_reserve))
    if budget_d < 0 or reserve_d < 0:
        raise ValueError("investment_budget and emergency_reserve must be non-negative.")
    if reserve_d > budget_d:
        raise ValueError(f"Emergency reserve ({reserve_d}) exceeds investment budget ({budget_d}).")

    fa, meta = build_v75_assumptions(
        business_id=business_id,
        premises=premises,
        currency=currency,
        exchange_rate=exchange_rate,
        overrides=overrides,
    )
    cur = fa.currency
    avail_d = budget_d - reserve_d

    # Compute capital breakdown cleanly via V7 engine
    base_plan = compute_financial_plan(
        {
            "investment_budget": float(budget_d),
            "emergency_reserve": float(reserve_d),
            "available_premises": premises,
            "financial_template_origin": "USER_PROVIDED",
            "financial_assumptions": fa.model_dump(mode="json"),
        }
    )
    cap = base_plan["capital_summary"]

    conservative = _compute_single_scenario(
        fa, investment_budget=budget_d, emergency_reserve=reserve_d, premises=premises,
        sales_multiplier=D("0.75"), label="Conservative (-25% sales)",
    )
    base = _compute_single_scenario(
        fa, investment_budget=budget_d, emergency_reserve=reserve_d, premises=premises,
        sales_multiplier=D("1.00"), label="Base (100% assumptions)",
    )
    optimistic = _compute_single_scenario(
        fa, investment_budget=budget_d, emergency_reserve=reserve_d, premises=premises,
        sales_multiplier=D("1.20"), label="Optimistic (+20% sales)",
    )

    return {
        "engine": "7.5",
        "calculation_method": "deterministic_decimal",
        "llm_override_allowed": False,
        "currency": cur,
        "business_id": meta["business_id"],
        "business_name": meta["business_name"],
        "business_name_km": meta["business_name_km"],
        "premises": premises,
        "evidence_status": meta["evidence_status"],
        "input_sources": meta["input_sources"],
        "exchange_rate_applied": meta["exchange_rate_applied"],
        "capital_breakdown": {
            "initial_investment": serialize_money(budget_d, cur),
            "emergency_reserve": serialize_money(reserve_d, cur),
            "available_capital": serialize_money(avail_d, cur),
            "equipment_cost": serialize_money(fa.equipment, cur),
            "initial_inventory": serialize_money(fa.initial_inventory, cur),
            "setup_expenses": serialize_money(fa.setup_expenses, cur),
            "rental_deposit": serialize_money(D("0") if premises in ("own", "home", "online") else fa.rental_deposit, cur),
            "total_startup_investment": serialize_money(cap["total_startup_investment"], cur),
            "working_capital": serialize_money(cap["working_capital_reserve"], cur),
            "total_required_capital": serialize_money(cap["total_required_capital"], cur),
            "funding_gap": serialize_money(cap["funding_gap"], cur),
            "remaining_capital_buffer": serialize_money(avail_d - D(str(cap["total_required_capital"])), cur),
        },
        "scenarios": {
            "conservative": conservative,
            "base": base,
            "optimistic": optimistic,
        },
        "disclaimer": meta["disclaimer"],
    }


def run_v75_what_if(
    *,
    what_if_type: str,
    business_id: str = "cafe",
    investment_budget: float = 5000.0,
    emergency_reserve: float = 1000.0,
    premises: str = "rent",
    currency: str = "USD",
    province: str | None = None,
    exchange_rate: dict[str, Any] | None = None,
    overrides: dict[str, Any] | None = None,
    parameter: float | str | None = None,
    language: str = "km",
) -> dict[str, Any]:
    """Run any of the 7 interactive Phase-8 what-if analyses deterministically."""
    base_suite = compute_v75_financial_scenarios(
        business_id=business_id,
        investment_budget=investment_budget,
        emergency_reserve=emergency_reserve,
        premises=premises,
        currency=currency,
        exchange_rate=exchange_rate,
        overrides=overrides,
    )
    fa_base, _ = build_v75_assumptions(
        business_id=business_id,
        premises=premises,
        currency=currency,
        exchange_rate=exchange_rate,
        overrides=overrides,
    )
    base_b = base_suite["scenarios"]["base"]
    base_cap = base_suite["capital_breakdown"]
    cur = base_suite["currency"]
    sym = "$" if cur == "USD" else "KHR "
    km = language == "km"

    mod_overrides = dict(overrides or {})
    mod_budget = investment_budget
    mod_premises = premises
    mod_sales_mult = D("1.00")
    location_comparison: dict[str, Any] | None = None
    desc_en = ""
    desc_km = ""

    if what_if_type == "rent_increase_pct":
        pct = float(parameter) if parameter is not None else 20.0
        if pct < -100:
            raise ValueError("Rent change percentage cannot be below -100%.")
        new_rent = float(_q(fa_base.rent * (D("1") + D(str(pct)) / D("100")), cur))
        mod_overrides["rent"] = new_rent
        desc_en = f"Rent increases by {pct:g}% (from {sym}{float(fa_base.rent):,.2f} to {sym}{new_rent:,.2f}/month)"
        desc_km = f"ថ្លៃជួលកើនឡើង {pct:g}% (ពី {sym}{float(fa_base.rent):,.2f} ដល់ {sym}{new_rent:,.2f}/ខែ)"

    elif what_if_type == "sales_decrease_pct":
        pct = float(parameter) if parameter is not None else 30.0
        if not (0 <= pct <= 100):
            raise ValueError("Sales decrease percentage must be between 0 and 100.")
        mod_sales_mult = max(D("0"), D("1") - D(str(pct)) / D("100"))
        desc_en = f"Sales volume decreases by {pct:g}%"
        desc_km = f"បរិមាណលក់ថយចុះ {pct:g}%"

    elif what_if_type == "hire_employee":
        rate_info = exchange_rate or dict(V75_CFG["exchange_rate_default"])
        default_sal = 220.0 * float(rate_info["khr_per_usd"]) if cur == "KHR" else 220.0
        add_sal = float(parameter) if parameter is not None else default_sal
        if add_sal < 0:
            raise ValueError("Additional employee salary cannot be negative.")
        new_sal = float(_q(fa_base.salaries + D(str(add_sal)), cur))
        mod_overrides["salaries"] = new_sal
        desc_en = f"Hire 1 additional employee (+{sym}{add_sal:,.2f}/month illustrative salary -> total salaries {sym}{new_sal:,.2f}/month)"
        desc_km = f"ជួលបុគ្គលិកបន្ថែម ១ នាក់ (+{sym}{add_sal:,.2f}/ខែ -> ប្រាក់ខែសរុប {sym}{new_sal:,.2f}/ខែ)"

    elif what_if_type == "reduce_starting_capital":
        reduce_pct = float(parameter) if parameter is not None else 20.0
        if not (0 < reduce_pct < 100):
            raise ValueError("Capital reduction percentage must be between 0 and 100.")
        mod_budget = round(investment_budget * (1.0 - reduce_pct / 100.0), 2)
        if mod_budget < emergency_reserve:
            mod_budget = emergency_reserve
        desc_en = f"Reduce starting investment budget by {reduce_pct:g}% (from {sym}{investment_budget:,.2f} to {sym}{mod_budget:,.2f})"
        desc_km = f"កាត់បន្ថយដើមទុនចាប់ផ្តើម {reduce_pct:g}% (ពី {sym}{investment_budget:,.2f} មក {sym}{mod_budget:,.2f})"

    elif what_if_type == "own_equipment":
        mod_overrides["equipment"] = 0.0
        desc_en = f"Already own required equipment (saves {sym}{float(fa_base.equipment):,.2f} upfront)"
        desc_km = f"មានឧបករណ៍ប្រើប្រាស់ស្រាប់ (សន្សំទុនចាប់ផ្តើម {sym}{float(fa_base.equipment):,.2f})"

    elif what_if_type == "start_from_home":
        mod_premises = "home"
        mod_overrides["rent"] = 0.0
        mod_overrides["rental_deposit"] = 0.0
        desc_en = f"Start from home (eliminates {sym}{float(fa_base.rent):,.2f}/month rent and rental deposit)"
        desc_km = f"ចាប់ផ្តើមពីផ្ទះ (កាត់បន្ថយថ្លៃជួល {sym}{float(fa_base.rent):,.2f}/ខែ និងប្រាក់កក់)"

    elif what_if_type == "change_location":
        target_prov = resolve_province(str(parameter)) if parameter else "Siem Reap"
        old_loc = analyze_location_market(province=province or "Phnom Penh", business_id=business_id)
        new_loc = analyze_location_market(province=target_prov, business_id=business_id)
        location_comparison = {
            "from_province": old_loc["location"]["province"],
            "to_province": new_loc["location"]["province"],
            "from_osm_pois": old_loc["observed_mapped_businesses_osm"]["province_total_pois"],
            "to_osm_pois": new_loc["observed_mapped_businesses_osm"]["province_total_pois"],
            "from_moc_companies": old_loc["registered_companies_moc"]["province_total_registered"],
            "to_moc_companies": new_loc["registered_companies_moc"]["province_total_registered"],
            "from_census_2022": old_loc["estimated_geographic_context_census_2022"]["province_establishments_2022"],
            "to_census_2022": new_loc["estimated_geographic_context_census_2022"]["province_establishments_2022"],
            "rent_note": "SmartRobor does NOT fabricate provincial rent multipliers; enter your actual local rent quote to recalculate fixed expenses.",
        }
        desc_en = f"Change business location from {old_loc['location']['province']} to {new_loc['location']['province']} (financials held constant until local rent is verified)"
        desc_km = f"ប្ដូរទីតាំងអាជីវកម្មពី {old_loc['location']['province']} ទៅ {new_loc['location']['province']} (មិនប្រឌិតថ្លៃជួលថ្មីទេ — សូមបញ្ចូលថ្លៃជួលជាក់ស្តែង)"

    else:
        raise ValueError(
            f"Unsupported what_if_type '{what_if_type}'. Supported: rent_increase_pct, sales_decrease_pct, "
            "hire_employee, reduce_starting_capital, own_equipment, start_from_home, change_location."
        )

    # Compute stressed scenario
    mod_fa, _ = build_v75_assumptions(
        business_id=business_id,
        premises=mod_premises,
        currency=currency,
        exchange_rate=exchange_rate,
        overrides=mod_overrides,
    )
    stressed_suite = compute_v75_financial_scenarios(
        business_id=business_id,
        investment_budget=mod_budget,
        emergency_reserve=emergency_reserve,
        premises=mod_premises,
        currency=currency,
        exchange_rate=exchange_rate,
        overrides=mod_overrides,
    )
    if mod_sales_mult != D("1.00"):
        stressed_sc = _compute_single_scenario(
            mod_fa,
            investment_budget=D(str(mod_budget)),
            emergency_reserve=D(str(emergency_reserve)),
            premises=mod_premises,
            sales_multiplier=mod_sales_mult,
            label=f"What-If: {what_if_type}",
        )
    else:
        stressed_sc = stressed_suite["scenarios"]["base"]

    st_cap = stressed_suite["capital_breakdown"]
    delta_op = D(str(stressed_sc["net_operating_profit"]["decimal"])) - D(str(base_b["net_operating_profit"]["decimal"]))
    delta_req = D(str(st_cap["total_required_capital"]["decimal"])) - D(str(base_cap["total_required_capital"]["decimal"]))
    delta_gap = D(str(st_cap["funding_gap"]["decimal"])) - D(str(base_cap["funding_gap"]["decimal"]))

    summary_en = (
        f"What-If ({desc_en}): Required capital changes from {sym}{base_cap['total_required_capital']['amount']:,.2f} "
        f"to {sym}{st_cap['total_required_capital']['amount']:,.2f} (funding gap: {sym}{st_cap['funding_gap']['amount']:,.2f}). "
        f"Monthly net operating profit moves from {sym}{base_b['net_operating_profit']['amount']:,.2f} "
        f"to {sym}{stressed_sc['net_operating_profit']['amount']:,.2f} ({sym}{float(delta_op):+,.2f}/month). "
        f"Payback: {stressed_sc['payback_period_months']} months." if stressed_sc["payback_period_months"] is not None
        else f"What-If ({desc_en}): Required capital is {sym}{st_cap['total_required_capital']['amount']:,.2f} "
        f"(funding gap: {sym}{st_cap['funding_gap']['amount']:,.2f}). Monthly net operating profit becomes "
        f"{sym}{stressed_sc['net_operating_profit']['amount']:,.2f} — payback is UNDEFINED because cash flow is non-positive."
    )
    summary_km = (
        f"ការវិភាគសាកល្បង ({desc_km})៖ ដើមទុនត្រូវការផ្លាស់ប្តូរពី {sym}{base_cap['total_required_capital']['amount']:,.2f} "
        f"ទៅ {sym}{st_cap['total_required_capital']['amount']:,.2f} (ខ្វះទុន៖ {sym}{st_cap['funding_gap']['amount']:,.2f})។ "
        f"ប្រាក់ចំណេញប្រតិបត្តិការប្រចាំខែផ្លាស់ប្តូរពី {sym}{base_b['net_operating_profit']['amount']:,.2f} "
        f"ទៅ {sym}{stressed_sc['net_operating_profit']['amount']:,.2f} ({sym}{float(delta_op):+,.2f}/ខែ)។ "
        + (
            f"រយៈពេលរួចដើមប៉ាន់ស្មាន៖ {stressed_sc['payback_period_months']} ខែ។"
            if stressed_sc["payback_period_months"] is not None
            else "រយៈពេលរួចដើមមិនអាចកំណត់បានទេ ព្រោះលំហូរសាច់ប្រាក់ប្រតិបត្តិការមិនវិជ្ជមាន។"
        )
    )

    return {
        "engine": "7.5",
        "what_if_type": what_if_type,
        "business_id": base_suite["business_id"],
        "currency": cur,
        "evidence_status": base_suite["evidence_status"],
        "description_en": desc_en,
        "description_km": desc_km,
        "summary_en": summary_en,
        "summary_km": summary_km,
        "answer": summary_km if km else summary_en,
        "before": {
            "total_required_capital": base_cap["total_required_capital"],
            "funding_gap": base_cap["funding_gap"],
            "monthly_revenue": base_b["monthly_revenue"],
            "monthly_fixed_costs": base_b["monthly_fixed_costs"],
            "net_operating_profit": base_b["net_operating_profit"],
            "break_even_sales": base_b["break_even_sales"],
            "payback_period_months": base_b["payback_period_months"],
            "zero_revenue_cash_runway_months": base_b["zero_revenue_cash_runway_months"],
        },
        "after": {
            "total_required_capital": st_cap["total_required_capital"],
            "funding_gap": st_cap["funding_gap"],
            "monthly_revenue": stressed_sc["monthly_revenue"],
            "monthly_fixed_costs": stressed_sc["monthly_fixed_costs"],
            "net_operating_profit": stressed_sc["net_operating_profit"],
            "break_even_sales": stressed_sc["break_even_sales"],
            "payback_period_months": stressed_sc["payback_period_months"],
            "zero_revenue_cash_runway_months": stressed_sc["zero_revenue_cash_runway_months"],
        },
        "deltas": {
            "required_capital_change": serialize_money(delta_req, cur),
            "funding_gap_change": serialize_money(delta_gap, cur),
            "monthly_operating_profit_change": serialize_money(delta_op, cur),
        },
        "location_comparison": location_comparison,
        "disclaimer": "Deterministic Decimal what-if calculation. Never overrides verified user inputs or predicts guaranteed profit.",
    }
