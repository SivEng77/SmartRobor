"""V6.6 deterministic financial validation, Khmer/English currency parsing, and universal simulator."""

from __future__ import annotations

import json
import math
import re
import unicodedata
from datetime import date
from decimal import ROUND_CEILING, ROUND_DOWN, ROUND_HALF_UP, Decimal as D, InvalidOperation
from functools import lru_cache
from typing import Annotated, Literal

import pandas as pd
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from src.directory import ROOT
from src.financial_engine import Amount, Strict
from src.v6.engine import ExchangeRate, Profile, census
from src.v6_5.data import DATA as V65_DATA

KHMER_DIGITS = str.maketrans("០១២៣៤៥៦៧៨៩", "0123456789")


def normalize_numerals(text: str) -> str:
    """Convert Khmer (and Unicode) digits to ASCII digits and normalize whitespace."""
    cleaned = unicodedata.normalize("NFKC", str(text)).replace("\u200b", "")
    return cleaned.translate(KHMER_DIGITS)


def parse_money_amount(raw: str | int | float | D) -> tuple[D, str | None]:
    """Parse USD/KHR amounts with Khmer numerals, currency symbols, and thousands separators."""
    if isinstance(raw, D):
        if not raw.is_finite():
            raise ValueError("Amount must be finite")
        if raw < 0:
            raise ValueError("Amount cannot be negative")
        return raw.quantize(D("0.01"), rounding=ROUND_HALF_UP), None
    if isinstance(raw, (int, float)):
        if not math.isfinite(raw):
            raise ValueError("Amount must be finite")
        if raw < 0:
            raise ValueError("Amount cannot be negative")
        return D(str(raw)).quantize(D("0.01"), rounding=ROUND_HALF_UP), None

    s = normalize_numerals(str(raw)).strip()
    if not s:
        raise ValueError("Empty monetary value")

    currency: str | None = None
    has_usd = bool(re.search(r"\$|usd|dollar|ដុល្លារ|ដុល្លា", s, re.I))
    has_khr = bool(re.search(r"៛|khr|riel|រៀល", s, re.I))
    if has_usd and has_khr:
        raise ValueError("Mixed currencies in a single monetary amount")
    if has_usd:
        currency = "USD"
    elif has_khr:
        currency = "KHR"

    stripped = re.sub(r"(?:usd|khr|dollars?|riels?|ដុល្លារ|ដុល្លា|រៀល|[$៛\s])", "", s, flags=re.I)
    if re.search(r"^-", stripped):
        raise ValueError("Monetary amount cannot be negative")
    stripped = re.sub(r"(?<=\d),(?=\d{3}(?:[.,]|$))", "", stripped)
    if not re.fullmatch(r"\d+(?:\.\d{1,6})?", stripped):
        raise ValueError(f"Invalid monetary format: {raw}")
    try:
        val = D(stripped)
    except InvalidOperation as exc:
        raise ValueError(f"Invalid numeric amount: {raw}") from exc
    if not val.is_finite() or val < 0:
        raise ValueError("Monetary amount must be finite and non-negative")
    return val.quantize(D("0.01"), rounding=ROUND_HALF_UP), currency


class FinancialValidationError(ValueError):
    """Structured financial validation error with bilingual English/Khmer explanation."""

    def __init__(self, code: str, message_en: str, message_km: str, field: str | None = None):
        self.code = code
        self.message_en = message_en
        self.message_km = message_km
        self.field = field
        super().__init__(f"{message_en} ({message_km})")


