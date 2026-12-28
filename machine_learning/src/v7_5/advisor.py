"""Phase 12: SmartRobor AI V7.5.0 Multi-Turn Conversational Business Consultation Advisor.

Supports natural Khmer, English, and mixed-language multi-turn sessions using existing `sr6` HMAC cookie
session isolation + local Ollama `qwen3:4b` + 9-rule grounding self-checker + deterministic fallback.
Specifically supports the full 6-turn consultation flow:
  1. Budget entry -> detects budget, asks relevant missing info (location, skills, preferences)
  2. Location & skills -> recommends personalized eligible businesses with evidence
  3. Emergency reserve update -> recalculates available capital & refreshes eligible options
  4. Compare business #1 and #2 -> structured multi-criteria comparison
  5. Which has lower risk? -> 12-category risk & uncertainty comparison
  6. Create a business plan -> tailored 30-day action plan + V7 17-section plan handoff
"""

from __future__ import annotations

import re
import uuid
from typing import Any

from src.v7_3.financial_concepts import build_concept_answer
from src.v7_3.khmer_nlu import extract_v73_intent
from src.v7_3.llm_service import BASELINE_MODEL, generate_structured_answer
from src.v7_3.rag_v73 import search_evidence_v73
from src.v7_3.self_check import validate_and_finalize_response
from src.v6_6.rag import EvidenceSearchRequestV66
from src.v7_5 import ENGINE_NAME, PROFITABILITY_PREDICTION_ENABLED, VERSION
from src.v7_5.engine import recommend_v75
from src.v7_5.financial_scenarios import run_v75_what_if
from src.v7_5.location_market import search_moc_intelligence
from src.v7_5.profiling import validate_and_enrich_profile
from src.v7_5.risk_compare_plan import (
    assess_business_risks,
    compare_businesses_v75,
    generate_30_day_action_plan,
)

_COMPARE_PAIR_RE = re.compile(
    r"(?:ទី\s*([១២៣៤៥1-5])|(?:#|number|option)?\s*([1-5]))\s*(?:និង|ហើយនិង|and|vs|&)\s*(?:ទី\s*([១២៣៤៥1-5])|(?:#|number|option)?\s*([1-5]))",
    re.I,
)
_KH_DIGIT = str.maketrans("០១២៣៤៥៦៧៨៩", "0123456789")


