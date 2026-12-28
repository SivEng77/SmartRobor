"""Evidence-limited planning. Monetary inputs share a single currency."""

import json
import uuid
from datetime import date
from decimal import ROUND_CEILING, ROUND_DOWN
from decimal import Decimal as D
from functools import lru_cache
from typing import Literal

from pydantic import Field, model_validator

from src.directory import OSM, ROOT, connect
from src.financial_engine import Amount, Finance, Strict, calculate
from src.v5.screening import catalog, census, km_names


class ExchangeRate(Strict):
    khr_per_usd: D = Field(gt=0, le=10**8, decimal_places=6)
    source: str = Field(min_length=1, max_length=200)
    observed_on: date


class Profile(Strict):
    exchange_rate: ExchangeRate | None = None
    investment_budget: Amount | None = None
    currency: Literal["USD", "KHR"] | None = None
    emergency_reserve: Amount | None = None
    monthly_income: Amount | None = None
    living_expenses: Amount | None = None
    commitments: Amount | None = None
    debt: Amount | None = None
    expected_monthly_income: Amount | None = None
    working_capital: Amount | None = None
    max_monthly_rent: Amount | None = None
    preferred_categories: list[str] = []
    excluded_categories: list[str] = []
    skills: list[str] = []
    equipment: list[str] = []
    experience_years: float | None = Field(None, ge=0, le=100)
    training: str | None = None
    hours_per_week: float | None = Field(None, ge=0, le=168)
    schedule: str | None = None
    business_type: Literal["ONLINE", "PHYSICAL", "HYBRID"] | None = None
    employees: int | None = Field(None, ge=0)
    goals: str | None = None
    province: str | None = None
    district: str | None = None
    commune: str | None = None
    latitude: float | None = Field(None, ge=-90, le=90)
    longitude: float | None = Field(None, ge=-180, le=180)
    radius_m: int | None = Field(None, gt=0, le=50000)
    premises: Literal["own", "rent"] | None = None
    available_space: float | None = Field(None, gt=0)
    risk_tolerance: Literal["LOW", "MEDIUM", "HIGH"] | None = None
    language: Literal["en", "km"] | None = None
    interests: list[str] = []
    investment_months: int | None = Field(None, gt=0)
    complexity: str | None = None
    single_supplier: bool | None = None

    @model_validator(mode="after")
    def valid(self):
        if self.province and self.province not in census():
            raise ValueError("Unknown province")
        if self.latitude is not None or self.longitude is not None:
            from src.geographic_engine import Location, province

            if None in (self.latitude, self.longitude, self.province):
                raise ValueError("Incomplete site")
            province(
                Location(
                    province=self.province,
                    latitude=self.latitude,
                    longitude=self.longitude,
                )
            )
        return self


financial = "investment_budget currency emergency_reserve monthly_income living_expenses commitments debt expected_monthly_income working_capital max_monthly_rent".split()
questions = {
    "investment_budget": ("What budget can you invest?", "តើអ្នកមានដើមទុនប៉ុន្មាន?"),
    "currency": ("USD or KHR?", "ដុល្លារ ឬរៀល?"),
    "province": ("Which province or capital?", "តើអ្នកចង់បើកអាជីវកម្មនៅរាជធានី ឬខេត្តណា?"),
    "premises": ("Do you own or rent the space?", "តើអ្នកមានទីតាំងផ្ទាល់ខ្លួន ឬត្រូវជួល?"),
    "experience_years": ("How many years of experience?", "តើអ្នកមានបទពិសោធន៍ប៉ុន្មានឆ្នាំ?"),
    "emergency_reserve": ("How much should stay protected?", "តើអ្នកចង់ទុកប្រាក់បម្រុងប៉ុន្មាន?"),
    "hours_per_week": ("How many hours per week?", "តើអ្នកមានពេលប៉ុន្មានម៉ោងក្នុងមួយសប្ដាហ៍?"),
}


