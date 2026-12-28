"""Phase 3 (V7.6.1): Seven-Layer Session-Scoped Conversation Memory Manager.

Maintains 7 strictly separated memory layers stored inside the existing `sr6` HMAC-cookie
session dictionary (`state["v76"]`), guaranteeing zero cross-session leakage and full
backward compatibility with V7.6.0 summary fields:
  Layer 1 (`dialogue_history`):        Recent conversation history (bounded last 30 turns).
  Layer 2 (`confirmed_profile`):       Confirmed user profile + per-field metadata (`field_metadata`:
                                       `value`, `source_message`, `updated_at`, `confirmation_status`,
                                       `is_hypothetical`, `previous_value`).
  Layer 3 (`recommendation_memory`):   Current recommendation context (last ranked options & conditionals).
  Layer 4 (`selection_and_comparison`):Selected business and comparison state (active business, compared pair, last risk).
  Layer 5 (`confirmed_financial_assumptions`): Confirmed financial assumptions (unit price, daily volume, operating days,
                                       monthly rent, equipment spending, extra expenses).
  Layer 6 (`temporary_scenarios`):     Temporary hypothetical scenarios (`ចុះបើនៅសៀមរាបវិញ?`, `បើថ្លៃជួលឡើង 20%`)
                                       that NEVER overwrite Layer 2 or Layer 5!
  Layer 7 (`unresolved_clarifications`): Unresolved clarification questions (e.g. missing currency, range confirmation).

Strict Memory Invariants:
- Explicit corrections override previous confirmed values and record `previous_value` in `field_metadata` & `correction_audit`.
- Hypothetical scenarios NEVER silently overwrite confirmed values.
- Missing/None fields NEVER erase existing confirmed values.
- Returning to a confirmed scenario (`ត្រឡប់ទៅគម្រោងនៅភ្នំពេញវិញ`) clears the active hypothetical overlay cleanly.
"""

from __future__ import annotations

import copy
import datetime
from decimal import Decimal as D, ROUND_HALF_UP
from typing import Any

MAX_HISTORY_TURNS = 30

PROFILE_SCALAR_FIELDS = (
    "investment_budget",
    "budget_min",
    "budget_max",
    "budget_qualifier",
    "emergency_reserve",
    "emergency_reserve_pct",
    "available_capital_min",
    "available_capital_max",
    "gross_vs_net_mode",
    "future_capital",
    "currency",
    "province",
    "district",
    "commune",
    "premises",
    "has_premises",
    "no_debt_preference",
    "business_experience_years",
    "available_hours_per_week",
    "expected_monthly_income",
    "monthly_rent",
    "operating_expenses",
    "risk_tolerance",
    "work_commitment",
    "employees",
)

PROFILE_LIST_FIELDS = (
    "skills",
    "lacked_skills",
    "existing_equipment",
    "unavailable_equipment",
    "borrowed_equipment",
    "planned_equipment_purchases",
    "preferred_categories",
    "excluded_categories",
    "excluded_premises",
    "business_modes",
    "historical_experience",
)

FINANCIAL_ASSUMPTION_FIELDS = (
    "selling_price",
    "unit_cost",
    "daily_sales_volume",
    "operating_days_per_month",
    "equipment_spending",
    "extra_monthly_expense",
    "monthly_rent",
    "operating_expenses",
)


def _now_iso() -> str:
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def _blank_memory() -> dict[str, Any]:
    return {
        "schema_version": "7.6.2",
        "conversation_context": {
            "language": "km",
            "response_mode": "detailed",
            "active_business_id": None,
            "active_business_name_km": None,
            "active_business_name_en": None,
            "last_intent": None,
            "last_financial_calc": None,
            "pending_clarification": None,
            "active_hypothetical_index": None,
        },
        # Layer 1
        "dialogue_history": [],
        # Layer 2
        "confirmed_profile": {},
        "profile_provenance": {},
        "field_metadata": {},
        "correction_audit": [],
        # Layer 3
        "recommendation_memory": {
            "last_recommendations": [],
            "last_conditionals": [],
            "last_compared_ids": [],
            "last_profile_snapshot": {},
            "recommendation_count": 0,
        },
        # Layer 4
        "selection_and_comparison": {
            "selected_business_id": None,
            "selected_business_name_km": None,
            "selected_business_name_en": None,
            "compared_business_ids": [],
            "last_comparison_summary": None,
            "last_risk_assessed_id": None,
        },
        # Layer 5
        "confirmed_financial_assumptions": {},
        # Layer 6
        "temporary_scenarios": [],
        # Layer 7
        "unresolved_clarifications": [],
    }


