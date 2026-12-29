"""Phase 6: 115-Category Business Knowledge Catalog & 10 Reusable Business-Model Financial Structures.

Rules:
- Audits all 115 existing taxonomy categories from V6.5/V6.6 without inventing startup costs.
- Strictly separates epistemic tags: OBSERVED, VERIFIED, DERIVED, SIMULATED, USER_PROVIDED, UNKNOWN.
- Provides 10 reusable business-model financial calculation structures for user-entered assumptions.
"""

from __future__ import annotations

from decimal import Decimal as D, ROUND_HALF_UP
from functools import lru_cache
from typing import Any

from src.v6.engine import catalog as SIMULATED_CATALOG
from src.v6_5 import planning as v65_plan

# 10 Reusable Business-Model Financial Calculation Structures (Phase 6)
BUSINESS_MODEL_STRUCTURES: dict[str, dict[str, Any]] = {
    "Retail": {
        "model_id": "retail",
        "name_en": "Retail",
        "name_km": "លក់រាយ",
        "revenue_sources": ["Direct unit merchandise sales", "Bundle/seasonal retail offers"],
        "cost_components": {
            "startup": ["Initial merchandise inventory", "Shelving & POS equipment", "Shop signage & deposit"],
            "fixed_monthly": ["Shop rent", "Staff wages", "Electricity & POS internet", "Marketing"],
            "variable": ["Cost of goods sold (COGS) per unit", "Packaging bags & payment fees"],
        },
        "default_working_capital_months": 3,
        "key_unit_metric": "Daily customer purchases × average basket",
        "evidence_status": "USER_PROVIDED",
    },
    "Food and beverage": {
        "model_id": "food_and_beverage",
        "name_en": "Food and beverage",
        "name_km": "ម្ហូបអាហារ និងភេសជ្ជៈ",
        "revenue_sources": ["Dine-in & takeaway orders", "Delivery app orders", "Beverage add-ons"],
        "cost_components": {
            "startup": ["Kitchen/barista equipment", "Renovation & seating", "Initial perishable stock", "Deposit"],
            "fixed_monthly": ["Premises rent", "Kitchen/service staff", "Utilities (electricity, water, gas)", "Local promo"],
            "variable": ["Ingredients & beverage consumables", "Takeaway cups/boxes", "Delivery commission"],
        },
        "default_working_capital_months": 3,
        "key_unit_metric": "Daily orders × average ticket",
        "evidence_status": "USER_PROVIDED",
    },
    "Service": {
        "model_id": "service",
        "name_en": "Service",
        "name_km": "សេវាកម្ម",
        "revenue_sources": ["Per-visit / per-project service fees", "Repeat client packages"],
        "cost_components": {
            "startup": ["Tools & workstation setup", "Certification / branding", "Initial consumables"],
            "fixed_monthly": ["Office/shop rent (or home-based $0)", "Staff/assistant", "Internet & utilities", "Digital ads"],
            "variable": ["Service consumables per client", "Transport/on-site travel cost"],
        },
        "default_working_capital_months": 3,
        "key_unit_metric": "Billable client jobs per day × service fee",
        "evidence_status": "USER_PROVIDED",
    },
    "Manufacturing": {
        "model_id": "manufacturing",
        "name_en": "Manufacturing",
        "name_km": "ផលិតកម្ម និងកែច្នៃ",
        "revenue_sources": ["Wholesale finished goods orders", "Direct-to-buyer batch sales"],
        "cost_components": {
            "startup": ["Production machinery", "Workshop fit-out", "Raw material batch stock", "Safety compliance"],
            "fixed_monthly": ["Workshop rent", "Production labor", "Industrial power & maintenance"],
            "variable": ["Raw materials per unit", "Packaging & freight per batch"],
        },
        "default_working_capital_months": 4,
        "key_unit_metric": "Units produced & sold per month × unit margin",
        "evidence_status": "USER_PROVIDED",
    },
    "Agriculture": {
        "model_id": "agriculture",
        "name_en": "Agriculture",
        "name_km": "កសិកម្ម និងកសិឧស្សាហកម្ម",
        "revenue_sources": ["Harvest cycle crop/livestock sales", "Value-added farm products"],
        "cost_components": {
            "startup": ["Land preparation / irrigation", "Seeds / seedlings / stock", "Farm tools"],
            "fixed_monthly": ["Land lease (if rented)", "Farm labor", "Water/pump fuel & storage"],
            "variable": ["Fertilizer, feed & crop protection", "Harvesting & market transport"],
        },
        "default_working_capital_months": 6,
        "key_unit_metric": "Harvest cycle yield × farmgate price (seasonal)",
        "evidence_status": "USER_PROVIDED",
    },
    "Online business": {
        "model_id": "online_business",
        "name_en": "Online business",
        "name_km": "អាជីវកម្មអនឡាញ",
        "revenue_sources": ["Facebook/TikTok/Telegram direct orders", "Pre-order & COD sales"],
        "cost_components": {
            "startup": ["Initial curated stock (or low-stock pre-order)", "Smartphone/lighting/packaging setup"],
            "fixed_monthly": ["Home/storage rent ($0 if home-based)", "Internet & phone", "Paid social boosting"],
            "variable": ["Product wholesale cost", "Courier/delivery fees", "Return/COD failure allowance"],
        },
        "default_working_capital_months": 2,
        "key_unit_metric": "Daily online orders × net order value",
        "evidence_status": "USER_PROVIDED",
    },
    "Subscription": {
        "model_id": "subscription",
        "name_en": "Subscription",
        "name_km": "សេវាកម្មបង់ប្រចាំខែ",
        "revenue_sources": ["Recurring monthly member fees", "Tiered annual plans"],
        "cost_components": {
            "startup": ["Platform/software setup", "Content/facility equipment", "Launch acquisition"],
            "fixed_monthly": ["Hosting/facility rent", "Support & operations staff", "Retention marketing"],
            "variable": ["Per-subscriber support/delivery cost", "Payment processing fee"],
        },
        "default_working_capital_months": 4,
        "key_unit_metric": "Active paying subscribers × monthly ARPU",
        "evidence_status": "USER_PROVIDED",
    },
    "Rental": {
        "model_id": "rental",
        "name_en": "Rental",
        "name_km": "សេវាកម្មជួល",
        "revenue_sources": ["Daily / weekly / monthly asset rental fees", "Damage deposit & add-on services"],
        "cost_components": {
            "startup": ["Rental asset fleet/equipment acquisition", "Storage & tracking setup"],
            "fixed_monthly": ["Storage/yard rent", "Insurance & routine maintenance", "Staff & listings"],
            "variable": ["Cleaning, turnaround & wear-and-tear per booking"],
        },
        "default_working_capital_months": 3,
        "key_unit_metric": "Utilization rate × rental units × daily rate",
        "evidence_status": "USER_PROVIDED",
    },
    "Wholesale": {
        "model_id": "wholesale",
        "name_en": "Wholesale",
        "name_km": "លក់ដុំ និងចែកចាយ",
        "revenue_sources": ["Bulk B2B retailer orders", "Regional distribution contracts"],
        "cost_components": {
            "startup": ["Bulk opening inventory", "Warehouse racking & transport vehicle/arrangement"],
            "fixed_monthly": ["Warehouse rent", "Sales & delivery staff", "Utilities & logistics"],
            "variable": ["Bulk purchase COGS", "Delivery fuel & trade discounts"],
        },
        "default_working_capital_months": 4,
        "key_unit_metric": "Monthly B2B orders × wholesale margin",
        "evidence_status": "USER_PROVIDED",
    },
    "Repair services": {
        "model_id": "repair_services",
        "name_en": "Repair services",
        "name_km": "សេវាកម្មជួសជុល",
        "revenue_sources": ["Diagnostic & labor repair fees", "Replacement spare parts markup"],
        "cost_components": {
            "startup": ["Diagnostic & repair toolkit", "Workbench & safety gear", "Common spare parts kit"],
            "fixed_monthly": ["Workshop rent", "Technician wages", "Electricity & local signage"],
            "variable": ["Spare parts per job", "Consumables (solder, oil, adhesives)"],
        },
        "default_working_capital_months": 3,
        "key_unit_metric": "Daily repair tickets × (labor fee + parts margin)",
        "evidence_status": "USER_PROVIDED",
    },
}