def _extract_v75_profile_patch(message: str, nlu: dict[str, Any], prev_profile: dict[str, Any]) -> dict[str, Any]:
    """Translate V7.3 bilingual NLU deltas + V7.5 extra signals into a clean UserProfileV75 patch."""
    patch: dict[str, Any] = {}
    delta = nlu.get("delta", {})
    low = message.casefold()

    if "investment_budget" in delta and delta["investment_budget"] is not None:
        patch["investment_budget"] = float(delta["investment_budget"])
    if "emergency_reserve" in delta and delta["emergency_reserve"] is not None:
        patch["emergency_reserve"] = float(delta["emergency_reserve"])
    if "currency" in delta and delta["currency"] is not None:
        patch["currency"] = delta["currency"]
    if "province" in delta and delta["province"] is not None:
        patch["province"] = delta["province"]
    if "district" in delta and delta["district"] is not None:
        patch["district"] = delta["district"]
    if "premises" in delta and delta["premises"] is not None:
        patch["premises"] = delta["premises"]
    if "experience_years" in delta and delta["experience_years"] is not None:
        patch["business_experience_years"] = float(delta["experience_years"])
    if "hours_per_week" in delta and delta["hours_per_week"] is not None:
        patch["available_hours_per_week"] = float(delta["hours_per_week"])
    if "expected_monthly_income" in delta and delta["expected_monthly_income"] is not None:
        patch["expected_monthly_income"] = float(delta["expected_monthly_income"])
    if "risk_tolerance" in delta and delta["risk_tolerance"] is not None:
        rt = str(delta["risk_tolerance"]).lower()
        patch["risk_tolerance"] = "moderate" if rt == "medium" else rt

    # Merge list fields cleanly (never silently dropping prior user skills/exclusions!)
    new_skills = list(delta.get("skills") or [])
    extra_skill_hits = [
        ("it", ("it", "អាយធី", "computer repair", "software", "coding", "បច្ចេកវិទ្យា")),
        ("video editing", ("video editing", "video edit", "កាត់តវីដេអូ", "កាត់តវិដេអូ", "capcut", "premiere")),
        ("graphic design", ("graphic", "design", "photoshop", "canva", "រចនា")),
        ("digital marketing", ("digital marketing", "facebook ads", "tiktok", "ទីផ្សារឌីជីថល", "social media")),
        ("tutoring", ("tutoring", "teaching", "បង្រៀន")),
        ("translation", ("translation", "translate", "បកប្រែ", "cv")),
        ("photography", ("photography", "ថតរូប")),
        ("sewing", ("sewing", "tailor", "ដេរ", "កាត់ដេរ")),
        ("cleaning", ("cleaning", "សម្អាត")),
        ("agricultural", ("agriculture", "farming", "vegetable", "mushroom", "កសិកម្ម", "ដាំបន្លែ", "ផ្សិត")),
        ("phone repair", ("phone repair", "ជួសជុលទូរស័ព្ទ")),
        ("motorcycle", ("motorcycle", "motorbike", "ជួសជុលម៉ូតូ")),
        ("beauty", ("beauty", "salon", "សាឡន", "សម្រស់")),
    ]
    for canon, kws in extra_skill_hits:
        if any(
            (re.search(rf"\b{re.escape(k)}\b", low) if k.isascii() and len(k) <= 3 else (k in low))
            for k in kws
        ):
            if canon not in new_skills:
                new_skills.append(canon)
    if new_skills:
        patch["skills"] = sorted(set(prev_profile.get("skills", []) + new_skills))

    # Phase 3 & 5: Detect user-owned equipment (laptop, smartphone, motorbike, kitchen, land, internet, sewing machine)
    new_equip = list(prev_profile.get("existing_equipment", []))
    equip_patterns = [
        ("laptop", ("មានកុំព្យូទ័រ", "own a laptop", "have a laptop", "have laptop", "laptop", "កុំព្យូទ័រ")),
        ("smartphone", ("មានទូរស័ព្ទ", "own a phone", "have a smartphone", "smartphone", "ទូរស័ព្ទ")),
        ("internet", ("មានអ៊ីនធឺណិត", "have internet", "wifi", "wi-fi", "អ៊ីនធឺណិត")),
        ("motorbike", ("មានម៉ូតូ", "own a motorbike", "have motorbike", "motorbike", "motorcycle", "ម៉ូតូ")),
        ("kitchen", ("មានផ្ទះបាយ", "have kitchen", "own kitchen", "ផ្ទះបាយ", "ចង្ក្រាន")),
        ("land", ("មានដី", "have land", "own land", "ដីស្រាប់", "សួន")),
        ("sewing machine", ("មានម៉ាស៊ីនដេរ", "sewing machine", "ម៉ាស៊ីនដេរ")),
    ]
    for eq_name, kws in equip_patterns:
        if any(k in low for k in kws) and not any(neg in low for neg in (f"អត់មាន{eq_name}", f"គ្មាន{eq_name}", f"no {eq_name}")):
            if eq_name == "laptop" and ("ជួសជុលកុំព្យូទ័រ" in low and "មានកុំព្យូទ័រ" not in low):
                continue
            if eq_name == "smartphone" and ("ជួសជុលទូរស័ព្ទ" in low and "មានទូរស័ព្ទ" not in low):
                continue
            if eq_name not in new_equip:
                new_equip.append(eq_name)
    if new_equip != prev_profile.get("existing_equipment", []):
        patch["existing_equipment"] = new_equip

    # Phase 5 Example 4: Explicit zero-capital statement ("ខ្ញុំមិនទាន់មានដើមទុនទេ" / "I have no capital yet")
    if any(k in low for k in ("មិនទាន់មានដើមទុន", "អត់មានដើមទុន", "គ្មានដើមទុន", "អត់មានលុយ", "no capital", "zero capital", "don't have capital", "no budget yet")):
        if "investment_budget" not in patch:
            patch["investment_budget"] = 0.0
            patch["currency"] = "USD"

    # Phase 5 Example 3: Explicit business request like "ខ្ញុំចង់បើកហាងកាហ្វេ"
    if any(k in low for k in ("បើកហាងកាហ្វេ", "open a coffee shop", "open coffee shop", "start a cafe")):
        prefs = list(patch.get("preferred_categories") or prev_profile.get("preferred_categories") or [])
        if "cafe" not in prefs:
            prefs.append("cafe")
            patch["preferred_categories"] = prefs

    if nlu.get("lacked_skills"):
        patch["lacked_skills"] = sorted(set(prev_profile.get("lacked_skills", []) + list(nlu["lacked_skills"])))

    if delta.get("preferred_categories"):
        patch["preferred_categories"] = sorted(set(prev_profile.get("preferred_categories", []) + list(delta["preferred_categories"])))
    if delta.get("excluded_categories"):
        patch["excluded_categories"] = sorted(set(prev_profile.get("excluded_categories", []) + list(delta["excluded_categories"])))

    # Business modes detection
    modes = list(prev_profile.get("business_modes", []))
    if any(k in low for k in ("online", "អនឡាញ", "facebook", "tiktok")) and "online" not in modes:
        modes.append("online")
    if any(k in low for k in ("from home", "at home", "នៅផ្ទះ", "ផ្ទះផ្ទាល់ខ្លួន", "ផ្ទះស្រាប់")) and "home_based" not in modes:
        modes.append("home_based")
        if "premises" not in patch and not prev_profile.get("premises"):
            patch["premises"] = "home"
    if any(k in low for k in ("mobile", "cart", "រទេះ", "ចល័ត")) and "mobile" not in modes:
        modes.append("mobile")
    if modes != prev_profile.get("business_modes", []):
        patch["business_modes"] = modes

    if any(k in low for k in ("part-time", "part time", "ក្រៅម៉ោង", "ពេលល្ងាច")):
        patch["work_commitment"] = "part_time"
    elif any(k in low for k in ("full-time", "full time", "ពេញម៉ោង")):
        patch["work_commitment"] = "full_time"

    patch["preferred_language"] = nlu["language"]
    return patch


