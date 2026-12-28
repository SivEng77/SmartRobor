"""Phase 3: Audited Cambodian Business Knowledge Catalog (V7.5.0).

Principles:
- Preserves the exact 115-category SmartRobor taxonomy (never inflating category count artificially).
- Retains all 12 V2/V6 simulated templates (labeled SIMULATED).
- Adds 17 documented Cambodian entrepreneur opportunity contexts requested in V7.5 Phase 3
  (mobile coffee cart, online clothing shop, phone repair, computer repair, graphic design,
  IT support, digital marketing, printing & photocopy, laundry service, motorcycle maintenance,
  beauty salon, agricultural product trading, vegetable production, organic food distribution,
  local delivery service, home-based online business, Khmer food stall variant) for a total of
  29 structured opportunity profiles — EVERY illustrative financial range is explicitly labeled
  ILLUSTRATIVE_ASSUMPTION (never presented as verified market prices).
"""

from __future__ import annotations

from functools import lru_cache
from typing import Any

from src.v5.screening import catalog as V6_SIM_CATALOG, km_names as V6_KM_NAMES
from src.v6_5.data import normalize
from src.v7_3.catalog import build_115_category_catalog, catalog_coverage_summary
from src.v7_5.low_capital_catalog import EQUIPMENT_CATALOG, PHASE2_LOW_CAPITAL_SPECS

VERIFICATION_DATE = "2026-12-26"

INVESTMENT_TIERS: tuple[tuple[str, float, float | None], ...] = (
    ("below_100", 0.0, 100.0),
    ("100_to_300", 100.0, 300.0),
    ("300_to_500", 300.0, 500.0),
    ("500_to_1000", 500.0, 1000.0),
    ("1000_to_3000", 1000.0, 3000.0),
    ("3000_to_5000", 3000.0, 5000.0),
    ("5000_to_10000", 5000.0, 10000.0),
    ("above_10000", 10000.0, None),
)

OPERATING_CONFIGURATIONS: tuple[str, ...] = (
    "start_from_home",
    "online_only",
    "mobile_service",
    "shared_workspace",
    "rented_physical_shop",
    "existing_family_premises",
    "part_time_operation",
    "full_time_operation",
)


def classify_investment_tier(amount_usd: float) -> str:
    for name, lo, hi in INVESTMENT_TIERS:
        if hi is None:
            if amount_usd >= lo:
                return name
        elif lo <= amount_usd < hi:
            return name
    return "below_100"


def _default_equipment_items_for_opp(business_id: str, startup_base: float) -> list[dict[str, Any]]:
    if business_id in ("it_support_service", "graphic_design_service", "digital_marketing", "computer_repair_service"):
        return [{"item_key": "laptop", "label": "Work Laptop/PC", "cost_usd": round(min(400.0, startup_base * 0.45), 2)}]
    if business_id in ("online_clothing_shop", "home_based_online_business"):
        return [{"item_key": "smartphone", "label": "Smartphone & Ring Light", "cost_usd": round(min(150.0, startup_base * 0.35), 2)}]
    if business_id in ("khmer_food_stall", "fast_food"):
        return [{"item_key": "kitchen_basic", "label": "Stove & Cooking Equipment", "cost_usd": round(min(220.0, startup_base * 0.25), 2)}]
    if business_id in ("local_delivery_service",):
        return [{"item_key": "motorbike", "label": "Delivery Motorbike Setup", "cost_usd": round(min(300.0, startup_base * 0.50), 2)}]
    if business_id in ("vegetable_production", "agri_product_trading"):
        return [{"item_key": "farm_land_tools", "label": "Basic Farm & Irrigation Tools", "cost_usd": round(min(200.0, startup_base * 0.25), 2)}]
    if business_id in ("phone_repair_service", "motorcycle_maintenance"):
        return [{"item_key": "repair_toolkit", "label": "Core Repair Toolkit", "cost_usd": round(min(180.0, startup_base * 0.18), 2)}]
    return []


def compute_equipment_deductions(
    opp: dict[str, Any],
    existing_equipment: list[str] | None,
    has_internet: bool | None = None,
    has_vehicle: bool | None = None,
) -> dict[str, Any]:
    """Phase 3: Verify suitability of user-owned equipment before deducting costs (never deduct unsuitable items!)."""
    owned_tokens = [normalize(e) for e in (existing_equipment or []) if normalize(e)]
    if has_internet:
        owned_tokens.append("internet")
    if has_vehicle:
        owned_tokens.append("motorbike")

    deducted_items: list[dict[str, Any]] = []
    unsuitable_user_items: list[str] = []
    total_deducted = 0.0

    req_items = opp.get("cost_structure", {}).get("mandatory_equipment_items", [])
    matched_user_tokens: set[str] = set()
    for item in req_items:
        ikey = item["item_key"]
        cost = float(item["cost_usd"])
        kws = [normalize(k) for k in EQUIPMENT_CATALOG.get(ikey, {}).get("suitability_keywords", [ikey])]
        hit_tok = next((ut for ut in owned_tokens if any(kw in ut or ut in kw for kw in kws)), None)
        if hit_tok is not None and cost > 0:
            matched_user_tokens.add(hit_tok)
            deducted_items.append({
                "item_key": ikey,
                "label": item["label"],
                "matched_user_resource": hit_tok,
                "deducted_usd": cost,
                "provenance": "USER_PROVIDED",
            })
            total_deducted += cost

    for ut in owned_tokens:
        if ut not in matched_user_tokens:
            unsuitable_user_items.append(ut)

    return {
        "total_deduction_usd": round(total_deducted, 2),
        "deducted_items": deducted_items,
        "unmatched_or_unsuitable_user_items": sorted(set(unsuitable_user_items)),
    }


def resolve_operating_configuration(
    opp: dict[str, Any],
    *,
    premises: str | None = None,
    business_modes: list[str] | None = None,
    operating_configuration: str | None = None,
    work_commitment: str | None = None,
) -> dict[str, Any]:
    """Phase 3: Resolve valid operating configuration (home/online/mobile/shared/rented/family/part-time/full-time)."""
    modes = set(opp["supported_modes"])
    u_modes = set(business_modes or [])
    cfg = operating_configuration

    if cfg == "start_from_home" and ("home_based" in modes or "online" in modes):
        return {"configuration": "start_from_home", "premises_effective": "home", "rent_factor": 0.0, "deposit_factor": 0.0}
    if cfg == "online_only" and ("online" in modes or "hybrid" in modes):
        return {"configuration": "online_only", "premises_effective": "online", "rent_factor": 0.0, "deposit_factor": 0.0}
    if cfg == "mobile_service" and "mobile" in modes:
        return {"configuration": "mobile_service", "premises_effective": "mobile", "rent_factor": 0.5, "deposit_factor": 0.0}
    if cfg == "shared_workspace":
        return {"configuration": "shared_workspace", "premises_effective": "rent", "rent_factor": 0.45, "deposit_factor": 0.5}
    if cfg == "existing_family_premises":
        return {"configuration": "existing_family_premises", "premises_effective": "own", "rent_factor": 0.0, "deposit_factor": 0.0}
    if cfg == "rented_physical_shop":
        return {"configuration": "rented_physical_shop", "premises_effective": "rent", "rent_factor": 1.0, "deposit_factor": 1.0}

    # Automatic best valid configuration based on user premises & modes
    if premises == "own":
        return {"configuration": "existing_family_premises", "premises_effective": "own", "rent_factor": 0.0, "deposit_factor": 0.0}
    if premises == "online" and ("online" in modes or "hybrid" in modes or "home_based" in modes):
        return {"configuration": "online_only", "premises_effective": "online", "rent_factor": 0.0, "deposit_factor": 0.0}
    if premises == "home" and ("home_based" in modes or "online" in modes):
        return {"configuration": "start_from_home", "premises_effective": "home", "rent_factor": 0.0, "deposit_factor": 0.0}
    if premises == "mobile" and "mobile" in modes:
        return {"configuration": "mobile_service", "premises_effective": "mobile", "rent_factor": 0.5, "deposit_factor": 0.0}
    if ("online" in u_modes or "home_based" in u_modes) and ("online" in modes or "home_based" in modes):
        return {"configuration": "start_from_home", "premises_effective": "home", "rent_factor": 0.0, "deposit_factor": 0.0}
    if "physical" not in modes and ("home_based" in modes or "online" in modes):
        return {"configuration": "online_only" if "online" in modes else "start_from_home", "premises_effective": "home", "rent_factor": 0.0, "deposit_factor": 0.0}
    if "mobile" in modes and "physical" not in modes:
        return {"configuration": "mobile_service", "premises_effective": "mobile", "rent_factor": 0.0, "deposit_factor": 0.0}
    if work_commitment == "part_time" and opp["time_requirements"]["part_time_feasible"] and ("home_based" in modes or "online" in modes):
        return {"configuration": "part_time_operation", "premises_effective": "home", "rent_factor": 0.0, "deposit_factor": 0.0}
    return {"configuration": "rented_physical_shop", "premises_effective": "rent", "rent_factor": 1.0, "deposit_factor": 1.0}


