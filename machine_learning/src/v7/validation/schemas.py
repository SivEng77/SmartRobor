"""V7 strict Pydantic v2 validation schemas and security helpers."""

from __future__ import annotations

from datetime import date
from decimal import Decimal as D
from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from src.financial_engine import Amount, Strict
from src.v6.engine import census

ProjectStatus = Literal[
    "DRAFT",
    "INCOMPLETE",
    "READY_FOR_ANALYSIS",
    "GENERATED",
    "IN_REVIEW",
    "FINALIZED",
    "ARCHIVED",
]

CreationSource = Literal["recommendation", "category", "custom"]

SECTION_KEYS: tuple[str, ...] = (
    "cover_page",
    "executive_summary",
    "business_description",
    "problem_solution",
    "market_analysis",
    "customer_analysis",
    "competitor_analysis",
    "swot_analysis",
    "business_model_canvas",
    "marketing_strategy",
    "operational_plan",
    "organization_management",
    "financial_plan",
    "risk_management",
    "implementation_roadmap",
    "conclusion",
    "references_assumptions",
)

CANVAS_BLOCKS: tuple[str, ...] = (
    "key_partners",
    "key_activities",
    "key_resources",
    "value_propositions",
    "customer_relationships",
    "channels",
    "customer_segments",
    "cost_structure",
    "revenue_streams",
)


def sanitize_spreadsheet_cell(value: Any) -> Any:
    """Neutralize CSV/Excel formula injection on user-authored text strings."""
    if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@", "\t", "\r")):
        return "'" + value
    return value


class ProductItemV7(Strict):
    name: str = Field(min_length=1, max_length=120)
    selling_price: Amount = Field(gt=0)
    unit_cost: Amount = D(0)
    expected_daily_sales: int = Field(ge=0, le=50000)
    operating_days: int = Field(26, ge=1, le=31)

    @model_validator(mode="after")
    def check_margin(self):
        if self.unit_cost >= self.selling_price:
            raise ValueError(
                f"Product '{self.name}': unit_cost ({self.unit_cost}) must be strictly less than selling_price ({self.selling_price})."
            )
        return self


class FinancialAssumptionsV7(Strict):
    currency: Literal["USD", "KHR"] = "USD"
    # Startup cost breakdown
    equipment: Amount = D(0)
    initial_inventory: Amount = D(0)
    renovation: Amount = D(0)
    setup_expenses: Amount = D(0)
    rental_deposit: Amount = D(0)
    marketing_launch: Amount = D(0)
    other_startup: Amount = D(0)
    contingency_pct: D = Field(D("0.05"), ge=0, le=D("0.50"))
    working_capital_months: int = Field(3, ge=0, le=24)
    # Monthly operating expenses
    rent: Amount = D(0)
    salaries: Amount = D(0)
    electricity: Amount = D(0)
    water: Amount = D(0)
    internet: Amount = D(0)
    transportation: Amount = D(0)
    marketing: Amount = D(0)
    maintenance: Amount = D(0)
    other_fixed: Amount = D(0)
    other_variable_pct: D = Field(D("0"), ge=0, le=D("0.80"))
    tax_interest: Amount = D(0)
    # Revenue model (multi-product)
    products: list[ProductItemV7] = Field(default_factory=list, max_length=30)
    # Projection controls
    start_month: str = Field("2027-01", pattern=r"^\d{4}-(0[1-9]|1[0-2])$")
    seasonal_factors: list[Annotated[D, Field(ge=0, le=5, decimal_places=4)]] = Field(
        default_factory=lambda: [D("1.0")] * 12, min_length=12, max_length=12
    )
    conservative_factor: D = Field(D("0.80"), ge=0, le=1)
    optimistic_factor: D = Field(D("1.20"), ge=1, le=5)
    # Optional financing & depreciation (strictly separate from personal emergency reserve)
    initial_financing: Amount = D(0)
    monthly_financing_repayment: Amount = D(0)
    annual_interest_rate_pct: D = Field(D("0"), ge=0, le=D("100"))
    depreciation_years: int = Field(0, ge=0, le=30)
    # Optional personal finance separation (never mixed into business cash flow)
    personal_monthly_income: Amount | None = None
    personal_living_expenses: Amount | None = None


class SupplierQuoteV7(Strict):
    item_name: str = Field(min_length=1, max_length=120)
    supplier_name: str = Field(min_length=1, max_length=160)
    category: str = Field("equipment", max_length=60)
    unit_price: Amount
    quantity: int = Field(1, ge=1, le=100000)
    notes: str = Field("", max_length=300)
    verified_by_user: bool = False