def get_memory_v76(state: dict[str, Any]) -> dict[str, Any]:
    """Retrieve or initialize the 7-layer V7.6.1 memory inside an isolated session state dict."""
    if "v76" not in state or not isinstance(state["v76"], dict) or "confirmed_profile" not in state["v76"]:
        mem = _blank_memory()
        src_prof = state.get("v75_profile") or state.get("profile") or {}
        if isinstance(src_prof, dict):
            now = _now_iso()
            for k in PROFILE_SCALAR_FIELDS:
                if src_prof.get(k) is not None:
                    mem["confirmed_profile"][k] = src_prof[k]
                    mem["profile_provenance"][k] = "session_inherited"
                    mem["field_metadata"][k] = {
                        "value": src_prof[k],
                        "source_message": "session_inherited",
                        "updated_at": now,
                        "confirmation_status": "CONFIRMED",
                        "is_hypothetical": False,
                        "previous_value": None,
                    }
            for k in PROFILE_LIST_FIELDS:
                if src_prof.get(k):
                    vals = list(src_prof[k])
                    mem["confirmed_profile"][k] = vals
                    mem["profile_provenance"][k] = "session_inherited"
                    mem["field_metadata"][k] = {
                        "value": vals,
                        "source_message": "session_inherited",
                        "updated_at": now,
                        "confirmation_status": "CONFIRMED",
                        "is_hypothetical": False,
                        "previous_value": None,
                    }
        state["v76"] = mem
    else:
        # Seamlessly upgrade any pre-existing V7.6.0 dict in memory to 7 layers
        mem = state["v76"]
        for k, default in _blank_memory().items():
            mem.setdefault(k, copy.deepcopy(default))
    return state["v76"]


def reset_memory_v76(state: dict[str, Any], *, full_session: bool = False) -> dict[str, Any]:
    """Reset V7.6.1 conversation memory cleanly."""
    if full_session:
        state.clear()
    else:
        state.pop("v76", None)
        state.pop("v75_profile", None)
        state.pop("v75_last_recs", None)
    return get_memory_v76(state)


def clear_financial_fields_v76(state: dict[str, Any]) -> dict[str, Any]:
    """Selectively remove financial fields while keeping non-financial profile context intact."""
    mem = get_memory_v76(state)
    fin_keys = (
        "investment_budget",
        "budget_min",
        "budget_max",
        "budget_qualifier",
        "emergency_reserve",
        "currency",
        "expected_monthly_income",
        "monthly_rent",
        "operating_expenses",
    )
    for k in fin_keys:
        mem["confirmed_profile"].pop(k, None)
        mem["profile_provenance"].pop(k, None)
        mem["field_metadata"].pop(k, None)
    mem["confirmed_financial_assumptions"] = {}
    mem["conversation_context"]["last_financial_calc"] = None
    mem["recommendation_memory"]["last_recommendations"] = []
    mem["recommendation_memory"]["last_conditionals"] = []
    mem["temporary_scenarios"] = []
    mem["unresolved_clarifications"] = []
    return mem


def return_to_confirmed_scenario_v76(mem: dict[str, Any]) -> dict[str, Any]:
    """Deactivate any temporary hypothetical overlay and return cleanly to Layer 2 confirmed profile."""
    mem["conversation_context"]["active_hypothetical_index"] = None
    return copy.deepcopy(mem["confirmed_profile"])


