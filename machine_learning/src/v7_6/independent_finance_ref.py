"""Phase 1 (Issue B): 100% Standalone Independent Reference Financial Calculator.

CRITICAL SCIENTIFIC GUARANTEE:
- Imports ZERO production financial calculation modules (`src/v7/`, `src/v7_5/financial_scenarios.py`,
  `src/financial_engine.py`, etc.). Uses ONLY Python's standard library `decimal.Decimal`.
- Serves as an independent mathematical oracle to cross-verify production financial outputs
  across USD, KHR, owned-equipment deductions, home/rent modes, zero sales, and stress tests.
"""

from __future__ import annotations

from decimal import Decimal as D, ROUND_HALF_UP
from typing import Any


def _q(val: D, currency: str) -> D:
    step = D("1") if currency == "KHR" else D("0.01")
    return val.quantize(step, rounding=ROUND_HALF_UP)


def independent_reference_finance(
    *,
    investment_budget: float,
    emergency_reserve: float,
    equipment_cost: float,
    equipment_deduction: float,
    initial_inventory: float,
    setup_expenses: float,
    rental_deposit: float,
    monthly_rent: float,
    monthly_salaries: float,
    monthly_utilities: float,
    monthly_other_fixed: float,
    working_capital_months: int,
    selling_price: float,
    unit_cost: float,
    expected_daily_units: int,
    operating_days: int,
    premises: str = "rent",
    currency: str = "USD",
    sales_multiplier: float = 1.0,
) -> dict[str, Any]:
    """Independent reference implementation of deterministic startup & monthly operating finance."""
    bud = D(str(investment_budget))
    res = D(str(emergency_reserve))
    if bud < 0 or res < 0 or res > bud:
        raise ValueError("Invalid budget/reserve in reference oracle.")

    avail = _q(bud - res, currency)
    no_rent = premises in ("own", "home", "online")

    eff_eq = max(D("0"), D(str(equipment_cost)) - D(str(equipment_deduction)))
    eff_dep = D("0") if no_rent else D(str(rental_deposit))
    eff_rent = D("0") if no_rent else D(str(monthly_rent))

    startup = _q(eff_eq + D(str(initial_inventory)) + D(str(setup_expenses)) + eff_dep, currency)
    m_fixed = _q(eff_rent + D(str(monthly_salaries)) + D(str(monthly_utilities)) + D(str(monthly_other_fixed)), currency)
    wc = _q(m_fixed * D(working_capital_months), currency)
    total_req = _q(startup + wc, currency)
    funding_gap = _q(max(D("0"), total_req - avail), currency)

    # Monthly operating scenario
    eff_daily = max(0, int((D(str(expected_daily_units)) * D(str(sales_multiplier))).quantize(D("1"), rounding=ROUND_HALF_UP)))
    m_units = D(eff_daily) * D(operating_days)
    price = D(str(selling_price))
    ucost = D(str(unit_cost))

    m_rev = _q(m_units * price, currency)
    m_var = _q(m_units * ucost, currency)
    gross = _q(m_rev - m_var, currency)
    net_op = _q(gross - m_fixed, currency)

    unit_margin = price - ucost
    cm_ratio = (unit_margin / price) if price > 0 else D("0")
    be_sales = _q(m_fixed / cm_ratio, currency) if cm_ratio > 0 else None
    be_units = float((m_fixed / unit_margin).quantize(D("0.1"), rounding=ROUND_HALF_UP)) if unit_margin > 0 else None
    payback = float((total_req / net_op).quantize(D("0.1"), rounding=ROUND_HALF_UP)) if (net_op > 0 and total_req > 0) else None
    op_cash = max(D("0"), avail - startup)
    runway = float((op_cash / m_fixed).quantize(D("0.1"), rounding=ROUND_HALF_UP)) if m_fixed > 0 else None

    return {
        "currency": currency,
        "available_capital": float(avail),
        "startup_investment": float(startup),
        "working_capital": float(wc),
        "total_required_capital": float(total_req),
        "funding_gap": float(funding_gap),
        "monthly_fixed_costs": float(m_fixed),
        "monthly_revenue": float(m_rev),
        "monthly_variable_costs": float(m_var),
        "gross_profit": float(gross),
        "net_operating_profit": float(net_op),
        "break_even_sales": float(be_sales) if be_sales is not None else None,
        "break_even_units": be_units,
        "payback_period_months": payback,
        "zero_revenue_runway_months": runway,
    }


def independent_monthly_revenue_calc(
    *,
    unit_price: float,
    daily_units: float,
    operating_days: int = 26,
    currency: str = "KHR",
) -> dict[str, Any]:
    """Standalone exact Decimal monthly revenue calculator for conversational Khmer financial Q&A."""
    p = D(str(unit_price))
    q = D(str(daily_units))
    d = D(str(operating_days))
    if p < 0 or q < 0 or operating_days < 1 or operating_days > 31:
        raise ValueError("Invalid price, volume, or operating days.")
    daily_rev = _q(p * q, currency)
    monthly_rev = _q(daily_rev * d, currency)
    return {
        "unit_price": float(_q(p, currency)),
        "daily_units": float(q),
        "operating_days": operating_days,
        "currency": currency,
        "daily_revenue": float(daily_rev),
        "monthly_revenue": float(monthly_rev),
        "is_profit": False,
    }