def _make_opp(
    *,
    business_id: str,
    name_en: str,
    name_km: str,
    category: str,
    subcategory: str,
    description_en: str,
    description_km: str,
    business_model: str,
    modes: list[str],
    target_customers: list[str],
    required_skills: list[str],
    mandatory_skills: list[str],
    skill_domains: list[str],
    recommended_experience_years: float,
    required_equipment: list[str],
    min_operating_requirements: list[str],
    startup_min: float,
    startup_base: float,
    startup_max: float,
    wc_months: int,
    monthly_rent: float,
    monthly_salary: float,
    monthly_utilities: float,
    monthly_other: float,
    unit_price: float,
    unit_cost: float,
    daily_units_base: int,
    operating_days: int,
    space_sqm: float,
    supplier_requirements: list[str],
    time_hours_week: int,
    part_time_feasible: bool,
    competition_sensitivity: str,
    seasonality_considerations: str,
    digital_readiness: str,
    complexity: str,
    growth_potential_index: float,
    urban_affinity: float,
    risk_factors: list[str],
    possible_alternatives: list[str],
    applicable_location_types: list[str],
    evidence_sources: list[str],
    evidence_quality: str,
    osm_category_key: str,
    moc_search_terms: list[str],
    taxonomy_id: str,
    is_v6_simulated_template: bool = False,
    mandatory_equipment_items: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    monthly_fixed_rent = round(monthly_rent + monthly_salary + monthly_utilities + monthly_other, 2)
    monthly_fixed_no_rent = round(monthly_salary + monthly_utilities + monthly_other, 2)
    wc_rent = round(monthly_fixed_rent * wc_months, 2)
    wc_no_rent = round(monthly_fixed_no_rent * wc_months, 2)
    eq_items = mandatory_equipment_items if mandatory_equipment_items is not None else _default_equipment_items_for_opp(business_id, startup_base)
    eq_total = round(sum(float(x["cost_usd"]) for x in eq_items), 2)
    non_eq_startup = round(max(0.0, startup_base - eq_total), 2)
    init_inv = round(non_eq_startup * 0.45, 2)
    init_mkt = round(min(80.0, max(5.0, non_eq_startup * 0.20)), 2)
    setup_permits = round(max(0.0, non_eq_startup - init_inv - init_mkt), 2)
    supported_configs = [
        c for c, ok in [
            ("start_from_home", "home_based" in modes or "online" in modes),
            ("online_only", "online" in modes or "hybrid" in modes),
            ("mobile_service", "mobile" in modes),
            ("shared_workspace", "online" in modes or "home_based" in modes or "physical" in modes),
            ("rented_physical_shop", "physical" in modes or "hybrid" in modes),
            ("existing_family_premises", True),
            ("part_time_operation", part_time_feasible),
            ("full_time_operation", True),
        ] if ok
    ]
    min_viable_total = round(max(startup_min, startup_base - eq_total) + wc_no_rent, 2)
    return {
        "business_id": business_id,
        "taxonomy_id": taxonomy_id,
        "investment_tier_base": classify_investment_tier(startup_base + wc_no_rent),
        "investment_tier_with_owned_equipment": classify_investment_tier(min_viable_total),
        "supported_operating_configurations": supported_configs,
        "cost_structure": {
            "currency": "USD",
            "source_date": VERIFICATION_DATE,
            "evidence_status": evidence_quality,
            "mandatory_equipment_items": eq_items,
            "mandatory_costs_usd": {
                "equipment_purchase": eq_total if eq_total > 0 else round(startup_base * 0.55, 2),
                "initial_inventory": init_inv,
                "setup_and_permits": setup_permits,
                "initial_marketing": init_mkt,
                "rental_deposit_if_renting": monthly_rent,
            },
            "recurring_monthly_costs_usd": {
                "rent_if_renting": monthly_rent,
                "salaries": monthly_salary,
                "utilities": monthly_utilities,
                "transportation_and_other": monthly_other,
            },
            "optional_expansion_costs_usd": {
                "upgraded_equipment_or_signage": round(max(100.0, (startup_max - startup_base) * 0.6), 2),
                "expanded_marketing_campaign": round(max(50.0, (startup_max - startup_base) * 0.4), 2),
                "status": "OPTIONAL",
            },
            "unknown_costs": [
                "Exact municipal/sangkat license & patent tax fees (varies by jurisdiction & business scale — UNKNOWN, NOT treated as $0)",
                "Actual street-level landlord rent & deposit (UNKNOWN until local landlord quote is verified)",
                "Actual local supplier wholesale discounts & transport rates (UNKNOWN until Week-2 quotes)",
            ],
            "emergency_reserve_compatibility": "Personal emergency reserve is ALWAYS protected separately and NEVER counted as business operating cash.",
        },
        "name_en": name_en,
        "name_km": name_km,
        "category": category,
        "subcategory": subcategory,
        "description_en": description_en,
        "description_km": description_km,
        "business_model": business_model,
        "supported_modes": modes,
        "target_customers": target_customers,
        "required_skills": required_skills,
        "mandatory_skills": mandatory_skills,
        "skill_domains": skill_domains,
        "recommended_experience_years": recommended_experience_years,
        "required_equipment": required_equipment,
        "min_operating_requirements": min_operating_requirements,
        "startup_cost_range_usd": {
            "min": startup_min,
            "base": startup_base,
            "max": startup_max,
            "evidence_status": evidence_quality,
            "note": (
                "V2/V6 simulated USD template (illustrative — NOT verified local market quotes)."
                if is_v6_simulated_template
                else "Documented illustrative assumption range (NOT verified local market prices; confirm vendor quotes before investing)."
            ),
        },
        "working_capital_requirements": {
            "recommended_months": wc_months,
            "estimated_usd_with_rent": wc_rent,
            "estimated_usd_without_rent": wc_no_rent,
            "evidence_status": evidence_quality,
        },
        "monthly_expense_assumptions_usd": {
            "rent": monthly_rent,
            "salaries": monthly_salary,
            "utilities": monthly_utilities,
            "other_fixed": monthly_other,
            "total_fixed_with_rent": monthly_fixed_rent,
            "total_fixed_without_rent": monthly_fixed_no_rent,
            "evidence_status": evidence_quality,
        },
        "unit_economics_assumptions_usd": {
            "selling_price": unit_price,
            "unit_cost": unit_cost,
            "expected_daily_units": daily_units_base,
            "operating_days_per_month": operating_days,
            "evidence_status": evidence_quality,
            "note": "Illustrative unit assumptions for deterministic scenario testing — NOT a demand forecast.",
        },
        "space_requirements_sqm": space_sqm,
        "supplier_requirements": supplier_requirements,
        "time_requirements": {
            "min_hours_per_week": time_hours_week,
            "part_time_feasible": part_time_feasible,
        },
        "competition_sensitivity": competition_sensitivity,
        "seasonality_considerations": seasonality_considerations,
        "digital_readiness": digital_readiness,
        "complexity": complexity,
        "growth_potential_index": growth_potential_index,
        "urban_affinity": urban_affinity,
        "risk_factors": risk_factors,
        "possible_alternatives": possible_alternatives,
        "applicable_location_types": applicable_location_types,
        "evidence_sources": evidence_sources,
        "last_verification_date": VERIFICATION_DATE,
        "evidence_quality": evidence_quality,
        "osm_category_key": osm_category_key,
        "moc_search_terms": moc_search_terms,
        "is_v6_simulated_template": is_v6_simulated_template,
    }


@lru_cache(1)
def build_v75_opportunities() -> list[dict[str, Any]]:
    """Build the 29 documented Cambodian business opportunity profiles (12 V6 simulated + 17 Phase-3 contexts)."""
    opps: list[dict[str, Any]] = []

    # --- A. All 12 existing V6 simulated templates (preserving exact simulated financial baselines) ---
    v6_meta: dict[str, dict[str, Any]] = {
        "cafe": {
            "sub": "Small coffee shop", "model": "Food and beverage", "modes": ["physical", "hybrid"],
            "skills": ["barista", "customer service", "sales"], "mandatory": [], "domains": ["cooking", "sales"],
            "exp": 0.5, "hrs": 48, "pt": False, "comp": "HIGH", "dig": "MEDIUM", "cx": "MEDIUM", "gr": 0.72, "urb": 0.78,
            "price": 2.5, "cost": 0.95, "daily": 45, "osm": "cafe", "moc": ["coffee", "cafe", "កាហ្វេ"],
            "alts": ["mobile_coffee_cart", "fast_food", "home_based_online_business"],
            "locs": ["Near universities", "Office street", "Residential corner"],
            "supp": ["Roasted coffee bean roasters", "Dairy/condensed milk wholesalers", "Cup & packaging vendors"],
            "risks": ["High urban cafe density", "Rent escalation", "Perishable ingredient waste"],
        },
        "fast_food": {
            "sub": "Khmer food stall / quick-service eatery", "model": "Food and beverage", "modes": ["physical", "mobile"],
            "skills": ["cooking", "food hygiene", "sales"], "mandatory": ["cooking"], "domains": ["cooking", "sales"],
            "exp": 0.5, "hrs": 50, "pt": False, "comp": "HIGH", "dig": "MEDIUM", "cx": "MEDIUM", "gr": 0.68, "urb": 0.72,
            "price": 3.0, "cost": 1.35, "daily": 40, "osm": "fast_food", "moc": ["food", "restaurant", "ម្ហូប"],
            "alts": ["mobile_coffee_cart", "organic_food_distribution", "convenience"],
            "locs": ["Market entrance", "Near schools/factories", "Busy street corner"],
            "supp": ["Wet market fresh produce vendors", "Rice & dry grocery wholesalers", "Gas & packaging suppliers"],
            "risks": ["Fresh ingredient spoilage", "Food safety consistency", "Rainy-season foot traffic drops"],
        },
        "clothes": {
            "sub": "Physical clothing retail shop", "model": "Retail", "modes": ["physical", "hybrid"],
            "skills": ["sales", "fashion", "marketing"], "mandatory": [], "domains": ["sales", "marketing"],
            "exp": 0.5, "hrs": 44, "pt": True, "comp": "HIGH", "dig": "HIGH", "cx": "LOW", "gr": 0.65, "urb": 0.74,
            "price": 12.0, "cost": 6.5, "daily": 8, "osm": "clothes", "moc": ["clothing", "garment", "សម្លៀកបំពាក់"],
            "alts": ["online_clothing_shop", "home_based_online_business", "convenience"],
            "locs": ["Market street", "Commercial strip", "Near campuses"],
            "supp": ["Phnom Penh wholesale markets (Orussey/Olympic)", "Local garment makers", "Import distributors"],
            "risks": ["Unsold seasonal inventory", "Price competition from online livestreamers"],
        },
        "convenience": {
            "sub": "Neighborhood grocery / mini-mart", "model": "Retail", "modes": ["physical"],
            "skills": ["sales", "inventory", "accounting"], "mandatory": [], "domains": ["sales", "management"],
            "exp": 0.5, "hrs": 60, "pt": False, "comp": "MEDIUM", "dig": "LOW", "cx": "LOW", "gr": 0.60, "urb": 0.55,
            "price": 4.0, "cost": 2.9, "daily": 45, "osm": "convenience", "moc": ["grocery", "minimart", "mart", "លក់ចាប់ហួយ"],
            "alts": ["organic_food_distribution", "agri_product_trading", "laundry_service"],
            "locs": ["Residential borey / village street", "Near schools", "Provincial town road"],
            "supp": ["FMCG distributors", "Beverage wholesalers", "Local agricultural wholesalers"],
            "risks": ["Thin unit margins", "Working capital tied in slow stock", "Shrinkage/expiry"],
        },
        "car_repair": {
            "sub": "Automotive repair & maintenance workshop", "model": "Repair services", "modes": ["physical"],
            "skills": ["mechanic", "diagnostics", "customer service"], "mandatory": ["technical"], "domains": ["technical", "business"],
            "exp": 2.0, "hrs": 52, "pt": False, "comp": "MEDIUM", "dig": "LOW", "cx": "HIGH", "gr": 0.66, "urb": 0.65,
            "price": 45.0, "cost": 18.0, "daily": 4, "osm": "car_repair", "moc": ["car repair", "garage", "automotive", "ជួសជុលរថយន្ត"],
            "alts": ["motorcycle_maintenance", "phone_repair_service", "local_delivery_service"],
            "locs": ["Main highway frontage", "Provincial ring road", "Spacious parking lot"],
            "supp": ["Auto spare parts importers", "Lubricant distributors", "Tool suppliers"],
            "risks": ["Specialized technician dependency", "Diagnostic equipment breakdown", "Parts sourcing delays"],
        },
        "restaurant": {
            "sub": "Full-service restaurant", "model": "Food and beverage", "modes": ["physical"],
            "skills": ["cooking", "management", "hospitality"], "mandatory": ["cooking"], "domains": ["cooking", "management"],
            "exp": 2.0, "hrs": 60, "pt": False, "comp": "HIGH", "dig": "MEDIUM", "cx": "HIGH", "gr": 0.70, "urb": 0.80,
            "price": 8.5, "cost": 3.8, "daily": 35, "osm": "restaurant", "moc": ["restaurant", "food", "ភោជនីយដ្ឋាន"],
            "alts": ["fast_food", "cafe", "organic_food_distribution"],
            "locs": ["Commercial avenue", "Tourist area", "Riverside / town center"],
            "supp": ["Wholesale produce & meat suppliers", "Beverage distributors", "Commercial kitchen suppliers"],
            "risks": ["High fixed rent and staffing overhead", "Demand volatility", "Strict hygiene & license compliance"],
        },
        "bar": {
            "sub": "Evening lounge / bar", "model": "Food and beverage", "modes": ["physical"],
            "skills": ["hospitality", "bartending", "management"], "mandatory": [], "domains": ["business", "management"],
            "exp": 2.0, "hrs": 42, "pt": True, "comp": "HIGH", "dig": "MEDIUM", "cx": "HIGH", "gr": 0.62, "urb": 0.88,
            "price": 9.0, "cost": 3.4, "daily": 32, "osm": "bar", "moc": ["bar", "pub", "beverage", "ភេសជ្ជៈ"],
            "alts": ["cafe", "restaurant"],
            "locs": ["Urban entertainment district", "Tourist hub (Phnom Penh / Siem Reap / Kampot)"],
            "supp": ["Licensed beverage distributors", "Ice & snack wholesalers"],
            "risks": ["Regulatory & curfew sensitivity", "High tourist seasonality", "Staff turnover"],
        },
        "pharmacy": {
            "sub": "Licensed retail pharmacy", "model": "Service", "modes": ["physical"],
            "skills": ["pharmacy", "compliance", "customer service"], "mandatory": ["pharmacy"], "domains": ["business", "management"],
            "exp": 2.0, "hrs": 56, "pt": False, "comp": "MEDIUM", "dig": "LOW", "cx": "HIGH", "gr": 0.74, "urb": 0.65,
            "price": 7.5, "cost": 4.8, "daily": 38, "osm": "pharmacy", "moc": ["pharmacy", "pharmaceutical", "ឱសថស្ថាន"],
            "alts": ["convenience", "organic_food_distribution"],
            "locs": ["Residential hub", "Near clinics/hospitals", "District market"],
            "supp": ["Ministry-licensed pharmaceutical distributors"],
            "risks": ["Mandatory pharmacist license (MoH)", "Medicine expiry", "Strict storage temperature control"],
        },
        "guest_house": {
            "sub": "Small guesthouse / boutique lodging", "model": "Rental", "modes": ["physical"],
            "skills": ["hospitality", "management", "digital"], "mandatory": [], "domains": ["business", "management"],
            "exp": 2.0, "hrs": 56, "pt": False, "comp": "HIGH", "dig": "HIGH", "cx": "HIGH", "gr": 0.65, "urb": 0.78,
            "price": 24.0, "cost": 6.0, "daily": 10, "osm": "guest_house", "moc": ["guesthouse", "hospitality", "ផ្ទះសំណាក់"],
            "alts": ["cafe", "laundry_service"],
            "locs": ["Tourist zone", "Provincial town center", "Coastal / heritage corridor"],
            "supp": ["Linen & hospitality amenity vendors", "OTA platforms (Booking/Agoda)"],
            "risks": ["Strong dry/wet tourist seasonality", "High lease commitment", "OTA commission dependency"],
        },
        "clinic": {
            "sub": "Licensed private medical clinic", "model": "Service", "modes": ["physical"],
            "skills": ["medicine", "management", "compliance"], "mandatory": ["medicine"], "domains": ["business", "management"],
            "exp": 4.0, "hrs": 54, "pt": False, "comp": "MEDIUM", "dig": "MEDIUM", "cx": "HIGH", "gr": 0.78, "urb": 0.75,
            "price": 25.0, "cost": 8.0, "daily": 18, "osm": "clinic", "moc": ["clinic", "medical", "healthcare", "គ្លីនិក"],
            "alts": ["pharmacy"],
            "locs": ["Urban residential hub", "Provincial center"],
            "supp": ["Licensed medical equipment & consumable importers"],
            "risks": ["Strict MoH medical licensing", "High equipment capital", "Clinical liability"],
        },
        "supermarket": {
            "sub": "Mid-size retail supermarket", "model": "Retail", "modes": ["physical"],
            "skills": ["management", "inventory", "sales"], "mandatory": [], "domains": ["management", "sales"],
            "exp": 3.0, "hrs": 65, "pt": False, "comp": "HIGH", "dig": "MEDIUM", "cx": "HIGH", "gr": 0.70, "urb": 0.85,
            "price": 12.0, "cost": 8.8, "daily": 95, "osm": "supermarket", "moc": ["supermarket", "retail", "ផ្សារទំនើប"],
            "alts": ["convenience", "organic_food_distribution"],
            "locs": ["Major urban arterial road", "Large borey community"],
            "supp": ["National FMCG importers", "Cold-chain food distributors"],
            "risks": ["High working capital & cold-chain utilities", "Competition from major chains"],
        },
        "hotel": {
            "sub": "Full-service hotel", "model": "Rental", "modes": ["physical"],
            "skills": ["hospitality", "management", "marketing"], "mandatory": [], "domains": ["management", "business"],
            "exp": 4.0, "hrs": 65, "pt": False, "comp": "HIGH", "dig": "HIGH", "cx": "HIGH", "gr": 0.68, "urb": 0.88,
            "price": 45.0, "cost": 12.0, "daily": 18, "osm": "hotel", "moc": ["hotel", "resort", "សណ្ឋាគារ"],
            "alts": ["guest_house", "restaurant"],
            "locs": ["Major tourist or business center"],
            "supp": ["Hospitality supply wholesalers", "OTA channels"],
            "risks": ["Very high fixed costs", "Severe tourism cycle swings"],
        },
    }

    for bid, sim in V6_SIM_CATALOG.items():
        m = v6_meta[bid]
        startup_base = round(float(sim["equipment_cost"]) + float(sim["initial_inventory"]) + float(sim["setup_cost"]), 2)
        opps.append(
            _make_opp(
                business_id=bid,
                taxonomy_id=bid,
                name_en=sim["business"],
                name_km=V6_KM_NAMES.get(bid, sim["business"]),
                category=m["model"],
                subcategory=m["sub"],
                description_en=f"{sim['business']} ({m['sub']}) evaluated with SmartRobor V2/V6 simulated USD cost structure.",
                description_km=f"{V6_KM_NAMES.get(bid, sim['business'])} ដោយប្រើរចនាសម្ព័ន្ធចំណាយសន្មតជាដុល្លារ (ត្រូវផ្ទៀងផ្ទាត់តម្លៃមូលដ្ឋានជាក់ស្តែង)។",
                business_model=m["model"],
                modes=m["modes"],
                target_customers=["Local walk-in customers", "Neighborhood households & commuters"],
                required_skills=m["skills"],
                mandatory_skills=m["mandatory"],
                skill_domains=m["domains"],
                recommended_experience_years=m["exp"],
                required_equipment=[f"Core {sim['business']} setup & equipment (simulated budget ${float(sim['equipment_cost']):,.0f})"],
                min_operating_requirements=[
                    f"Minimum workspace ~{sim['minimum_space']} sqm",
                    "Local commercial/tax registration check before launch",
                    "Dedicated daily bookkeeping separate from personal funds",
                ],
                startup_min=round(startup_base * 0.80, 2),
                startup_base=startup_base,
                startup_max=round(startup_base * 1.35, 2),
                wc_months=3,
                monthly_rent=float(sim["monthly_rent"]),
                monthly_salary=float(sim["monthly_salary"]),
                monthly_utilities=float(sim["monthly_utilities"]),
                monthly_other=float(sim["other_monthly_cost"]),
                unit_price=m["price"],
                unit_cost=m["cost"],
                daily_units_base=m["daily"],
                operating_days=26,
                space_sqm=float(sim["minimum_space"]),
                supplier_requirements=m["supp"],
                time_hours_week=m["hrs"],
                part_time_feasible=m["pt"],
                competition_sensitivity=m["comp"],
                seasonality_considerations="Cambodia wet season (May–Oct) vs dry/peak season (Nov–Apr) affects walk-in demand.",
                digital_readiness=m["dig"],
                complexity=m["cx"],
                growth_potential_index=m["gr"],
                urban_affinity=m["urb"],
                risk_factors=m["risks"],
                possible_alternatives=m["alts"],
                applicable_location_types=m["locs"],
                evidence_sources=[
                    "V2/V6 simulated USD financial template (SIMULATED — not field-verified prices)",
                    "OSM Cambodia 2025 mapped POIs (18,134 records)",
                    "MoC Cambodia Company Registry (30,874 companies, no GPS)",
                    "NIS Economic Census 2022 (25 jurisdictions)",
                ],
                evidence_quality="SIMULATED",
                osm_category_key=m["osm"],
                moc_search_terms=m["moc"],
                is_v6_simulated_template=True,
            )
        )

    # --- B. 17 Documented Phase-3 Cambodian Business Contexts (strictly labeled ILLUSTRATIVE_ASSUMPTION) ---
    phase3_specs = [
        dict(
            business_id="mobile_coffee_cart", taxonomy_id="cafe",
            name_en="Mobile Coffee Cart", name_km="រទេះលក់កាហ្វេចល័ត",
            category="Food and beverage", subcategory="Street / mobile coffee kiosk",
            description_en="Low-overhead mobile coffee cart targeting morning commuters, students, and office clusters without high shopfront rent.",
            description_km="រទេះលក់កាហ្វេចល័តចំណាយដើមទុនទាប ផ្តោតលើអ្នកធ្វើដំណើរពេលព្រឹក សិស្សនិស្សិត និងបុគ្គលិកការិយាល័យ ដោយកាត់បន្ថយថ្លៃជួលហាងខ្ពស់។",
            business_model="Food and beverage", modes=["mobile", "physical"],
            target_customers=["Morning commuters", "University students", "Office workers", "Industrial/market workers"],
            required_skills=["barista", "sales", "customer service"], mandatory_skills=[], skill_domains=["cooking", "sales"],
            recommended_experience_years=0.0,
            required_equipment=["Custom coffee cart/kiosk", "Manual/semi-auto espresso or phin brewing kit", "Ice cooler & umbrella"],
            min_operating_requirements=["Permitted sidewalk/private frontage spot", "Clean ice & water supply", "Morning peak hours (6:30am–11:30am)"],
            startup_min=550, startup_base=950, startup_max=1600, wc_months=2,
            monthly_rent=60, monthly_salary=0, monthly_utilities=35, monthly_other=40,
            unit_price=1.5, unit_cost=0.55, daily_units_base=40, operating_days=26, space_sqm=4,
            supplier_requirements=["Local roasted coffee bean wholesalers", "Condensed/fresh milk distributors", "Plastic cup & ice suppliers"],
            time_hours_week=30, part_time_feasible=True, competition_sensitivity="HIGH",
            seasonality_considerations="Rainy-season downpours reduce open-air street traffic; dry season boosts iced drink volume.",
            digital_readiness="MEDIUM", complexity="LOW", growth_potential_index=0.66, urban_affinity=0.70,
            risk_factors=["Weather exposure", "Spot permission / sidewalk relocation risk", "Low price ceiling per cup"],
            possible_alternatives=["cafe", "fast_food", "local_delivery_service"],
            applicable_location_types=["School/university gate", "Factory/office street", "District market corner"],
            osm_category_key="cafe", moc_search_terms=["coffee", "cafe", "កាហ្វេ"],
        ),
        dict(
            business_id="online_clothing_shop", taxonomy_id="clothes",
            name_en="Online Clothing Shop", name_km="ហាងលក់សម្លៀកបំពាក់អនឡាញ",
            category="Retail", subcategory="Social commerce apparel (Facebook/TikTok/Telegram)",
            description_en="Home-based or lean social-commerce apparel shop selling via Facebook Live, TikTok Shop, and Telegram without retail storefront rent.",
            description_km="អាជីវកម្មលក់សម្លៀកបំពាក់តាមអនឡាញ (Facebook, TikTok, Telegram) ចាប់ផ្តើមពីផ្ទះ ដោយមិនចាំបាច់ជួលហាងថ្លៃ។",
            business_model="Online business", modes=["online", "home_based"],
            target_customers=["Young Cambodian shoppers (18–35)", "Office workers", "Provincial online buyers via courier"],
            required_skills=["sales", "digital", "marketing", "fashion"], mandatory_skills=[], skill_domains=["sales", "digital", "marketing"],
            recommended_experience_years=0.0,
            required_equipment=["Smartphone with good camera & ring light", "Initial curated apparel stock", "Packaging & shipping labels"],
            min_operating_requirements=["Reliable internet & ABA/KHQR payment account", "Courier partnership (J&T/Vireak Buntham/local)", "Consistent livestream or product posting"],
            startup_min=300, startup_base=650, startup_max=1500, wc_months=2,
            monthly_rent=0, monthly_salary=0, monthly_utilities=25, monthly_other=95,
            unit_price=11.0, unit_cost=6.2, daily_units_base=7, operating_days=26, space_sqm=6,
            supplier_requirements=["Wholesale garment suppliers (Phnom Penh / border trade)", "Local delivery couriers"],
            time_hours_week=24, part_time_feasible=True, competition_sensitivity="HIGH",
            seasonality_considerations="Sales spike around Khmer New Year, Pchum Ben, Water Festival, and wedding season.",
            digital_readiness="HIGH", complexity="LOW", growth_potential_index=0.76, urban_affinity=0.65,
            risk_factors=["Ad cost inflation (Facebook/TikTok)", "Cash-on-delivery (COD) refusals & returns", "Fast-changing fashion sizes/trends"],
            possible_alternatives=["home_based_online_business", "clothes", "digital_marketing"],
            applicable_location_types=["Home-based anywhere with courier access", "Urban or provincial town"],
            osm_category_key="clothes", moc_search_terms=["clothing", "apparel", "fashion", "សម្លៀកបំពាក់"],
        ),
        dict(
            business_id="phone_repair_service", taxonomy_id="mobile_phone",
            name_en="Phone Repair Service", name_km="សេវាកម្មជួសជុលទូរស័ព្ទដៃ",
            category="Technology", subcategory="Smartphone hardware & software repair",
            description_en="Screen replacement, battery swap, charging port repair, and basic smartphone troubleshooting for high-penetration mobile users.",
            description_km="សេវាកម្មជួសជុលទូរស័ព្ទដៃ ដូរអេក្រង់ ដូរថ្ម និងដោះស្រាយបញ្ហាសូហ្វវែរ សម្រាប់អតិថិជនប្រើប្រាស់ស្មាតហ្វូនប្រចាំថ្ងៃ។",
            business_model="Repair services", modes=["physical", "home_based", "hybrid"],
            target_customers=["Students", "Local residents", "Ride-hailing & delivery drivers", "Small shop owners"],
            required_skills=["technical", "phone repair", "customer service"], mandatory_skills=["technical"], skill_domains=["technical", "sales"],
            recommended_experience_years=1.0,
            required_equipment=["Precision repair toolkit & heat gun/separator", "Power supply & multimeter", "Common screen/battery starter parts"],
            min_operating_requirements=["Verified smartphone repair skill", "ESD-safe workbench", "Reliable spare-parts distributor"],
            startup_min=650, startup_base=1200, startup_max=2500, wc_months=3,
            monthly_rent=120, monthly_salary=0, monthly_utilities=35, monthly_other=45,
            unit_price=18.0, unit_cost=7.5, daily_units_base=5, operating_days=26, space_sqm=12,
            supplier_requirements=["Phnom Penh mobile spare-parts wholesalers", "Screen/accessory distributors"],
            time_hours_week=42, part_time_feasible=True, competition_sensitivity="MEDIUM",
            seasonality_considerations="Relatively steady year-round; minor increases during rainy season (water damage).",
            digital_readiness="HIGH", complexity="MEDIUM", growth_potential_index=0.74, urban_affinity=0.68,
            risk_factors=["Warranty/damage liability on expensive phones", "Defective aftermarket spare parts", "Rapid device model turnover"],
            possible_alternatives=["computer_repair_service", "it_support_service", "printing_photocopy_shop"],
            applicable_location_types=["Near universities/high schools", "Provincial town market street", "Home workshop"],
            osm_category_key="mobile_phone", moc_search_terms=["phone", "mobile", "telecom", "ទូរស័ព្ទ"],
        ),
        dict(
            business_id="computer_repair_service", taxonomy_id="computer",
            name_en="Computer Repair Service", name_km="សេវាកម្មជួសជុលកុំព្យូទ័រ",
            category="Technology", subcategory="Laptop & desktop repair, upgrades & OS setup",
            description_en="Laptop/PC diagnostics, SSD/RAM upgrades, OS installation, virus removal, and preventive maintenance for students and SMEs.",
            description_km="សេវាកម្មជួសជុលកុំព្យូទ័រ ដំឡើងកម្មវិធី ប្តូរ SSD/RAM និងថែទាំប្រព័ន្ធសម្រាប់និស្សិត និងអាជីវកម្មខ្នាតតូច។",
            business_model="Repair services", modes=["physical", "home_based", "hybrid"],
            target_customers=["University students", "SME offices", "Freelancers & designers", "Local schools"],
            required_skills=["it", "computer repair", "technical"], mandatory_skills=["technical"], skill_domains=["technical", "digital"],
            recommended_experience_years=0.5,
            required_equipment=["Diagnostic laptop & repair toolset", "External backup drives & boot media", "Starter SSD/RAM/thermal consumables"],
            min_operating_requirements=["Practical PC/laptop troubleshooting skill", "Clean anti-static desk", "Clear customer data-backup consent policy"],
            startup_min=500, startup_base=1100, startup_max=2600, wc_months=3,
            monthly_rent=120, monthly_salary=0, monthly_utilities=35, monthly_other=40,
            unit_price=22.0, unit_cost=7.0, daily_units_base=4, operating_days=26, space_sqm=12,
            supplier_requirements=["Phnom Penh computer hardware distributors", "Licensed software resellers"],
            time_hours_week=36, part_time_feasible=True, competition_sensitivity="MEDIUM",
            seasonality_considerations="Higher demand at start of university semesters and exam periods.",
            digital_readiness="HIGH", complexity="MEDIUM", growth_potential_index=0.78, urban_affinity=0.78,
            risk_factors=["Customer data-loss liability", "Warranty disputes on refurbished parts", "Price competition from retail computer shops"],
            possible_alternatives=["it_support_service", "phone_repair_service", "graphic_design_service"],
            applicable_location_types=["Near universities", "Urban commercial neighborhood", "Home-based on-call service"],
            osm_category_key="computer", moc_search_terms=["computer", "it", "technology", "កុំព្យូទ័រ", "បច្ចេកវិទ្យា"],
        ),
        dict(
            business_id="it_support_service", taxonomy_id="office_it",
            name_en="IT Support & SME Tech Service", name_km="សេវាកម្មគាំទ្រព័ត៌មានវិទ្យា (IT Support)",
            category="Technology", subcategory="Managed IT, Wi-Fi/CCTV/POS setup & small office support",
            description_en="On-call and monthly retainer IT support for Cambodian SMEs, cafes, clinics, and offices covering networking, POS, email, and backups.",
            description_km="សេវាកម្មគាំទ្រប្រព័ន្ធ IT បណ្តាញ Wi-Fi កាមេរ៉ា និងប្រព័ន្ធ POS សម្រាប់ក្រុមហ៊ុន ហាងកាហ្វេ និងអាជីវកម្មខ្នាតតូច។",
            business_model="Service", modes=["online", "home_based", "mobile", "hybrid"],
            target_customers=["SMEs & startups", "Cafes & retail shops needing POS/Wi-Fi", "Clinics & private schools", "NGOs"],
            required_skills=["it", "technical", "customer service"], mandatory_skills=["technical"], skill_domains=["technical", "digital", "sales"],
            recommended_experience_years=1.0,
            required_equipment=["Work laptop & network tester/crimper", "Basic router/cable spare kit", "Transport (motorbike) for client visits"],
            min_operating_requirements=["Strong IT & networking skills", "Written service SLA / scope agreement", "Zero storefront rent needed initially"],
            startup_min=350, startup_base=850, startup_max=2200, wc_months=3,
            monthly_rent=0, monthly_salary=0, monthly_utilities=30, monthly_other=55,
            unit_price=45.0, unit_cost=8.0, daily_units_base=2, operating_days=24, space_sqm=5,
            supplier_requirements=["Networking & CCTV wholesalers", "Cloud/domain resellers"],
            time_hours_week=32, part_time_feasible=True, competition_sensitivity="MEDIUM",
            seasonality_considerations="Low weather seasonality; B2B procurement slows slightly during Khmer New Year.",
            digital_readiness="HIGH", complexity="MEDIUM", growth_potential_index=0.85, urban_affinity=0.85,
            risk_factors=["Slow B2B invoice collection", "Client concentration risk", "Scope creep without clear contracts"],
            possible_alternatives=["computer_repair_service", "digital_marketing", "graphic_design_service"],
            applicable_location_types=["Phnom Penh / major provincial business centers", "Home office + on-site visits"],
            osm_category_key="computer", moc_search_terms=["technology", "it", "software", "computer", "បច្ចេកវិទ្យា"],
        ),
        dict(
            business_id="graphic_design_service", taxonomy_id="office_advertising_agency",
            name_en="Graphic Design Service", name_km="សេវាកម្មរចនាក្រាហ្វិក (Graphic Design)",
            category="Technology", subcategory="Branding, social media posters, menus & packaging design",
            description_en="Low-capital creative studio providing Facebook/TikTok artwork, logos, cafe menus, and print-ready posters for local businesses.",
            description_km="សេវាកម្មរចនាក្រាហ្វិក រចនាឡូហ្គោ ផ្ទាំងផ្សព្វផ្សាយបណ្តាញសង្គម ម៉ឺនុយ និងស្លាកយីហោសម្រាប់អាជីវកម្មក្នុងស្រុក ដោយប្រើដើមទុនតិច។",
            business_model="Service", modes=["online", "home_based"],
            target_customers=["Cafes & restaurants", "Online shops", "Local SMEs", "Event organizers"],
            required_skills=["graphic design", "digital", "marketing"], mandatory_skills=["digital"], skill_domains=["digital", "marketing"],
            recommended_experience_years=0.5,
            required_equipment=["Design-capable laptop/PC", "Licensed design software (Adobe/Affinity/Canva)", "Portfolio website/Telegram channel"],
            min_operating_requirements=["Demonstrable Khmer & English typography portfolio", "Clear revision limits per package", "Deposit policy before final files"],
            startup_min=250, startup_base=700, startup_max=1800, wc_months=2,
            monthly_rent=0, monthly_salary=0, monthly_utilities=25, monthly_other=45,
            unit_price=25.0, unit_cost=3.0, daily_units_base=2, operating_days=24, space_sqm=4,
            supplier_requirements=["Software subscription providers", "Partner printing shops for print fulfillment"],
            time_hours_week=25, part_time_feasible=True, competition_sensitivity="HIGH",
            seasonality_considerations="Higher demand before holiday promotions and major sales campaigns.",
            digital_readiness="HIGH", complexity="LOW", growth_potential_index=0.80, urban_affinity=0.75,
            risk_factors=["Intense freelance price competition", "Excessive client revisions", "Irregular project pipeline"],
            possible_alternatives=["digital_marketing", "printing_photocopy_shop", "it_support_service"],
            applicable_location_types=["Home-based anywhere with stable internet", "Urban creative hub"],
            osm_category_key="office_advertising_agency", moc_search_terms=["design", "media", "advertising", "រចនា"],
        ),
        dict(
            business_id="digital_marketing", taxonomy_id="office_advertising_agency",
            name_en="Digital Marketing Service", name_km="សេវាកម្មទីផ្សារឌីជីថល (Digital Marketing)",
            category="Technology", subcategory="Social media management, paid ads & content strategy",
            description_en="Boutique social media management, Facebook/TikTok ad optimization, and short-form video content retainers for Cambodian SMEs.",
            description_km="សេវាកម្មគ្រប់គ្រងផេក ផ្សព្វផ្សាយពាណិជ្ជកម្មតាម Facebook/TikTok និងផលិតខ្លឹមសារសម្រាប់អាជីវកម្មខ្នាតតូច និងមធ្យម។",
            business_model="Subscription", modes=["online", "home_based"],
            target_customers=["Local retail brands", "Clinics & beauty salons", "Real estate agents", "Food & beverage outlets"],
            required_skills=["digital", "marketing", "sales"], mandatory_skills=["marketing"], skill_domains=["marketing", "digital", "sales"],
            recommended_experience_years=0.5,
            required_equipment=["Laptop & smartphone with microphone/tripod", "Analytics & scheduling tools", "Client reporting templates"],
            min_operating_requirements=["Proven campaign/content skills", "Separate client ad-spend billing (never mix client ad budgets with agency revenue)", "Monthly KPI reporting"],
            startup_min=200, startup_base=500, startup_max=1500, wc_months=2,
            monthly_rent=0, monthly_salary=0, monthly_utilities=25, monthly_other=50,
            unit_price=180.0, unit_cost=30.0, daily_units_base=1, operating_days=6, space_sqm=4,
            supplier_requirements=["Ad platforms (Meta/TikTok/Google)", "Freelance videographers/designers"],
            time_hours_week=25, part_time_feasible=True, competition_sensitivity="HIGH",
            seasonality_considerations="Budget peaks around Q4, Khmer New Year, and retail promotion cycles.",
            digital_readiness="HIGH", complexity="MEDIUM", growth_potential_index=0.84, urban_affinity=0.82,
            risk_factors=["Client churn if sales expectations are unrealistic", "Platform algorithm/policy changes", "Small client base concentration"],
            possible_alternatives=["graphic_design_service", "online_clothing_shop", "it_support_service"],
            applicable_location_types=["Home-based anywhere with internet", "Phnom Penh / Siem Reap / Battambang SME hubs"],
            osm_category_key="office_advertising_agency", moc_search_terms=["marketing", "advertising", "digital", "ទីផ្សារ"],
        ),
        dict(
            business_id="printing_photocopy_shop", taxonomy_id="copyshop",
            name_en="Printing & Photocopy Shop", name_km="ហាងបោះពុម្ព និងថតចម្លងឯកសារ",
            category="Service", subcategory="Document printing, photocopying, binding & ID photos",
            description_en="Neighborhood document printing, thesis binding, photocopying, laminating, and simple graphic formatting near schools or offices.",
            description_km="សេវាកម្មព្រីនឯកសារ ថតចម្លង ចងសៀវភៅ អ៊ុតប្លាស្ទិក និងថតរូបកាត នៅក្បែរសាលារៀន សាកលវិទ្យាល័យ ឬការិយាល័យ។",
            business_model="Service", modes=["physical"],
            target_customers=["University & high-school students", "Government/office visitors", "Small businesses"],
            required_skills=["technical", "customer service", "digital"], mandatory_skills=[], skill_domains=["technical", "digital", "sales"],
            recommended_experience_years=0.0,
            required_equipment=["Multifunction copier/laser printer", "Color inkjet printer & laminator", "Desktop PC & paper cutter"],
            min_operating_requirements=["Location near school, university, or administrative office", "Reliable printer technician contact", "Consistent paper/toner supply"],
            startup_min=1400, startup_base=2400, startup_max=4500, wc_months=3,
            monthly_rent=160, monthly_salary=100, monthly_utilities=65, monthly_other=40,
            unit_price=1.8, unit_cost=0.65, daily_units_base=32, operating_days=26, space_sqm=16,
            supplier_requirements=["A4/photo paper wholesalers", "Toner & ink refill distributors", "Copier maintenance technicians"],
            time_hours_week=48, part_time_feasible=False, competition_sensitivity="HIGH",
            seasonality_considerations="Strong peaks during university thesis/exam months; quiet during school holidays.",
            digital_readiness="MEDIUM", complexity="LOW", growth_potential_index=0.60, urban_affinity=0.72,
            risk_factors=["Copier repair downtime", "School holiday revenue dips", "Low per-page margins"],
            possible_alternatives=["graphic_design_service", "computer_repair_service", "convenience"],
            applicable_location_types=["Directly near universities/schools", "Near district/ministry offices"],
            osm_category_key="copyshop", moc_search_terms=["printing", "print", "stationery", "បោះពុម្ព"],
        ),
        dict(
            business_id="laundry_service", taxonomy_id="laundry",
            name_en="Laundry Service", name_km="សេវាកម្មបោកអ៊ុតសម្លៀកបំពាក់",
            category="Service", subcategory="Wash-dry-fold & ironing neighborhood laundry",
            description_en="Neighborhood wash-dry-fold and ironing service serving apartment residents, students, and guesthouses.",
            description_km="សេវាកម្មបោកអ៊ុត និងសម្ងួតសម្លៀកបំពាក់ប្រចាំថ្ងៃ សម្រាប់និស្សិត អ្នកជួលបន្ទប់ និងផ្ទះសំណាក់។",
            business_model="Service", modes=["physical", "home_based"],
            target_customers=["Students & dormitory renters", "Young professionals in apartments", "Small guesthouses"],
            required_skills=["customer service", "operations"], mandatory_skills=[], skill_domains=["business", "sales"],
            recommended_experience_years=0.0,
            required_equipment=["2–3 commercial/heavy-duty washers & 1–2 dryers", "Steam iron & weighing scale", "Shelving & water drainage setup"],
            min_operating_requirements=["Reliable water pressure & electrical capacity", "Covered drying/ventilation space", "Clear garment tagging to prevent mix-ups"],
            startup_min=1100, startup_base=2100, startup_max=4200, wc_months=3,
            monthly_rent=150, monthly_salary=100, monthly_utilities=95, monthly_other=35,
            unit_price=3.0, unit_cost=0.85, daily_units_base=18, operating_days=26, space_sqm=18,
            supplier_requirements=["Bulk detergent & fabric softener distributors", "Appliance maintenance technicians"],
            time_hours_week=48, part_time_feasible=False, competition_sensitivity="MEDIUM",
            seasonality_considerations="Demand increases during rainy season when households struggle to air-dry clothes.",
            digital_readiness="MEDIUM", complexity="LOW", growth_potential_index=0.64, urban_affinity=0.76,
            risk_factors=["High electricity/water utility bills", "Machine breakdowns", "Garment damage/loss disputes"],
            possible_alternatives=["convenience", "local_delivery_service", "beauty_salon"],
            applicable_location_types=["Near rental rooms/apartments", "University dorm neighborhoods", "Tourist town side-streets"],
            osm_category_key="laundry", moc_search_terms=["laundry", "cleaning", "បោកអ៊ុត"],
        ),
        dict(
            business_id="motorcycle_maintenance", taxonomy_id="motorcycle_repair",
            name_en="Motorcycle Maintenance & Repair", name_km="ជាងជួសជុល និងថែទាំម៉ូតូ",
            category="Automotive", subcategory="Motorbike servicing, oil change, tires & spare parts",
            description_en="Everyday motorcycle maintenance (oil change, brakes, tires, tune-ups) serving Cambodia's primary daily transport fleet.",
            description_km="សេវាកម្មជួសជុល និងថែទាំម៉ូតូ ប្តូរប្រេងម៉ាស៊ីន ប៉ះកង់ និងលក់គ្រឿងបន្លាស់ ដែលជាមធ្យោបាយធ្វើដំណើរសំខាន់នៅកម្ពុជា។",
            business_model="Repair services", modes=["physical"],
            target_customers=["Daily motorbike commuters", "Delivery/PassApp riders", "Rural and urban households"],
            required_skills=["mechanic", "technical", "customer service"], mandatory_skills=["technical"], skill_domains=["technical", "sales"],
            recommended_experience_years=1.0,
            required_equipment=["Air compressor & tire tools", "Wrench/socket/electrical diagnostic kit", "Starter stock of engine oil, tubes & brake pads"],
            min_operating_requirements=["Proven motorbike mechanical skill", "Roadside accessible bay with shade", "Safe used-oil disposal"],
            startup_min=950, startup_base=1800, startup_max=3800, wc_months=3,
            monthly_rent=130, monthly_salary=100, monthly_utilities=45, monthly_other=35,
            unit_price=9.0, unit_cost=3.8, daily_units_base=11, operating_days=26, space_sqm=20,
            supplier_requirements=["Motorbike spare-parts wholesalers", "Engine oil & tire distributors"],
            time_hours_week=52, part_time_feasible=False, competition_sensitivity="MEDIUM",
            seasonality_considerations="Steady year-round; rainy season increases brake, tire, and electrical repairs.",
            digital_readiness="LOW", complexity="MEDIUM", growth_potential_index=0.68, urban_affinity=0.50,
            risk_factors=["Dependence on owner's physical labor", "Counterfeit spare parts", "Roadside lease insecurity"],
            possible_alternatives=["car_repair", "phone_repair_service", "local_delivery_service"],
            applicable_location_types=["District road frontage", "Residential commuter street", "Rural/provincial town"],
            osm_category_key="motorcycle_repair", moc_search_terms=["motorcycle", "motorbike", "repair", "ម៉ូតូ"],
        ),
        dict(
            business_id="beauty_salon", taxonomy_id="beauty",
            name_en="Beauty Salon & Grooming", name_km="ហាងសាឡន និងថែរក្សាសម្រស់",
            category="Service", subcategory="Haircut, styling, nails & basic grooming",
            description_en="Neighborhood hair, nail, and personal grooming salon relying on repeat local clients and practitioner skill.",
            description_km="សេវាកម្មសាឡន កាត់សក់ ធ្វើក្រចក និងថែរក្សាសម្រស់ ដែលពឹងផ្អែកលើជំនាញជាង និងអតិថិជនប្រចាំមូលដ្ឋាន។",
            business_model="Service", modes=["physical", "home_based"],
            target_customers=["Neighborhood women & men", "Students & office staff", "Wedding/event guests"],
            required_skills=["beauty", "customer service", "sales"], mandatory_skills=["business"], skill_domains=["business", "sales", "marketing"],
            recommended_experience_years=1.0,
            required_equipment=["Styling chairs, mirrors & wash basin", "Hair/nail tools & sterilizer", "Initial cosmetics & haircare stock"],
            min_operating_requirements=["Trained styling/nail practitioner", "Strict tool hygiene & sterilization", "Clean welcoming interior"],
            startup_min=900, startup_base=1800, startup_max=3500, wc_months=3,
            monthly_rent=160, monthly_salary=120, monthly_utilities=55, monthly_other=40,
            unit_price=8.0, unit_cost=2.2, daily_units_base=9, operating_days=26, space_sqm=18,
            supplier_requirements=["Cosmetics & salon supply wholesalers", "Beauty product distributors"],
            time_hours_week=48, part_time_feasible=False, competition_sensitivity="HIGH",
            seasonality_considerations="Strong peaks during wedding season (Nov–May) and major Khmer holidays.",
            digital_readiness="HIGH", complexity="MEDIUM", growth_potential_index=0.69, urban_affinity=0.72,
            risk_factors=["Stylist retention risk", "High local salon competition", "Cosmetic product allergy/quality risk"],
            possible_alternatives=["laundry_service", "online_clothing_shop", "home_based_online_business"],
            applicable_location_types=["Residential neighborhood street", "Market area", "Urban/provincial town"],
            osm_category_key="beauty", moc_search_terms=["beauty", "salon", "cosmetics", "សម្រស់", "សាឡន"],
        ),
        dict(
            business_id="agri_product_trading", taxonomy_id="011",
            name_en="Agricultural Product Trading", name_km="ពាណិជ្ជកម្មទិញលក់កសិផល",
            category="Agriculture", subcategory="Local crop aggregation & wholesale trading",
            description_en="Collecting and trading regional Cambodian agricultural products (rice, cashew, pepper, fruit, vegetables) between farms and town/city buyers.",
            description_km="ការប្រមូលទិញ និងចែកចាយកសិផលក្នុងស្រុក (អង្ករ ស្វាយចន្ទី ម្រេច ផ្លែឈើ បន្លែ) ភ្ជាប់ពីកសិករទៅកាន់ទីផ្សារទីក្រុង ឬឈ្មួញដុំ។",
            business_model="Wholesale", modes=["physical", "mobile", "hybrid"],
            target_customers=["Provincial wet-market wholesalers", "Urban grocery/organic shops", "Processors & restaurants"],
            required_skills=["agricultural", "sales", "negotiation"], mandatory_skills=[], skill_domains=["agricultural", "sales", "management"],
            recommended_experience_years=1.0,
            required_equipment=["Weighing scale & sorting crates", "Dry/cool temporary storage space", "Transport arrangement (pickup/motorbike trailer)"],
            min_operating_requirements=["Trusted farmer supplier network", "Confirmed wholesale buyer relationships", "Cash working capital for harvest purchases"],
            startup_min=900, startup_base=1900, startup_max=4500, wc_months=3,
            monthly_rent=70, monthly_salary=100, monthly_utilities=30, monthly_other=90,
            unit_price=35.0, unit_cost=26.0, daily_units_base=6, operating_days=24, space_sqm=25,
            supplier_requirements=["Local smallholder farmers & agricultural cooperatives"],
            time_hours_week=45, part_time_feasible=False, competition_sensitivity="MEDIUM",
            seasonality_considerations="Highly seasonal around provincial harvest calendars and weather conditions.",
            digital_readiness="MEDIUM", complexity="MEDIUM", growth_potential_index=0.77, urban_affinity=0.25,
            risk_factors=["Farmgate and wholesale price swings", "Post-harvest spoilage", "Transport fuel & road weather delays"],
            possible_alternatives=["vegetable_production", "organic_food_distribution", "convenience"],
            applicable_location_types=["Agricultural provinces (Battambang, Kampot, Takeo, Kampong Cham, etc.)", "District market hubs"],
            osm_category_key="convenience", moc_search_terms=["agriculture", "agri", "rice", "trading", "កសិកម្ម", "កសិផល"],
        ),
        dict(
            business_id="vegetable_production", taxonomy_id="011",
            name_en="Vegetable Production (Small Farm / Net-House)", name_km="ការដាំដុះបន្លែសុវត្ថិភាពខ្នាតតូច",
            category="Agriculture", subcategory="Short-cycle safe vegetable cultivation",
            description_en="Small-scale safe vegetable farming (leafy greens, herbs, cucumbers) using drip irrigation or basic net-house protection for local markets.",
            description_km="ការដាំដុះបន្លែសុវត្ថិភាពរយៈពេលខ្លី (បន្លែស្លឹក ជី ត្រសក់) ដោយប្រើប្រព័ន្ធស្រោចស្រព និងសំណាញ់ការពារ សម្រាប់ផ្គត់ផ្គង់ទីផ្សារក្នុងស្រុក។",
            business_model="Agriculture", modes=["physical", "home_based"],
            target_customers=["Local wet markets", "Organic food distributors", "Neighborhood households & eateries"],
            required_skills=["agricultural", "farming"], mandatory_skills=["agricultural"], skill_domains=["agricultural", "business"],
            recommended_experience_years=0.5,
            required_equipment=["Access to arable land/yard", "Shade net, drip irrigation & water pump", "Seeds, compost & basic farm tools"],
            min_operating_requirements=["Reliable clean water source", "Usable farmland or peri-urban plot", "Short-cycle crop rotation plan"],
            startup_min=350, startup_base=850, startup_max=2000, wc_months=3,
            monthly_rent=40, monthly_salary=0, monthly_utilities=30, monthly_other=50,
            unit_price=1.4, unit_cost=0.55, daily_units_base=22, operating_days=24, space_sqm=150,
            supplier_requirements=["Agricultural input shops (seeds, organic fertilizer, netting)"],
            time_hours_week=36, part_time_feasible=True, competition_sensitivity="MEDIUM",
            seasonality_considerations="Flooding/heavy rain in wet season and heat/water scarcity in dry season significantly affect yield.",
            digital_readiness="LOW", complexity="MEDIUM", growth_potential_index=0.72, urban_affinity=0.20,
            risk_factors=["Pest & weather crop loss", "Water supply disruption", "Market glut lowering harvest prices"],
            possible_alternatives=["agri_product_trading", "organic_food_distribution"],
            applicable_location_types=["Rural & peri-urban land across all provinces", "Kandal / Takeo / Battambang / Kampot agricultural belts"],
            osm_category_key="convenience", moc_search_terms=["agriculture", "farm", "vegetable", "កសិកម្ម", "បន្លែ"],
        ),
        dict(
            business_id="organic_food_distribution", taxonomy_id="convenience",
            name_en="Organic & Safe Food Distribution", name_km="ការចែកចាយអាហារសរីរាង្គ និងបន្លែសុវត្ថិភាព",
            category="Agriculture", subcategory="Pre-order / subscription safe produce delivery",
            description_en="Curated weekly safe-produce boxes and traceable farm products delivered to urban families via Telegram/Facebook pre-orders.",
            description_km="ការរៀបចំ និងចែកចាយឈុតបន្លែសុវត្ថិភាព ឬផលិតផលកសិកម្មសរីរាង្គតាមការកុម្ម៉ង់ប្រចាំសប្តាហ៍ ជូនគ្រួសារនៅទីក្រុង។",
            business_model="Subscription", modes=["online", "home_based", "hybrid"],
            target_customers=["Health-conscious urban families", "Expat & office households", "Boutique cafes"],
            required_skills=["sales", "digital", "agricultural"], mandatory_skills=[], skill_domains=["sales", "digital", "agricultural"],
            recommended_experience_years=0.5,
            required_equipment=["Insulated cooler boxes & weighing scale", "Refrigerator/chiller for short-term holding", "Telegram/Facebook order system"],
            min_operating_requirements=["Verified safe-produce farm suppliers", "Strict pre-order cut-off to minimize spoilage", "Fast same-day urban delivery"],
            startup_min=600, startup_base=1300, startup_max=3200, wc_months=3,
            monthly_rent=80, monthly_salary=100, monthly_utilities=45, monthly_other=65,
            unit_price=14.0, unit_cost=8.8, daily_units_base=8, operating_days=24, space_sqm=12,
            supplier_requirements=["Verified Cambodian safe-vegetable cooperatives", "Provincial specialty producers"],
            time_hours_week=34, part_time_feasible=True, competition_sensitivity="MEDIUM",
            seasonality_considerations="Seasonal produce availability changes menu composition across wet and dry months.",
            digital_readiness="HIGH", complexity="MEDIUM", growth_potential_index=0.79, urban_affinity=0.80,
            risk_factors=["High perishability & cold-chain waste", "Supplier quality inconsistency", "Customer trust verification"],
            possible_alternatives=["agri_product_trading", "vegetable_production", "home_based_online_business"],
            applicable_location_types=["Phnom Penh / Siem Reap / Battambang urban residential zones", "Home-based cold-pack hub"],
            osm_category_key="convenience", moc_search_terms=["organic", "food", "agriculture", "សរីរាង្គ"],
        ),
        dict(
            business_id="local_delivery_service", taxonomy_id="492",
            name_en="Local Delivery & Errand Service", name_km="សេវាកម្មដឹកជញ្ជូនទំនិញក្នុងតំបន់",
            category="Service", subcategory="Same-day parcel & online-shop delivery",
            description_en="Lean same-day motorbike parcel delivery serving local online shops, pharmacies, and provincial town merchants.",
            description_km="សេវាកម្មដឹកជញ្ជូនទំនិញក្នុងថ្ងៃតែមួយតាមម៉ូតូ សម្រាប់ហាងលក់អនឡាញ ហាងទំនិញ និងអតិថិជននៅក្នុងក្រុង ឬទីរួមខេត្ត។",
            business_model="Service", modes=["mobile"],
            target_customers=["Online clothing & cosmetic sellers", "Local eateries & bakeries", "Busy households"],
            required_skills=["sales", "customer service"], mandatory_skills=[], skill_domains=["business", "sales"],
            recommended_experience_years=0.0,
            required_equipment=["Reliable motorbike & insulated delivery box", "Smartphone with GPS & KHQR", "Simple parcel tracking sheet"],
            min_operating_requirements=["Valid driver license & safe motorbike", "Clear COD cash-reconciliation process", "Knowledge of local streets"],
            startup_min=250, startup_base=550, startup_max=1400, wc_months=2,
            monthly_rent=0, monthly_salary=0, monthly_utilities=15, monthly_other=75,
            unit_price=1.5, unit_cost=0.45, daily_units_base=24, operating_days=26, space_sqm=2,
            supplier_requirements=["Fuel & motorbike maintenance shops", "Online-seller merchant partners"],
            time_hours_week=40, part_time_feasible=True, competition_sensitivity="HIGH",
            seasonality_considerations="Rainy season slows delivery speed and increases rider fatigue, though online orders stay active.",
            digital_readiness="HIGH", complexity="LOW", growth_potential_index=0.67, urban_affinity=0.65,
            risk_factors=["Road safety & accident risk", "Fuel price increases", "Competition from large delivery apps"],
            possible_alternatives=["mobile_coffee_cart", "online_clothing_shop", "motorcycle_maintenance"],
            applicable_location_types=["Provincial towns (underserved by big apps)", "Urban districts"],
            osm_category_key="convenience", moc_search_terms=["delivery", "logistics", "express", "ដឹកជញ្ជូន"],
        ),
        dict(
            business_id="home_based_online_business", taxonomy_id="clothes",
            name_en="Home-Based Micro Online Business", name_km="អាជីវកម្មអនឡាញខ្នាតតូចនៅផ្ទះ",
            category="Retail", subcategory="Low-capital pre-order / home-made / niche online store",
            description_en="Ultra-lean home-based online venture (curated accessories, snacks, study supplies, or pre-order goods) designed for very small starting budgets or part-time students.",
            description_km="អាជីវកម្មអនឡាញខ្នាតតូចចាប់ផ្តើមពីផ្ទះ (គ្រឿងបន្សំ អាហារសម្រន់ ឬទំនិញកុម្ម៉ង់ទុកមុន) សមស្របសម្រាប់ដើមទុនតិច ឬនិស្សិតធ្វើក្រៅម៉ោង។",
            business_model="Online business", modes=["online", "home_based"],
            target_customers=["Social media shoppers", "Students & young adults", "Local community buyers"],
            required_skills=["sales", "digital"], mandatory_skills=[], skill_domains=["sales", "digital", "marketing"],
            recommended_experience_years=0.0,
            required_equipment=["Existing smartphone & internet", "Small starter batch or pre-order supplier agreement", "Basic packaging supplies"],
            min_operating_requirements=["Consistent social media presence", "Accurate delivery fee calculation", "Strict separation of stock cash vs personal spending"],
            startup_min=80, startup_base=220, startup_max=900, wc_months=2,
            monthly_rent=0, monthly_salary=0, monthly_utilities=15, monthly_other=35,
            unit_price=6.5, unit_cost=3.6, daily_units_base=5, operating_days=24, space_sqm=3,
            supplier_requirements=["Local wholesalers or pre-order suppliers", "Provincial/urban courier services"],
            time_hours_week=15, part_time_feasible=True, competition_sensitivity="HIGH",
            seasonality_considerations="Modest spikes around festivals and payday cycles.",
            digital_readiness="HIGH", complexity="LOW", growth_potential_index=0.70, urban_affinity=0.55,
            risk_factors=["Low barrier to entry (easy to copy)", "Paid ad spend eating thin margins", "Inconsistent daily order volume"],
            possible_alternatives=["online_clothing_shop", "digital_marketing", "graphic_design_service"],
            applicable_location_types=["Home-based in any of Cambodia's 25 provinces with courier service"],
            osm_category_key="clothes", moc_search_terms=["online", "ecommerce", "retail", "អនឡាញ"],
        ),
        dict(
            business_id="khmer_food_stall", taxonomy_id="fast_food",
            name_en="Small Khmer Food Stall", name_km="តូបលក់អាហារខ្មែរខ្នាតតូច",
            category="Food and beverage", subcategory="Neighborhood breakfast / noodle / rice stall",
            description_en="Compact neighborhood Khmer breakfast or lunch stall (bai sach chrouk, kuy teav, nom banh chok) with lower rent and equipment cost than a full shop.",
            description_km="តូបលក់អាហារខ្មែរខ្នាតតូច (បាយសាច់ជ្រូក គុយទាវ ឬនំបញ្ចុក) ចំណាយទុនចាប់ផ្តើមតិចជាងហាងពេញលេញ ផ្តោតលើអតិថិជនប្រចាំថ្ងៃ។",
            business_model="Food and beverage", modes=["physical", "mobile", "home_based"],
            target_customers=["Neighborhood families", "Morning workers & students", "Market shoppers"],
            required_skills=["cooking", "food hygiene", "sales"], mandatory_skills=["cooking"], skill_domains=["cooking", "sales"],
            recommended_experience_years=0.5,
            required_equipment=["Cooking stove, pots & display glass cabinet", "Folding tables/chairs & utensils", "Daily fresh ingredients"],
            min_operating_requirements=["Consistent cooking skill & hygiene", "Early morning prep schedule", "Visible local street or home frontage"],
            startup_min=450, startup_base=900, startup_max=1900, wc_months=2,
            monthly_rent=70, monthly_salary=0, monthly_utilities=45, monthly_other=40,
            unit_price=2.0, unit_cost=0.95, daily_units_base=38, operating_days=26, space_sqm=10,
            supplier_requirements=["Daily wet market meat & vegetable vendors", "Rice & noodle wholesalers"],
            time_hours_week=42, part_time_feasible=True, competition_sensitivity="HIGH",
            seasonality_considerations="Rain reduces outdoor seating walk-ins; takeaway packaging helps stabilize sales.",
            digital_readiness="MEDIUM", complexity="LOW", growth_potential_index=0.65, urban_affinity=0.55,
            risk_factors=["Daily unsold perishable food waste", "Early-morning physical fatigue", "Ingredient price fluctuations"],
            possible_alternatives=["fast_food", "mobile_coffee_cart", "organic_food_distribution"],
            applicable_location_types=["Home frontage", "Near markets, schools, or factories in any province"],
            osm_category_key="fast_food", moc_search_terms=["food", "khmer food", "noodle", "ម្ហូប", "អាហារ"],
        ),
    ]

    for spec in phase3_specs:
        opps.append(
            _make_opp(
                evidence_sources=[
                    "Documented Cambodian SME assumption profile (ILLUSTRATIVE_ASSUMPTION — NOT verified market prices)",
                    "OSM Cambodia 2025 mapped POIs (18,134 records)",
                    "MoC Cambodia Company Registry (30,874 companies, no GPS)",
                    "NIS Economic Census 2022 (25 jurisdictions)",
                ],
                evidence_quality="ILLUSTRATIVE_ASSUMPTION",
                is_v6_simulated_template=False,
                **spec,
            )
        )

    # --- C. 23 V7.5.1 Low-Capital & Micro-Service Cambodian Contexts (strictly labeled ILLUSTRATIVE_ASSUMPTION) ---
    for spec in PHASE2_LOW_CAPITAL_SPECS:
        opps.append(
            _make_opp(
                evidence_sources=[
                    "Documented Cambodian low-capital SME assumption profile V7.5.1 (ILLUSTRATIVE_ASSUMPTION — NOT verified market prices)",
                    "OSM Cambodia 2025 mapped POIs (18,134 records)",
                    "MoC Cambodia Company Registry (30,874 companies, no GPS)",
                    "NIS Economic Census 2022 (25 jurisdictions)",
                ],
                evidence_quality="ILLUSTRATIVE_ASSUMPTION",
                is_v6_simulated_template=False,
                **spec,
            )
        )

    return opps


def get_opportunity_by_id(business_id: str) -> dict[str, Any] | None:
    key = normalize(business_id)
    for opp in build_v75_opportunities():
        if normalize(opp["business_id"]) == key or normalize(opp["name_en"]) == key:
            return opp
    return None


def catalog_v75_summary() -> dict[str, Any]:
    opps = build_v75_opportunities()
    v73_sum = catalog_coverage_summary()
    sim_n = sum(1 for o in opps if o["evidence_quality"] == "SIMULATED")
    ill_n = sum(1 for o in opps if o["evidence_quality"] == "ILLUSTRATIVE_ASSUMPTION")
    by_tier: dict[str, int] = {}
    for o in opps:
        t = o["investment_tier_with_owned_equipment"]
        by_tier[t] = by_tier.get(t, 0) + 1
    return {
        "taxonomy_categories_preserved": v73_sum["total_categories"],
        "documented_opportunity_profiles": len(opps),
        "simulated_v6_templates": sim_n,
        "documented_illustrative_profiles": ill_n,
        "verified_field_cost_templates": 0,
        "counts_by_investment_tier": by_tier,
        "transparency_note": (
            f"SmartRobor preserves the exact 115-category taxonomy without inflating category count. "
            f"{len(opps)} documented Cambodian business opportunity profiles ({sim_n} V6 simulated templates + "
            f"{ill_n} documented illustrative profiles across all 8 investment tiers) are supported; "
            f"zero templates claim field-verified market prices."
        ),
    }
