"""Phase 2: Intelligent User Profiling with Provenance Tracking, Partial Input Support & Minimal Clarifications.

Provenance tags:
- USER_PROVIDED: Explicitly supplied in the current request/turn.
- USER_CONFIRMED: Explicitly confirmed by the user across turns.
- DERIVED: Deterministically calculated from user-provided values (e.g., available_capital = budget - reserve).
- SYSTEM_ASSUMPTION: Default working assumption clearly disclosed (never silently presented as user fact).
- UNKNOWN: Not yet supplied; handled transparently without inflating recommendation scores.
"""

from __future__ import annotations

import json
from decimal import Decimal as D, ROUND_HALF_UP
from typing import Any, Literal

from pydantic import Field, field_validator, model_validator

from src.core.paths import resolve_project_root
from src.core.runtime_assets import CANONICAL_CAMBODIA_JURISDICTIONS, is_valid_runtime_file
from src.financial_engine import Strict
from src.v5.screening import census
from src.v6_5.data import normalize

ROOT = resolve_project_root()
V75_CFG = json.loads((ROOT / "config/v75.json").read_text(encoding="utf-8"))

PROVENANCE_VALUES = (
    "USER_PROVIDED",
    "USER_CONFIRMED",
    "DERIVED",
    "SYSTEM_ASSUMPTION",
    "UNKNOWN",
)

SUPPORTED_PROVINCES: list[str] = (
    sorted(census().keys())
    if is_valid_runtime_file("datasets/processed/economic_census_clean.csv")
    else list(CANONICAL_CAMBODIA_JURISDICTIONS)
)
_PROVINCE_LOOKUP: dict[str, str] = {normalize(p): p for p in SUPPORTED_PROVINCES}
_PROVINCE_ALIASES: dict[str, str] = {
    "phnom penh": "Phnom Penh",
    "pp": "Phnom Penh",
    "ភ្នំពេញ": "Phnom Penh",
    "រាជធានីភ្នំពេញ": "Phnom Penh",
    "battambang": "Battambang",
    "បាត់ដំបង": "Battambang",
    "siem reap": "Siem Reap",
    "សៀមរាប": "Siem Reap",
    "sihanoukville": "Preah Sihanouk",
    "preah sihanouk": "Preah Sihanouk",
    "ព្រះសីហនុ": "Preah Sihanouk",
    "កំពង់សោម": "Preah Sihanouk",
    "kampot": "Kampot",
    "កំពត": "Kampot",
    "kandal": "Kandal",
    "កណ្ដាល": "Kandal",
    "កណ្តាល": "Kandal",
    "kampong cham": "Kampong Cham",
    "កំពង់ចាម": "Kampong Cham",
    "takeo": "Takeo",
    "តាកែវ": "Takeo",
    "banteay meanchey": "Banteay Meanchey",
    "បន្ទាយមានជ័យ": "Banteay Meanchey",
    "kampong speu": "Kampong Speu",
    "កំពង់ស្ពឺ": "Kampong Speu",
    "kampong thom": "Kampong Thom",
    "កំពង់ធំ": "Kampong Thom",
    "kampong chhnang": "Kampong Chhnang",
    "កំពង់ឆ្នាំង": "Kampong Chhnang",
    "prey veng": "Prey Veng",
    "ព្រៃវែង": "Prey Veng",
    "svay rieng": "Svay Rieng",
    "ស្វាយរៀង": "Svay Rieng",
    "pursat": "Pursat",
    "ពោធិ៍សាត់": "Pursat",
    "kratie": "Kratie",
    "ក្រចេះ": "Kratie",
    "koh kong": "Koh Kong",
    "កោះកុង": "Koh Kong",
    "kep": "Kep",
    "កែប": "Kep",
    "pailin": "Pailin",
    "ប៉ៃលិន": "Pailin",
    "preah vihear": "Preah Vihear",
    "ព្រះវិហារ": "Preah Vihear",
    "stung treng": "Stung Treng",
    "ស្ទឹងត្រែង": "Stung Treng",
    "ratanak kiri": "Ratanak Kiri",
    "ratanakiri": "Ratanak Kiri",
    "រតនគិរី": "Ratanak Kiri",
    "mondul kiri": "Mondul Kiri",
    "mondulkiri": "Mondul Kiri",
    "មណ្ឌលគិរី": "Mondul Kiri",
    "oddar meanchey": "Oddar Meanchey",
    "ឧត្តរមានជ័យ": "Oddar Meanchey",
    "tboung khmum": "Tboung Khmum",
    "ត្បូងឃ្មុំ": "Tboung Khmum",
}