def _detect_v75_what_if(message: str, nlu: dict[str, Any]) -> tuple[str, float | str | None] | None:
    low = message.translate(_KH_DIGIT).casefold()
    if any(k in low for k in ("hire", "another employee", "ជួលបុគ្គលិក", "ថែមបុគ្គលិក")):
        m = re.search(r"(\d+(?:\.\d+)?)", low)
        return ("hire_employee", float(m.group(1)) if m and float(m.group(1)) >= 50 else None)
    if any(k in low for k in ("already own", "own equipment", "មានឧបករណ៍ស្រាប់")):
        return ("own_equipment", None)
    if any(k in low for k in ("start from home", "work from home", "ចាប់ផ្តើមពីផ្ទះ", "ធ្វើពីផ្ទះ")) and any(
        k in low for k in ("what if", "បើ", "suppose")
    ):
        return ("start_from_home", None)
    if any(k in low for k in ("reduce", "lower", "កាត់បន្ថយ")) and any(k in low for k in ("capital", "budget", "ដើមទុន", "ទុន")):
        m = re.search(r"(\d+(?:\.\d+)?)\s*%", low)
        return ("reduce_starting_capital", float(m.group(1)) if m else 20.0)
    wif = nlu.get("what_if")
    if wif:
        if wif["kind"] == "rent_increase_pct":
            return ("rent_increase_pct", wif.get("pct", 20.0))
        if wif["kind"] == "sales_decrease_pct":
            return ("sales_decrease_pct", wif.get("pct", 30.0))
    return None