def apply_slot_updates_v76(
    mem: dict[str, Any],
    slots: dict[str, Any],
    *,
    is_hypothetical: bool = False,
    is_correction: bool = False,
    source_message: str = "",
) -> dict[str, Any]:
    """Apply extracted slots safely across the 7 layers.

    - Hypotheticals write ONLY to Layer 6 (`temporary_scenarios`) — Layer 2 (`confirmed_profile`) is untouched.
    - Corrections & permanent updates write to Layer 2 + Layer 5 with full per-field metadata (`previous_value`).
    - Missing/None slots NEVER erase existing confirmed values.
    """
    confirmed = mem["confirmed_profile"]
    prov = mem["profile_provenance"]
    fmeta = mem["field_metadata"]
    now = _now_iso()

    if is_hypothetical and not is_correction:
        overlay = copy.deepcopy(confirmed)
        changed: list[str] = []
        for k in PROFILE_SCALAR_FIELDS:
            if slots.get(k) is not None and not (k == "no_debt_preference" and slots[k] is False):
                overlay[k] = slots[k]
                changed.append(k)
        for k in PROFILE_LIST_FIELDS:
            if slots.get(k):
                overlay[k] = sorted(set(list(overlay.get(k) or []) + list(slots[k])))
                changed.append(k)
        if slots.get("extra_monthly_expense") is not None:
            overlay["extra_monthly_expense"] = slots["extra_monthly_expense"]
            changed.append("extra_monthly_expense")
        if slots.get("excluded_categories"):
            overlay["preferred_categories"] = [
                c for c in overlay.get("preferred_categories", []) if c not in slots["excluded_categories"]
            ]
        if slots.get("unavailable_equipment"):
            overlay["existing_equipment"] = [
                e for e in overlay.get("existing_equipment", []) if e not in slots["unavailable_equipment"]
            ]
        mem["temporary_scenarios"].append(
            {
                "timestamp": now,
                "source_message": source_message[:200],
                "changed_fields": changed,
                "overlay_profile": overlay,
                "is_hypothetical": True,
            }
        )
        if len(mem["temporary_scenarios"]) > 15:
            mem["temporary_scenarios"] = mem["temporary_scenarios"][-15:]
        mem["conversation_context"]["active_hypothetical_index"] = len(mem["temporary_scenarios"]) - 1
        return {
            "effective_profile": overlay,
            "is_temporary_overlay": True,
            "updated_fields": changed,
            "corrections": [],
        }

    # Permanent update or explicit correction -> clear active hypothetical pointer
    mem["conversation_context"]["active_hypothetical_index"] = None
    updated: list[str] = []
    corrections: list[dict[str, Any]] = []
    tag = "user_corrected" if is_correction else "user_provided"
    conf_status = "CORRECTED" if is_correction else "CONFIRMED"

    # If user provides a new exact budget (not a range), clear stale budget_min/budget_max from any old range!
    if slots.get("investment_budget") is not None and slots.get("budget_qualifier") != "range":
        if slots.get("budget_min") is None:
            confirmed.pop("budget_min", None)
        if slots.get("budget_max") is None:
            confirmed.pop("budget_max", None)

    for k in PROFILE_SCALAR_FIELDS:
        val = slots.get(k)
        if val is None:
            continue
        if k == "no_debt_preference" and val is False:
            continue
        if k == "currency" and not val:
            continue
        old_val = confirmed.get(k)
        if old_val is not None and old_val != val:
            corrections.append({"field": k, "old": old_val, "new": val, "is_explicit_correction": is_correction})
            mem["correction_audit"].append(
                {
                    "timestamp": now,
                    "field": k,
                    "old_value": old_val,
                    "new_value": val,
                    "message": source_message[:200],
                }
            )
        confirmed[k] = val
        prov[k] = tag
        fmeta[k] = {
            "value": val,
            "source_message": source_message[:200],
            "updated_at": now,
            "confirmation_status": conf_status,
            "is_hypothetical": False,
            "previous_value": old_val if old_val != val else (fmeta.get(k) or {}).get("previous_value"),
        }
        updated.append(k)

    # Layer 5 confirmed financial assumptions
    for fk in FINANCIAL_ASSUMPTION_FIELDS:
        fval = slots.get(fk)
        if fval is not None:
            mem["confirmed_financial_assumptions"][fk] = {
                "value": fval,
                "currency": slots.get("currency") or confirmed.get("currency"),
                "updated_at": now,
                "source_message": source_message[:200],
            }

    # List fields with strict positive/negative mutual exclusion
    for k in PROFILE_LIST_FIELDS:
        vals = slots.get(k)
        if not vals:
            continue
        prev = list(confirmed.get(k) or [])
        merged = sorted(set(prev + list(vals)))
        if merged != prev:
            confirmed[k] = merged
            prov[k] = tag
            fmeta[k] = {
                "value": merged,
                "source_message": source_message[:200],
                "updated_at": now,
                "confirmation_status": conf_status,
                "is_hypothetical": False,
                "previous_value": prev,
            }
            updated.append(k)

    if slots.get("excluded_categories"):
        excl = set(slots["excluded_categories"])
        if confirmed.get("preferred_categories"):
            confirmed["preferred_categories"] = [c for c in confirmed["preferred_categories"] if c not in excl]
    if slots.get("reconsider_categories") or (slots.get("preferred_categories") and is_correction):
        recons = set(slots.get("reconsider_categories") or []) | (set(slots.get("preferred_categories") or []) if is_correction else set())
        if confirmed.get("excluded_categories"):
            confirmed["excluded_categories"] = [c for c in confirmed["excluded_categories"] if c not in recons]
    if slots.get("unavailable_equipment"):
        unav = set(slots["unavailable_equipment"])
        if confirmed.get("existing_equipment"):
            confirmed["existing_equipment"] = [e for e in confirmed["existing_equipment"] if e not in unav]
    if slots.get("existing_equipment"):
        av = set(slots["existing_equipment"])
        if confirmed.get("unavailable_equipment"):
            confirmed["unavailable_equipment"] = [e for e in confirmed["unavailable_equipment"] if e not in av]
    if slots.get("lacked_skills"):
        lacked = set(slots["lacked_skills"])
        if confirmed.get("skills"):
            confirmed["skills"] = [s for s in confirmed["skills"] if s not in lacked]

    # Recompute exact Decimal emergency_reserve (if pct set across turns) and available_capital_min/max
    def _d2_mem(v: D) -> float:
        return float(v.quantize(D("0.01"), rounding=ROUND_HALF_UP))

    if confirmed.get("emergency_reserve_pct") is not None and confirmed.get("investment_budget") is not None and slots.get("emergency_reserve") is None and slots.get("emergency_reserve_pct") is not None:
        pct_d = D(str(confirmed["emergency_reserve_pct"])) / D("100")
        b_base = D(str(confirmed.get("budget_min") if confirmed.get("budget_qualifier") == "range" and confirmed.get("budget_min") is not None else confirmed["investment_budget"]))
        confirmed["emergency_reserve"] = _d2_mem(b_base * pct_d)

    if confirmed.get("investment_budget") is not None:
        res_d = D(str(confirmed.get("emergency_reserve") or 0.0))
        if confirmed.get("budget_qualifier") == "range" and confirmed.get("budget_min") is not None and confirmed.get("budget_max") is not None:
            bmin_d = D(str(confirmed["budget_min"]))
            bmax_d = D(str(confirmed["budget_max"]))
            confirmed["available_capital_min"] = _d2_mem(bmin_d - res_d)
            confirmed["available_capital_max"] = _d2_mem(bmax_d - res_d)
        else:
            b_d = D(str(confirmed["investment_budget"]))
            confirmed["available_capital_min"] = _d2_mem(b_d - res_d)
            confirmed["available_capital_max"] = _d2_mem(b_d - res_d)

    return {
        "effective_profile": copy.deepcopy(confirmed),
        "is_temporary_overlay": False,
        "updated_fields": updated,
        "corrections": corrections,
    }