class ProfileV66(Profile):
    """Strict V6.6 user profile enforcing financial consistency (HTTP 422 on invalid inputs)."""

    working_capital_months: int = Field(3, ge=0, le=60)
    occupation: str | None = Field(None, max_length=120)

    @model_validator(mode="after")
    def validate_v66_finances(self):
        if (
            self.investment_budget is not None
            and self.emergency_reserve is not None
            and self.emergency_reserve > self.investment_budget
        ):
            raise ValueError(
                f"Emergency reserve ({self.emergency_reserve}) exceeds total investment budget ({self.investment_budget}). "
                f"ប្រាក់បម្រុងបន្ទាន់ ({self.emergency_reserve}) លើសពីដើមទុនវិនិយោគសរុប ({self.investment_budget})។"
            )
        if self.currency == "KHR" and self.exchange_rate is not None:
            if self.exchange_rate.khr_per_usd <= 0:
                raise ValueError("Exchange rate must be strictly positive")
        for attr in (
            "investment_budget",
            "emergency_reserve",
            "monthly_income",
            "living_expenses",
            "commitments",
            "debt",
            "expected_monthly_income",
            "working_capital",
            "max_monthly_rent",
        ):
            val = getattr(self, attr)
            if val is not None and (not val.is_finite() or val < 0):
                raise ValueError(f"{attr} must be finite and non-negative")
        return self


class FinancialValidationRequest(Strict):
    """Explicit financial validation payload for /api/v6_6/financial/validate."""

    currency: Literal["USD", "KHR"] = "USD"
    investment_budget: D = Field(ge=0, le=10**13)
    emergency_reserve: D = Field(D(0), ge=0, le=10**13)
    exchange_rate: ExchangeRate | None = None
    monthly_income: D | None = Field(None, ge=0, le=10**13)
    living_expenses: D | None = Field(None, ge=0, le=10**13)
    commitments: D | None = Field(None, ge=0, le=10**13)
    debt: D | None = Field(None, ge=0, le=10**13)
    equipment_cost: D = Field(D(0), ge=0, le=10**13)
    initial_inventory: D = Field(D(0), ge=0, le=10**13)
    setup_cost: D = Field(D(0), ge=0, le=10**13)
    monthly_rent: D = Field(D(0), ge=0, le=10**13)
    monthly_salary: D = Field(D(0), ge=0, le=10**13)
    monthly_utilities: D = Field(D(0), ge=0, le=10**13)
    monthly_marketing: D = Field(D(0), ge=0, le=10**13)
    other_monthly_cost: D = Field(D(0), ge=0, le=10**13)
    selling_price: D | None = Field(None, gt=0, le=10**13)
    variable_cost_per_sale: D | None = Field(None, ge=0, le=10**13)
    daily_customers: int | None = Field(None, ge=0, le=100000)
    operating_days: int = Field(26, ge=1, le=31)
    working_capital_months: int = Field(3, ge=0, le=60)
    require_usd_conversion: bool = False

    @model_validator(mode="after")
    def validate_rules(self):
        if self.emergency_reserve > self.investment_budget:
            raise ValueError(
                f"Emergency reserve ({self.emergency_reserve}) exceeds investment budget ({self.investment_budget}). "
                "ប្រាក់បម្រុងបន្ទាន់លើសពីដើមទុនវិនិយោគសរុប។"
            )
        if self.require_usd_conversion and self.currency == "KHR" and self.exchange_rate is None:
            raise ValueError(
                "Missing exchange rate for KHR-to-USD conversion. "
                "សូមបញ្ចូលអត្រាប្តូរប្រាក់សម្រាប់ការគណនាជារៀល។"
            )
        if (
            self.selling_price is not None
            and self.variable_cost_per_sale is not None
            and self.variable_cost_per_sale >= self.selling_price
        ):
            raise ValueError(
                "Invalid contribution margin: variable cost per sale must be less than selling price to avoid non-positive unit margin. "
                "ថ្លៃដើមប្រែប្រួលក្នុងមួយឯកតាត្រូវតែតិចជាងតម្លៃលក់។"
            )
        return self