def respond_v75(
    state: dict[str, Any],
    message: str,
    *,
    lang: str | None = None,
    use_llm: bool = False,
    model: str = BASELINE_MODEL,
) -> dict[str, Any]:
    """Handle one V7.5 multi-turn consultation turn with accurate memory, session isolation & grounded explanations."""
    prev_v75 = dict(state.get("v75_profile", {}))
    # Bridge any prior V6/V7.3 profile state cleanly if starting from an existing session
    if not prev_v75 and state.get("profile"):
        sp = state["profile"]
        for k in ("investment_budget", "emergency_reserve", "currency", "province", "district", "premises", "skills", "preferred_categories", "excluded_categories"):
            if sp.get(k) is not None:
                prev_v75[k] = sp[k]

    nlu = extract_v73_intent(message, current_profile=prev_v75, lang_hint=lang)
    km = nlu["language"] == "km"
    t = lambda en, kh: kh if km else en

    # 1. Control & safety commands
    if "new_conversation" in nlu["intents"] or "start_over" in nlu["intents"]:
        state.pop("v75_profile", None)
        state.pop("v75_last_recs", None)
        state.pop("v75_history", None)
        if "start_over" in nlu["intents"]:
            state.clear()
        return {
            "version": VERSION, "engine": ENGINE_NAME, "language": nlu["language"],
            "primary_intent": nlu["primary_intent"],
            "answer": t("Started a fresh V7.5 business consultation.", "បានចាប់ផ្តើមការពិគ្រោះយោបល់អាជីវកម្មថ្មី V7.5។"),
            "provider": "deterministic", "model": None, "generation_mode": "deterministic_fallback",
            "profitability_prediction_enabled": PROFITABILITY_PREDICTION_ENABLED,
            "profile_summary": {}, "recommendations": [], "self_check": {"passed": True, "failure_reasons": []},
        }

    if "forget_finances" in nlu["intents"]:
        for fk in ("investment_budget", "emergency_reserve", "available_working_capital", "monthly_operating_budget", "max_acceptable_loss", "expected_monthly_income"):
            prev_v75.pop(fk, None)
        state["v75_profile"] = prev_v75
        state.pop("v75_last_recs", None)
        return {
            "version": VERSION, "engine": ENGINE_NAME, "language": nlu["language"],
            "primary_intent": "forget_finances",
            "answer": t("Financial information removed from this session.", "បានលុបព័ត៌មានហិរញ្ញវត្ថុចេញពីវគ្គសន្ទនានេះ។"),
            "provider": "deterministic", "model": None, "generation_mode": "deterministic_fallback",
            "profitability_prediction_enabled": PROFITABILITY_PREDICTION_ENABLED,
            "profile_summary": prev_v75, "recommendations": [], "self_check": {"passed": True, "failure_reasons": []},
        }

    if "unsupported_profit_guarantee" in nlu["intents"]:
        return {
            "version": VERSION, "engine": ENGINE_NAME, "language": nlu["language"],
            "primary_intent": "unsupported_profit_guarantee",
            "answer": t(
                "SmartRobor AI does not predict or guarantee business profitability (startup profitability ML models remain disabled after geographic holdout testing). I can analyze budget fit, break-even scenarios, and risks instead.",
                "SmartRobor AI មិនព្យាករណ៍ ឬធានាប្រាក់ចំណេញទេ (គំរូព្យាករណ៍ប្រាក់ចំណេញត្រូវបានបិទបន្ទាប់ពីការផ្ទៀងផ្ទាត់ឆ្លងខេត្ត)។ ខ្ញុំអាចជួយវិភាគដើមទុន ចំណុចរួចថ្លៃដើម និងហានិភ័យជូនអ្នកបាន។",
            ),
            "provider": "deterministic", "model": None, "generation_mode": "deterministic_fallback",
            "profitability_prediction_enabled": PROFITABILITY_PREDICTION_ENABLED,
            "profile_summary": prev_v75, "recommendations": [], "self_check": {"passed": True, "failure_reasons": []},
        }

    # 2. Merge & validate profile patch cleanly (never silently overwriting explicit preferences)
    patch = _extract_v75_profile_patch(message, nlu, prev_v75)
    try:
        prof_wrap = validate_and_enrich_profile(prev_v75 or patch, existing_state=prev_v75 if prev_v75 else None, explicit_updates=patch if prev_v75 else None)
    except Exception as err:
        return {
            "version": VERSION, "engine": ENGINE_NAME, "language": nlu["language"],
            "primary_intent": "validation_error", "validation_error": True,
            "answer": t(f"Profile validation error: {err}", f"កំហុសផ្ទៀងផ្ទាត់ព័ត៌មាន៖ {err}"),
            "provider": "deterministic", "model": None, "generation_mode": "deterministic_fallback",
            "profitability_prediction_enabled": PROFITABILITY_PREDICTION_ENABLED,
            "profile_summary": prev_v75, "recommendations": [], "self_check": {"passed": True, "failure_reasons": []},
        }

    p = prof_wrap["profile"]
    der = prof_wrap["derived"]
    state["v75_profile"] = {k: v for k, v in p.items() if v is not None and v != [] and v != {}}
    last_recs: list[dict[str, Any]] = list(state.get("v75_last_recs") or [])

    # 3. Intent routing: What-if, Directory Search, Concept Question, Compare, Risk, Action Plan, Recommend
    # 3a. What-If Financial Analysis
    wif_hit = _detect_v75_what_if(message, nlu)
    if wif_hit is not None:
        wtype, wparam = wif_hit
        target_bid = last_recs[0]["business_id"] if last_recs else "cafe"
        wif_res = run_v75_what_if(
            what_if_type=wtype,
            business_id=target_bid,
            investment_budget=der["investment_budget_usd"] or 3000.0,
            emergency_reserve=der["emergency_reserve_usd"] or 0.0,
            premises=p.get("premises") or "rent",
            currency="USD",
            province=p.get("province"),
            parameter=wparam,
            language=nlu["language"],
        )
        state.setdefault("v75_history", []).append({"q": message, "a": wif_res["answer"]})
        return {
            "version": VERSION, "engine": ENGINE_NAME, "language": nlu["language"],
            "primary_intent": "financial_what_if",
            "answer": wif_res["answer"],
            "what_if_result": wif_res,
            "provider": "deterministic", "model": None, "generation_mode": "deterministic_fallback",
            "profitability_prediction_enabled": PROFITABILITY_PREDICTION_ENABLED,
            "profile_summary": prof_wrap["derived"] | {"province": p.get("province"), "skills": p.get("skills"), "currency": p.get("currency")},
            "recommendations": [], "self_check": {"passed": True, "failure_reasons": []},
        }

    # 3b. MoC Registered Business Directory Search
    if nlu["primary_intent"] == "directory_search":
        kw = nlu.get("directory_query") or ""
        moc = search_moc_intelligence(query=kw, province=p.get("province"), size=5)
        items = moc["items"]
        if items:
            lines = [f"- {it['company_name']} ({it['registered_location']} · MoC ID: {it['registration_number']}, no GPS)" for it in items]
            ans = t(
                f"Found {moc['total']:,} MoC-registered businesses matching '{kw or p.get('province') or 'Cambodia'}' (top {len(items)}; no GPS, operating status unverified):\n" + "\n".join(lines),
                f"រកឃើញក្រុមហ៊ុនចុះបញ្ជី MoC ចំនួន {moc['total']:,} សម្រាប់ '{kw or p.get('province') or 'កម្ពុជា'}' (គ្មាន GPS និងស្ថានភាពប្រតិបត្តិការមិនទាន់ផ្ទៀងផ្ទាត់)៖\n" + "\n".join(lines),
            )
        else:
            ans = t(f"No MoC records matched '{kw}'.", f"មិនរកឃើញក្រុមហ៊ុនចុះបញ្ជី MoC សម្រាប់ '{kw}' ទេ។")
        return {
            "version": VERSION, "engine": ENGINE_NAME, "language": nlu["language"],
            "primary_intent": "directory_search", "answer": ans, "moc_results": moc,
            "provider": "deterministic", "model": None, "generation_mode": "deterministic_fallback",
            "profitability_prediction_enabled": PROFITABILITY_PREDICTION_ENABLED,
            "profile_summary": prof_wrap["derived"] | {"province": p.get("province"), "skills": p.get("skills")},
            "recommendations": [], "self_check": {"passed": True, "failure_reasons": []},
        }

    # 3c. Compare previously recommended businesses (e.g., "ប្រៀបធៀបមុខរបរទី១ និងទី២")
    pair_m = _COMPARE_PAIR_RE.search(message)
    is_cmp = nlu["is_compare"] or pair_m is not None or any(k in message.casefold() for k in ("ប្រៀបធៀប", "compare"))
    if is_cmp and len(last_recs) >= 2:
        if pair_m:
            i1 = int((pair_m.group(1) or pair_m.group(2)).translate(_KH_DIGIT))
            i2 = int((pair_m.group(3) or pair_m.group(4)).translate(_KH_DIGIT))
            picks = [last_recs[idx - 1]["business_id"] for idx in (i1, i2) if 1 <= idx <= len(last_recs)]
            if len(picks) < 2:
                picks = [r["business_id"] for r in last_recs[:2]]
        else:
            picks = [r["business_id"] for r in last_recs[: min(3, len(last_recs))]]
        cmp_res = compare_businesses_v75(business_ids=picks, profile=p)
        c1, c2 = cmp_res["comparisons"][0], cmp_res["comparisons"][1]
        n1 = c1["business_name_km"] if km else c1["business_name"]
        n2 = c2["business_name_km"] if km else c2["business_name"]
        ans = t(
            f"Comparison of #1 {n1} vs #2 {n2} (no single option is universally best):\n"
            f"- {n1}: Required ${c1['total_required_capital_usd']:,.2f} | Monthly fixed ${c1['monthly_expenses_usd']:,.2f} | Fit {c1['suitability_score']:.1f}/100 | Risk {c1['risk_level']} | Evidence {c1['evidence_level']}\n"
            f"- {n2}: Required ${c2['total_required_capital_usd']:,.2f} | Monthly fixed ${c2['monthly_expenses_usd']:,.2f} | Fit {c2['suitability_score']:.1f}/100 | Risk {c2['risk_level']} | Evidence {c2['evidence_level']}\n"
            f"Lowest capital: {cmp_res['tradeoff_highlights']['lowest_initial_capital']['business_name']}. "
            f"Best profile match: {cmp_res['tradeoff_highlights']['best_profile_match']['business_name']}.",
            f"ការប្រៀបធៀបមុខរបរទី១ ({n1}) និងទី២ ({n2}) (គ្មានជម្រើសណាល្អបំផុតជាសកលទេ)៖\n"
            f"- {n1}៖ ដើមទុនត្រូវការ ${c1['total_required_capital_usd']:,.2f} | ចំណាយថេរ ${c1['monthly_expenses_usd']:,.2f}/ខែ | ភាពសមស្រប {c1['suitability_score']:.1f}/100 | ហានិភ័យ {c1['risk_level']} | ភស្តុតាង {c1['evidence_level']}\n"
            f"- {n2}៖ ដើមទុនត្រូវការ ${c2['total_required_capital_usd']:,.2f} | ចំណាយថេរ ${c2['monthly_expenses_usd']:,.2f}/ខែ | ភាពសមស្រប {c2['suitability_score']:.1f}/100 | ហានិភ័យ {c2['risk_level']} | ភស្តុតាង {c2['evidence_level']}\n"
            f"ប្រើទុនតិចជាង៖ {cmp_res['tradeoff_highlights']['lowest_initial_capital']['business_name']} · សមស្របតាមព័ត៌មានជាង៖ {cmp_res['tradeoff_highlights']['best_profile_match']['business_name']}។",
        )
        state.setdefault("v75_history", []).append({"q": message, "a": ans})
        return {
            "version": VERSION, "engine": ENGINE_NAME, "language": nlu["language"],
            "primary_intent": "compare_businesses", "answer": ans, "comparison": cmp_res,
            "provider": "deterministic", "model": None, "generation_mode": "deterministic_fallback",
            "profitability_prediction_enabled": PROFITABILITY_PREDICTION_ENABLED,
            "profile_summary": prof_wrap["derived"] | {"province": p.get("province"), "skills": p.get("skills"), "currency": p.get("currency")},
            "recommendations": last_recs[: len(picks)], "self_check": {"passed": True, "failure_reasons": []},
        }

    # 3d. Compare Risk Intent ("តើមួយណាមានហានិភ័យតិចជាង?" / "Which one has lower risk?")
    if nlu["primary_intent"] == "compare_risk" and last_recs:
        risk_order = {"LOW": 1, "MODERATE": 2, "HIGH": 3}
        assessed = []
        for r in last_recs[:3]:
            ra = assess_business_risks(business_id=r["business_id"], profile=p)
            assessed.append((r, ra))
        assessed.sort(key=lambda pair: (risk_order.get(pair[1]["business_risk_summary"]["overall_level"], 2), pair[0]["financial_feasibility"]["total_required_capital_usd"]))
        safest_r, safest_ra = assessed[0]
        sname = safest_r["business_name_km"] if km else safest_r["business_name"]
        biz_lvl = safest_ra["business_risk_summary"]["overall_level"]
        unc_lvl = safest_ra["data_uncertainty_summary"]["overall_level"]
        top_r_names = ", ".join(rk["category"] for rk in safest_ra["risks"] if rk["level"] in ("HIGH", "MODERATE"))[:140]
        ans = t(
            f"Among your recommended options, {sname} has the lower relative documented business risk "
            f"(Business Risk: {biz_lvl} | Data Uncertainty: {unc_lvl} | Required: ${safest_r['financial_feasibility']['total_required_capital_usd']:,.2f}). "
            f"Key watch-outs: {top_r_names}. Note: SmartRobor does not compute failure probabilities; lower risk does not guarantee profit.",
            f"ក្នុងចំណោមជម្រើសដែលបានណែនាំ {sname} មានកម្រិតហានិភ័យអាជីវកម្មទាបជាងដោយប្រៀបធៀប "
            f"(ហានិភ័យអាជីវកម្ម៖ {biz_lvl} · ភាពមិនច្បាស់នៃទិន្នន័យ៖ {unc_lvl} · ដើមទុនត្រូវការ៖ ${safest_r['financial_feasibility']['total_required_capital_usd']:,.2f})។ "
            f"សម្គាល់៖ ហានិភ័យទាបជាងមិនធានាប្រាក់ចំណេញទេ សូមផ្ទៀងផ្ទាត់តម្រូវការទីផ្សារជាក់ស្តែង។",
        )
        state.setdefault("v75_history", []).append({"q": message, "a": ans})
        return {
            "version": VERSION, "engine": ENGINE_NAME, "language": nlu["language"],
            "primary_intent": "compare_risk", "answer": ans,
            "risk_assessments": [ra for _, ra in assessed],
            "lowest_risk_option": safest_r,
            "provider": "deterministic", "model": None, "generation_mode": "deterministic_fallback",
            "profitability_prediction_enabled": PROFITABILITY_PREDICTION_ENABLED,
            "profile_summary": prof_wrap["derived"] | {"province": p.get("province"), "skills": p.get("skills"), "currency": p.get("currency")},
            "recommendations": [r for r, _ in assessed], "self_check": {"passed": True, "failure_reasons": []},
        }

    # 3e. Create Business Plan / 30-Day Preparation Plan ("បង្កើតផែនការអាជីវកម្មឱ្យខ្ញុំ")
    if nlu["primary_intent"] == "create_business_plan" or any(k in message.casefold() for k in ("ផែនការអាជីវកម្ម", "action plan", "30-day", "30 day", "business plan")):
        t_ord = nlu.get("target_ordinal")
        target_rec = (
            last_recs[t_ord - 1]
            if (t_ord and 1 <= t_ord <= len(last_recs))
            else (last_recs[0] if last_recs else None)
        )
        target_bid = target_rec["business_id"] if target_rec else "it_support_service"
        plan = generate_30_day_action_plan(business_id=target_bid, profile=p, language=nlu["language"])
        bname = plan["business_name_km"] if km else plan["business_name"]
        w_lines = [
            f"- {w['theme_km'] if km else w['theme_en']}"
            for w in plan["weeks"]
        ]
        ans = t(
            f"Generated your personalized 30-day preparation plan for {bname} in {plan['province']}:\n"
            + "\n".join(w_lines)
            + "\nYou can also open the full 17-section V7 Business Plan Wizard (/ui#wizard7) for BMC, SWOT, PDF, DOCX, and Excel exports.",
            f"បានបង្កើតផែនការត្រៀមរៀបចំអាជីវកម្ម ៣០ ថ្ងៃសម្រាប់ {bname} នៅ {plan['province']}៖\n"
            + "\n".join(w_lines)
            + "\nអ្នកអាចបន្តបង្កើតផែនការ ១៧ ផ្នែកពេញលេញ (BMC, SWOT, PDF, DOCX, Excel) នៅក្នុងផ្ទាំងគម្រោង V7 (/ui#wizard7)។",
        )
        state.setdefault("v75_history", []).append({"q": message, "a": ans})
        return {
            "version": VERSION, "engine": ENGINE_NAME, "language": nlu["language"],
            "primary_intent": "create_business_plan", "answer": ans, "action_plan": plan,
            "provider": "deterministic", "model": None, "generation_mode": "deterministic_fallback",
            "profitability_prediction_enabled": PROFITABILITY_PREDICTION_ENABLED,
            "profile_summary": prof_wrap["derived"] | {"province": p.get("province"), "skills": p.get("skills"), "currency": p.get("currency")},
            "recommendations": [target_rec] if target_rec else [], "self_check": {"passed": True, "failure_reasons": []},
        }

    # 3f. Concept / Educational Definition Question
    if nlu["primary_intent"] == "concept_question":
        topic = nlu.get("concept_topic") or "general_business_knowledge"
        det_c, _ = build_concept_answer(topic=topic, question=message, language=nlu["language"], rag_items=[])
        return {
            "version": VERSION, "engine": ENGINE_NAME, "language": nlu["language"],
            "primary_intent": "concept_question", "answer": det_c,
            "provider": "deterministic", "model": None, "generation_mode": "deterministic_fallback",
            "profitability_prediction_enabled": PROFITABILITY_PREDICTION_ENABLED,
            "profile_summary": prof_wrap["derived"] | {"province": p.get("province"), "skills": p.get("skills")},
            "recommendations": [], "self_check": {"passed": True, "failure_reasons": []},
        }

    # 4. Default Multi-Stage Recommendation Flow (with Smart Minimal Clarifications on Partial Input!)
    req_n = nlu.get("requested_count")
    top_n = req_n if req_n in (1, 2, 3, 5, 10) else 5
    rec_res = recommend_v75(profile=p, top_n=top_n, include_rag_evidence=True)
    recs = rec_res["recommendations"]
    if recs:
        state["v75_last_recs"] = recs

    # Build grounded deterministic reply
    allowed_nums: set[float] = set()
    for v in (der["investment_budget_usd"], der["emergency_reserve_usd"], der["available_capital_usd"]):
        if v is not None:
            allowed_nums.add(float(v))

    lines: list[str] = []
    if der["currency_clarification_required"]:
        lines.append(rec_res["guidance_km"] if km else rec_res["guidance_en"])
    elif der["available_capital_usd"] is None:
        lines.append(t(
            "Please share your investment budget (USD or KHR) and province so I can recommend personalized, affordable business options.",
            "សូមប្រាប់ដើមទុន (USD ឬ KHR) និងខេត្តរបស់អ្នក ដើម្បីឱ្យខ្ញុំណែនាំអាជីវកម្មដែលសមស្របតាមលទ្ធភាព។",
        ))
    else:
        avail_v = der["available_capital_usd"]
        res_v = der["emergency_reserve_usd"] or 0.0
        prov_lbl = p.get("province") or t("Cambodia (province unspecified)", "កម្ពុជា (មិនទាន់បញ្ជាក់ខេត្ត)")
        erg = rec_res["empty_result_guidance"]
        owned_eq = p.get("existing_equipment") or []

        # Phase 5 Example 3: Explicitly explain requested physical business funding gap when unaffordable (e.g. $500 cafe)
        requested_prefs = p.get("preferred_categories") or []
        for pref_id in requested_prefs:
            inel_match = next((x for x in rec_res["ineligible_options"] if x["business_id"] == pref_id), None)
            if inel_match and inel_match.get("funding_gap_usd"):
                req_c = inel_match["total_required_capital_usd"]
                gap_c = inel_match["funding_gap_usd"]
                allowed_nums.update({float(req_c), float(gap_c)})
                lines.append(t(
                    f"Requested business '{inel_match['business_name']}' is currently INELIGIBLE at ${avail_v:,.2f}: modeled capital required is ${req_c:,.2f} (funding gap: ${gap_c:,.2f}). Smaller or alternative configurations are clearly separated below.",
                    f"អាជីវកម្មដែលអ្នកស្នើសុំ ({inel_match['business_name_km']}) មិនទាន់អាចបើកជាហាងពេញលេញក្នុងទុន ${avail_v:,.2f} បានទេ ព្រោះទុនសន្មតត្រូវការ ${req_c:,.2f} (ខ្វះដើមទុន ${gap_c:,.2f})។ ខាងក្រោមនេះជាជម្រើសតូចជាង ឬជម្រើសផ្សេងដែលសមស្របតាមលទ្ធភាព (ខុសពីហាងពេញលេញ)៖",
                ))

        if owned_eq:
            lines.append(t(
                f"Recognized existing resources ({', '.join(owned_eq)}): verified suitable equipment costs are deducted so only additional required capital is evaluated.",
                f"បានកត់សម្គាល់ឧបករណ៍មានស្រាប់ ({', '.join(owned_eq)})៖ ប្រព័ន្ធគណនាតែចំណាយបន្ថែមដែលនៅខ្វះប៉ុណ្ណោះ។",
            ))

        lines.append(t(
            f"Available capital: ${avail_v:,.2f} (emergency reserve ${res_v:,.2f} protected · Location: {prov_lbl} · Status: {rec_res['recommendation_status']}). Suitability scores are NOT success probabilities:",
            f"ដើមទុនប្រើប្រាស់បាន៖ ${avail_v:,.2f} (ប្រាក់បម្រុងគ្រាអាសន្ន ${res_v:,.2f} ត្រូវបានការពារ · ទីតាំង៖ {prov_lbl}) · ពិន្ទុភាពសមស្របមិនមែនជាប្រូបាប៊ីលីតេជោគជ័យទេ៖",
        ))
        if recs:
            for i, r in enumerate(recs, 1):
                nm = r["business_name_km"] if km else r["business_name"]
                rc = r["financial_feasibility"]["total_required_capital_usd"]
                ded_v = r["financial_feasibility"].get("existing_equipment_deduction_usd", 0.0)
                sc = r["suitability_score"]
                evl = r["evidence_assessment"]["level"]
                allowed_nums.update({float(rc), float(sc)})
                ded_s = (f" (saved ${ded_v:,.0f} owned equip)" if not km else f" (កាត់ឧបករណ៍ស្រាប់ ${ded_v:,.0f})") if ded_v > 0 else ""
                lines.append(t(
                    f"{i}. {nm} ({r['category']} · {r['operating_configuration']}) — Required: ${rc:,.2f}{ded_s} | Fit: {sc:.1f}/100 | Evidence: {evl} | Risk: {r['risk_assessment']['business_risk_summary']['overall_level']}",
                    f"{i}. {nm} ({r['category']}) — ដើមទុនត្រូវការបន្ថែម៖ ${rc:,.2f}{ded_s} | ភាពសមស្រប៖ {sc:.1f}/100 | ភស្តុតាង៖ {evl} | ហានិភ័យ៖ {r['risk_assessment']['business_risk_summary']['overall_level']}",
                ))
        elif erg["reason_en"]:
            lines.append(erg["reason_km"] if km else erg["reason_en"])
            for act in (erg["suggested_next_actions_km"] if km else erg["suggested_next_actions_en"])[:3]:
                lines.append(f"- {act}")

        # Low-budget or missing-resource clarification (Phase 5 Examples 1 & 4)
        if avail_v <= 300 and not owned_eq:
            lines.append(t(
                "Helpful question: Do you already own a computer, smartphone, motorbike, or specific skills that you can use to start a business?",
                "សំណួរបន្ថែម៖ តើអ្នកមានកុំព្យូទ័រ ទូរស័ព្ទ ឬជំនាញអ្វីខ្លះ ដែលអាចប្រើសម្រាប់ចាប់ផ្តើមអាជីវកម្មបាន?",
            ))
        else:
            missing_qs = prof_wrap["missing_high_impact_questions"]
            if missing_qs:
                q_texts = [q["question_km"] if km else q["question_en"] for q in missing_qs[:2]]
                lines.append(t("To personalize further: ", "ដើម្បីណែនាំឱ្យកាន់តែចំគោលដៅ៖ ") + " ".join(q_texts))

    det_text = "\n".join(lines)

    # Optional grounded Ollama qwen3:4b polishing with Phase 10/13 self-check validation
    provider = "deterministic"
    used_model = None
    gen_mode = "deterministic_fallback"
    llm_latency_ms = None
    fallback_reason = None
    candidate = det_text

    if use_llm:
        llm_prompt = (
            "You are SmartRobor AI V7.5, a trustworthy Cambodian business advisor.\n"
            f"User message: {message}\n"
            f"Language: {'Khmer' if km else 'English'}\n"
            "STRICT GROUNDING RULES:\n"
            "- Keep EVERY dollar number, business name, and score identical to the verified engine output below.\n"
            "- NEVER guarantee profit, invent citations, or fabricate market prices.\n"
            f"Verified deterministic output:\n{det_text}\n"
        )
        llm_out = generate_structured_answer(
            prompt=llm_prompt,
            language=nlu["language"],
            model=model,
            fallback_text=det_text,
        )
        llm_latency_ms = llm_out.get("latency_ms")
        fallback_reason = llm_out.get("fallback_reason")
        if llm_out["generation_mode"] == "llm":
            candidate = llm_out["text"]
            provider = "ollama"
            used_model = llm_out["model"]
            gen_mode = "llm"

    checked = validate_and_finalize_response(
        candidate_text=candidate,
        deterministic_fallback=det_text,
        language=nlu["language"],
        allowed_numbers=allowed_nums,
        expected_province=p.get("province"),
        excluded_categories=p.get("excluded_categories") or None,
        is_llm_output=(gen_mode == "llm"),
        retry_fn=None,
    )
    final_text = checked["text"]
    if checked["fell_back_to_deterministic"] and gen_mode == "llm":
        provider = "deterministic"
        used_model = None
        gen_mode = "deterministic_fallback"
        fallback_reason = "self_check_rejected:" + ",".join(checked["failure_reasons"])

    state.setdefault("v75_history", []).append({"q": message, "a": final_text})
    state["v75_history"] = state["v75_history"][-30:]

    return {
        "version": VERSION,
        "engine": ENGINE_NAME,
        "language": nlu["language"],
        "primary_intent": "recommend",
        "answer": final_text,
        "provider": provider,
        "model": used_model,
        "generation_mode": gen_mode,
        "llm_latency_ms": llm_latency_ms,
        "fallback_reason": fallback_reason,
        "profitability_prediction_enabled": PROFITABILITY_PREDICTION_ENABLED,
        "profile_summary": prof_wrap["derived"] | {
            "investment_budget": p.get("investment_budget"),
            "emergency_reserve": p.get("emergency_reserve"),
            "currency": p.get("currency"),
            "province": p.get("province"),
            "skills": p.get("skills"),
            "existing_equipment": p.get("existing_equipment"),
            "premises": p.get("premises"),
            "excluded_categories": p.get("excluded_categories"),
        },
        "recommendation_status": rec_res["recommendation_status"],
        "empty_result_guidance": rec_res["empty_result_guidance"],
        "missing_high_impact_questions": prof_wrap["missing_high_impact_questions"],
        "recommendations": recs,
        "conditional_options": rec_res["conditional_options"],
        "rag_evidence": rec_res["rag_evidence"],
        "self_check": {
            "passed": checked["self_check_passed"],
            "status": checked["self_check_status"],
            "failure_reasons": checked["failure_reasons"],
            "fell_back_to_deterministic": checked["fell_back_to_deterministic"],
        },
    }