_SECTOR_TO_MODEL: dict[str, str] = {
    "Food and beverage": "Food and beverage",
    "Retail": "Retail",
    "Wholesale": "Wholesale",
    "Agriculture": "Agriculture",
    "Manufacturing": "Manufacturing",
    "Technology": "Online business",
    "Tourism": "Rental",
    "Real estate": "Rental",
    "Automotive": "Repair services",
    "Professional services": "Service",
    "Health": "Service",
    "Education": "Subscription",
    "Transportation": "Service",
    "Construction": "Service",
    "Financial services": "Service",
    "Personal services": "Service",
}

_SECTOR_KM_DESC: dict[str, tuple[str, list[str], list[str], list[str]]] = {
    "Food and beverage": (
        "អាជីវកម្មលក់ម្ហូបអាហារ ឬភេសជ្ជៈ ដែលពឹងផ្អែកលើទីតាំង គុណភាពរសជាតិ និងការគ្រប់គ្រងវត្ថុធាតុដើមប្រចាំថ្ងៃ។",
        ["Local walk-in customers", "Students & office workers", "Delivery app buyers"],
        ["cooking", "barista", "sales"],
        ["High-foot-traffic street", "Near schools/offices", "Market corner"],
    ),
    "Retail": (
        "អាជីវកម្មលក់រាយទំនិញប្រើប្រាស់ ឬសម្លៀកបំពាក់ ដោយគ្រប់គ្រងស្តុក តម្លៃប្រកួតប្រជែង និងការលក់ទាំងហាងផ្ទាល់ និងអនឡាញ។",
        ["Neighborhood shoppers", "Young urban consumers", "Repeat community buyers"],
        ["sales", "fashion", "accounting"],
        ["Commercial street", "Residential neighborhood", "Market area"],
    ),
    "Automotive": (
        "សេវាកម្មជួសជុល និងថែទាំយានយន្ត ដែលត្រូវការជំនាញបច្ចេកទេស ឧបករណ៍ត្រួតពិនិត្យ និងប្រភពគ្រឿងបន្លាស់គួរឱ្យទុកចិត្ត។",
        ["Commuters & car/motorbike owners", "Local delivery fleets"],
        ["mechanic", "sales"],
        ["Main road frontage", "Accessible parking bay"],
    ),
    "Technology": (
        "សេវាកម្មបច្ចេកវិទ្យា ជួសជុលឧបករណ៍អេឡិចត្រូនិក ឬពាណិជ្ជកម្មអនឡាញ ដែលអាចចាប់ផ្តើមដោយចំណាយទីតាំងទាប។",
        ["Students", "SMEs", "Smartphone & laptop users"],
        ["it", "sales"],
        ["Home office", "Near universities", "Online / hybrid"],
    ),
    "Health": (
        "សេវាកម្មសុខាភិបាល ឬឱសថស្ថាន ដែលតម្រូវឱ្យមានវិជ្ជាជីវៈ អាជ្ញាប័ណ្ណស្របច្បាប់ និងការផ្គត់ផ្គង់ផលិតផលមានស្តង់ដារ។",
        ["Local families", "Patients seeking licensed care"],
        ["pharmacy", "medicine"],
        ["Residential hub", "Near clinics/markets"],
    ),
    "Tourism": (
        "សេវាកម្មស្នាក់នៅ និងទេសចរណ៍ ដែលមានការប្រែប្រួលតាមរដូវកាលភ្ញៀវទេសចរជាតិ និងអន្តរជាតិ។",
        ["Domestic travelers", "International tourists", "Business visitors"],
        ["hospitality", "sales"],
        ["Tourist corridor", "Town center / riverside"],
    ),
}