def summary(p):
    missing = [
        k
        for k in questions
        if getattr(p, k) is None
        and not (k == "premises" and p.business_type == "ONLINE")
    ]
    disposable = (
        None
        if None in (p.monthly_income, p.living_expenses, p.commitments, p.debt)
        else p.monthly_income - p.living_expenses - p.commitments - p.debt
    )
    return dict(
        profile=p.model_dump(exclude_none=True),
        missing=missing,
        completeness=round(
            100 * (1 - len(missing) / (len(questions) - (p.business_type == "ONLINE")))
        ),
        disposable_income=disposable,
        available_capital=None
        if None in (p.investment_budget, p.emergency_reserve)
        else max(0, p.investment_budget - p.emergency_reserve),
    )


class Scenario(Strict):
    profile: Profile
    setup: Amount
    equipment: Amount
    equipment_credit: Amount = D(0)
    inventory: Amount
    rent: Amount
    salary: Amount
    electricity: Amount
    marketing: Amount
    transportation: Amount
    other: Amount
    product_cost: Amount
    price: Amount
    average_transaction: Amount | None = None
    customers: int = Field(ge=0, le=100000)
    days: int = Field(ge=1, le=31)
    months: int = Field(3, ge=0, le=60)
    downside: D = Field(D(".8"), ge=0, le=1)
    upside: D = Field(D("1.2"), ge=1, le=5)
    tax_interest: Amount | None = None


def simulate(s):
    p = s.profile
    if None in (p.investment_budget, p.currency, p.emergency_reserve):
        return dict(missing=[k for k in financial[:3] if getattr(p, k) is None])
    available = summary(p)["available_capital"]
    rent = 0 if p.premises == "own" else s.rent
    fixed = rent + s.salary + s.electricity + s.marketing + s.transportation + s.other
    startup = s.setup + max(0, s.equipment - s.equipment_credit) + s.inventory
    price = s.price if s.average_transaction is None else s.average_transaction

    def run(volume=1, lease=1, cost=1, sales=1):
        units = D(s.customers * s.days) * volume
        rev = price * units * sales
        gross = rev - s.product_cost * units * cost
        f = fixed + rent * (lease - 1)
        op = gross - f
        flow = op - (s.tax_interest or 0)
        required = startup + f * s.months
        margin = price * sales - s.product_cost * cost
        be = (
            (f / margin).to_integral_value(rounding=ROUND_CEILING)
            if margin > 0
            else None
        )
        cash = available - startup
        balances = [cash + i * flow for i in range(1, 13)]
        disposable = summary(p)["disposable_income"]
        data = dict(
            daily_revenue=rev / s.days,
            revenue=rev,
            expenses=rev - op,
            fixed=f,
            variable=rev - gross,
            gross_profit=gross,
            operating_profit=op,
            monthly_cash_flow=flow,
            contribution_margin=margin / (price * sales) if price * sales else None,
            unit_contribution=margin,
            income_compatible=flow >= p.expected_monthly_income
            if s.tax_interest is not None and p.expected_monthly_income is not None
            else None,
            break_even_units=be,
            break_even_revenue=f * price * sales / margin if margin > 0 else None,
            required_daily_customers=(be / s.days).to_integral_value(
                rounding=ROUND_CEILING
            )
            if be is not None
            else None,
            available=available,
            startup=startup,
            working_capital=f * s.months,
            required=required,
            funding_gap=max(0, required - available),
            affordable=required <= available
            and p.emergency_reserve <= p.investment_budget,
            cash=cash,
            cash_flow=balances,
            shortage=max(0, -min(cash, *balances)),
            runway=max(0, cash) / -flow if flow < 0 else None,
            payback=required / flow if flow > 0 and required else None,
            roi_annual_pct=1200 * flow / required
            if required and s.tax_interest is not None
            else None,
            personal_coverage=disposable + flow >= 0
            if disposable is not None
            else None,
        )
        return {
            k: round(v, 6)
            if k == "contribution_margin" and v is not None
            else [round(x, 2) for x in v]
            if isinstance(v, list)
            else round(v, 2)
            if isinstance(v, D)
            else v
            for k, v in data.items()
        }

    stress = {
        **{f"sales -{i}%": run(sales=1 - D(i) / 100) for i in (10, 20, 30)},
        **{f"rent +{i}%": run(lease=1 + D(i) / 100) for i in (10, 20)},
        "products +20%": run(cost=D("1.2")),
        "customers -20%": run(D(".8")),
        "combined": run(D(".7"), D("1.2"), D("1.2")),
        "no sales 3 months": run(0)["cash_flow"][:3],
    }
    return dict(
        basis="User scenario, constant monthly flows. No forecast.",
        inputs=s.model_dump(),
        scenarios=dict(
            conservative=run(s.downside), base=run(), optimistic=run(s.upside)
        ),
        stress=stress,
        reserve_shortfall=max(0, p.emergency_reserve - p.investment_budget),
    )


