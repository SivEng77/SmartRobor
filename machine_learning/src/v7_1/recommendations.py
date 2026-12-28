"""Phase 10: Recommendation Coverage & Structured Alternatives Engine.

Investigates empty-recommendation profiles without EVER bypassing hard budget/reserve gates
or fabricating startup costs. Separates every opportunity cleanly into:
  - FINANCIALLY_ELIGIBLE
  - DISCOVERY_ONLY
  - USER_ASSUMPTIONS_REQUIRED
  - INSUFFICIENT_BUDGET
  - INSUFFICIENT_EVIDENCE
"""

from __future__ import annotations

from decimal import Decimal as D
from typing import Any

from src.financial_engine import Finance, calculate
from src.v5.screening import catalog, km_names
from src.v6_5.planning import taxonomy
from src.v6_6.scoring import RecommendationRequestV66, expand_exclusions, recommend_v66

LOW_COST_DISCOVERY_IDEAS: list[dict[str, Any]] = [
    {
        "business_id": "office_it",
        "business_name": "IT Support & Computer Repair (Home / Freelance)",
        "business_name_km": "សេវាជួសជុលកុំព្យូទ័រ និងគាំទ្រ IT",
        "modes": ["HOME_BASED", "ONLINE", "PART_TIME"],
        "status": "USER_ASSUMPTIONS_REQUIRED",
        "reason": "Skill-based service with no mandatory shop lease; startup costs depend on tools you already own.",
    },
    {
        "business_id": "office_advertising_agency",
        "business_name": "Digital Marketing & Social Media Support",
        "business_name_km": "សេវាទីផ្សារឌីជីថល និងបណ្តាញសង្គម",
        "modes": ["HOME_BASED", "ONLINE", "PART_TIME"],
        "status": "USER_ASSUMPTIONS_REQUIRED",
        "reason": "Can operate online/part-time from home using an existing laptop; no verified template cost exists.",
    },
    {
        "business_id": "craft",
        "business_name": "Made-to-Order Online Retail / Crafts",
        "business_name_km": "លក់ផលិតផលអនឡាញ / សិប្បកម្មតាមការបញ្ជាទិញ",
        "modes": ["HOME_BASED", "ONLINE", "PART_TIME"],
        "status": "DISCOVERY_ONLY",
        "reason": "Online pre-order model avoids physical shop rent; requires user-supplied inventory & delivery quotes.",
    },
    {
        "business_id": "855",
        "business_name": "Private Tutoring / Short-Course Coaching",
        "business_name_km": "បង្រៀនគួរ ឬវគ្គសិក្សាខ្លីៗ",
        "modes": ["HOME_BASED", "ONLINE", "PART_TIME"],
        "status": "USER_ASSUMPTIONS_REQUIRED",
        "reason": "Suitable for students or part-time specialists; enter your own space/marketing assumptions.",
    },
    {
        "business_id": "mobile_phone",
        "business_name": "Mobile Phone Repair & Accessories Bench",
        "business_name_km": "ជួសជុលទូរស័ព្ទ និងគ្រឿងបន្លាស់",
        "modes": ["HOME_BASED", "PART_TIME"],
        "status": "USER_ASSUMPTIONS_REQUIRED",
        "reason": "Discoverable taxonomy category without a simulated cost template; simulate with real tool/parts quotes.",
    },
]


def classify_empty_result_reasons(req: RecommendationRequestV66, base_res: dict) -> list[str]:
    """Classify exactly why a recommendation request returned zero FINANCIALLY_ELIGIBLE rows."""
    p = req.profile
    reasons: list[str] = []
    if base_res.get("returned_count", 0) > 0:
        return []

    avail = base_res.get("profile_summary", {}).get("available_capital")
    excluded = base_res.get("excluded") or {}
    all_excl_codes = {code for codes in excluded.values() for code in codes}

    if p.investment_budget is None:
        reasons.append("missing_budget")
    if p.investment_budget is not None and p.currency is None:
        reasons.append("missing_currency_clarification_required")
    if base_res.get("zero_available_capital") or (avail is not None and avail <= 0):
        reasons.append("zero_available_capital_or_excessive_reserve")
    if p.business_type == "ONLINE" or "physical_template_only" in all_excl_codes:
        reasons.append("online_business_type_no_online_templates")
    if "no_operating_capacity" in all_excl_codes:
        reasons.append("no_operating_capacity")
    if "exceeds_max_monthly_rent" in all_excl_codes:
        reasons.append("rent_filter_too_restrictive")
    if "below_minimum_space" in all_excl_codes:
        reasons.append("space_filter_too_restrictive")
    if "excluded_by_user" in all_excl_codes and len(all_excl_codes) == 1:
        reasons.append("all_templates_excluded_by_user")
    if "insufficient_available_capital" in all_excl_codes and "zero_available_capital_or_excessive_reserve" not in reasons:
        reasons.append("insufficient_budget_for_simulated_templates")
    if "missing_startup_cost_template" in all_excl_codes:
        reasons.append("missing_startup_cost_information")
    if not reasons:
        reasons.append("combined_filter_constraints")
    return reasons