def _infer_business_model(item: dict[str, Any]) -> str:
    name_l = str(item.get("name", "")).casefold()
    cat_id = str(item.get("id", "")).casefold()
    if any(w in name_l or w in cat_id for w in ("repair", "mechanic", "garage", "fix", "service_center")):
        return "Repair services"
    if any(w in name_l or w in cat_id for w in ("online", "ecommerce", "digital", "social", "delivery")):
        return "Online business"
    if any(w in name_l or w in cat_id for w in ("gym", "fitness", "membership", "tuition", "school", "software", "saas")):
        return "Subscription"
    if any(w in name_l or w in cat_id for w in ("rent", "hotel", "guest_house", "hostel", "apartment")):
        return "Rental"
    if any(w in name_l or w in cat_id for w in ("wholesale", "distributor", "import", "trading")):
        return "Wholesale"
    if any(w in name_l or w in cat_id for w in ("farm", "agri", "livestock", "rice", "crop")):
        return "Agriculture"
    if any(w in name_l or w in cat_id for w in ("manufactur", "factory", "bakery_wholesale", "craft", "garment")):
        return "Manufacturing"
    return _SECTOR_TO_MODEL.get(item.get("sector", ""), "Service")


@lru_cache(1)
def build_115_category_catalog() -> list[dict[str, Any]]:
    """Build the complete traceable knowledge catalog for all 115 SmartRobor business categories."""
    entries: list[dict[str, Any]] = []
    for raw in v65_plan.taxonomy:
        cid = raw["id"]
        sector = raw.get("sector", "Service")
        bmodel = _infer_business_model(raw)
        bm_struct = BUSINESS_MODEL_STRUCTURES[bmodel]
        sim = SIMULATED_CATALOG.get(cid)
        km_desc, targets, req_skills, loc_types = _SECTOR_KM_DESC.get(
            sector,
            (
                f"អាជីវកម្មក្នុងវិស័យ {sector} ដែលត្រូវការការផ្ទៀងផ្ទាត់តម្រូវការទីផ្សារ និងការគណនាថ្លៃដើមជាក់ស្តែង។",
                ["Local Cambodian consumers", "Small businesses"],
                ["sales"],
                ["Commercial street", "Home/hybrid setup"],
            ),
        )
        if sim:
            cost_evidence = "SIMULATED"
            sim_startup = {
                "equipment_usd": float(sim["equipment_cost"]),
                "inventory_usd": float(sim["initial_inventory"]),
                "setup_usd": float(sim["setup_cost"]),
                "monthly_rent_usd": float(sim["monthly_rent"]),
                "monthly_salary_usd": float(sim["monthly_salary"]),
                "monthly_utilities_usd": float(sim["monthly_utilities"]),
                "other_monthly_usd": float(sim["other_monthly_cost"]),
                "working_capital_3m_usd": float(sim["working_capital"]),
                "total_required_rent_usd": float(sim["total_required"]),
                "evidence_status": "SIMULATED",
                "note": "Illustrative USD template only — NOT independently verified market startup costs.",
            }
            req_skills = list(sim.get("skills", req_skills))
            equipment_list = [f"Core {raw['name']} equipment (simulated USD template available)"]
        else:
            cost_evidence = "UNKNOWN"
            sim_startup = None
            equipment_list = bm_struct["cost_components"]["startup"]

        entries.append({
            "category_id": cid,
            "name_en": raw["name"],
            "name_km": raw.get("name_km") or raw["name"],
            "sector": sector,
            "business_model": bmodel,
            "business_model_km": bm_struct["name_km"],
            "description_en": f"{raw['name']} operating under the {bmodel} business model in Cambodia's {sector} sector.",
            "description_km": km_desc,
            "target_customers": targets,
            "suitable_location_types": loc_types,
            "required_equipment": equipment_list,
            "required_skills": req_skills,
            "operating_requirements": [
                "Verify local municipal/ministry registration requirements",
                "Validate customer willingness to pay before signing long lease",
                "Track daily cash inflows and fixed overhead separately from personal funds",
            ],
            "revenue_sources": bm_struct["revenue_sources"],
            "cost_components": bm_struct["cost_components"],
            "potential_suppliers": f"Searchable via MoC/OSM directory under sector '{sector}' (unverified operating status)",
            "common_operational_risks": [
                "Unverified local customer demand",
                "Working capital depletion during low-season months",
                "Supplier price volatility or stockouts",
            ],
            "seasonal_considerations": "Cambodia wet season (May–Oct) vs dry/tourist peak season (Nov–Apr) impacts foot traffic and logistics.",
            "startup_cost_evidence_status": cost_evidence,
            "simulated_template": sim_startup,
            "supports_assumption_builder": True,
            "relevant_source_records": {
                "taxonomy_source": "datasets/v6_5/business_taxonomy.json",
                "directory_source": "datasets/v4/directory.sqlite (MoC & OSM kept separate)",
                "cost_template_reason": (
                    "1 of 12 illustrative V2/V6 simulated USD templates"
                    if sim
                    else "1 of 103 categories without verified startup cost survey — use Interactive Financial Assumption Builder (USER_PROVIDED)"
                ),
            },
        })
    return entries