SKILL_DOMAINS: tuple[str, ...] = (
    "business",
    "technical",
    "sales",
    "marketing",
    "cooking",
    "agricultural",
    "digital",
    "management",
)

SKILL_CANONICAL_MAP: dict[str, list[str]] = {
    "technical": [
        "it", "computer", "laptop", "software", "coding", "programming", "tech",
        "phone repair", "computer repair", "hardware", "network", "electronics",
        "mechanic", "motorcycle", "car repair", "repair",
        "កុំព្យូទ័រ", "អាយធី", "បច្ចេកវិទ្យា", "ជួសជុល", "ទូរស័ព្ទ", "ម៉ូតូ",
    ],
    "digital": [
        "digital", "online", "social media", "graphic design", "design", "photoshop",
        "canva", "video", "video editing", "editing", "photography", "content", "website",
        "ecommerce", "facebook", "tiktok", "digital marketing", "translation", "data entry",
        "document formatting", "cv", "tutoring",
        "អនឡាញ", "ឌីជីថល", "រចនាក្រាហ្វិក", "ទីផ្សារឌីជីថល", "កាត់តវីដេអូ", "បកប្រែ", "ថតរូប",
    ],
    "cooking": [
        "cooking", "cook", "chef", "barista", "coffee", "food", "kitchen", "baking",
        "ធ្វើម្ហូប", "ចុងភៅ", "ឆុងកាហ្វេ", "កាហ្វេ", "ម្ហូប",
    ],
    "sales": [
        "sales", "selling", "retail", "customer service", "negotiation", "shop",
        "លក់", "លក់ដូរ", "សេវាអតិថិជន",
    ],
    "marketing": [
        "marketing", "advertising", "branding", "promotion", "content", "seo",
        "ទីផ្សារ", "ផ្សព្វផ្សាយ",
    ],
    "agricultural": [
        "agriculture", "farming", "farm", "vegetable", "organic", "crop", "agri",
        "seedling", "herb", "mushroom", "garden", "compost",
        "កសិកម្ម", "ដាំបន្លែ", "កសិផល", "សរីរាង្គ", "ផ្សិត", "បណ្តុះកូន",
    ],
    "management": [
        "management", "accounting", "finance", "operations", "inventory", "leadership",
        "គ្រប់គ្រង", "គណនេយ្យ", "ហិរញ្ញវត្ថុ",
    ],
    "business": [
        "business", "entrepreneurship", "startup", "trading", "wholesale", "hospitality",
        "beauty", "salon", "laundry", "delivery", "printing", "pharmacy", "medicine",
        "sewing", "cleaning", "tutoring", "teaching", "errands", "commission",
        "អាជីវកម្ម", "រកស៊ី", "សាឡន", "បោកអ៊ុត", "ដឹកជញ្ជូន", "ដេរ", "សម្អាត", "បង្រៀន",
    ],
}


def resolve_province(raw: str | None) -> str | None:
    if raw is None or not str(raw).strip():
        return None
    norm = normalize(str(raw))
    if norm in _PROVINCE_LOOKUP:
        return _PROVINCE_LOOKUP[norm]
    if str(raw).strip().lower() in _PROVINCE_ALIASES:
        return _PROVINCE_ALIASES[str(raw).strip().lower()]
    if str(raw).strip() in _PROVINCE_ALIASES:
        return _PROVINCE_ALIASES[str(raw).strip()]
    for alias, canon in _PROVINCE_ALIASES.items():
        if alias in norm or norm in alias:
            return canon
    raise ValueError(
        f"Unsupported province '{raw}'. Supported Cambodian jurisdictions ({len(SUPPORTED_PROVINCES)}): "
        + ", ".join(SUPPORTED_PROVINCES[:8])
        + ", ..."
    )