def record_recommendations_v76(
    mem: dict[str, Any],
    recommendations: list[dict[str, Any]],
    conditionals: list[dict[str, Any]],
    profile_snapshot: dict[str, Any],
) -> None:
    """Save compact structured summaries of the latest recommendations into Layer 3 & Layer 4."""
    rm = mem["recommendation_memory"]
    rm["last_recommendations"] = [
        {
            "rank": idx + 1,
            "business_id": r["business_id"],
            "name_en": r.get("business_name") or r.get("name_en") or r["business_id"],
            "name_km": r.get("business_name_km") or r.get("name_km") or r.get("business_name") or r["business_id"],
            "category": r.get("category"),
            "suitability_score": r.get("suitability_score"),
            "total_required_capital_usd": r["financial_feasibility"]["total_required_capital_usd"],
            "startup_cost_usd": r["financial_feasibility"]["startup_cost_usd"],
            "working_capital_usd": r["financial_feasibility"]["working_capital_usd"],
            "monthly_fixed_cost_usd": r["financial_feasibility"].get("monthly_fixed_cost_usd"),
            "risk_level": (r.get("risk_assessment") or {}).get("overall_level")
            or (r.get("risk_assessment") or {}).get("overall_risk_level")
            or "MODERATE",
            "evidence_quality": (r.get("evidence_assessment") or {}).get("evidence_quality")
            or r.get("evidence_quality")
            or "ILLUSTRATIVE_ASSUMPTION",
        }
        for idx, r in enumerate(recommendations)
    ]
    rm["last_conditionals"] = [
        {
            "business_id": c["business_id"],
            "name_en": c.get("business_name") or c.get("name_en") or c["business_id"],
            "name_km": c.get("business_name_km") or c.get("name_km") or c.get("business_name") or c["business_id"],
            "funding_gap_usd": c.get("funding_gap_usd") or (c.get("financial_feasibility") or {}).get("funding_gap_usd"),
            "total_required_capital_usd": c.get("total_required_capital_usd") or (c.get("financial_feasibility") or {}).get("total_required_capital_usd"),
        }
        for c in conditionals[:5]
    ]
    rm["last_profile_snapshot"] = copy.deepcopy(profile_snapshot)
    rm["recommendation_count"] = len(recommendations)
    if recommendations:
        top = rm["last_recommendations"][0]
        ctx = mem["conversation_context"]
        sel = mem["selection_and_comparison"]
        if not ctx.get("active_business_id") or ctx["active_business_id"] not in [r["business_id"] for r in recommendations]:
            ctx["active_business_id"] = top["business_id"]
            ctx["active_business_name_km"] = top["name_km"]
            ctx["active_business_name_en"] = top["name_en"]
            sel["selected_business_id"] = top["business_id"]
            sel["selected_business_name_km"] = top["name_km"]
            sel["selected_business_name_en"] = top["name_en"]