class ProjectCreateV7(Strict):
    project_name: str = Field(min_length=1, max_length=180)
    business_name: str = Field(min_length=1, max_length=180)
    business_category: str = Field("custom", max_length=80)
    creation_source: CreationSource = "custom"
    source_recommendation_id: str | None = Field(None, max_length=80)
    business_description: str = Field("", max_length=2500)
    business_objectives: list[str] = Field(default_factory=list, max_length=15)
    products_services_summary: list[str] = Field(default_factory=list, max_length=20)
    province: str = Field("Phnom Penh", max_length=80)
    district: str | None = Field(None, max_length=120)
    commune: str | None = Field(None, max_length=120)
    latitude: float | None = Field(None, ge=-90, le=90)
    longitude: float | None = Field(None, ge=-180, le=180)
    radius_m: Literal[500, 1000, 3000, 5000, 10000] = 1000
    investment_budget: Amount | None = None
    currency: Literal["USD", "KHR"] = "USD"
    emergency_reserve: Amount = D(0)
    experience_years: float | None = Field(None, ge=0, le=100)
    skills: list[str] = Field(default_factory=list, max_length=25)
    working_hours_per_week: float | None = Field(None, ge=0, le=168)
    schedule: str | None = Field(None, max_length=80)
    team_size: int = Field(1, ge=1, le=500)
    existing_equipment: list[str] = Field(default_factory=list, max_length=25)
    available_premises: Literal["own", "rent", "home", "online"] | None = None
    available_space_sqm: float | None = Field(None, gt=0, le=1000000)
    business_type: Literal["PHYSICAL", "ONLINE", "HYBRID"] = "PHYSICAL"
    target_customers: list[str] = Field(default_factory=list, max_length=20)
    customer_problems: list[str] = Field(default_factory=list, max_length=20)
    customer_preferences: list[str] = Field(default_factory=list, max_length=20)
    sales_channels: list[str] = Field(default_factory=list, max_length=15)
    marketing_channels: list[str] = Field(default_factory=list, max_length=15)
    competitor_notes: str = Field("", max_length=1500)
    unique_selling_proposition: str = Field("", max_length=800)
    preferred_language: Literal["en", "km"] = "en"
    financial_assumptions: FinancialAssumptionsV7 | None = None
    supplier_quotes: list[SupplierQuoteV7] = Field(default_factory=list, max_length=50)
    apply_simulated_template: bool = False

    @model_validator(mode="after")
    def validate_project(self):
        if self.province not in census():
            raise ValueError(f"Unknown Cambodian jurisdiction: {self.province}")
        if (self.latitude is None) != (self.longitude is None):
            raise ValueError("Provide both latitude and longitude, or omit both.")
        if self.latitude is not None and self.longitude is not None:
            from src.geographic_engine import Location, province as check_prov

            check_prov(
                Location(
                    province=self.province,
                    latitude=self.latitude,
                    longitude=self.longitude,
                )
            )
        if (
            self.investment_budget is not None
            and self.emergency_reserve is not None
            and self.emergency_reserve > self.investment_budget
        ):
            raise ValueError(
                f"Emergency reserve ({self.emergency_reserve}) exceeds total investment budget ({self.investment_budget}). "
                f"ប្រាក់បម្រុងបន្ទាន់ ({self.emergency_reserve}) លើសពីដើមទុនវិនិយោគសរុប ({self.investment_budget})។"
            )
        return self


class ProjectPatchV7(Strict):
    expected_version: int | None = Field(None, ge=1)
    project_name: str | None = Field(None, min_length=1, max_length=180)
    business_name: str | None = Field(None, min_length=1, max_length=180)
    business_category: str | None = Field(None, max_length=80)
    business_description: str | None = Field(None, max_length=2500)
    business_objectives: list[str] | None = None
    products_services_summary: list[str] | None = None
    province: str | None = Field(None, max_length=80)
    district: str | None = Field(None, max_length=120)
    commune: str | None = Field(None, max_length=120)
    latitude: float | None = Field(None, ge=-90, le=90)
    longitude: float | None = Field(None, ge=-180, le=180)
    radius_m: Literal[500, 1000, 3000, 5000, 10000] | None = None
    investment_budget: Amount | None = None
    currency: Literal["USD", "KHR"] | None = None
    emergency_reserve: Amount | None = None
    experience_years: float | None = Field(None, ge=0, le=100)
    skills: list[str] | None = None
    working_hours_per_week: float | None = Field(None, ge=0, le=168)
    schedule: str | None = None
    team_size: int | None = Field(None, ge=1, le=500)
    existing_equipment: list[str] | None = None
    available_premises: Literal["own", "rent", "home", "online"] | None = None
    available_space_sqm: float | None = Field(None, gt=0, le=1000000)
    business_type: Literal["PHYSICAL", "ONLINE", "HYBRID"] | None = None
    target_customers: list[str] | None = None
    customer_problems: list[str] | None = None
    customer_preferences: list[str] | None = None
    sales_channels: list[str] | None = None
    marketing_channels: list[str] | None = None
    competitor_notes: str | None = None
    unique_selling_proposition: str | None = None
    preferred_language: Literal["en", "km"] | None = None
    status: ProjectStatus | None = None
    financial_assumptions: FinancialAssumptionsV7 | None = None
    supplier_quotes: list[SupplierQuoteV7] | None = None