class ExchangeRateV75(Strict):
    khr_per_usd: float = Field(gt=100, le=100000)
    source: str = Field(min_length=2, max_length=160)
    observed_on: str = Field(min_length=8, max_length=32)


class UserProfileV75(Strict):
    # Personal profile
    province: str | None = Field(default=None, max_length=80)
    district: str | None = Field(default=None, max_length=80)
    commune: str | None = Field(default=None, max_length=80)
    latitude: float | None = Field(default=None, ge=9.5, le=15.0)
    longitude: float | None = Field(default=None, ge=102.0, le=108.0)
    preferred_language: Literal["km", "en"] = "km"
    available_hours_per_week: float | None = Field(default=None, ge=0, le=112)
    work_commitment: Literal["full_time", "part_time", "flexible"] | None = None

    # Financial profile
    investment_budget: float | None = Field(default=None, ge=0, le=100_000_000_000)
    emergency_reserve: float | None = Field(default=None, ge=0, le=100_000_000_000)
    available_working_capital: float | None = Field(default=None, ge=0, le=100_000_000_000)
    monthly_operating_budget: float | None = Field(default=None, ge=0, le=100_000_000_000)
    max_acceptable_loss: float | None = Field(default=None, ge=0, le=100_000_000_000)
    existing_equipment: list[str] = Field(default_factory=list, max_length=30)
    has_vehicle: bool | None = None
    has_internet: bool | None = None
    premises: Literal["own", "rent", "home", "mobile", "online"] | None = None
    operating_configuration: Literal[
        "start_from_home",
        "online_only",
        "mobile_service",
        "shared_workspace",
        "rented_physical_shop",
        "existing_family_premises",
        "part_time_operation",
        "full_time_operation",
    ] | None = None
    currency: Literal["USD", "KHR"] | None = None
    exchange_rate: ExchangeRateV75 | None = None
    risk_tolerance: Literal["low", "moderate", "high"] | None = None

    # Skills & experience
    business_experience_years: float | None = Field(default=None, ge=0, le=60)
    skills: list[str] = Field(default_factory=list, max_length=40)
    lacked_skills: list[str] = Field(default_factory=list, max_length=20)
    skill_levels: dict[str, Literal["none", "basic", "intermediate", "advanced"]] = Field(default_factory=dict)
    industry_interests: list[str] = Field(default_factory=list, max_length=20)

    # Business preferences
    business_modes: list[Literal["online", "physical", "home_based", "mobile"]] = Field(default_factory=list, max_length=4)
    preferred_categories: list[str] = Field(default_factory=list, max_length=20)
    excluded_categories: list[str] = Field(default_factory=list, max_length=30)
    expected_monthly_income: float | None = Field(default=None, ge=0, le=100_000_000_000)
    goals: list[str] = Field(default_factory=list, max_length=15)

    # Provenance overrides & confirmations
    confirmed_fields: list[str] = Field(default_factory=list, max_length=40)

    @field_validator("province")
    @classmethod
    def _val_province(cls, v: str | None) -> str | None:
        return resolve_province(v)

    @field_validator("risk_tolerance", mode="before")
    @classmethod
    def _norm_risk(cls, v: Any) -> Any:
        if isinstance(v, str):
            low = v.strip().lower()
            if low == "medium":
                return "moderate"
            return low
        return v

    @model_validator(mode="after")
    def _validate_cross_fields(self) -> "UserProfileV75":
        if (self.latitude is None) != (self.longitude is None):
            raise ValueError("Both latitude and longitude must be provided together when specifying GPS coordinates.")
        if (
            self.investment_budget is not None
            and self.emergency_reserve is not None
            and self.emergency_reserve > self.investment_budget
        ):
            raise ValueError(
                f"Emergency reserve ({self.emergency_reserve:,.2f}) exceeds total investment budget ({self.investment_budget:,.2f})."
            )
        if self.business_modes:
            dedup = []
            for m in self.business_modes:
                if m not in dedup:
                    dedup.append(m)
            self.business_modes = dedup
        return self


