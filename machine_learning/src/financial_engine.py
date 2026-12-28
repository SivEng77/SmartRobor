"""Single-currency monthly scenarios with constant sales and cash costs."""

from decimal import ROUND_CEILING, ROUND_HALF_UP, localcontext
from decimal import Decimal as D
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

Amount = Annotated[D, Field(ge=0, le=10**13, max_digits=15, decimal_places=2)]
Ratio = Annotated[D, Field(ge=0, le=1, decimal_places=6)]


class Strict(BaseModel):
    model_config = ConfigDict(
        extra="forbid", allow_inf_nan=False, str_strip_whitespace=True
    )


class Budget(Strict):
    currency: Literal["USD", "KHR"] = "USD"
    investment_budget: Amount
    emergency_reserve: Amount = D(0)
    working_capital_months: int = Field(3, ge=0, le=60)
    expected_monthly_income: Amount | None = None

    @model_validator(mode="after")
    def sufficient(self):
        if self.emergency_reserve > self.investment_budget:
            raise ValueError("Reserve exceeds budget")
        return self


class Finance(Budget):
    equipment_cost: Amount
    initial_inventory: Amount
    setup_cost: Amount
    rental_deposit: Amount = D(0)
    monthly_rent: Amount
    monthly_salary: Amount
    monthly_utilities: Amount
    other_monthly_cost: Amount
    contribution_margin: Ratio
    monthly_revenue: Amount | None = None
    unit_price: Amount | None = Field(None, gt=0)
    monthly_cogs: Amount | None = None
    tax_and_interest: Amount | None = None
    conservative_factor: D = Field(D(".8"), ge=0, le=1, decimal_places=4)
    optimistic_factor: D = Field(D("1.2"), ge=1, le=5, decimal_places=4)

    @model_validator(mode="after")
    def consistent(self):
        if self.monthly_cogs is not None and (
            self.monthly_revenue is None
            or self.monthly_cogs > self.monthly_revenue * (1 - self.contribution_margin)
        ):
            raise ValueError("COGS must be part of variable costs")
        return self


def calculate(f: Finance, factor: D = D(1)) -> dict:
    """All inputs share the declared currency. Round only displayed results."""
    available = f.investment_budget - f.emergency_reserve
    startup = f.equipment_cost + f.initial_inventory + f.setup_cost + f.rental_deposit
    fixed = (
        f.monthly_rent + f.monthly_salary + f.monthly_utilities + f.other_monthly_cost
    )
    work = fixed * f.working_capital_months
    required = startup + work
    cash = available - startup
    margin = f.contribution_margin
    revenue = None if f.monthly_revenue is None else f.monthly_revenue * factor
    operating = None if revenue is None else revenue * margin - fixed
    net = (
        None
        if operating is None or f.tax_and_interest is None
        else operating - f.tax_and_interest
    )
    flow = net if net is not None else operating
    goal = f.expected_monthly_income

    def rounded(n):
        with localcontext() as ctx:
            ctx.prec = 60
            return (
                float(n.quantize(D(".01"), rounding=ROUND_HALF_UP))
                if isinstance(n, D)
                else n
            )

    values = dict(
        currency=f.currency,
        available_budget=available,
        emergency_reserve=f.emergency_reserve,
        startup_cost=startup,
        monthly_fixed_cost=fixed,
        working_capital=work,
        total_required=required,
        remaining_available_budget=available - required,
        funding_gap=max(0, required - available),
        contribution_margin=margin,
        monthly_revenue=revenue,
        variable_expenses=None if revenue is None else revenue * (1 - margin),
        gross_profit=None
        if f.monthly_cogs is None
        else revenue - f.monthly_cogs * factor,
        operating_profit=operating,
        net_profit=net,
        break_even_revenue=fixed / margin if margin else None,
        break_even_units=int(
            (fixed / (margin * f.unit_price)).to_integral_value(rounding=ROUND_CEILING)
        )
        if margin and f.unit_price
        else None,
        roi_annual_pct=net * 1200 / required if required and net is not None else None,
        payback_months=required / flow if flow is not None and flow > 0 else None,
        runway_months=max(0, cash) / -flow if flow is not None and flow < 0 else None,
        income_compatible=net >= goal if net is not None and goal is not None else None,
        monthly_cash_flow=flow,
        cash_flow_basis="net" if net is not None else "operating",
        closing_cash_12m=None
        if flow is None
        else [rounded(cash + i * flow) for i in range(1, 13)],
    )
    return {
        k: (float(v) if k == "contribution_margin" else rounded(v))
        for k, v in values.items()
    }


def scenarios(f: Finance) -> dict:
    return {
        k: calculate(f, v)
        for k, v in [
            ("conservative", f.conservative_factor),
            ("base", D(1)),
            ("optimistic", f.optimistic_factor),
        ]
    }