class CanvasItemV7(Strict):
    id: str = Field(min_length=1, max_length=64)
    text: str = Field(min_length=1, max_length=400)
    source: Literal["user", "ai_suggestion", "observed_evidence"] = "ai_suggestion"
    needs_confirmation: bool = True


class CanvasUpdateV7(Strict):
    expected_version: int | None = Field(None, ge=1)
    blocks: dict[str, list[CanvasItemV7]]


class SwotItemV7(Strict):
    id: str = Field(min_length=1, max_length=64)
    description: str = Field(min_length=1, max_length=500)
    reason: str = Field(min_length=1, max_length=500)
    evidence_source: str | None = Field(None, max_length=250)
    suggested_action: str = Field(min_length=1, max_length=400)
    priority: Literal["HIGH", "MEDIUM", "LOW"] = "MEDIUM"
    verification_status: Literal["OBSERVED_EVIDENCE", "USER_INPUT", "AI_HYPOTHESIS", "VERIFIED"] = "AI_HYPOTHESIS"


class SwotUpdateV7(Strict):
    expected_version: int | None = Field(None, ge=1)
    strengths: list[SwotItemV7] = Field(default_factory=list)
    weaknesses: list[SwotItemV7] = Field(default_factory=list)
    opportunities: list[SwotItemV7] = Field(default_factory=list)
    threats: list[SwotItemV7] = Field(default_factory=list)


class RoadmapTaskCreateV7(Strict):
    phase: Literal["PHASE_A_30D", "PHASE_B_60D", "PHASE_C_90D"] = "PHASE_A_30D"
    title: str = Field(min_length=1, max_length=200)
    description: str = Field("", max_length=1000)
    priority: Literal["HIGH", "MEDIUM", "LOW"] = "MEDIUM"
    responsible_person: str = Field("Founder", max_length=100)
    estimated_cost: Amount = D(0)
    due_date: date | None = None
    dependencies: list[str] = Field(default_factory=list, max_length=10)
    completed: bool = False
    notes: str = Field("", max_length=1000)


class RoadmapTaskPatchV7(Strict):
    phase: Literal["PHASE_A_30D", "PHASE_B_60D", "PHASE_C_90D"] | None = None
    title: str | None = Field(None, min_length=1, max_length=200)
    description: str | None = Field(None, max_length=1000)
    priority: Literal["HIGH", "MEDIUM", "LOW"] | None = None
    responsible_person: str | None = Field(None, max_length=100)
    estimated_cost: Amount | None = None
    due_date: date | None = None
    dependencies: list[str] | None = None
    completed: bool | None = None
    notes: str | None = Field(None, max_length=1000)


class GeneratePlanRequestV7(Strict):
    language: Literal["en", "km"] | None = None
    use_llm: bool = False
    preserve_manual_edits: bool = True


class GenerateSectionRequestV7(Strict):
    section_key: str = Field(min_length=2, max_length=60)
    language: Literal["en", "km"] | None = None
    use_llm: bool = False
    instructions: str = Field("", max_length=600)


class EditWithAIRequestV7(Strict):
    instruction: str = Field(min_length=2, max_length=1500)
    section_key: str | None = Field(None, max_length=60)
    manual_content: dict[str, Any] | None = None
    use_llm: bool = False
    language: Literal["en", "km"] | None = None


class RestoreVersionRequestV7(Strict):
    version_number: int = Field(ge=1)


class ExportRequestV7(Strict):
    language: Literal["en", "km"] | None = None
    canvas_format: Literal["pdf", "png"] = "png"


class ProjectCompareRequestV7(Strict):
    project_ids: list[str] = Field(min_length=2, max_length=5)