@lru_cache(1)
def discovery():
    with connect() as c:
        rows = c.execute(
            """select subcategory,count(distinct categories.id),count(latitude) from categories join locations using(id) where subcategory!='' group by subcategory"""
        ).fetchall()
        groups = dict(
            c.execute(
                "select subcategory,min(category) from categories group by subcategory"
            )
        )
        groups.update(
            {
                item: label
                for label, items in {
                    "Technology and IT services": "computer office_it electronics mobile_phone 620",
                    "Beauty and personal care": "hairdresser beauty cosmetics",
                    "Repair and maintenance": "car_wash car_repair 452",
                    "Transportation and logistics": "office_logistics car_rental 491 492 493",
                    "Education and training": "851 852 853 854 855",
                    "Creative and digital services": "craft office_advertising_agency",
                    "Agriculture": "011 012 013 014 016",
                    "Tourism and hospitality": "apartment hostel resort motel guest_house hotel office_travel_agent",
                    "Manufacturing": "factory",
                }.items()
                for item in items.split()
            }
        )
        acts = dict(
            c.execute("select code,min(description) from activities group by code")
        )
    return [
        dict(
            id=k,
            name=catalog[k]["business"]
            if k in catalog
            else acts.get(k, k.replace("_", " ")),
            group=groups.get(k, OSM.get(k, "Other")),
            records=n,
            geographic=bool(g),
            financial="simulated USD" if k in catalog else "missing costs",
            source="MoC activity example" if k.isdigit() else "mapped tag",
        )
        for k, n, g in rows
        if k in OSM or k.isdigit() and k in acts
    ]


@lru_cache(128)
def evidence(province, district):
    with connect() as c:
        return dict(
            c.execute(
                """select subcategory,count(distinct categories.id) from locations join categories using(id) where province=? and (? is null or district=?) and latitude is not null group by subcategory""",
                (province, district, district),
            )
        )


weights = json.loads((ROOT / "config/v6.json").read_bytes())
skills = dict(
    zip(
        catalog,
        "barista cooking hospitality pharmacy retail retail cooking sales mechanic hospitality medicine bartending".split(),
    )
)