class UniversalSimulationRequest(Strict):
    """Interactive financial assumption builder for ANY of the 115 categories (incl. 103 without templates)."""

    business_id: str | None = Field(None, max_length=80)
    business_name: str = Field(min_length=1, max_length=180)
    currency: Literal["USD", "KHR"] = "USD"
    investment_budget: Amount
    emergency_reserve: Amount = D(0)
    premises: Literal["own", "rent"] = "rent"
    equipment: Amount = D(0)
    equipment_credit: Amount = D(0)
    inventory: Amount = D(0)
    setup: Amount = D(0)
    rent: Amount = D(0)
    salary: Amount = D(0)
    electricity: Amount = D(0)
    marketing: Amount = D(0)
    transportation: Amount = D(0)
    other: Amount = D(0)
    selling_price: Amount = Field(gt=0)
    variable_cost_per_sale: Amount = D(0)
    daily_customers: int = Field(ge=0, le=100000)
    operating_days: int = Field(26, ge=1, le=31)
    working_capital_months: int = Field(3, ge=0, le=60)
    tax_interest: Amount | None = None
    downside: D = Field(D("0.80"), ge=0, le=1)
    upside: D = Field(D("1.20"), ge=1, le=5)
    volume_factors: list[Annotated[D, Field(ge=0, le=5, decimal_places=4)]] = Field(
        default_factory=lambda: [D(1)] * 12, min_length=12, max_length=12
    )
    monthly_income: Amount | None = None
    living_expenses: Amount | None = None
    commitments: Amount | None = None
    debt: Amount | None = None
    expected_monthly_income: Amount | None = None
    exchange_rate: ExchangeRate | None = None

    @model_validator(mode="after")
    def validate_simulation(self):
        if self.emergency_reserve > self.investment_budget:
            raise ValueError(
                f"Emergency reserve ({self.emergency_reserve}) exceeds total budget ({self.investment_budget}). "
                "ប្រាក់បម្រុងបន្ទាន់លើសពីដើមទុនវិនិយោគសរុប។"
            )
        if self.equipment_credit > self.equipment:
            raise ValueError(
                "Equipment credit cannot exceed equipment cost. ឥណទានឧបករណ៍មិនអាចលើសពីថ្លៃឧបករណ៍ទេ។"
            )
        if self.variable_cost_per_sale >= self.selling_price:
            raise ValueError(
                "Invalid contribution margin: variable cost per sale must be strictly lower than selling price. "
                "ថ្លៃដើមប្រែប្រួលត្រូវតែទាបជាងតម្លៃលក់ដើម្បីមានប្រាក់ចំណេញរួមចំណែកវិជ្ជមាន។"
            )
        return self


def _r2(val: D | None) -> float | None:
    if val is None:
        return None
    return float(val.quantize(D("0.01"), rounding=ROUND_HALF_UP))


def validate_financial_inputs(req: FinancialValidationRequest) -> dict:
    """Validate financial inputs and return deterministic derived financial summary."""
    available = req.investment_budget - req.emergency_reserve
    startup = req.equipment_cost + req.initial_inventory + req.setup_cost
    monthly_fixed = (
        req.monthly_rent
        + req.monthly_salary
        + req.monthly_utilities
        + req.monthly_marketing
        + req.other_monthly_cost
    )
    working_capital = monthly_fixed * req.working_capital_months
    total_required = startup + working_capital
    funding_gap = max(D(0), total_required - available)
    remaining = available - total_required

    warnings: list[str] = []
    if available == 0:
        warnings.append(
            "Available capital is zero after protecting the emergency reserve. Only zero-capital or delayed-launch plans are feasible."
        )
    if req.daily_customers == 0:
        warnings.append("Daily customers set to 0 — revenue will be zero.")

    unit_margin = None
    margin_ratio = None
    break_even_units = None
    break_even_revenue = None
    if req.selling_price is not None and req.variable_cost_per_sale is not None:
        unit_margin = req.selling_price - req.variable_cost_per_sale
        margin_ratio = float((unit_margin / req.selling_price).quantize(D("0.000001")))
        if unit_margin > 0:
            break_even_units = int((monthly_fixed / unit_margin).to_integral_value(rounding=ROUND_CEILING))
            break_even_revenue = _r2(monthly_fixed * req.selling_price / unit_margin)

    disposable = None
    if None not in (req.monthly_income, req.living_expenses, req.commitments, req.debt):
        disposable = _r2(req.monthly_income - req.living_expenses - req.commitments - req.debt)

    return {
        "valid": True,
        "currency": req.currency,
        "investment_budget": _r2(req.investment_budget),
        "emergency_reserve": _r2(req.emergency_reserve),
        "available_capital": _r2(available),
        "zero_available_capital": available == 0,
        "startup_cost": _r2(startup),
        "monthly_fixed_cost": _r2(monthly_fixed),
        "working_capital": _r2(working_capital),
        "total_required": _r2(total_required),
        "funding_gap": _r2(funding_gap),
        "remaining_available_budget": _r2(remaining),
        "affordable": funding_gap == 0 and req.emergency_reserve <= req.investment_budget,
        "unit_contribution": _r2(unit_margin),
        "contribution_margin_ratio": margin_ratio,
        "break_even_units": break_even_units,
        "break_even_revenue": break_even_revenue,
        "disposable_income": disposable,
        "warnings": warnings,
        "calculation_engine": "deterministic_decimal_v6_6",
        "evidence_status": "USER_PROVIDED",
    }