def expand_skill_domains(skills: list[str], skill_levels: dict[str, str] | None = None) -> dict[str, Any]:
    """Map raw bilingual skills into canonical tokens and the 8 Phase-2 skill domains (word-boundary safe for short ASCII tokens like 'it')."""
    import re as _re

    def _kw_match(kw: str, target: str) -> bool:
        nkw = normalize(kw)
        if not nkw:
            return False
        if nkw.isascii() and len(nkw) <= 3:
            return bool(_re.search(rf"\b{_re.escape(nkw)}\b", target))
        return (nkw in target) or (target in nkw and len(target) > 3)

    raw_tokens: set[str] = set()
    domains: set[str] = set()
    for sk in skills:
        ns = normalize(sk)
        if not ns:
            continue
        raw_tokens.add(ns)
        for dom, kws in SKILL_CANONICAL_MAP.items():
            if any(_kw_match(kw, ns) for kw in kws):
                domains.add(dom)
    if skill_levels:
        for dom, lvl in skill_levels.items():
            nd = dom.strip().lower()
            if nd in SKILL_DOMAINS and lvl in ("basic", "intermediate", "advanced"):
                domains.add(nd)
                raw_tokens.add(nd)
    return {
        "raw_tokens": sorted(raw_tokens),
        "domains": sorted(domains),
    }


def _to_usd(val: float | None, currency: str | None, rate_val: float | None) -> float | None:
    if val is None:
        return None
    if currency == "USD" or currency is None:
        return float(D(str(val)).quantize(D("0.01"), rounding=ROUND_HALF_UP))
    if currency == "KHR" and rate_val and rate_val > 0:
        return float((D(str(val)) / D(str(rate_val))).quantize(D("0.01"), rounding=ROUND_HALF_UP))
    return None