def get_category_detail(category_id: str) -> dict[str, Any] | None:
    cid = category_id.strip().lower()
    for row in build_115_category_catalog():
        if row["category_id"].lower() == cid or row["name_en"].lower() == cid:
            return row
    return None


def catalog_coverage_summary() -> dict[str, Any]:
    rows = build_115_category_catalog()
    by_model: dict[str, int] = {}
    by_evidence: dict[str, int] = {}
    for r in rows:
        by_model[r["business_model"]] = by_model.get(r["business_model"], 0) + 1
        by_evidence[r["startup_cost_evidence_status"]] = by_evidence.get(r["startup_cost_evidence_status"], 0) + 1
    return {
        "total_categories": len(rows),
        "simulated_templates": by_evidence.get("SIMULATED", 0),
        "verified_templates": 0,
        "unknown_startup_cost_categories": by_evidence.get("UNKNOWN", 0),
        "assumption_builder_supported": len(rows),
        "business_models_supported": len(BUSINESS_MODEL_STRUCTURES),
        "counts_by_business_model": by_model,
        "counts_by_cost_evidence": by_evidence,
        "why_only_12_have_templates": (
            "The 12 templates originated as illustrative V2 USD financial prototypes for core urban businesses. "
            "No independent Cambodian field startup-cost survey has been collected yet for the remaining 103 categories; "
            "SmartRobor refuses to fabricate costs and instead provides 10 reusable business-model structures for user-entered assumptions."
        ),
    }