def recommend_v71_with_alternatives(req: RecommendationRequestV66) -> dict[str, Any]:
    """Run V6.6 strict hard-gated scoring and augment with structured honest alternatives when empty/sparse."""
    base = recommend_v66(req)
    p = req.profile
    excluded_set = expand_exclusions(p.excluded_categories)
    avail_raw = base.get("profile_summary", {}).get("available_capital")
    avail = D(str(avail_raw)) if avail_raw is not None else D(0)
    reserve = D(str(base.get("profile_summary", {}).get("emergency_reserve") or 0))

    # Tag every ranked recommendation explicitly as FINANCIALLY_ELIGIBLE
    for rec in base["recommendations"]:
        rec["eligibility_status"] = "FINANCIALLY_ELIGIBLE"

    empty_reasons = classify_empty_result_reasons(req, base)

    # Compute lowest-cost simulated templates & exact additional capital required (NEVER bypassing budget gates!)
    budget_gap_options: list[dict[str, Any]] = []
    for cid, tpl in catalog.items():
        if cid in excluded_set:
            continue
        rent = D(0) if p.premises == "own" else D(str(tpl["monthly_rent"]))
        f = calculate(
            Finance(
                **{a: tpl[a] for a in Finance.model_fields if a in tpl and a != "monthly_rent"},
                investment_budget=max(D(1), avail + reserve),
                emergency_reserve=min(reserve, max(D(1), avail + reserve)),
                monthly_rent=rent,
                working_capital_months=p.working_capital_months,
            )
        )
        req_cap = D(str(f["total_required"]))
        if req_cap > avail:
            budget_gap_options.append(
                {
                    "business_id": cid,
                    "business_name": tpl["business"],
                    "business_name_km": km_names[cid],
                    "eligibility_status": "INSUFFICIENT_BUDGET",
                    "evidence_status": "SIMULATED",
                    "required_capital_usd": float(req_cap),
                    "available_capital_usd": float(avail),
                    "additional_capital_needed_usd": float((req_cap - avail).quantize(D("0.01"))),
                    "note": "NOT currently eligible under hard budget/reserve gates. Shown only as a savings/capital target.",
                }
            )
    budget_gap_options.sort(key=lambda x: x["required_capital_usd"])

    # Structured discovery-only / user-assumption-required alternatives (never marked FINANCIALLY_ELIGIBLE!)
    alt_discovery = []
    for idea in LOW_COST_DISCOVERY_IDEAS:
        if idea["business_id"] in excluded_set:
            continue
        alt_discovery.append(
            idea
            | {
                "eligibility_status": idea["status"],
                "evidence_status": "UNAVAILABLE",
                "financial_template_available": False,
                "action_endpoint": "/api/v7/projects",
                "action_hint": "Create a V7 business project using your own equipment/operating cost assumptions.",
            }
        )

    # Existing discoverable matches from V6.6 tagged explicitly
    for disc in base.get("matching_discoverable_categories") or []:
        disc["eligibility_status"] = "DISCOVERY_ONLY"

    # Budget adjustment scenarios (only if empty due to capital)
    budget_adjustments = []
    if budget_gap_options and base["returned_count"] == 0:
        cheapest = budget_gap_options[0]
        budget_adjustments.append(
            {
                "scenario": "reach_lowest_simulated_template",
                "target_business": cheapest["business_name"],
                "target_available_capital_usd": cheapest["required_capital_usd"],
                "additional_capital_needed_usd": cheapest["additional_capital_needed_usd"],
                "preserves_emergency_reserve": True,
            }
        )
        if p.premises != "own":
            # Also show lower-cost effect if user secures own/family premises (rent = $0)
            budget_adjustments.append(
                {
                    "scenario": "own_or_home_premises_rent_zero",
                    "description": "Operating from owned/family space removes simulated monthly rent and working-capital rent buffer.",
                    "preserves_emergency_reserve": True,
                }
            )

    # Determine overall recommendation outcome status
    if base["returned_count"] > 0:
        outcome_status = "FINANCIALLY_ELIGIBLE"
    elif "zero_available_capital_or_excessive_reserve" in empty_reasons:
        outcome_status = "INSUFFICIENT_BUDGET"
    elif "online_business_type_no_online_templates" in empty_reasons or "missing_startup_cost_information" in empty_reasons:
        outcome_status = "USER_ASSUMPTIONS_REQUIRED"
    elif "missing_currency_clarification_required" in empty_reasons:
        outcome_status = "CURRENCY_CLARIFICATION_REQUIRED"
    elif "insufficient_budget_for_simulated_templates" in empty_reasons:
        outcome_status = "INSUFFICIENT_BUDGET"
    elif "missing_budget" in empty_reasons:
        outcome_status = "INSUFFICIENT_EVIDENCE"
    else:
        outcome_status = "DISCOVERY_ONLY"

    return base | {
        "engine": "7.1",
        "outcome_status": outcome_status,
        "empty_result_reasons": empty_reasons,
        "alternatives": {
            "lower_cost_budget_targets": budget_gap_options[:3],
            "home_online_part_time_options": alt_discovery,
            "budget_adjustment_scenarios": budget_adjustments,
            "interactive_planning_available": True,
            "hard_constraints_bypassed": False,
        },
        "status_definitions": {
            "FINANCIALLY_ELIGIBLE": "Passes all hard budget, reserve, rent, space, and exclusion gates over simulated templates.",
            "DISCOVERY_ONLY": "Discoverable business category without startup cost evidence — NOT classified as affordable.",
            "USER_ASSUMPTIONS_REQUIRED": "No cost template exists; requires user-supplied startup and operating assumptions.",
            "INSUFFICIENT_BUDGET": "Available capital (after emergency reserve) is below required capital.",
            "INSUFFICIENT_EVIDENCE": "Key profile inputs or cost templates are missing to verify affordability.",
        },
    }