def rank(p, top=5, w=None, cheap=False):
    if p.currency == "KHR" and p.exchange_rate:
        rate = p.exchange_rate.khr_per_usd
        converted = {
            k: (getattr(p, k) / rate).quantize(D(".01"), rounding=ROUND_DOWN)
            for k in financial
            if k != "currency" and getattr(p, k) is not None
        }
        if p.emergency_reserve is not None:
            converted["emergency_reserve"] = (p.emergency_reserve / rate).quantize(
                D(".01"), rounding=ROUND_CEILING
            )
        result = rank(
            p.model_copy(update=converted | dict(currency="USD", exchange_rate=None)),
            top,
            w,
            cheap,
        )
        return result | dict(
            exchange_rate=p.exchange_rate.model_dump(mode="json"),
            original_currency="KHR",
            basis="USD simulation with user-supplied KHR rate",
        )
    w = w or weights
    if (
        set(w)
        != {
            "budget",
            "skills",
            "sustainability",
            "market",
            "preferences",
            "time",
            "location",
            "competition",
        }
        or sum(w.values()) != 100
        or min(w.values()) < 0
        or w["budget"] <= 0
    ):
        raise ValueError("Invalid experimental weights")
    info = summary(p)
    rows = []
    excluded = {}
    counts = evidence(p.province, p.district) if p.province else {}
    for k, r in catalog.items():
        own = p.premises == "own"
        rent = 0 if own else D(r["monthly_rent"])
        failures = []
        if p.hours_per_week == 0 and p.employees == 0:
            failures.append("no operating capacity")
        if k in p.excluded_categories:
            failures.append("excluded")
        if p.currency != "USD" or p.investment_budget is None:
            failures.append("USD budget required")
        if p.business_type in ("ONLINE", "HYBRID"):
            failures.append("physical only")
        if p.max_monthly_rent is not None and rent > p.max_monthly_rent:
            failures.append("rent")
        if p.available_space is not None and p.available_space < r["minimum_space"]:
            failures.append("space")
        if failures:
            excluded[k] = failures
            continue
        reserve = p.emergency_reserve or 0
        if reserve > p.investment_budget:
            excluded[k] = ["reserve exceeds budget"]
            continue
        f = calculate(
            Finance(
                **{
                    a: r[a]
                    for a in Finance.model_fields
                    if a in r and a != "monthly_rent"
                },
                investment_budget=p.investment_budget,
                emergency_reserve=reserve,
                monthly_rent=rent,
            )
        )
        if f["funding_gap"] > 0:
            excluded[k] = ["capital"]
            continue
        available = p.investment_budget - reserve
        spare = available - D(str(f["total_required"]))
        fixed = D(str(f["monthly_fixed_cost"]))
        count = counts.get(k)
        factors = dict.fromkeys(w)
        factors["budget"] = float(spare / available)
        if p.preferred_categories or p.interests:
            factors["preferences"] = int(k in p.preferred_categories + p.interests)
        if p.skills:
            factors["skills"] = int(skills[k] in [s.lower() for s in p.skills])
        if info["disposable_income"] is not None and fixed:
            factors["sustainability"] = float(
                min(
                    1,
                    max(
                        0,
                        (spare + info["disposable_income"])
                        / (fixed * (6 if p.risk_tolerance == "LOW" else 3)),
                    ),
                )
            )
        coverage = sum(w[a] for a, v in factors.items() if v is not None)
        points = round(
            sum(w[a] * v for a, v in factors.items() if v is not None) * 100 / coverage,
            2,
        )
        missing = [a for a, v in factors.items() if v is None] + info["missing"]
        rows.append(
            dict(
                business_id=k,
                recommendation_id=uuid.uuid4().hex,
                business_name=r["business"],
                business_name_km=km_names[k],
                category=OSM[k],
                financial=f,
                eligible=True if p.emergency_reserve is not None else None,
                score_breakdown=factors,
                evidence_coverage_pct=coverage,
                suitability_score=points,
                skills_required=[skills[k]],
                experience_compatibility="Beginner, verify training"
                if p.experience_years == 0
                else None,
                time_compatibility="Verify staffing and opening hours"
                if p.schedule or p.hours_per_week is not None
                else None,
                recorded_competition=count,
                market_evidence=census()
                .get(p.province, {})
                .get("total_establishments"),
                risk_factors=["Unverified cost and demand"]
                + (["New operator"] if p.experience_years == 0 else []),
                reasons=["Within simulated capital limit"]
                + (["Preferred category"] if factors["preferences"] else []),
                caution="Physical USD simulation. Missing reserve modeled at zero. Records do not measure demand.",
                missing=missing,
                improvements=[
                    "Verify lease and setup quotes",
                    "Measure customer traffic",
                ],
                citations=[
                    "V2 simulated catalog",
                    "Economic Census 2022, province establishments",
                    "V4 mapped tags, administrative scope",
                ],
            )
        )
    rows.sort(
        key=lambda r: (
            0 if cheap else -r["suitability_score"],
            r["financial"]["total_required"],
            r["business_id"],
        )
    )
    return dict(
        province=p.province,
        recommendations=[dict(r, rank=i) for i, r in enumerate(rows[:top], 1)],
        excluded=excluded,
        missing=info["missing"],
        basis="Experimental fit, no success probability",
    )