def simulate_universal(req: UniversalSimulationRequest) -> dict:
    """Deterministic 12-month + seasonal financial simulation from user assumptions (no invented costs)."""
    available = req.investment_budget - req.emergency_reserve
    effective_rent = D(0) if req.premises == "own" else req.rent
    fixed = (
        effective_rent
        + req.salary
        + req.electricity
        + req.marketing
        + req.transportation
        + req.other
    )
    net_equipment = max(D(0), req.equipment - req.equipment_credit)
    startup = req.setup + net_equipment + req.inventory
    working_capital = fixed * req.working_capital_months
    total_required = startup + working_capital

    disposable = None
    if None not in (req.monthly_income, req.living_expenses, req.commitments, req.debt):
        disposable = req.monthly_income - req.living_expenses - req.commitments - req.debt

    def run_case(volume_mult: D = D(1), rent_mult: D = D(1), cost_mult: D = D(1), price_mult: D = D(1)) -> dict:
        units = D(req.daily_customers * req.operating_days) * volume_mult
        unit_price = req.selling_price * price_mult
        unit_var = req.variable_cost_per_sale * cost_mult
        revenue = unit_price * units
        variable = unit_var * units
        gross_profit = revenue - variable
        case_fixed = fixed + effective_rent * (rent_mult - D(1))
        operating_profit = gross_profit - case_fixed
        monthly_cash_flow = operating_profit - (req.tax_interest or D(0))
        case_required = startup + case_fixed * req.working_capital_months
        unit_margin = unit_price - unit_var
        margin_ratio = float((unit_margin / unit_price).quantize(D("0.000001"))) if unit_price > 0 else None
        be_units = (
            int((case_fixed / unit_margin).to_integral_value(rounding=ROUND_CEILING))
            if unit_margin > 0
            else None
        )
        be_rev = _r2(case_fixed * unit_price / unit_margin) if unit_margin > 0 else None
        req_daily_cust = (
            int((D(be_units) / D(req.operating_days)).to_integral_value(rounding=ROUND_CEILING))
            if be_units is not None
            else None
        )
        opening_cash = available - startup
        flat_balances = [opening_cash + i * monthly_cash_flow for i in range(1, 13)]

        # Seasonal 12-month series
        s_cash = opening_cash
        seasonal_flows = []
        seasonal_balances = []
        for vf in req.volume_factors:
            s_units = D(req.daily_customers * req.operating_days) * volume_mult * vf
            s_net = (unit_price - unit_var) * s_units - case_fixed - (req.tax_interest or D(0))
            seasonal_flows.append(_r2(s_net))
            s_cash += s_net
            seasonal_balances.append(_r2(s_cash))

        funding_gap = max(D(0), case_required - available)
        flat_shortage = max(D(0), -min(opening_cash, *flat_balances))
        seasonal_shortage = max(0.0, -min(float(opening_cash), *seasonal_balances))
        runway = _r2(max(D(0), opening_cash) / (-monthly_cash_flow)) if monthly_cash_flow < 0 else None
        payback = _r2(case_required / monthly_cash_flow) if monthly_cash_flow > 0 and case_required > 0 else None
        roi_annual = (
            _r2(D(1200) * monthly_cash_flow / case_required)
            if case_required > 0 and req.tax_interest is not None
            else None
        )

        return {
            "daily_revenue": _r2(revenue / D(req.operating_days)),
            "revenue": _r2(revenue),
            "variable_expenses": _r2(variable),
            "fixed_expenses": _r2(case_fixed),
            "total_expenses": _r2(variable + case_fixed),
            "gross_profit": _r2(gross_profit),
            "operating_profit": _r2(operating_profit),
            "monthly_cash_flow": _r2(monthly_cash_flow),
            "unit_contribution": _r2(unit_margin),
            "contribution_margin": margin_ratio,
            "break_even_units": be_units,
            "break_even_revenue": be_rev,
            "required_daily_customers": req_daily_cust,
            "available_capital": _r2(available),
            "startup_cost": _r2(startup),
            "working_capital": _r2(case_fixed * req.working_capital_months),
            "total_required": _r2(case_required),
            "remaining_available_budget": _r2(available - case_required),
            "funding_gap": _r2(funding_gap),
            "affordable": funding_gap == 0 and req.emergency_reserve <= req.investment_budget,
            "opening_cash": _r2(opening_cash),
            "cash_flow_12m": [_r2(x) for x in flat_balances],
            "shortage": _r2(flat_shortage),
            "seasonal_net_12m": seasonal_flows,
            "seasonal_closing_cash_12m": seasonal_balances,
            "seasonal_shortage": round(seasonal_shortage, 2),
            "runway_months": runway,
            "payback_months": payback,
            "roi_annual_pct": roi_annual,
            "income_compatible": (
                monthly_cash_flow >= req.expected_monthly_income
                if req.tax_interest is not None and req.expected_monthly_income is not None
                else None
            ),
            "personal_coverage": (
                disposable + monthly_cash_flow >= 0 if disposable is not None else None
            ),
        }

    stress = {
        "sales_-10pct": run_case(price_mult=D("0.90")),
        "sales_-20pct": run_case(price_mult=D("0.80")),
        "sales_-30pct": run_case(price_mult=D("0.70")),
        "rent_+10pct": run_case(rent_mult=D("1.10")),
        "rent_+20pct": run_case(rent_mult=D("1.20")),
        "variable_cost_+20pct": run_case(cost_mult=D("1.20")),
        "customers_-20pct": run_case(volume_mult=D("0.80")),
        "combined_adverse": run_case(volume_mult=D("0.70"), rent_mult=D("1.20"), cost_mult=D("1.20")),
        "zero_sales_3m_cash": run_case(volume_mult=D(0))["cash_flow_12m"][:3],
    }

    return {
        "business_id": req.business_id,
        "business_name": req.business_name,
        "currency": req.currency,
        "premises": req.premises,
        "evidence_status": "USER_PROVIDED",
        "evidence_notice": (
            "Calculated deterministically from user-supplied assumptions only. "
            "These figures are NOT verified market costs or profitability forecasts."
        ),
        "evidence_notice_km": (
            "គណនាដោយផ្អែកលើការសន្មតដែលអ្នកប្រើប្រាស់បានបញ្ចូលប៉ុណ្ណោះ។ "
            "តួលេខទាំងនេះមិនមែនជាទិន្នន័យទីផ្សារដែលបានផ្ទៀងផ្ទាត់ ឬការព្យាករណ៍ប្រាក់ចំណេញទេ។"
        ),
        "calculation_engine": "deterministic_decimal_v6_6",
        "zero_available_capital": available == 0,
        "summary": {
            "investment_budget": _r2(req.investment_budget),
            "emergency_reserve": _r2(req.emergency_reserve),
            "available_capital": _r2(available),
            "startup_cost": _r2(startup),
            "monthly_fixed_cost": _r2(fixed),
            "working_capital": _r2(working_capital),
            "total_required": _r2(total_required),
        },
        "scenarios": {
            "conservative": run_case(volume_mult=req.downside),
            "base": run_case(volume_mult=D(1)),
            "optimistic": run_case(volume_mult=req.upside),
        },
        "stress": stress,
        "formulas": [
            "Available capital = investment_budget - emergency_reserve",
            "Startup cost = setup + max(0, equipment - equipment_credit) + inventory",
            "Monthly fixed = (0 if own premises else rent) + salary + electricity + marketing + transportation + other",
            "Working capital = monthly_fixed * working_capital_months",
            "Operating profit = (daily_customers * operating_days * factor) * (selling_price - variable_cost) - monthly_fixed",
            "Break-even units = ceil(monthly_fixed / (selling_price - variable_cost))",
        ],
    }