def append_turn_v76(
    mem: dict[str, Any],
    *,
    user_message: str,
    primary_intent: str,
    language: str,
    answer_preview: str,
    is_hypothetical: bool = False,
) -> None:
    """Append a compact turn record to bounded Layer 1 dialogue history."""
    hist = mem["dialogue_history"]
    hist.append(
        {
            "turn": len(hist) + 1,
            "timestamp": _now_iso(),
            "user_message": user_message[:300],
            "primary_intent": primary_intent,
            "language": language,
            "is_hypothetical": is_hypothetical,
            "answer_preview": answer_preview[:240],
        }
    )
    if len(hist) > MAX_HISTORY_TURNS:
        mem["dialogue_history"] = hist[-MAX_HISTORY_TURNS:]


def summarize_memory_v76(mem: dict[str, Any]) -> dict[str, Any]:
    """Return a clean, user-inspectable summary of all 7 memory layers (preserving V7.6.0 keys too)."""
    return {
        "schema_version": mem.get("schema_version", "7.6.1"),
        # Backward-compatible V7.6.0 aliases
        "layer_1_conversation_context": copy.deepcopy(mem["conversation_context"]),
        "layer_2_confirmed_profile": copy.deepcopy(mem["confirmed_profile"]),
        "layer_2_provenance": copy.deepcopy(mem["profile_provenance"]),
        "layer_3_recommendation_memory": {
            "count": mem["recommendation_memory"]["recommendation_count"],
            "top_business_ids": [r["business_id"] for r in mem["recommendation_memory"]["last_recommendations"]],
            "last_compared_ids": list(mem["recommendation_memory"]["last_compared_ids"]),
        },
        "layer_4_temporary_scenarios_count": len(mem["temporary_scenarios"]),
        "layer_5_dialogue_turns": len(mem["dialogue_history"]),
        # Explicit 7-layer V7.6.1 view
        "seven_layers": {
            "layer_1_recent_history_count": len(mem["dialogue_history"]),
            "layer_2_confirmed_profile": copy.deepcopy(mem["confirmed_profile"]),
            "layer_2_field_metadata_keys": sorted(mem.get("field_metadata", {}).keys()),
            "layer_3_recommendation_context": [r["business_id"] for r in mem["recommendation_memory"]["last_recommendations"]],
            "layer_4_selection_and_comparison": copy.deepcopy(mem.get("selection_and_comparison", {})),
            "layer_5_confirmed_financial_assumptions": copy.deepcopy(mem.get("confirmed_financial_assumptions", {})),
            "layer_6_temporary_scenarios_count": len(mem["temporary_scenarios"]),
            "layer_6_active_hypothetical_index": mem["conversation_context"].get("active_hypothetical_index"),
            "layer_7_unresolved_clarifications": copy.deepcopy(mem.get("unresolved_clarifications", [])),
        },
        "correction_count": len(mem["correction_audit"]),
    }