def validate_and_enrich_profile(
    profile: UserProfileV75 | dict[str, Any],
    *,
    existing_state: dict[str, Any] | None = None,
    explicit_updates: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Validate user profile, merge safely without silently overwriting explicit preferences, and tag field provenance."""
    corrections: list[dict[str, Any]] = []
    warnings: list[str] = []
    contradictions: list[str] = []

    if isinstance(profile, UserProfileV75):
        p = profile
        provided_keys = set(p.model_fields_set)
    else:
        provided_keys = {k for k, v in profile.items() if v is not None and v != [] and v != {}}
        p = UserProfileV75(**profile)

    # Safe merge when updating an existing profile (never silently overwrite unless in explicit_updates)
    if existing_state and explicit_updates:
        merged = dict(existing_state)
        for k, new_val in explicit_updates.items():
            if new_val is None:
                continue
            old_val = merged.get(k)
            if old_val is not None and old_val != new_val:
                corrections.append({"field": k, "previous": old_val, "updated": new_val})
            merged[k] = new_val
            # Clear stale sub-location when province changes
            if k == "province" and old_val and old_val != new_val:
                for stale in ("district", "commune", "latitude", "longitude"):
                    if stale not in explicit_updates and merged.get(stale) is not None:
                        corrections.append({"field": stale, "previous": merged[stale], "updated": None, "reason": "cleared_after_province_change"})
                        merged.pop(stale, None)
        p = UserProfileV75(**merged)
        provided_keys = {k for k, v in merged.items() if v is not None and v != [] and v != {}}

    # Provenance map across all core dimensions
    provenance: dict[str, str] = {}
    confirmed_set = set(p.confirmed_fields)
    track_fields = [
        "province", "district", "commune", "latitude", "longitude",
        "preferred_language", "available_hours_per_week", "work_commitment",
        "investment_budget", "emergency_reserve", "available_working_capital",
        "monthly_operating_budget", "max_acceptable_loss", "existing_equipment",
        "premises", "currency", "risk_tolerance", "business_experience_years",
        "skills", "industry_interests", "business_modes",
        "preferred_categories", "excluded_categories", "expected_monthly_income", "goals",
    ]
    for f in track_fields:
        val = getattr(p, f)
        has_val = val is not None and val != [] and val != {}
        if f in confirmed_set and has_val:
            provenance[f] = "USER_CONFIRMED"
        elif f in provided_keys and has_val:
            provenance[f] = "USER_PROVIDED"
        elif f == "preferred_language":
            provenance[f] = "USER_PROVIDED" if f in provided_keys else "SYSTEM_ASSUMPTION"
        else:
            provenance[f] = "UNKNOWN"

    # Derived financial and commitment values
    currency_clarification_required = p.investment_budget is not None and p.currency is None
    effective_currency = p.currency
    exchange_rate_used: dict[str, Any] | None = None
    if effective_currency == "KHR":
        if p.exchange_rate is not None:
            exchange_rate_used = p.exchange_rate.model_dump() | {"provenance": "USER_PROVIDED"}
        else:
            exchange_rate_used = dict(V75_CFG["exchange_rate_default"]) | {"provenance": "SYSTEM_ASSUMPTION"}
            warnings.append(
                f"KHR budget converted for USD catalog comparison using configurable default rate "
                f"({exchange_rate_used['khr_per_usd']:,.0f} KHR/USD, {exchange_rate_used['source']}, {exchange_rate_used['observed_on']})."
            )

    reserve_effective = p.emergency_reserve if p.emergency_reserve is not None else 0.0
    if p.investment_budget is not None and p.emergency_reserve is None:
        provenance["emergency_reserve"] = "SYSTEM_ASSUMPTION"
        warnings.append(
            "Emergency reserve was not specified and is modeled as 0 for screening. "
            "Confirming a personal emergency buffer is strongly recommended before investing."
        )

    available_native: float | None = None
    if p.investment_budget is not None:
        available_native = float(
            (D(str(p.investment_budget)) - D(str(reserve_effective))).quantize(D("0.01"), rounding=ROUND_HALF_UP)
        )
        provenance["available_capital"] = "DERIVED"
    else:
        provenance["available_capital"] = "UNKNOWN"

    rate_num = float(exchange_rate_used["khr_per_usd"]) if exchange_rate_used else None
    budget_usd = _to_usd(p.investment_budget, effective_currency, rate_num) if not currency_clarification_required else None
    reserve_usd = _to_usd(reserve_effective, effective_currency, rate_num) if (p.investment_budget is not None and not currency_clarification_required) else None
    available_usd = _to_usd(available_native, effective_currency, rate_num) if not currency_clarification_required else None
    working_cap_usd = _to_usd(p.available_working_capital, effective_currency, rate_num) if not currency_clarification_required else None
    monthly_op_usd = _to_usd(p.monthly_operating_budget, effective_currency, rate_num) if not currency_clarification_required else None
    max_loss_usd = _to_usd(p.max_acceptable_loss, effective_currency, rate_num) if not currency_clarification_required else None
    income_goal_usd = _to_usd(p.expected_monthly_income, effective_currency, rate_num) if not currency_clarification_required else None

    derived_commitment = p.work_commitment
    if derived_commitment is None and p.available_hours_per_week is not None:
        derived_commitment = "part_time" if p.available_hours_per_week <= 28 else "full_time"
        provenance["work_commitment"] = "DERIVED"

    # Detect contradictions transparently (never silently hide!)
    if p.available_hours_per_week is not None and p.available_hours_per_week == 0:
        contradictions.append("available_hours_per_week is 0; operating an active owner-run business requires available hours or staff.")
    if p.work_commitment == "full_time" and p.available_hours_per_week is not None and p.available_hours_per_week < 20:
        contradictions.append("work_commitment is full_time but available_hours_per_week is under 20 hours.")
    if set(p.preferred_categories) & set(p.excluded_categories):
        overlap = sorted(set(p.preferred_categories) & set(p.excluded_categories))
        contradictions.append(f"Category conflict: {', '.join(overlap)} appears in both preferred and excluded categories (exclusion takes hard priority).")
    if "online" in p.business_modes and p.premises == "rent" and len(p.business_modes) == 1:
        warnings.append("Online-only mode selected alongside rented premises; rent can often be avoided if starting from home.")
    if max_loss_usd is not None and available_usd is not None and max_loss_usd < available_usd * 0.25 and max_loss_usd > 0:
        warnings.append(
            f"Maximum acceptable financial loss (${max_loss_usd:,.2f}) is much lower than available capital (${available_usd:,.2f}); prioritize lower-capital options."
        )

    skill_info = expand_skill_domains(p.skills, p.skill_levels)

    # Smart minimal clarification: return ONLY the 1–3 highest-impact missing questions
    missing_questions: list[dict[str, str]] = []
    if p.investment_budget is None:
        missing_questions.append({
            "field": "investment_budget",
            "priority": "high",
            "question_en": "What is your total investment budget (and currency: USD or KHR)?",
            "question_km": "តើអ្នកមានដើមទុនសរុបប៉ុន្មាន (ដុល្លារ USD ឬ រៀល KHR)?",
        })
    elif currency_clarification_required:
        missing_questions.append({
            "field": "currency",
            "priority": "high",
            "question_en": f"Is your budget of {p.investment_budget:,.2f} in USD ($) or KHR (៛)?",
            "question_km": f"តើដើមទុន {p.investment_budget:,.2f} របស់អ្នកជាប្រាក់ដុល្លារ (USD) ឬប្រាក់រៀល (KHR)?",
        })
    if p.province is None:
        missing_questions.append({
            "field": "province",
            "priority": "high",
            "question_en": "Which Cambodian province or city do you plan to operate in?",
            "question_km": "តើអ្នកមានគម្រោងបើកអាជីវកម្មនៅខេត្ត ឬរាជធានីណា?",
        })
    if not p.skills and not p.industry_interests and not p.preferred_categories:
        missing_questions.append({
            "field": "skills",
            "priority": "medium",
            "question_en": "What skills or industry interests do you have (e.g., IT, coffee/food, sales, repair, agriculture)?",
            "question_km": "តើអ្នកមានជំនាញ ឬចំណាប់អារម្មណ៍វិស័យអ្វីខ្លះ (ឧ. IT កាហ្វេ/ម្ហូប លក់ដូរ ជួសជុល ឬកសិកម្ម)?",
        })
    if p.investment_budget is not None and p.emergency_reserve is None and len(missing_questions) < 3:
        missing_questions.append({
            "field": "emergency_reserve",
            "priority": "medium",
            "question_en": "How much personal emergency reserve would you like to keep untouched?",
            "question_km": "តើអ្នកចង់ទុកប្រាក់បម្រុងផ្ទាល់ខ្លួនប៉ុន្មានសម្រាប់គ្រាអាសន្ន?",
        })
    if p.premises is None and not p.business_modes and len(missing_questions) < 3:
        missing_questions.append({
            "field": "premises",
            "priority": "low",
            "question_en": "Do you prefer an online/home-based setup, owned premises, mobile cart, or rented shop?",
            "question_km": "តើអ្នកចង់ធ្វើអាជីវកម្មអនឡាញ/នៅផ្ទះ មានទីតាំងផ្ទាល់ខ្លួន រទេះចល័ត ឬជួលហាង?",
        })

    core_fields = [
        "investment_budget", "currency", "emergency_reserve", "province",
        "skills", "business_experience_years", "available_hours_per_week",
        "premises", "risk_tolerance", "preferred_categories",
    ]
    filled_core = sum(
        1 for f in core_fields
        if provenance.get(f) in ("USER_PROVIDED", "USER_CONFIRMED", "DERIVED")
    )
    completeness_pct = round(filled_core * 100.0 / len(core_fields), 1)

    return {
        "valid": True,
        "profile": p.model_dump(mode="json"),
        "derived": {
            "available_capital_native": available_native,
            "investment_budget_usd": budget_usd,
            "emergency_reserve_usd": reserve_usd,
            "available_capital_usd": available_usd,
            "available_working_capital_usd": working_cap_usd,
            "monthly_operating_budget_usd": monthly_op_usd,
            "max_acceptable_loss_usd": max_loss_usd,
            "expected_monthly_income_usd": income_goal_usd,
            "effective_work_commitment": derived_commitment,
            "skill_domains": skill_info["domains"],
            "skill_tokens": skill_info["raw_tokens"],
            "currency_clarification_required": currency_clarification_required,
            "exchange_rate_used": exchange_rate_used,
            "completeness_pct": completeness_pct,
        },
        "provenance": provenance,
        "missing_high_impact_questions": missing_questions[:3],
        "corrections_applied": corrections,
        "warnings": warnings,
        "contradictions": contradictions,
    }