@lru_cache(1)
def financial_evidence_audit() -> dict:
    """Summarize all financial evidence layers cleanly without mixing observed operating data and startup costs."""
    bfo_path = V65_DATA / "business_financial_observations.csv"
    tax_path = V65_DATA / "taxonomy.json"
    df = pd.read_csv(bfo_path)
    taxonomy = json.loads(tax_path.read_bytes())

    monetary_cols = [
        "monthly_revenue",
        "monthly_salary",
        "monthly_electricity",
        "raw_material",
        "inventory_purchases",
        "reported_net_amount",
    ]
    startup_cols = [
        "startup_capital",
        "equipment_cost",
        "initial_inventory",
        "setup_cost",
        "monthly_rent",
    ]
    with_money = int(df[monetary_cols].notna().any(axis=1).sum())

    field_availability = []
    for col in monetary_cols + startup_cols + ["number_of_employees", "start_year", "profit_status"]:
        non_null = int(df[col].notna().sum()) if col in df.columns else 0
        field_availability.append(
            {
                "field": col,
                "available_rows": non_null,
                "missing_rows": int(len(df) - non_null),
                "coverage_pct": round(100.0 * non_null / len(df), 2),
                "evidence_type": (
                    "OBSERVED_OPERATING"
                    if non_null > 0 and col in monetary_cols
                    else "OBSERVED_METADATA"
                    if non_null > 0
                    else "UNAVAILABLE_IN_ISBS"
                ),
            }
        )

    city_scale = []
    for city, grp in df.groupby("city", dropna=False):
        rev = grp["monthly_revenue"].dropna()
        sal = grp["monthly_salary"].dropna()
        city_scale.append(
            {
                "city": str(city),
                "interviews": int(len(grp)),
                "revenue_rows": int(len(rev)),
                "median_monthly_revenue_raw": round(float(rev.median()), 2) if len(rev) else None,
                "median_monthly_salary_raw": round(float(sal.median()), 2) if len(sal) else None,
                "scale_warning": "Documented KHR in ISBS codebook; cross-city magnitude differences unverified — do NOT auto-rescale.",
            }
        )

    simulated_ids = [r["id"] for r in taxonomy if r.get("financial") == "simulated USD"]
    missing_ids = [r["id"] for r in taxonomy if r.get("financial") != "simulated USD"]

    return {
        "total_taxonomy_categories": len(taxonomy),
        "verified_startup_templates": 0,
        "simulated_startup_templates": len(simulated_ids),
        "categories_without_startup_costs": len(missing_ids),
        "interactive_assumption_builder_coverage": len(taxonomy),
        "isbs_total_interviews": int(len(df)),
        "isbs_interviews_with_monetary_amounts": with_money,
        "isbs_cities": sorted(df["city"].dropna().astype(str).unique().tolist()),
        "isbs_observed_activity_groups": int(df["business_type"].dropna().nunique()),
        "isbs_currency_documented": "KHR",
        "evidence_separation": {
            "OBSERVED": f"{with_money} ISBS 2024 existing-enterprise monthly operating interviews (4 cities, KHR documented, scale unverified)",
            "VERIFIED": "0 verified startup cost templates (requires consented field survey collection)",
            "SIMULATED": f"{len(simulated_ids)} physical USD startup templates (illustrative only)",
            "USER_PROVIDED": f"Interactive Financial Assumption Builder supports all {len(taxonomy)} categories",
            "DERIVED": "Deterministic break-even, working capital, 12-month & seasonal cash-flow calculations",
            "UNAVAILABLE": f"{len(missing_ids)} categories have no pre-filled startup cost template",
        },
        "field_availability": field_availability,
        "city_scale_check": city_scale,
    }