def calculate_model_structure_scenario(
    *,
    business_model: str,
    currency: str,
    equipment: D,
    inventory: D,
    setup: D,
    monthly_fixed: D,
    selling_price: D,
    variable_cost: D,
    daily_units: D,
    operating_days: int,
    working_capital_months: int,
    investment_budget: D,
    emergency_reserve: D,
) -> dict[str, Any]:
    """Deterministic Decimal calculator for any of the 10 reusable business-model structures (USER_PROVIDED)."""
    if business_model not in BUSINESS_MODEL_STRUCTURES:
        raise ValueError(f"Unsupported business_model '{business_model}'. Choose from {sorted(BUSINESS_MODEL_STRUCTURES)}")
    if emergency_reserve > investment_budget:
        raise ValueError("Emergency reserve exceeds investment budget.")
    if selling_price < 0 or variable_cost < 0 or monthly_fixed < 0:
        raise ValueError("Financial inputs must be non-negative.")

    q = D("1") if currency == "KHR" else D("0.01")
    r_val = lambda x: x.quantize(q, rounding=ROUND_HALF_UP)

    startup = equipment + inventory + setup
    wc = monthly_fixed * D(working_capital_months)
    total_required = startup + wc
    available = investment_budget - emergency_reserve
    funding_gap = max(D("0"), total_required - available)

    monthly_units = daily_units * D(operating_days)
    monthly_revenue = monthly_units * selling_price
    monthly_var = monthly_units * variable_cost
    gross_profit = monthly_revenue - monthly_var
    operating_profit = gross_profit - monthly_fixed
    unit_margin = selling_price - variable_cost
    be_units = (monthly_fixed / unit_margin) if unit_margin > 0 else None
    be_revenue = (be_units * selling_price) if be_units is not None else None
    be_daily = (be_units / D(operating_days)) if (be_units is not None and operating_days > 0) else None
    runway_months = (available / monthly_fixed) if monthly_fixed > 0 else None

    return {
        "business_model": business_model,
        "currency": currency,
        "evidence_status": "USER_PROVIDED",
        "disclaimer": "Calculated deterministically from user-provided assumptions — not verified market data.",
        "startup_cost": float(r_val(startup)),
        "working_capital": float(r_val(wc)),
        "total_required_capital": float(r_val(total_required)),
        "available_capital": float(r_val(available)),
        "funding_gap": float(r_val(funding_gap)),
        "monthly_revenue": float(r_val(monthly_revenue)),
        "monthly_variable_costs": float(r_val(monthly_var)),
        "gross_profit": float(r_val(gross_profit)),
        "operating_profit": float(r_val(operating_profit)),
        "unit_contribution_margin": float(r_val(unit_margin)),
        "break_even_units_per_month": float(be_units.quantize(D("0.1"), rounding=ROUND_HALF_UP)) if be_units is not None else None,
        "break_even_units_per_day": float(be_daily.quantize(D("0.1"), rounding=ROUND_HALF_UP)) if be_daily is not None else None,
        "break_even_revenue": float(r_val(be_revenue)) if be_revenue is not None else None,
        "zero_revenue_runway_months": float(runway_months.quantize(D("0.1"), rounding=ROUND_HALF_UP)) if runway_months is not None else None,
    }
