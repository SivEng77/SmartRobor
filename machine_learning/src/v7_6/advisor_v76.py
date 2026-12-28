"""Phases 7, 8, 12, 13, 14 & 15: SmartRobor AI V7.6.0 Conversational Business Advisor.

Full end-to-end conversational pipeline:
  User message
  -> Khmer/Bilingual Normalization (`khmer_nlp.py`)
  -> Structured Entity Extraction (`entity_extractor.py`)
  -> Hybrid 36-Intent & Multi-Intent Classification (`intent_router.py`)
  -> 5-Layer Session Memory Read (`memory_v76.py`)
  -> Short Follow-Up & Ordinal Reference Resolution (all 14 Phase-7 Khmer examples)
  -> Clarification Gate (only asks the single most helpful missing question)
  -> Authoritative Deterministic Tool Execution:
     * V7.5.1 Personalized Recommendation Engine (`recommend_v75`, Issue A fixed)
     * Multi-Criteria Business Comparison (`compare_businesses_v75`)
     * 12-Category Risk Assessment (`assess_business_risks`)
     * 30-Day Action Plan & V7 17-Section Business Plan Handoff (`generate_30_day_action_plan`)
     * Exact Decimal Financial Q&A (unit-price * volume * operating_days, rent/sales % what-if, break-even, payback, runway)
     * Separate MoC Company Registry Search (`search_moc_intelligence`) & OSM Market Analysis (`analyze_location_market`)
     * Advanced RRF Hybrid RAG (`search_rag_v76`) + Bilingual Financial Glossary (`glossary.py`)
  -> Optional Local Ollama `qwen3:4b` Natural Khmer Polishing (preserving all exact numbers)
  -> Content-Inspecting Claim Verification & Hallucination Prevention Gate (`claim_verifier.py`)
  -> Safe 5-Layer Memory Commit (permanent updates vs non-destructive temporary hypotheticals)
"""

from __future__ import annotations

import copy
import re
import time
from decimal import Decimal as D, ROUND_HALF_UP
from typing import Any, Literal

from src.v7_3.llm_service import BASELINE_MODEL, generate_structured_answer
from src.v7_5.catalog import build_v75_opportunities, get_opportunity_by_id as opportunity_by_id
from src.v7_5.engine import recommend_v75
from src.v7_5.financial_scenarios import compute_v75_financial_scenarios, run_v75_what_if
from src.v7_5.location_market import analyze_location_market, search_moc_intelligence
from src.v7_5.risk_compare_plan import (
    assess_business_risks,
    compare_businesses_v75,
    generate_30_day_action_plan,
)
from src.v7_6 import ENGINE_NAME, PROFITABILITY_PREDICTION_ENABLED, VERSION
from src.v7_6.claim_verifier import validate_response_for_hallucinations, verify_claim_against_content
from src.v7_6.glossary import lookup_glossary_term
from src.v7_6.independent_finance_ref import independent_monthly_revenue_calc
from src.v7_6.intent_router import classify_intents_v76
from src.v7_6.memory_v76 import (
    append_turn_v76,
    apply_slot_updates_v76,
    clear_financial_fields_v76,
    get_memory_v76,
    record_recommendations_v76,
    reset_memory_v76,
    return_to_confirmed_scenario_v76,
    summarize_memory_v76,
)
from src.v7_6.rag_v76 import search_rag_v76

ResponseMode = Literal["concise", "detailed", "beginner", "research"]

_PAIR_ORDINAL_RE = re.compile(
    r"(?:ទី\s*([1-5])|(?:#|option|number)\s*([1-5]))\s*(?:និង|ហើយនិង|and|vs\.?|&)\s*(?:ទី\s*([1-5])|(?:#|option|number)\s*([1-5]))",
    re.I,
)
_SINGLE_ORDINAL_RE = re.compile(r"(?:មួយទី|ជម្រើសទី|ទី|#\s*|option\s+|number\s+)([1-5])\b", re.I)
_TWO_THOSE_RE = re.compile(r"ពីរនោះ|ពីរដំបូង|both\s+of\s+them|those\s+two|first\s+two|top\s*2", re.I)


def _fmt_money(amount: float | int | D, currency: str = "USD") -> str:
    val = D(str(amount)).quantize(D("1") if currency == "KHR" else D("0.01"), rounding=ROUND_HALF_UP)
    if currency == "KHR":
        return f"{int(val):,} រៀល (KHR)"
    return f"${val:,.2f} USD" if val != int(val) else f"${int(val):,} USD"


def _resolve_target_businesses(
    normalized_text: str,
    slots: dict[str, Any],
    mem: dict[str, Any],
) -> tuple[list[str], str | None]:
    """Resolve ordinal/pronoun follow-ups ('មួយទី១', 'ប្រៀបធៀបពីរនោះ', 'អាជីវកម្មនេះ') against session memory."""
    last_recs = mem["recommendation_memory"]["last_recommendations"]
    rec_ids = [r["business_id"] for r in last_recs]
    ctx = mem["conversation_context"]

    # 1. Explicit pair ("ទី 1 និង ទី 2")
    pm = _PAIR_ORDINAL_RE.search(normalized_text)
    if pm and len(rec_ids) >= 2:
        i1 = int(pm.group(1) or pm.group(2)) - 1
        i2 = int(pm.group(3) or pm.group(4)) - 1
        if 0 <= i1 < len(rec_ids) and 0 <= i2 < len(rec_ids) and i1 != i2:
            return [rec_ids[i1], rec_ids[i2]], "ordinal_pair"

    # 2. "ប្រៀបធៀបពីរនោះ" / "those two" / "first two"
    if _TWO_THOSE_RE.search(normalized_text) and len(rec_ids) >= 2:
        return rec_ids[:2], "top_two_reference"

    # 3. Single ordinal ("មួយទី 1", "ជម្រើសទី 2")
    sm = _SINGLE_ORDINAL_RE.search(normalized_text)
    if sm and rec_ids:
        idx = int(sm.group(1)) - 1
        if 0 <= idx < len(rec_ids):
            return [rec_ids[idx]], f"ordinal_{idx + 1}"

    # 4. Explicit category/business name mentioned in utterance
    all_opps = build_v75_opportunities()
    low = normalized_text.casefold()
    explicit_ids: list[str] = []
    for cat in slots.get("preferred_categories") or []:
        if opportunity_by_id(cat) is not None and cat not in explicit_ids:
            explicit_ids.append(cat)
    for opp in all_opps:
        if opp["business_id"] in explicit_ids:
            continue
        if opp["name_en"].casefold() in low or opp["name_km"] in normalized_text:
            explicit_ids.append(opp["business_id"])
    if explicit_ids:
        return explicit_ids[:3], "explicit_business_name"

    # 5. Active business from conversation context or top-1 from last recommendations
    if ctx.get("active_business_id"):
        return [ctx["active_business_id"]], "active_business_context"
    if rec_ids:
        return [rec_ids[0]], "top_1_fallback"
    return [], None


def _build_v75_profile_payload(eff: dict[str, Any], lang: str) -> dict[str, Any]:
    """Map V7.6 5-layer profile dict cleanly into UserProfileV75 compatible payload."""
    payload: dict[str, Any] = {
        "preferred_language": "km" if lang == "km" else "en",
    }
    direct_keys = (
        "investment_budget",
        "emergency_reserve",
        "currency",
        "province",
        "district",
        "commune",
        "premises",
        "business_experience_years",
        "available_hours_per_week",
        "expected_monthly_income",
        "risk_tolerance",
        "work_commitment",
        "skills",
        "lacked_skills",
        "existing_equipment",
        "preferred_categories",
        "excluded_categories",
        "business_modes",
    )
    for k in direct_keys:
        if eff.get(k) is not None:
            payload[k] = eff[k]
    return payload


def _suggested_followups(
    km: bool,
    primary_intent: str,
    recs: list[dict[str, Any]],
    active_biz: dict[str, Any] | None,
) -> list[str]:
    """Generate contextual clickable follow-up chips for the dashboard UI."""
    if recs:
        b1 = (recs[0].get("business_name_km") or recs[0].get("name_km") or recs[0]["business_id"]) if km else (recs[0].get("business_name") or recs[0].get("name_en") or recs[0]["business_id"])
        if km:
            out = [
                f"ចង់ដឹងលម្អិតពី {b1}",
                "ប្រៀបធៀបពីរនោះ" if len(recs) >= 2 else "មានមុខរបរផ្សេងទៀតទេ?",
                "មួយណាមានហានិភ័យតិចជាង?",
                "បើថ្លៃជួលឡើង ២០% វិញ?",
                "បង្កើតផែនការ ៣០ ថ្ងៃ",
            ]
        else:
            out = [
                f"Tell me more about {b1}",
                "Compare the top 2" if len(recs) >= 2 else "Show other options",
                "Which one has lower risk?",
                "What if rent increases by 20%?",
                "Create a 30-day action plan",
            ]
        return out[:5]
    if active_biz:
        if km:
            return [
                "តើមានហានិភ័យអ្វីខ្លះ?",
                "បើថ្លៃជួលឡើង ២០% វិញ?",
                "ប៉ុន្មានខែរួចដើម?",
                "បង្កើតផែនការ ៣០ ថ្ងៃ",
            ]
        return [
            "What are the main risks?",
            "What if rent increases by 20%?",
            "What is the payback period?",
            "Create a 30-day action plan",
        ]
    if km:
        return [
            "ខ្ញុំមានដើមទុន ៣០០០ ដុល្លារ នៅភ្នំពេញ គួររកស៊ីអ្វី?",
            "ខ្ញុំមាន ៣០០ ដុល្លារ និងមានកុំព្យូទ័ររួចហើយ",
            "ទុនបង្វិលមានន័យដូចម្តេច?",
            "ខ្ញុំលក់កាហ្វេមួយកែវ ៥០០០ រៀល មួយថ្ងៃលក់បាន ៥០ កែវ មួយខែរកបានប៉ុន្មាន?",
        ]
    return [
        "I have $3,000 in Phnom Penh, what business should I start?",
        "I have $300 and already own a laptop",
        "What is working capital?",
        "Compare coffee shop and clothing shop",
    ]


def _format_recs_answer(
    res: dict[str, Any],
    *,
    km: bool,
    mode: ResponseMode,
    is_hypothetical: bool,
    corrections: list[dict[str, Any]],
    extra_risk_note: str = "",
) -> str:
    """Format natural, clear Cambodian business consultation text matching the selected response mode."""
    recs = res["recommendations"]
    conds = res.get("conditional_alternatives") or []
    avail = res["profile_validation"]["derived"]["available_capital_usd"]
    bud = res["profile_validation"]["derived"]["investment_budget_usd"]
    resv = res["profile_validation"]["derived"]["emergency_reserve_usd"]
    prov = res["profile_validation"]["profile"].get("province") or ("កម្ពុជា" if km else "Cambodia")

    lines: list[str] = []
    if corrections:
        c = corrections[0]
        if km:
            lines.append(f"បានកែសម្រួលព័ត៌មានរួចរាល់ ({c['field']}: {c['old']} → {c['new']})។")
        else:
            lines.append(f"Profile updated ({c['field']}: {c['old']} -> {c['new']}).")
    if is_hypothetical:
        lines.append(
            "សេណារីយ៉ូសាកល្បង (មិនបានផ្លាស់ប្តូរព័ត៌មានដើមរបស់អ្នកទេ)៖"
            if km else
            "Hypothetical scenario (your confirmed profile was NOT overwritten):"
        )

    if not recs:
        erg = res["empty_result_guidance"]
        lines.append(erg["reason_km"] if km else erg["reason_en"])
        if conds:
            lines.append("ជម្រើសជិតបំផុតប្រសិនបើមានដើមទុនបន្ថែម៖" if km else "Closest conditional options if capital increases:")
            for c in conds[:3]:
                nm = (c.get("business_name_km") or c.get("name_km") or c["business_id"]) if km else (c.get("business_name") or c.get("name_en") or c["business_id"])
                req_c = c.get("total_required_capital_usd") or (c.get("financial_feasibility") or {}).get("total_required_capital_usd") or 0
                gap_c = c.get("funding_gap_usd") or (c.get("financial_feasibility") or {}).get("funding_gap_usd") or 0
                lines.append(
                    f"• {nm} — ត្រូវការដើមទុនសរុប ≈ ${req_c:,.0f} (ខ្វះ ${gap_c:,.0f})"
                    if km else
                    f"• {nm} — Est. required capital ${req_c:,.0f} (funding gap ${gap_c:,.0f})"
                )
        q_clar = erg.get("clarification_question_km" if km else "clarification_question_en")
        if q_clar:
            lines.append(q_clar)
        return "\n".join(lines)

    if km:
        lines.append(
            f"ផ្អែកលើដើមទុនវិនិយោគ ${bud:,.0f} (ដកប្រាក់បម្រុង ${resv:,.0f} → ដើមទុនអាចប្រើបាន ${avail:,.0f}) "
            f"នៅ{prov} ខាងក្រោមនេះជាជម្រើសអាជីវកម្មសមស្របចំនួន {len(recs)}៖"
        )
    else:
        lines.append(
            f"Based on ${bud:,.0f} budget (minus ${resv:,.0f} emergency reserve → ${avail:,.0f} available capital) "
            f"in {prov}, here are {len(recs)} financially eligible recommendations:"
        )

    for idx, r in enumerate(recs, 1):
        b_km = r.get("business_name_km") or r.get("name_km") or r["business_id"]
        b_en = r.get("business_name") or r.get("name_en") or r["business_id"]
        nm = f"{b_km} ({b_en})" if km else f"{b_en} ({b_km})"
        ff = r["financial_feasibility"]
        req = ff["total_required_capital_usd"]
        sc = r["suitability_score"]
        rk = (r.get("risk_assessment") or {}).get("overall_level") or (r.get("risk_assessment") or {}).get("overall_risk_level") or "MODERATE"
        if mode == "concise":
            lines.append(
                f"{idx}. {nm} — ដើមទុន ≈ ${req:,.0f} | ពិន្ទុភាពសមស្រប {sc:.1f}/100 | ហានិភ័យ៖ {rk}"
                if km else
                f"{idx}. {nm} — Est. capital ${req:,.0f} | Suitability {sc:.1f}/100 | Risk: {rk}"
            )
        else:
            st = ff["startup_cost_usd"]
            wc = ff["working_capital_usd"]
            ev = (r.get("evidence_assessment") or {}).get("evidence_quality") or r.get("evidence_quality") or "ILLUSTRATIVE_ASSUMPTION"
            if km:
                lines.append(
                    f"{idx}. {nm}\n"
                    f"   • ដើមទុនត្រូវការសរុប ≈ ${req:,.0f} (ចាប់ផ្តើម ${st:,.0f} + ទុនបង្វិល ${wc:,.0f}) | ពិន្ទុភាពសមស្រប {sc:.1f}/100 (មិនមែនជាប្រូបាប៊ីលីតេជោគជ័យទេ)\n"
                    f"   • កម្រិតហានិភ័យ៖ {rk} | ប្រភពប៉ាន់ស្មាន៖ {ev}"
                )
            else:
                lines.append(
                    f"{idx}. {nm}\n"
                    f"   • Est. total capital ${req:,.0f} (startup ${st:,.0f} + working capital ${wc:,.0f}) | Suitability {sc:.1f}/100 (NOT a probability of success)\n"
                    f"   • Risk level: {rk} | Evidence quality: {ev}"
                )
            if mode == "research":
                cov_pct = r.get("evidence_coverage_pct", 0)
                lines.append(
                    f"   • [Research] Evidence coverage: {cov_pct}% | Claims verified: {r['claim_verification']['supported_claims']}/{r['claim_verification']['verifiable_claims']}"
                )

    if extra_risk_note:
        lines.append("\n" + extra_risk_note)

    if mode == "beginner":
        lines.append(
            "\nចំណាំសម្រាប់អ្នកចាប់ផ្តើមដំបូង៖ តួលេខដើមទុនខាងលើជាការប៉ាន់ស្មានគំរូ សូមសួរតម្លៃជួល និងតម្លៃទំនិញជាក់ស្តែងនៅមូលដ្ឋានមុនសម្រេចចិត្ត។ ប្រាក់បម្រុងបន្ទាន់របស់អ្នកមិនត្រូវបានដកយកមកប្រើទេ។"
            if km else
            "\nBeginner note: Startup costs above are illustrative estimates — please verify actual local rent and supplier quotes before investing. Your emergency reserve remains untouched."
        )
    else:
        lines.append(
            "\nសម្គាល់៖ ពិន្ទុភាពសមស្របមិនមែនជាប្រូបាប៊ីលីតេនៃប្រាក់ចំណេញទេ (ការព្យាករណ៍ប្រាក់ចំណេញត្រូវបានបិទ)។ អ្នកអាចសួរបន្តដូចជា «ប្រៀបធៀបពីរនោះ» ឬ «មួយណាមានហានិភ័យតិចជាង?»។"
            if km else
            "\nNote: Suitability scores are not probabilities of profit (startup profitability prediction is disabled). Ask 'compare the top 2' or 'which has lower risk?' to explore further."
        )
    return "\n".join(lines)


def _handle_khmer_financial_qa(
    slots: dict[str, Any],
    mem: dict[str, Any],
    *,
    km: bool,
    primary_intent: str,
    eff_profile: dict[str, Any],
    target_biz_id: str | None,
) -> dict[str, Any]:
    """Phase 14: Exact Decimal financial Q&A (unit-price * daily-volume * days, what-if, break-even, payback, runway)."""
    ctx = mem["conversation_context"]
    claims: list[dict[str, Any]] = []

    # Case 0A: Multi-item remaining capital calculation ("ដើមទុន 3000 USD ប្រាក់បម្រុង 500 USD ចំណាយទិញសម្ភារៈ 800 USD" -> 1,700 USD)
    if slots.get("equipment_spending") is not None:
        bud_v = D(str(eff_profile.get("investment_budget") or slots.get("investment_budget") or 0))
        res_v = D(str(eff_profile.get("emergency_reserve") or slots.get("emergency_reserve") or 0))
        eq_v = D(str(slots["equipment_spending"]))
        cur = slots.get("currency") or eff_profile.get("currency") or "USD"
        avail_after_res = bud_v - res_v
        rem_cap = avail_after_res - eq_v
        detail = {
            "investment_budget": float(bud_v),
            "emergency_reserve": float(res_v),
            "available_before_equipment": float(avail_after_res),
            "equipment_spending": float(eq_v),
            "remaining_capital": float(rem_cap),
            "currency": cur,
        }
        if km:
            ans = (
                f"ការគណនាដើមទុននៅសល់ (គណនាដោយ Decimal)៖\n"
                f"• ដើមទុនសរុប៖ {_fmt_money(bud_v, cur)}\n"
                f"• ដកប្រាក់បម្រុងគ្រាអាសន្ន៖ -{_fmt_money(res_v, cur)} (ការពារដាច់ដោយឡែក)\n"
                f"• ដកចំណាយទិញសម្ភារៈ៖ -{_fmt_money(eq_v, cur)}\n"
                f"• **ដើមទុននៅសល់សម្រាប់ទុនបង្វិល និងចំណាយផ្សេងៗ៖ {_fmt_money(rem_cap, cur)}**"
            )
        else:
            ans = (
                f"Remaining Capital Calculation (exact Decimal engine):\n"
                f"• Total budget: {_fmt_money(bud_v, cur)}\n"
                f"• Minus emergency reserve: -{_fmt_money(res_v, cur)} (protected)\n"
                f"• Minus equipment purchase: -{_fmt_money(eq_v, cur)}\n"
                f"• **Remaining capital: {_fmt_money(rem_cap, cur)}**"
            )
        claims.append(
            verify_claim_against_content(
                {
                    "claim_text": f"Remaining capital = {float(rem_cap)} {cur} ({float(bud_v)} - {float(res_v)} - {float(eq_v)}).",
                    "source_id": "deterministic_decimal_engine",
                    "claim_type": "financial_derivation",
                    "geographic_coverage": "Cambodia",
                    "supporting_field": "remaining_capital",
                },
                context_data={"expected_value": float(rem_cap)},
            )
        )
        return {"answer": ans, "financial_detail": detail, "claims": claims}

    # Case 0B: Current available capital / profile balance inquiry ("តើឥឡូវខ្ញុំមានដើមទុនប្រើប្រាស់ប៉ុន្មាន?")
    if (
        slots.get("selling_price") is None
        and slots.get("rent_increase_pct") is None
        and slots.get("sales_decrease_pct") is None
        and slots.get("extra_monthly_expense") is None
        and primary_intent == "FINANCIAL_CALCULATION"
        and eff_profile.get("investment_budget") is not None
    ):
        bud_v = D(str(eff_profile.get("investment_budget") or 0))
        res_v = D(str(eff_profile.get("emergency_reserve") or 0))
        avail_v = bud_v - res_v
        cur = eff_profile.get("currency") or "USD"
        prov_v = eff_profile.get("province") or ("មិនទាន់កំណត់" if km else "not specified")
        sk_v = ", ".join(eff_profile.get("skills") or []) or ("មិនទាន់កំណត់" if km else "none")
        eq_v = ", ".join(eff_profile.get("existing_equipment") or []) or ("មិនទាន់កំណត់" if km else "none")
        prem_v = eff_profile.get("premises") or ("មិនទាន់កំណត់" if km else "not specified")
        detail = {
            "investment_budget": float(bud_v),
            "emergency_reserve": float(res_v),
            "available_capital": float(avail_v),
            "currency": cur,
            "province": eff_profile.get("province"),
            "skills": list(eff_profile.get("skills") or []),
            "existing_equipment": list(eff_profile.get("existing_equipment") or []),
            "premises": eff_profile.get("premises"),
        }
        if km:
            ans = (
                f"សង្ខេបដើមទុនដែលបានបញ្ជាក់បច្ចុប្បន្នរបស់អ្នក (គណនាដោយ Decimal)៖\n"
                f"• ដើមទុនវិនិយោគសរុប៖ {_fmt_money(bud_v, cur)}\n"
                f"• ប្រាក់បម្រុងគ្រាអាសន្ន៖ {_fmt_money(res_v, cur)} (មិនប៉ះពាល់)\n"
                f"• **ដើមទុនប្រើប្រាស់បានបច្ចុប្បន្ន៖ {_fmt_money(avail_v, cur)}**\n"
                f"• ព័ត៌មានរក្សាទុក៖ ខេត្ត={prov_v} | ជំនាញ={sk_v} | ឧបករណ៍={eq_v} | ទីតាំង={prem_v}"
            )
        else:
            ans = (
                f"Your Current Confirmed Capital Summary (exact Decimal engine):\n"
                f"• Confirmed investment budget: {_fmt_money(bud_v, cur)}\n"
                f"• Emergency reserve: {_fmt_money(res_v, cur)} (protected)\n"
                f"• **Available investment capital: {_fmt_money(avail_v, cur)}**\n"
                f"• Preserved profile: province={prov_v} | skills={sk_v} | equipment={eq_v} | premises={prem_v}"
            )
        claims.append(
            verify_claim_against_content(
                {
                    "claim_text": f"Available capital = {float(avail_v)} {cur} ({float(bud_v)} - {float(res_v)}).",
                    "source_id": "deterministic_decimal_engine",
                    "claim_type": "financial_derivation",
                    "geographic_coverage": "Cambodia",
                    "supporting_field": "available_capital",
                },
                context_data={"expected_value": float(avail_v)},
            )
        )
        return {"answer": ans, "financial_detail": detail, "claims": claims}

    # Case 0C: Extra monthly expense what-if (e.g. "បើខ្ញុំចំណាយលើការផ្សព្វផ្សាយ 100 USD ក្នុងមួយខែ?")
    if slots.get("extra_monthly_expense") is not None:
        extra = D(str(slots["extra_monthly_expense"]))
        cur = slots.get("currency") or eff_profile.get("currency") or "USD"
        biz_id_ex = target_biz_id or ctx.get("active_business_id") or "cafe"
        if opportunity_by_id(biz_id_ex) is None:
            biz_id_ex = "cafe"
        fin_ex = compute_v75_financial_scenarios(
            business_id=biz_id_ex,
            investment_budget=float(eff_profile.get("investment_budget") or 3000.0),
            emergency_reserve=float(eff_profile.get("emergency_reserve") or 500.0),
            premises=eff_profile.get("premises") if eff_profile.get("premises") in ("rent", "own", "home", "mobile", "online") else "rent",
            currency=cur if cur in ("USD", "KHR") else "USD",
        )
        sc_b = fin_ex["scenarios"]["base"]
        base_fix = D(str(sc_b["monthly_fixed_costs"]["amount"] if isinstance(sc_b["monthly_fixed_costs"], dict) else sc_b["monthly_fixed_costs"]))
        base_op = D(str(sc_b["net_operating_profit"]["amount"] if isinstance(sc_b["net_operating_profit"], dict) else sc_b["net_operating_profit"]))
        new_fix = base_fix + extra
        new_op = base_op - extra
        detail = {
            "business_id": biz_id_ex,
            "extra_monthly_expense": float(extra),
            "base_monthly_fixed": float(base_fix),
            "new_monthly_fixed": float(new_fix),
            "base_operating_profit": float(base_op),
            "new_operating_profit": float(new_op),
            "currency": cur,
        }
        if km:
            ans = (
                f"សេណារីយ៉ូសាកល្បងបន្ថែមចំណាយប្រចាំខែ {_fmt_money(extra, cur)} (មិនផ្លាស់ប្តូរព័ត៌មានដើម)៖\n"
                f"• ចំណាយថេរប្រចាំខែ៖ {_fmt_money(base_fix, cur)} → {_fmt_money(new_fix, cur)}\n"
                f"• ប្រាក់ចំណេញប្រតិបត្តិការគំរូ៖ {_fmt_money(base_op, cur)} → {_fmt_money(new_op, cur)}\n"
                f"• ចំណាំ៖ ការបន្ថែមចំណាយថេរប្រចាំខែនឹងបង្កើនចំណុចរួចថ្លៃដើមប្រចាំខែ។"
            )
        else:
            ans = (
                f"Hypothetical Extra Monthly Expense (+{_fmt_money(extra, cur)}/mo, confirmed profile preserved):\n"
                f"• Monthly fixed costs: {_fmt_money(base_fix, cur)} → {_fmt_money(new_fix, cur)}\n"
                f"• Modeled operating profit: {_fmt_money(base_op, cur)} → {_fmt_money(new_op, cur)}"
            )
        return {"answer": ans, "financial_detail": detail, "claims": claims}

    # Case 1: Unit price * daily sales volume (+ optional unit cost & fixed costs -> gross contribution & net operating profit!)
    if slots.get("selling_price") is not None and slots.get("daily_sales_volume") is not None:
        up = float(slots["selling_price"])
        vol = float(slots["daily_sales_volume"])
        days = int(slots["operating_days_per_month"]) if slots.get("operating_days_per_month") else 26
        assumed_days = slots.get("operating_days_per_month") is None
        cur = slots.get("currency") or "KHR"
        calc = independent_monthly_revenue_calc(
            unit_price=up,
            daily_units=vol,
            operating_days=days,
            currency=cur,
        )
        uc = slots.get("unit_cost")
        fixed_c = slots.get("operating_expenses") or slots.get("monthly_rent")
        var_cost_mo: float | None = None
        gross_contrib: float | None = None
        net_op_prof: float | None = None
        if uc is not None:
            vc_d = (D(str(uc)) * D(str(vol)) * D(str(days))).quantize(D("0.01"), rounding=ROUND_HALF_UP)
            gc_d = (D(str(calc["monthly_revenue"])) - vc_d).quantize(D("0.01"), rounding=ROUND_HALF_UP)
            var_cost_mo = float(vc_d)
            gross_contrib = float(gc_d)
            calc["unit_cost"] = float(uc)
            calc["monthly_variable_cost"] = var_cost_mo
            calc["gross_contribution"] = gross_contrib
            if fixed_c is not None:
                np_d = (gc_d - D(str(fixed_c))).quantize(D("0.01"), rounding=ROUND_HALF_UP)
                net_op_prof = float(np_d)
                calc["fixed_operating_expenses"] = float(fixed_c)
                calc["net_operating_profit"] = net_op_prof

        calc["ambiguous_unit_cost_or_price"] = bool(slots.get("ambiguous_unit_cost_or_price"))
        ctx["last_financial_calc"] = {
            "unit_price": up,
            "unit_cost": uc,
            "daily_units": vol,
            "operating_days": days,
            "currency": cur,
            "monthly_revenue": calc["monthly_revenue"],
            "monthly_variable_cost": var_cost_mo,
            "gross_contribution": gross_contrib,
            "fixed_operating_expenses": fixed_c,
            "net_operating_profit": net_op_prof,
            "monthly_rent": eff_profile.get("monthly_rent"),
            "business_id": target_biz_id,
        }
        rev_str = _fmt_money(calc["monthly_revenue"], cur)
        daily_str = _fmt_money(calc["daily_revenue"], cur)
        up_str = _fmt_money(up, cur)
        if km:
            day_note = f"សន្មតបើកលក់ {days} ថ្ងៃក្នុងមួយខែ (អ្នកអាចប្រាប់ចំនួនថ្ងៃជាក់ស្តែងបាន)" if assumed_days else f"បើកលក់ {days} ថ្ងៃក្នុងមួយខែ"
            extra_pl = ""
            if var_cost_mo is not None and gross_contrib is not None:
                extra_pl += (
                    f"\n• ចំណាយប្រែប្រួលប្រចាំខែ ({_fmt_money(uc, cur)} × {vol:g} × {days}) = **{_fmt_money(var_cost_mo, cur)}**"
                    f"\n• ប្រាក់ចំណេញដុលមុនចំណាយថេរ (Gross Contribution) = **{_fmt_money(gross_contrib, cur)}**"
                )
            if net_op_prof is not None:
                extra_pl += (
                    f"\n• ចំណាយថេរប្រចាំខែ = {_fmt_money(fixed_c, cur)}"
                    f"\n• **ប្រាក់ចំណេញប្រតិបត្តិការសុទ្ធ (Net Operating Profit) = {_fmt_money(net_op_prof, cur)}**"
                )
            ans = (
                f"ការគណនាចំណូលលក់ប្រចាំខែ (គណនាដោយម៉ាស៊ីនគណិតវិទ្យា Decimal)៖\n"
                f"• ចំណូលប្រចាំថ្ងៃ = {up_str} × {vol:g} = {daily_str}\n"
                f"• ចំណូលលក់ប្រចាំខែ = {daily_str} × {days} ថ្ងៃ = **{rev_str}**{extra_pl}\n"
                f"• ការសន្មត៖ {day_note}\n"
                f"• សម្គាល់សំខាន់៖ នេះគឺជា **ចំណូលលក់សរុប (Revenue)** មិនទាន់ជា **ប្រាក់ចំណេញសុទ្ធ (Net Profit)** ទេ — SmartRobor មិនប្រឌិតចំណាយដែលអ្នកមិនបានបញ្ជាក់ឡើយ។"
            )
        else:
            day_note = f"assuming {days} operating days/month (you can specify your exact days)" if assumed_days else f"for {days} operating days/month"
            extra_pl = ""
            if var_cost_mo is not None and gross_contrib is not None:
                extra_pl += (
                    f"\n• Monthly variable cost ({_fmt_money(uc, cur)} × {vol:g} × {days}) = **{_fmt_money(var_cost_mo, cur)}**"
                    f"\n• Gross contribution before fixed costs = **{_fmt_money(gross_contrib, cur)}**"
                )
            if net_op_prof is not None:
                extra_pl += (
                    f"\n• Monthly fixed operating expenses = {_fmt_money(fixed_c, cur)}"
                    f"\n• **Net operating profit = {_fmt_money(net_op_prof, cur)}**"
                )
            amb_note = (
                f"\n• Clarification needed: You wrote 'costs {up_str}' — if {up_str} is the **selling price**, monthly revenue is **{rev_str}** (NOT profit). If {up_str} is your **production/purchase cost**, then {rev_str} is monthly variable cost; please share your selling price."
                if slots.get("ambiguous_unit_cost_or_price")
                else ""
            )
            ans = (
                f"Monthly Sales Revenue Calculation (exact Decimal engine):\n"
                f"• Daily revenue = {up_str} × {vol:g} = {daily_str}\n"
                f"• Monthly revenue = {daily_str} × {days} days = **{rev_str}**{extra_pl}\n"
                f"• Assumption disclosed: {day_note}.{amb_note}\n"
                f"• Important distinction: Gross Sales Revenue is NOT Net Profit — unspecified costs are never invented."
            )
        claims.append(
            verify_claim_against_content(
                {
                    "claim_text": f"Monthly revenue = {calc['monthly_revenue']} {cur} ({up} x {vol} x {days} days).",
                    "source_id": "deterministic_decimal_engine",
                    "claim_type": "financial_derivation",
                    "geographic_coverage": "Cambodia",
                    "supporting_field": "monthly_revenue",
                },
                context_data={"expected_value": calc["monthly_revenue"]},
            )
        )
        return {"answer": ans, "financial_detail": calc, "claims": claims}

    # Case 2: Rent increase % or Sales decrease % what-if (preserving confirmed profile!)
    biz_id = target_biz_id or ctx.get("active_business_id") or "cafe"
    if opportunity_by_id(biz_id) is None:
        biz_id = "cafe"
    has_user_bud = eff_profile.get("investment_budget") is not None
    bud = float(eff_profile["investment_budget"]) if has_user_bud else 3000.0
    if eff_profile.get("emergency_reserve") is not None:
        resv = float(eff_profile["emergency_reserve"])
    else:
        resv = 0.0 if has_user_bud else 500.0
    if resv > bud:
        resv = 0.0 if not has_user_bud else bud
    cur = eff_profile.get("currency") or "USD"
    prem = eff_profile.get("premises") or "rent"

    if primary_intent == "FINANCIAL_WHAT_IF" or slots.get("rent_increase_pct") is not None or slots.get("sales_decrease_pct") is not None:
        if slots.get("rent_increase_pct") is not None:
            wtype, param = "rent_increase_pct", float(slots["rent_increase_pct"])
        elif slots.get("sales_decrease_pct") is not None:
            wtype, param = "sales_decrease_pct", float(slots["sales_decrease_pct"])
        elif prem == "home":
            wtype, param = "start_from_home", None
        elif slots.get("existing_equipment"):
            wtype, param = "own_equipment", None
        else:
            wtype, param = "rent_increase_pct", 20.0

        wif = run_v75_what_if(
            what_if_type=wtype,
            business_id=biz_id,
            investment_budget=bud,
            emergency_reserve=resv,
            premises=prem if prem in ("rent", "own", "home", "mobile", "online") else "rent",
            currency=cur if cur in ("USD", "KHR") else "USD",
            province=eff_profile.get("province"),
            parameter=param,
            language="km" if km else "en",
        )
        opp = opportunity_by_id(biz_id)
        nm = opp["name_km"] if (km and opp) else (opp["name_en"] if opp else biz_id)
        def _amt(v: Any) -> float:
            if isinstance(v, dict):
                return float(v.get("amount") or 0.0)
            return float(v or 0.0)
        bef = wif.get("before", {})
        aft = wif.get("after", {})
        base_m = bef.get("scenarios", {}).get("base", bef) if isinstance(bef, dict) else {}
        new_m = aft.get("scenarios", {}).get("base", aft) if isinstance(aft, dict) else {}
        b_fix = _amt(base_m.get("monthly_fixed_costs") or base_m.get("monthly_fixed_cost"))
        n_fix = _amt(new_m.get("monthly_fixed_costs") or new_m.get("monthly_fixed_cost"))
        b_rev = _amt(base_m.get("monthly_revenue"))
        n_rev = _amt(new_m.get("monthly_revenue"))
        b_prof = _amt(base_m.get("net_operating_profit"))
        n_prof = _amt(new_m.get("net_operating_profit"))
        b_be = _amt(base_m.get("break_even_sales"))
        n_be = _amt(new_m.get("break_even_sales"))
        if km:
            ans = (
                f"ការវិភាគសេណារីយ៉ូសាកល្បង ({wtype}, តម្លៃ {param}) សម្រាប់ **{nm}** "
                f"(រក្សាទុកសេណារីយ៉ូដើមដដែល)៖\n"
                f"• សង្ខេប៖ {wif.get('summary_km') or wif.get('description_km') or ''}\n"
                f"• ចំណាយថេរប្រចាំខែ៖ ${b_fix:,.2f} → ${n_fix:,.2f}\n"
                f"• ចំណូលប្រចាំខែ (គំរូមធ្យម)៖ ${b_rev:,.2f} → ${n_rev:,.2f}\n"
                f"• ប្រាក់ចំណេញប្រតិបត្តិការ៖ ${b_prof:,.2f} → ${n_prof:,.2f}\n"
                f"• ចំណុចរួចថ្លៃដើមប្រចាំខែ៖ ${b_be:,.2f} → ${n_be:,.2f}\n"
                f"• សម្គាល់៖ តួលេខទាំងនេះជាសេណារីយ៉ូប៉ាន់ស្មានគំរូ មិនមែនជាការព្យាករណ៍ប្រាក់ចំណេញពិតទេ។"
            )
        else:
            ans = (
                f"What-If Scenario Analysis ({wtype}, param={param}) for **{nm}** (original baseline preserved):\n"
                f"• Summary: {wif.get('summary_en') or wif.get('description_en') or ''}\n"
                f"• Monthly fixed cost: ${b_fix:,.2f} → ${n_fix:,.2f}\n"
                f"• Monthly revenue (base): ${b_rev:,.2f} → ${n_rev:,.2f}\n"
                f"• Operating profit: ${b_prof:,.2f} → ${n_prof:,.2f}\n"
                f"• Break-even revenue/mo: ${b_be:,.2f} → ${n_be:,.2f}\n"
                f"• Note: Illustrative financial scenario only — not a profitability forecast."
            )
        claims.append(
            verify_claim_against_content(
                {
                    "claim_text": f"Modified operating profit scenario = {n_prof} USD.",
                    "source_id": "deterministic_decimal_engine",
                    "claim_type": "financial_derivation",
                    "geographic_coverage": "Cambodia",
                },
                context_data={"expected_value": n_prof},
            )
        )
        return {"answer": ans, "financial_detail": wif, "claims": claims}

    # Case 3: Break-even / Payback / Cash flow / ROI for active business
    fin = compute_v75_financial_scenarios(
        business_id=biz_id,
        investment_budget=bud,
        emergency_reserve=resv,
        premises=prem if prem in ("rent", "own", "home", "mobile", "online") else "rent",
        currency=cur if cur in ("USD", "KHR") else "USD",
    )
    opp = opportunity_by_id(biz_id)
    nm = opp["name_km"] if (km and opp) else (opp["name_en"] if opp else biz_id)
    def _amt3(v: Any) -> float:
        if isinstance(v, dict):
            return float(v.get("amount") or 0.0)
        return float(v or 0.0)
    sc_r = fin["scenarios"]["base"]
    sc_c = fin["scenarios"]["conservative"]
    cap = fin["capital_breakdown"]
    tot_cap = _amt3(cap.get("total_required_capital"))
    st_cap = _amt3(cap.get("total_startup_investment"))
    wc_cap = _amt3(cap.get("working_capital"))
    be_r = _amt3(sc_r.get("break_even_sales"))
    op_c = _amt3(sc_c.get("net_operating_profit"))
    pb = sc_r.get("payback_period_months")
    pb_str = f"{pb:.1f} ខែ" if (km and pb is not None) else (f"{pb:.1f} months" if pb is not None else ("មិនរួចដើមក្នុងសេណារីយ៉ូនេះ" if km else "not achieved in this scenario"))
    if km:
        ans = (
            f"ការវិភាគហិរញ្ញវត្ថុគំរូសម្រាប់ **{nm}** (គណនាដោយ Decimal)៖\n"
            f"• ដើមទុនត្រូវការសរុប ≈ ${tot_cap:,.2f} (ចាប់ផ្តើម ${st_cap:,.2f} + ទុនបង្វិល ${wc_cap:,.2f})\n"
            f"• ចំណុចរួចថ្លៃដើម (Break-Even Revenue) ≈ ${be_r:,.2f}/ខែ\n"
            f"• រយៈពេលរួចដើម (Payback Period - សេណារីយ៉ូមធ្យម)៖ {pb_str}\n"
            f"• លំហូរសាច់ប្រាក់ទ្រាំទ្រដោយគ្មានចំណូល (Cash Runway)៖ {sc_r.get('zero_revenue_cash_runway_months', 'N/A')} ខែ\n"
            f"• សេណារីយ៉ូប្រុងប្រយ័ត្ន (Conservative)៖ ចំណេញប្រតិបត្តិការ ${op_c:,.2f}/ខែ\n"
            f"• ប្រភព៖ {fin['evidence_status']} — សូមបញ្ចូលតម្លៃជួល និងថ្លៃទំនិញជាក់ស្តែងរបស់អ្នកដើម្បីផ្ទៀងផ្ទាត់។"
        )
    else:
        ans = (
            f"Illustrative Financial Scenario for **{nm}** (exact Decimal engine):\n"
            f"• Total required capital ≈ ${tot_cap:,.2f} (startup ${st_cap:,.2f} + working capital ${wc_cap:,.2f})\n"
            f"• Monthly break-even revenue ≈ ${be_r:,.2f}/mo\n"
            f"• Estimated payback period (base): {pb_str}\n"
            f"• Cash runway without revenue: {sc_r.get('zero_revenue_cash_runway_months', 'N/A')} months\n"
            f"• Conservative operating profit: ${op_c:,.2f}/mo\n"
            f"• Source: {fin['evidence_status']} — verify actual local quotes before investing."
        )
    claims.append(
        verify_claim_against_content(
            {
                "claim_text": f"Total required capital = {tot_cap} USD; break-even revenue = {be_r} USD.",
                "source_id": "deterministic_decimal_engine",
                "claim_type": "financial_derivation",
                "geographic_coverage": "Cambodia",
            },
            context_data={"expected_value": tot_cap},
        )
    )
    return {"answer": ans, "financial_detail": fin, "claims": claims}


def respond_v76(
    state: dict[str, Any],
    message: str,
    *,
    language: str | None = None,
    response_mode: ResponseMode = "detailed",
    use_llm: bool = False,
    model: str = BASELINE_MODEL,
    top_n: int = 5,
    use_semantic_intent: bool = False,
) -> dict[str, Any]:
    """Execute one full SmartRobor V7.6.0 conversational turn with 5-layer memory, RRF RAG, and hallucination gate."""
    t0 = time.perf_counter()
    mem = get_memory_v76(state)
    ctx = mem["conversation_context"]
    has_prior_recs = len(mem["recommendation_memory"]["last_recommendations"]) > 0

    # 1. NLU: Normalization + Structured 23-Entity Extraction + Hybrid 36-Intent & Multi-Intent Classification
    nlu = classify_intents_v76(
        message,
        has_prior_recs=has_prior_recs,
        use_semantic_fallback=use_semantic_intent,
    )
    ext = nlu["extraction"]
    norm = ext["normalized"]
    slots = ext["slots"]
    primary = nlu["primary_intent"]
    all_intents = nlu["all_intents"]

    # Determine output language cleanly (explicit override > utterance language > prior context language)
    if language in ("km", "en"):
        out_lang = language
    elif norm["detected_language"] in ("km", "mixed"):
        out_lang = "km"
    elif norm["detected_language"] == "en":
        out_lang = "en"
    else:
        out_lang = ctx.get("language", "km")
    km = out_lang == "km"
    ctx["language"] = out_lang
    ctx["response_mode"] = response_mode

    def _pack(
        answer_text: str,
        *,
        recommendations: list[dict[str, Any]] | None = None,
        citations: list[dict[str, Any]] | None = None,
        claims: list[dict[str, Any]] | None = None,
        tool_calls: list[str] | None = None,
        structured_data: dict[str, Any] | None = None,
        is_hypothetical: bool = False,
        clarification_requested: bool = False,
        generation_mode: str = "deterministic_grounded",
        provider: str = "deterministic",
        model_used: str | None = None,
        fallback_reason: str | None = None,
        llm_latency_ms: float | None = None,
        token_usage: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        # Phase 13: Pre-response Hallucination Prevention Gate
        gate = validate_response_for_hallucinations(
            response_text=answer_text,
            confirmed_profile=mem["confirmed_profile"],
            is_llm_output=(generation_mode == "llm_generated"),
        )
        final_answer = gate["cleaned_text"]
        if not gate["passed"] and any("profit_guarantee" in f for f in gate["issues"]):
            final_answer += (
                "\n[សម្គាល់សុវត្ថិភាព៖ SmartRobor មិនធានា ឬព្យាករណ៍ប្រាក់ចំណេញទេ។]"
                if km else
                "\n[Safety note: SmartRobor does not guarantee or predict profitability.]"
            )
        unsupported_cnt = sum(1 for c in (claims or []) if c.get("v76_claim_class") == "UNSUPPORTED")
        ctx["last_intent"] = primary
        append_turn_v76(
            mem,
            user_message=message,
            primary_intent=primary,
            language=out_lang,
            answer_preview=final_answer,
            is_hypothetical=is_hypothetical,
        )
        recs_out = recommendations or []
        active_biz = opportunity_by_id(ctx["active_business_id"]) if ctx.get("active_business_id") else None
        return {
            "version": VERSION,
            "engine": ENGINE_NAME,
            "language": out_lang,
            "detected_language": norm["detected_language"],
            "response_mode": response_mode,
            "primary_intent": primary,
            "secondary_intents": nlu["secondary_intents"],
            "all_intents": all_intents,
            "intent_confidence": nlu["confidence"],
            "classification_method": nlu["classification_method"],
            "entities": ext["entities"],
            "answer": final_answer,
            "provider": provider,
            "model": model_used,
            "generation_mode": generation_mode,
            "fallback_reason": fallback_reason,
            "llm_latency_ms": llm_latency_ms,
            "token_usage": token_usage or {"prompt_tokens": 0, "completion_tokens": 0},
            "profitability_prediction_enabled": PROFITABILITY_PREDICTION_ENABLED,
            "is_hypothetical_scenario": is_hypothetical,
            "clarification_requested": clarification_requested,
            "tools_used": tool_calls or [],
            "recommendations": recs_out,
            "citations": citations or [],
            "claim_verification": claims or [],
            "hallucination_gate": {
                "passed": gate["passed"],
                "flags": gate["issues"],
                "unsupported_claims": unsupported_cnt,
            },
            "suggested_followups": _suggested_followups(km, primary, recs_out, active_biz),
            "memory_summary": summarize_memory_v76(mem),
            "structured_data": structured_data or {},
            "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
        }

    # 2. Control & Guard Intents
    if primary == "RESET_CONTEXT":
        if re.search(r"ហិរញ្ញវត្ថុ|ដើមទុន|លុយ|financ|budget", norm["normalized_text"], re.I):
            clear_financial_fields_v76(state)
            return _pack(
                "បានលុបព័ត៌មានហិរញ្ញវត្ថុចេញពីវគ្គសន្ទនានេះរួចរាល់ (រក្សាទុកព័ត៌មានទីតាំង និងជំនាញដដែល)។"
                if km else
                "Financial information has been cleared from this session while keeping your non-financial profile.",
                tool_calls=["memory_clear_financial"],
            )
        reset_memory_v76(state, full_session=False)
        return _pack(
            "បានចាប់ផ្តើមការសន្ទនាថ្មីរួចរាល់! សូមប្រាប់ខ្ញុំពីដើមទុន ខេត្ត និងជំនាញរបស់អ្នក ដើម្បីខ្ញុំជួយណែនាំអាជីវកម្មសមស្រប។"
            if km else
            "Started a fresh SmartRobor V7.6 consultation! Share your investment budget, province, and skills so I can help.",
            tool_calls=["memory_reset"],
        )

    if primary == "GREETING":
        return _pack(
            "សួស្តី! ខ្ញុំជាទីប្រឹក្សាអាជីវកម្មឆ្លាតវៃ SmartRobor AI (V7.6)។ ខ្ញុំអាចជួយណែនាំអាជីវកម្មតាមដើមទុន និងជំនាញរបស់អ្នក គណនាចំណូល-ចំណាយ និងចំណុចរួចដើម វិភាគហានិភ័យ ឬស្វែងរកទិន្នន័យទីផ្សារកម្ពុជា។ តើអ្នកចង់ចាប់ផ្តើមពីណា?"
            if km else
            "Hello! I am SmartRobor AI (V7.6), your Cambodian business advisor. I can recommend budget-eligible businesses, calculate revenue/break-even scenarios, assess risks, and search Cambodia market records. How can I help today?",
            tool_calls=["greeting"],
        )

    if primary == "HELP":
        return _pack(
            "ខ្ញុំអាចជួយអ្នកបានលើផ្នែកសំខាន់ៗដូចជា៖\n1. ណែនាំអាជីវកម្មតាមដើមទុន ប្រាក់បម្រុង ខេត្ត ជំនាញ និងឧបករណ៍ដែលមានស្រាប់\n2. ប្រៀបធៀបជម្រើសអាជីវកម្ម និងវិភាគហានិភ័យ ១២ ប្រភេទ\n3. គណនាចំណូលប្រចាំខែ ចំណុចរួចដើម រយៈពេលរួចដើម និងសេណារីយ៉ូបើថ្លៃជួលឡើង ឬការលក់ធ្លាក់ចុះ\n4. ស្វែងរកក្រុមហ៊ុនចុះបញ្ជី MoC និងទិន្នន័យផែនទី OSM ដោយបំបែកដាច់ពីគ្នា\n5. បង្កើតផែនការសកម្មភាព ៣០ ថ្ងៃ និងពន្យល់ពាក្យហិរញ្ញវត្ថុអាជីវកម្ម។"
            if km else
            "I can help you with:\n1. Personalized budget-eligible business recommendations across Cambodia\n2. Side-by-side business comparisons and 12-category risk analysis\n3. Exact Decimal revenue, break-even, payback, and what-if financial scenarios\n4. Separate MoC registered company search and OSM mapped competitor analysis\n5. 30-day action plans and bilingual business finance explanations.",
            tool_calls=["help"],
        )

    if primary == "OUT_OF_SCOPE":
        return _pack(
            "សូមអភ័យទោស សំណួរនេះស្ថិតនៅក្រៅវិសាលភាពនៃប្រឹក្សាអាជីវកម្មកម្ពុជា (ឬពាក់ព័ន្ធនឹងការធានាប្រាក់ចំណេញដែល SmartRobor AI មិនគាំទ្រទេ ព្រោះគំរូព្យាករណ៍ប្រាក់ចំណេញត្រូវបានបិទ)។ សូមសួរអំពីការជ្រើសរើសអាជីវកម្ម ដើមទុន ការគណនាហិរញ្ញវត្ថុ ឬទីផ្សារកម្ពុជាវិញ។"
            if km else
            "Sorry, that request is outside SmartRobor AI's Cambodian business advisory scope (or asks for a profitability guarantee, which is intentionally disabled). I can help with business recommendations, financial feasibility, risks, and Cambodia market records instead.",
            tool_calls=["scope_guard"],
        )

    # 3. Handle explicit "return to confirmed/previous scenario" cleanly (clears Layer 6 overlay!)
    if slots.get("is_return_to_confirmed"):
        restored = return_to_confirmed_scenario_v76(mem)
        prov_r = restored.get("province") or ("កម្ពុជា" if km else "Cambodia")
        bud_r = restored.get("investment_budget")
        resv_r = restored.get("emergency_reserve") or 0
        cur_r = restored.get("currency") or "USD"
        bud_txt = _fmt_money(bud_r, cur_r) if bud_r is not None else ("មិនទាន់កំណត់" if km else "unset")
        return _pack(
            f"បានត្រឡប់មកគម្រោងដើមដែលបានបញ្ជាក់របស់អ្នកវិញរួចរាល់៖ ខេត្ត **{prov_r}**, ដើមទុន **{bud_txt}**, ប្រាក់បម្រុង **{_fmt_money(resv_r, cur_r)}** (សេណារីយ៉ូសាកល្បងមុននេះមិនបានផ្លាស់ប្តូរព័ត៌មានដើមទេ)។"
            if km else
            f"Returned to your confirmed plan: province **{prov_r}**, budget **{bud_txt}**, reserve **{_fmt_money(resv_r, cur_r)}** (previous hypothetical scenarios did not alter your confirmed profile).",
            tool_calls=["memory_return_to_confirmed"],
            structured_data={"restored_profile": restored},
        )

    # 4. Safe 7-Layer Memory Update (distinguishing explicit corrections vs non-destructive temporary hypotheticals!)
    is_hyp = bool(slots.get("is_hypothetical")) and not bool(slots.get("is_correction"))
    if primary == "FINANCIAL_WHAT_IF":
        is_hyp = True
    is_corr = bool(slots.get("is_correction")) or (primary == "CORRECTION")

    # Handle mixed USD + KHR clarification cleanly (NEVER mix currencies silently!)
    if slots.get("mixed_currency_detected"):
        mem["unresolved_clarifications"].append({"field": "mixed_currency", "message": message[:160]})
        return _pack(
            "អ្នកបានប្រើទាំងរូបិយប័ណ្ណ **ដុល្លារ (USD)** និង **ប្រាក់រៀល (KHR)** ក្នុងប្រយោគតែមួយ។ ដើម្បីជៀសវាងការបំប្លែងអត្រាប្តូរប្រាក់ខុស សូមបញ្ជាក់ថាតើអ្នកចង់គណនាជា **USD** ឬ **KHR** ឬផ្តល់អត្រាប្តូរប្រាក់ជាក់លាក់។"
            if km else
            "You mixed both **USD ($)** and **KHR (៛)** in the same financial statement. SmartRobor does not silently convert currencies — please state both amounts in one currency or specify your preferred exchange rate.",
            tool_calls=["clarification_gate"],
            clarification_requested=True,
        )

    # Handle missing currency clarification cleanly (NEVER guess USD/KHR silently!)
    if "currency" in (slots.get("clarification_required_fields") or []) and not mem["confirmed_profile"].get("currency"):
        amt = slots.get("investment_budget")
        ctx["pending_clarification"] = {"field": "currency", "amount": amt}
        mem["unresolved_clarifications"].append({"field": "currency", "amount": amt, "message": message[:160]})
        return _pack(
            f"អ្នកបានបញ្ជាក់ចំនួនទឹកប្រាក់ {amt:g} ប៉ុន្តែមិនទាន់បញ្ជាក់រូបិយប័ណ្ណទេ។ តើចំនួន {amt:g} នេះជា **ដុល្លារអាមេរិក (USD)** ឬ **ប្រាក់រៀល (KHR)**? ដើម្បីកុំឱ្យការគណនាដើមទុនខុស សូមជួយបញ្ជាក់ជាមុនសិន។"
            if km else
            f"You mentioned {amt:g} without specifying the currency. Is {amt:g} in **USD ($)** or **Cambodian Riel (KHR)**? Please clarify so I do not miscalculate your capital.",
            tool_calls=["clarification_gate"],
            clarification_requested=True,
        )

    # If user is answering a pending currency clarification ("ដុល្លារ" / "USD" / "រៀល")
    if ctx.get("pending_clarification") and ctx["pending_clarification"].get("field") == "currency":
        low_s = norm["normalized_text"].casefold()
        if re.search(r"usd|\$|ដុល្លារ", low_s):
            slots["currency"] = "USD"
            slots["investment_budget"] = ctx["pending_clarification"]["amount"]
            ctx["pending_clarification"] = None
        elif re.search(r"khr|៛|រៀល", low_s):
            slots["currency"] = "KHR"
            slots["investment_budget"] = ctx["pending_clarification"]["amount"]
            ctx["pending_clarification"] = None

    # Update memory safely
    mem_update = apply_slot_updates_v76(
        mem,
        slots,
        is_hypothetical=is_hyp,
        is_correction=is_corr,
        source_message=message,
    )
    eff_profile = mem_update["effective_profile"]
    requested_top_n = int(slots.get("requested_count") or top_n)
    if requested_top_n not in (1, 2, 3, 5, 10):
        requested_top_n = 5 if requested_top_n > 3 else max(1, min(3, requested_top_n))

    # Resolve follow-up targets (ordinal / pronoun / explicit business)
    target_ids, ref_mode = _resolve_target_businesses(norm["normalized_text"], slots, mem)
    primary_target_id = target_ids[0] if target_ids else None
    if primary_target_id and not is_hyp:
        opp_t = opportunity_by_id(primary_target_id)
        if opp_t:
            ctx["active_business_id"] = opp_t["business_id"]
            ctx["active_business_name_km"] = opp_t["name_km"]
            ctx["active_business_name_en"] = opp_t["name_en"]

    # 4. Route by Primary & Secondary Intents to Authoritative Deterministic Tools
    tools_used: list[str] = []
    citations: list[dict[str, Any]] = []
    claims: list[dict[str, Any]] = []
    recommendations_out: list[dict[str, Any]] = []
    structured_out: dict[str, Any] = {"reference_resolution": ref_mode}
    answer_text = ""

    # 4A. Bilingual Glossary / Knowledge Question (RAG + Glossary)
    if primary == "KNOWLEDGE_QUESTION":
        gloss = lookup_glossary_term(norm["normalized_text"])
        rag = search_rag_v76(norm["normalized_text"], method="rrf_filtered", k=4)
        tools_used.append("rag_rrf_filtered")
        citations = rag["items"]
        if gloss:
            tools_used.append("bilingual_glossary")
            if km:
                answer_text = (
                    f"**{gloss['km']} ({gloss['en']})**\n"
                    f"• អត្ថន័យ៖ {gloss['definition_km']}\n"
                    f"• រូបមន្ត៖ `{gloss['formula']}`\n"
                    f"• សម្គាល់៖ {gloss['definition_en']}"
                )
            else:
                answer_text = (
                    f"**{gloss['en']} ({gloss['km']})**\n"
                    f"• Definition: {gloss['definition_en']}\n"
                    f"• Formula: `{gloss['formula']}`"
                )
            claims.append(
                verify_claim_against_content(
                    {
                        "claim_text": f"{gloss['en']}: {gloss['definition_en']}",
                        "source_id": "smartrobor_bilingual_financial_glossary",
                        "claim_type": "financial_definition",
                        "geographic_coverage": "Cambodia",
                    }
                )
            )
        elif not rag["insufficient_evidence"]:
            top_hit = rag["items"][0]
            if km:
                answer_text = (
                    f"ផ្អែកលើទិន្នន័យក្នុងប្រព័ន្ធ ({top_hit['title']})៖\n{top_hit['text']}\n"
                    f"• ដែនកំណត់៖ {top_hit['limitations']}"
                )
            else:
                answer_text = (
                    f"Based on SmartRobor Knowledge Base ({top_hit['title']}):\n{top_hit['text']}\n"
                    f"• Limitation: {top_hit['limitations']}"
                )
        else:
            answer_text = rag["abstention_message_km"] if km else rag["abstention_message_en"]

    # 4B. Khmer/English Financial Calculation, What-If, Break-Even, Payback, Cash Flow, ROI
    elif primary in ("FINANCIAL_CALCULATION", "FINANCIAL_WHAT_IF", "BREAK_EVEN", "PAYBACK_PERIOD", "CASH_FLOW", "ROI_EXPLANATION"):
        tools_used.append("decimal_financial_engine")
        fres = _handle_khmer_financial_qa(
            slots,
            mem,
            km=km,
            primary_intent=primary,
            eff_profile=eff_profile,
            target_biz_id=primary_target_id,
        )
        answer_text = fres["answer"]
        claims.extend(fres["claims"])
        structured_out["financial"] = fres["financial_detail"]

    # 4C. Business Comparison ("ប្រៀបធៀបពីរនោះ", "compare coffee shop and clothing")
    elif primary == "BUSINESS_COMPARISON":
        cmp_ids = target_ids if len(target_ids) >= 2 else [r["business_id"] for r in mem["recommendation_memory"]["last_recommendations"][:2]]
        if len(cmp_ids) < 2:
            cmp_ids = ["cafe", "clothes"]
        tools_used.append("business_comparison")
        mem["recommendation_memory"]["last_compared_ids"] = cmp_ids[:3]
        mem["selection_and_comparison"]["compared_business_ids"] = cmp_ids[:3]
        prof_v75 = _build_v75_profile_payload(eff_profile, out_lang) if eff_profile.get("investment_budget") is not None else None
        cmp_res = compare_businesses_v75(business_ids=cmp_ids[:3], profile=prof_v75)
        structured_out["comparison"] = cmp_res
        rows_c = cmp_res["comparisons"]
        lines = [
            f"ការប្រៀបធៀបអាជីវកម្មចំនួន {len(rows_c)} ជម្រើស៖" if km else f"Side-by-side comparison of {len(rows_c)} businesses:"
        ]
        for b in rows_c:
            b_km = b.get("business_name_km") or b.get("business_name") or b["business_id"]
            b_en = b.get("business_name") or b["business_id"]
            nm = f"{b_km} ({b_en})" if km else b_en
            sk_str = ", ".join(b.get("skills_required") or []) or ("ទូទៅ" if km else "general")
            if km:
                lines.append(
                    f"• **{nm}** — ដើមទុនត្រូវការ ≈ ${b['total_required_capital_usd']:,.0f} | "
                    f"ចំណាយប្រចាំខែ ≈ ${b['monthly_expenses_usd']:,.0f} | ហានិភ័យ៖ {b['risk_level']} | "
                    f"ជំនាញ៖ {sk_str}"
                )
            else:
                lines.append(
                    f"• **{nm}** — Est. capital ${b['total_required_capital_usd']:,.0f} | "
                    f"Monthly expenses ${b['monthly_expenses_usd']:,.0f} | Risk: {b['risk_level']} | "
                    f"Skills: {sk_str}"
                )
        cheapest = min(rows_c, key=lambda x: x["total_required_capital_usd"])
        lines.append(
            f"សង្ខេប៖ **{cheapest['business_name_km']}** ប្រើដើមទុនចាប់ផ្តើមតិចជាងគេ (${cheapest['total_required_capital_usd']:,.0f})។"
            if km else
            f"Summary: **{cheapest['business_name']}** requires the lowest estimated starting capital (${cheapest['total_required_capital_usd']:,.0f})."
        )
        answer_text = "\n".join(lines)

    # 4D. Risk Assessment (including multi-intent budget + location + business + risk!)
    elif primary == "RISK_ASSESSMENT":
        tools_used.append("risk_assessment_12_categories")
        _r_ord = {"LOW": 1, "MODERATE": 2, "HIGH": 3}
        last_recs = mem["recommendation_memory"]["last_recommendations"]
        if re.search(r"មួយណា|which\s+one|lower\s+risk|safer", norm["normalized_text"], re.I) and len(last_recs) >= 2:
            prof_v75 = _build_v75_profile_payload(eff_profile, out_lang) if eff_profile.get("investment_budget") is not None else None
            r1 = assess_business_risks(business_id=last_recs[0]["business_id"], profile=prof_v75)
            r2 = assess_business_risks(business_id=last_recs[1]["business_id"], profile=prof_v75)
            structured_out["risk_comparison"] = [r1, r2]
            s1 = r1["business_risk_summary"]
            s2 = r2["business_risk_summary"]
            k1 = (_r_ord.get(s1["overall_level"], 2), s1["high_count"], s1["moderate_count"])
            k2 = (_r_ord.get(s2["overall_level"], 2), s2["high_count"], s2["moderate_count"])
            safer = r1 if k1 <= k2 else r2
            if km:
                answer_text = (
                    f"ការប្រៀបធៀបហានិភ័យ (១២ ប្រភេទ)៖\n"
                    f"• **{r1['business_name_km']}** — កម្រិតហានិភ័យ៖ {s1['overall_level']} (ខ្ពស់ {s1['high_count']}, មធ្យម {s1['moderate_count']})\n"
                    f"• **{r2['business_name_km']}** — កម្រិតហានិភ័យ៖ {s2['overall_level']} (ខ្ពស់ {s2['high_count']}, មធ្យម {s2['moderate_count']})\n"
                    f"• សង្ខេប៖ **{safer['business_name_km']}** មានហានិភ័យទាបជាង។"
                )
            else:
                answer_text = (
                    f"12-Category Risk Comparison:\n"
                    f"• **{r1['business_name']}** — Risk level: {s1['overall_level']} (high={s1['high_count']}, moderate={s1['moderate_count']})\n"
                    f"• **{r2['business_name']}** — Risk level: {s2['overall_level']} (high={s2['high_count']}, moderate={s2['moderate_count']})\n"
                    f"• Summary: **{safer['business_name']}** has lower assessed risk."
                )
        else:
            biz_id = primary_target_id or "cafe"
            if opportunity_by_id(biz_id) is None:
                biz_id = "cafe"
            prof_v75 = _build_v75_profile_payload(eff_profile, out_lang) if eff_profile.get("investment_budget") is not None else None
            r_ass = assess_business_risks(business_id=biz_id, profile=prof_v75)
            structured_out["risk_assessment"] = r_ass
            bsum = r_ass["business_risk_summary"]
            top_r = sorted(r_ass["risks"], key=lambda x: _r_ord.get(x["level"], 1), reverse=True)[:4]
            lines = [
                f"ការវិភាគហានិភ័យ ១២ ប្រភេទសម្រាប់ **{r_ass['business_name_km']} ({r_ass['business_name']})** — កម្រិតរួម៖ **{bsum['overall_level']}** (ខ្ពស់ {bsum['high_count']}, មធ្យម {bsum['moderate_count']})៖"
                if km else
                f"12-Category Risk Assessment for **{r_ass['business_name']}** — Overall: **{bsum['overall_level']}** (high={bsum['high_count']}, moderate={bsum['moderate_count']}):"
            ]
            for rc in top_r:
                lines.append(f"• {rc['category']} ({rc['level']}): {rc['suggested_mitigation']}")
            if (
                eff_profile.get("investment_budget") is not None
                and eff_profile.get("currency")
                and float(eff_profile.get("emergency_reserve") or 0) <= float(eff_profile["investment_budget"])
            ):
                tools_used.append("recommendation_engine_v75")
                rec_res = recommend_v75(profile=_build_v75_profile_payload(eff_profile, out_lang), top_n=min(3, requested_top_n), include_rag_evidence=False)
                recommendations_out = rec_res["recommendations"]
                if not is_hyp:
                    record_recommendations_v76(mem, recommendations_out, rec_res.get("conditional_alternatives") or [], eff_profile)
                avail_u = rec_res["profile_validation"]["derived"]["available_capital_usd"]
                lines.append(
                    f"\nជាមួយដើមទុនអាចប្រើបាន ${avail_u:,.0f} មានជម្រើសសមស្របចំនួន {len(recommendations_out)} អាជីវកម្ម។"
                    if km else
                    f"\nWith ${avail_u:,.0f} available capital, {len(recommendations_out)} eligible options were also identified."
                )
            answer_text = "\n".join(lines)

    # 4E. Action Plan / Business Plan / SWOT / BMC
    elif primary in ("ACTION_PLAN", "BUSINESS_PLAN", "SWOT_ANALYSIS", "BUSINESS_MODEL_CANVAS"):
        biz_id = primary_target_id or "cafe"
        if opportunity_by_id(biz_id) is None:
            biz_id = "cafe"
        tools_used.append("action_plan_30_days")
        prof_v75 = _build_v75_profile_payload(eff_profile, out_lang) if eff_profile.get("investment_budget") is not None else None
        plan = generate_30_day_action_plan(business_id=biz_id, profile=prof_v75, language=out_lang)
        structured_out["action_plan"] = plan
        nm = plan["business_name_km"] if km else plan["business_name"]
        if primary == "SWOT_ANALYSIS":
            opp = opportunity_by_id(biz_id)
            if km:
                answer_text = (
                    f"ការវិភាគ SWOT បឋមសម្រាប់ **{nm}**៖\n"
                    f"• ចំណុចខ្លាំង (Strengths)៖ ទម្រង់ដំណើរការ ({', '.join(opp['supported_modes'])}) និងតម្រូវការជំនាញច្បាស់លាស់\n"
                    f"• ចំណុចខ្សោយ (Weaknesses)៖ ត្រូវការទុនបង្វិលប្រចាំខែ និងតម្លៃដើមទុនជាការប៉ាន់ស្មានគំរូ ({opp['evidence_quality']})\n"
                    f"• ឱកាស (Opportunities)៖ ការលក់តាមអនឡាញ និងកែសម្រួលសេវាកម្មតាមតំបន់\n"
                    f"• ការគំរាមកំហែង (Threats)៖ ការប្រកួតប្រជែង និងការកើនឡើងថ្លៃជួល/វត្ថុធាតុដើម។"
                )
            else:
                answer_text = (
                    f"Preliminary SWOT Analysis for **{nm}**:\n"
                    f"• Strengths: Flexible operating modes ({', '.join(opp['supported_modes'])}) and clear skill alignment\n"
                    f"• Weaknesses: Ongoing working capital needs; cost templates are {opp['evidence_quality']}\n"
                    f"• Opportunities: Digital marketing channels and localized differentiation\n"
                    f"• Threats: Local competition and rent/input cost inflation."
                )
        elif primary == "BUSINESS_MODEL_CANVAS":
            opp = opportunity_by_id(biz_id)
            st_b = float((opp.get("startup_cost_range_usd") or {}).get("base") or 0.0)
            wc_b = float((opp.get("working_capital_requirements") or {}).get("estimated_usd_with_rent") or 0.0)
            if km:
                answer_text = (
                    f"សង្ខេបផ្ទាំងគំរូអាជីវកម្ម (Business Model Canvas) សម្រាប់ **{nm}**៖\n"
                    f"• អតិថិជនគោលដៅ៖ {', '.join(opp.get('target_customers') or ['អតិថិជនក្នុងតំបន់'])}\n"
                    f"• ទម្រង់ប្រតិបត្តិការ៖ {', '.join(opp['supported_modes'])}\n"
                    f"• ធនធានសំខាន់ៗ៖ {', '.join(opp.get('required_equipment') or ['ឧបករណ៍មូលដ្ឋាន'])}\n"
                    f"• រចនាសម្ព័ន្ធចំណាយ៖ ដើមទុនចាប់ផ្តើម ≈ ${st_b:,.0f} + ទុនបង្វិល ≈ ${wc_b:,.0f}។"
                )
            else:
                answer_text = (
                    f"Business Model Canvas Summary for **{nm}**:\n"
                    f"• Customer Segments: {', '.join(opp.get('target_customers') or ['Local Cambodian customers'])}\n"
                    f"• Channels / Modes: {', '.join(opp['supported_modes'])}\n"
                    f"• Key Resources: {', '.join(opp.get('required_equipment') or ['Core tools'])}\n"
                    f"• Cost Structure: Est. startup ${st_b:,.0f} + working capital ${wc_b:,.0f}."
                )
        else:
            weeks = plan["weeks"]
            lines = [
                f"ផែនការសកម្មភាព ៣០ ថ្ងៃសម្រាប់ **{nm}** (អ្នកក៏អាចបន្តទៅបង្កើតផែនការអាជីវកម្ម ១៧ ជំពូក V7 ពេញលេញផងដែរ)៖"
                if km else
                f"30-Day Preparation Action Plan for **{nm}** (ready for full V7 17-section Business Plan export):"
            ]
            for w in weeks:
                title = w.get("theme_km") if km else w.get("theme_en")
                t0_item = w["tasks"][0] if w.get("tasks") else {}
                task_txt = t0_item.get("title_km") if km else t0_item.get("title_en")
                lines.append(f"• **Week {w['week']} — {title}**: {task_txt}")
            answer_text = "\n".join(lines)

    # 4F. MoC Registered Company Directory Search (strictly separated from OSM, zero fabricated GPS!)
    elif primary == "MOC_DIRECTORY_SEARCH":
        tools_used.append("moc_company_registry")
        prov = eff_profile.get("province")
        moc_res = search_moc_intelligence(
            query=slots["preferred_categories"][0] if slots.get("preferred_categories") else "",
            province=prov,
            business_id=primary_target_id,
            mode="search",
            size=8,
        )
        structured_out["moc_directory"] = moc_res
        tot = moc_res["total"]
        if km:
            answer_text = (
                f"ទិន្នន័យក្រុមហ៊ុនចុះបញ្ជីក្រសួងពាណិជ្ជកម្ម (MoC)៖ រកឃើញ **{tot:,}** កំណត់ត្រា"
                f"{f' នៅ{prov}' if prov else ''}។\n"
                f"• សម្គាល់សំខាន់៖ ទិន្នន័យ MoC គឺជាបញ្ជីចុះបញ្ជីរដ្ឋបាល **គ្មានកូអរដោនេ GPS** និងមិនបញ្ជាក់ថាហាងកំពុងបើកដំណើរការជាក់ស្តែងទេ (បំបែកដាច់ពីផែនទី OSM ជានិច្ច)។"
            )
        else:
            answer_text = (
                f"Ministry of Commerce (MoC) Registered Companies: found **{tot:,}** records"
                f"{f' in {prov}' if prov else ''}.\n"
                f"• Disclosure: MoC administrative filings have **NO GPS coordinates** and do not verify active storefronts (kept strictly separate from OSM mapped POIs)."
            )
        claims.append(
            verify_claim_against_content(
                {
                    "claim_text": f"MoC registry returned {tot} registered companies (no GPS, unverified active status).",
                    "source_id": "moc_company_registry",
                    "claim_type": "directory_count",
                    "geographic_coverage": prov or "Cambodia",
                },
                context_data={"expected_moc_count": tot},
            )
        )

    # 4G. Competitor / Market / Location Analysis / Suppliers (OSM + Census 2022 + MoC separate layers)
    elif primary in ("COMPETITOR_SEARCH", "MARKET_ANALYSIS", "LOCATION_ANALYSIS", "SUPPLIER_SEARCH"):
        tools_used.append("location_market_intelligence")
        prov = eff_profile.get("province") or "Phnom Penh"
        loc = analyze_location_market(
            province=prov,
            district=eff_profile.get("district"),
            business_id=primary_target_id,
        )
        structured_out["market_analysis"] = loc
        cen_d = loc.get("estimated_geographic_context_census_2022") or {}
        osm_d = loc.get("observed_mapped_businesses_osm") or {}
        moc_d = loc.get("registered_companies_moc") or {}
        cen_cnt = cen_d.get("total_establishments")
        osm_tot = osm_d.get("province_total_mapped_pois") or osm_d.get("total_mapped_businesses") or osm_d.get("count") or 0
        moc_tot = moc_d.get("province_registered_companies") or moc_d.get("total_registered_companies") or moc_d.get("count") or 0
        cen_str = f"{int(cen_cnt):,}" if cen_cnt is not None else "N/A"
        if km:
            answer_text = (
                f"ការវិភាគទីផ្សារ និងគូប្រកួតនៅ **{prov}** (ទិន្នន័យប្រភពផ្សេងៗបំបែកដាច់ពីគ្នា)៖\n"
                f"• ជំរឿនសេដ្ឋកិច្ច NIS 2022៖ មានគ្រឹះស្ថានសរុប **{cen_str}** កន្លែង\n"
                f"• ផែនទី OpenStreetMap (OSM)៖ មានទីតាំងដែលបានគូសផែនទី **{int(osm_tot):,}** កន្លែង\n"
                f"• បញ្ជីក្រសួងពាណិជ្ជកម្ម (MoC)៖ មានក្រុមហ៊ុនចុះបញ្ជី **{int(moc_tot):,}** ក្រុមហ៊ុន (គ្មាន GPS)\n"
                f"• សម្គាល់៖ ចំនួនគូប្រកួតតិចលើផែនទី **មិនមែន** មានន័យថាតម្រូវការទីផ្សារខ្ពស់ដោយស្វ័យប្រវត្តិទេ សូមចុះពិនិត្យទីតាំងជាក់ស្តែង។"
            )
        else:
            answer_text = (
                f"Market & Competitor Overview in **{prov}** (separate evidence layers):\n"
                f"• NIS Economic Census 2022: **{cen_str}** total establishments\n"
                f"• OpenStreetMap (OSM) mapped layer: **{int(osm_tot):,}** mapped POIs\n"
                f"• Ministry of Commerce (MoC) registry: **{int(moc_tot):,}** registered companies (no GPS)\n"
                f"• Disclosure: Low mapped competitor counts do NOT automatically mean high customer demand; verify on-site."
            )
        if cen_cnt is not None:
            claims.append(
                verify_claim_against_content(
                    {
                        "claim_text": f"NIS Economic Census 2022 recorded {cen_cnt:,} total establishments in {prov}.",
                        "source_id": "economic_census_2022",
                        "claim_type": "macro_census",
                        "geographic_coverage": prov,
                    }
                )
            )

    # 4H. Explain Recommendation ("ហេតុអ្វី?" / "why did you recommend this?")
    elif primary == "EXPLAIN_RECOMMENDATION":
        tools_used.append("recommendation_explainer")
        last_recs = mem["recommendation_memory"]["last_recommendations"]
        if last_recs:
            top = last_recs[0]
            nm = f"{top['name_km']} ({top['name_en']})" if km else top["name_en"]
            if km:
                answer_text = (
                    f"ហេតុផលដែលប្រព័ន្ធណែនាំ **{nm}** (ពិន្ទុភាពសមស្រប {top['suitability_score']}/100)៖\n"
                    f"1. ត្រូវនឹងលក្ខខណ្ឌដើមទុន (ត្រូវការ ≈ ${top['total_required_capital_usd']:,.0f} ដោយមិនប៉ះពាល់ប្រាក់បម្រុងបន្ទាន់)\n"
                    f"2. វាយតម្លៃដោយកត្តាចម្រុះ ១៥ កត្តា (ដើមទុន ជំនាញ ឧបករណ៍ ពេលវេលា ទីតាំង និងហានិភ័យ) មិនមែនពឹងតែលើលុយសល់ទេ\n"
                    f"3. ប្រភពប៉ាន់ស្មាន៖ {top['evidence_quality']} — ពិន្ទុនេះមិនមែនជាប្រូបាប៊ីលីតេនៃភាពជោគជ័យទេ។"
                )
            else:
                answer_text = (
                    f"Why **{nm}** was recommended (suitability {top['suitability_score']}/100):\n"
                    f"1. Meets hard capital eligibility (est. ${top['total_required_capital_usd']:,.0f} without touching your emergency reserve)\n"
                    f"2. Ranked via 15 balanced factors (capital fit, skills, equipment, hours, location, and risk), not remaining cash alone\n"
                    f"3. Evidence quality: {top['evidence_quality']} — suitability is NOT a probability of success."
                )
        else:
            answer_text = (
                "មិនទាន់មានបញ្ជីអាជីវកម្មដែលបានណែនាំនៅឡើយទេ។ សូមប្រាប់ដើមទុន និងខេត្តរបស់អ្នកជាមុនសិន។"
                if km else
                "No recommendations have been generated yet in this session. Share your budget and province first."
            )

    # 4I. Business Details ("ចង់ដឹងលម្អិតពីមួយទី១")
    elif primary == "BUSINESS_DETAILS" and primary_target_id and opportunity_by_id(primary_target_id):
        tools_used.append("catalog_business_details")
        opp = opportunity_by_id(primary_target_id)
        nm = f"{opp['name_km']} ({opp['name_en']})" if km else f"{opp['name_en']} ({opp['name_km']})"
        scr = opp.get("startup_cost_range_usd") or {}
        wcr = opp.get("working_capital_requirements") or {}
        lo, base, hi = float(scr.get("min") or 0.0), float(scr.get("base") or 0.0), float(scr.get("max") or 0.0)
        wc = float(wcr.get("estimated_usd_with_rent") or wcr.get("estimated_usd_without_rent") or 0.0)
        structured_out["business_detail"] = opp
        if km:
            answer_text = (
                f"ព័ត៌មានលម្អិតសម្រាប់ **{nm}**៖\n"
                f"• ប្រភេទ៖ {opp['category']} / {opp['subcategory']} | ទម្រង់៖ {', '.join(opp['supported_modes'])}\n"
                f"• ដើមទុនចាប់ផ្តើមប៉ាន់ស្មាន៖ ${lo:,.0f} – ${hi:,.0f} (មធ្យម ${base:,.0f}) + ទុនបង្វិល ≈ ${wc:,.0f}\n"
                f"• ជំនាញចាំបាច់៖ {', '.join(opp.get('required_skills') or ['ទូទៅ'])}\n"
                f"• ឧបករណ៍សំខាន់ៗ៖ {', '.join(opp.get('required_equipment') or ['ឧបករណ៍មូលដ្ឋាន'])}\n"
                f"• កម្រិតភស្តុតាង៖ {opp['evidence_quality']} (សូមផ្ទៀងផ្ទាត់តម្លៃជាក់ស្តែងនៅមូលដ្ឋាន)។"
            )
        else:
            answer_text = (
                f"Business Details for **{nm}**:\n"
                f"• Sector: {opp['category']} / {opp['subcategory']} | Modes: {', '.join(opp['supported_modes'])}\n"
                f"• Est. startup cost: ${lo:,.0f} – ${hi:,.0f} (base ${base:,.0f}) + working capital ≈ ${wc:,.0f}\n"
                f"• Required skills: {', '.join(opp.get('required_skills') or ['general'])}\n"
                f"• Key equipment: {', '.join(opp.get('required_equipment') or ['basic tools'])}\n"
                f"• Evidence quality: {opp['evidence_quality']} (verify local Cambodian quotes independently)."
            )

    # 4J. Alternative Business / Business Recommendation / Profile/Budget/Reserve/Location/Skill/Exclusion/Follow-Up
    elif primary in (
        "BUSINESS_RECOMMENDATION",
        "ALTERNATIVE_BUSINESS",
        "CONTEXTUAL_FOLLOW_UP",
        "CORRECTION",
        "BUDGET_UPDATE",
        "RESERVE_UPDATE",
        "LOCATION_UPDATE",
        "SKILL_UPDATE",
        "BUSINESS_INTEREST",
        "BUSINESS_EXCLUSION",
        "PROFILE_UPDATE",
    ):
        # If asking for alternatives ("មានអ្វីផ្សេងទៀតទេ?"), exclude already-shown top items temporarily!
        rec_profile = copy.deepcopy(eff_profile)
        if primary == "ALTERNATIVE_BUSINESS":
            shown = [r["business_id"] for r in mem["recommendation_memory"]["last_recommendations"]]
            rec_profile["excluded_categories"] = sorted(set(list(rec_profile.get("excluded_categories") or []) + shown))

        if rec_profile.get("investment_budget") is None:
            # Smart single-question clarification: acknowledge what we saved and ask ONLY for budget!
            prov_note = f"នៅ{rec_profile['province']} " if rec_profile.get("province") else ""
            if km:
                answer_text = (
                    f"ខ្ញុំបានកត់ត្រាព័ត៌មានរបស់អ្នករួចរាល់{(' (' + prov_note.strip() + ')') if prov_note else ''}។ "
                    f"ដើម្បីខ្ញុំអាចណែនាំអាជីវកម្មដែលសមស្រប និងអាចចាប់ផ្តើមបានពិតប្រាកដ តើអ្នកមាន**ដើមទុនវិនិយោគប្រហែលប៉ុន្មាន** (ជា USD ឬ KHR)?"
                )
            else:
                prov_en = f" ({rec_profile['province']})" if rec_profile.get("province") else ""
                answer_text = (
                    f"I have saved your profile details{prov_en}. "
                    f"To recommend financially eligible businesses, what is your **starting investment budget** (in USD or KHR)?"
                )
            return _pack(answer_text, tool_calls=["memory_update", "clarification_gate"], clarification_requested=True)

        # Phase 2: Range + Reserve conflict & partial feasibility handling!
        is_range_budget = (
            rec_profile.get("budget_qualifier") == "range"
            and rec_profile.get("budget_min") is not None
            and rec_profile.get("budget_max") is not None
            and float(rec_profile["budget_max"]) > float(rec_profile["budget_min"])
        )
        r_c = float(rec_profile.get("emergency_reserve") or 0.0)
        cur_c = rec_profile.get("currency") or "USD"

        if is_range_budget:
            b_min = float(rec_profile["budget_min"])
            b_max = float(rec_profile["budget_max"])
            if r_c > b_max:
                ans_conflict = (
                    f"សម្គាល់៖ ប្រាក់បម្រុងគ្រាអាសន្ន ({_fmt_money(r_c, cur_c)}) ធំជាងចន្លោះដើមទុនទាំងមូល ({_fmt_money(b_min, cur_c)}–{_fmt_money(b_max, cur_c)}) ដូច្នេះដើមទុនអាចប្រើបានគឺ 0។ SmartRobor មិនកាត់ប្រាក់បម្រុងដោយស្វ័យប្រវត្តិទេ។"
                    if km else
                    f"Validation notice: Your protected emergency reserve ({_fmt_money(r_c, cur_c)}) exceeds your entire budget range ({_fmt_money(b_min, cur_c)}–{_fmt_money(b_max, cur_c)}), leaving zero investable capital. SmartRobor never reduces emergency reserves automatically."
                )
                return _pack(
                    ans_conflict,
                    tool_calls=["constraint_conflict_guard"],
                    is_hypothetical=is_hyp,
                    clarification_requested=True,
                    structured_data={"constraint_conflict": {"budget_min": b_min, "budget_max": b_max, "emergency_reserve": r_c, "reserve_reduced": False}},
                )
            if r_c > b_min:
                # Reserve exceeds LOWER bound only — evaluate feasible upper-bound portion strictly as CONDITIONAL & ask clarification!
                avail_max = float((D(str(b_max)) - D(str(r_c))).quantize(D("0.01"), rounding=ROUND_HALF_UP))
                hi_prof = copy.deepcopy(rec_profile)
                hi_prof["investment_budget"] = b_max
                hi_res = recommend_v75(profile=_build_v75_profile_payload(hi_prof, out_lang), top_n=requested_top_n, include_rag_evidence=False)
                cond_list = hi_res["recommendations"]
                c_names = ", ".join((x.get("business_name_km") if km else x.get("business_name")) or x["business_id"] for x in cond_list[:3]) or ("គ្មាន" if km else "none")
                ans_part = (
                    f"សម្គាល់ការប៉ះទង្គិចចន្លោះដើមទុន៖ ប្រាក់បម្រុងគ្រាអាសន្ន ({_fmt_money(r_c, cur_c)}) ធំជាងកម្រិតអប្បបរមា ({_fmt_money(b_min, cur_c)}) ដូច្នេះនៅកម្រិតទាបបំផុតដើមទុនប្រើបានគឺ $0 (SmartRobor មិនកាត់ប្រាក់បម្រុងទេ)។\n"
                    f"• ប្រសិនបើអ្នកមានទុនដល់កម្រិតអតិបរមា ({_fmt_money(b_max, cur_c)}) ដើមទុនប្រើបានអតិបរមាគឺ **{_fmt_money(avail_max, cur_c)}** — ជម្រើសមានលក្ខខណ្ឌ៖ {c_names}។\n"
                    f"• សូមបញ្ជាក់ដើមទុនជាក់លាក់ ឬប្រាក់បម្រុងរបស់អ្នក។"
                    if km else
                    f"Range-Reserve Conflict Notice: Your protected emergency reserve ({_fmt_money(r_c, cur_c)}) exceeds the lower budget bound ({_fmt_money(b_min, cur_c)}), leaving $0 available at the lower bound (your reserve is NEVER reduced).\n"
                    f"• Only if your capital reaches the upper bound ({_fmt_money(b_max, cur_c)}), up to **{_fmt_money(avail_max, cur_c)}** would be available — conditional options: {c_names}.\n"
                    f"• Please clarify your exact confirmed budget or emergency reserve."
                )
                return _pack(
                    ans_part,
                    tool_calls=["constraint_conflict_guard", "recommendation_engine_v75"],
                    is_hypothetical=is_hyp,
                    clarification_requested=True,
                    structured_data={
                        "range_reserve_partial_conflict": {
                            "budget_min": b_min, "budget_max": b_max, "emergency_reserve": r_c,
                            "available_capital_min": float((D(str(b_min)) - D(str(r_c))).quantize(D("0.01"))),
                            "available_capital_max": avail_max, "reserve_reduced": False,
                            "upper_bound_conditional_ids": [x["business_id"] for x in cond_list],
                        }
                    },
                )
        elif (
            rec_profile.get("emergency_reserve") is not None
            and rec_profile.get("investment_budget") is not None
            and r_c > float(rec_profile["investment_budget"])
        ):
            b_c = float(rec_profile["investment_budget"])
            ans_conflict = (
                f"សម្គាល់៖ ប្រាក់បម្រុងគ្រាអាសន្នដែលអ្នកបានកំណត់ ({_fmt_money(r_c, cur_c)}) ធំជាងដើមទុនក្នុងសេណារីយ៉ូនេះ ({_fmt_money(b_c, cur_c)}) ដូច្នេះដើមទុនអាចប្រើបានគឺ 0។ "
                f"SmartRobor មិនកាត់បន្ថយប្រាក់បម្រុងរបស់អ្នកដោយស្វ័យប្រវត្តិទេ — សូមបញ្ជាក់ប្រសិនបើអ្នកចង់ប្តូរចំនួនប្រាក់បម្រុង ឬបង្កើនដើមទុន។"
                if km else
                f"Notice: Your protected emergency reserve ({_fmt_money(r_c, cur_c)}) exceeds the budget in this scenario ({_fmt_money(b_c, cur_c)}), leaving zero investable capital. "
                f"SmartRobor never reduces your emergency reserve automatically — please confirm if you wish to adjust either amount."
            )
            return _pack(
                ans_conflict,
                tool_calls=["constraint_conflict_guard"],
                is_hypothetical=is_hyp,
                clarification_requested=True,
                structured_data={"constraint_conflict": {"budget": b_c, "emergency_reserve": r_c, "reserve_reduced": False}},
            )

        tools_used.append("recommendation_engine_v75")
        if is_range_budget:
            lo_prof = copy.deepcopy(rec_profile)
            lo_prof["investment_budget"] = float(rec_profile["budget_min"])
            rec_res = recommend_v75(
                profile=_build_v75_profile_payload(lo_prof, out_lang),
                top_n=requested_top_n,
                include_rag_evidence=True,
            )
            hi_prof = copy.deepcopy(rec_profile)
            hi_prof["investment_budget"] = float(rec_profile["budget_max"])
            hi_res = recommend_v75(
                profile=_build_v75_profile_payload(hi_prof, out_lang),
                top_n=requested_top_n,
                include_rag_evidence=False,
            )
            lo_ids = {r["business_id"] for r in rec_res["recommendations"]}
            upper_only = [r for r in hi_res["recommendations"] if r["business_id"] not in lo_ids]
            recommendations_out = rec_res["recommendations"]
            avail_min_val = float((D(str(rec_profile["budget_min"])) - D(str(r_c))).quantize(D("0.01"), rounding=ROUND_HALF_UP))
            avail_max_val = float((D(str(rec_profile["budget_max"])) - D(str(r_c))).quantize(D("0.01"), rounding=ROUND_HALF_UP))
            structured_out["range_recommendation_split"] = {
                "budget_min": float(rec_profile["budget_min"]),
                "budget_max": float(rec_profile["budget_max"]),
                "emergency_reserve": r_c,
                "available_capital_min": avail_min_val,
                "available_capital_max": avail_max_val,
                "currency": cur_c,
                "lower_bound_eligible_ids": [r["business_id"] for r in recommendations_out],
                "upper_bound_conditional_ids": [r["business_id"] for r in upper_only],
                "upper_bound_assumed_confirmed": False,
            }
            if not is_hyp and primary != "ALTERNATIVE_BUSINESS":
                record_recommendations_v76(mem, recommendations_out, rec_res.get("conditional_alternatives") or [], rec_profile)
            for r in recommendations_out:
                for cl in r.get("claim_verification", {}).get("claims", [])[:2]:
                    claims.append(cl)
            range_note = (
                f"\nចំណាំអំពីចន្លោះដើមទុន ({_fmt_money(rec_profile['budget_min'], cur_c)} – {_fmt_money(rec_profile['budget_max'], cur_c)}, ប្រាក់បម្រុង {_fmt_money(r_c, cur_c)} → ទុនប្រើបាន {_fmt_money(avail_min_val, cur_c)} – {_fmt_money(avail_max_val, cur_c)})៖ "
                f"ជម្រើសសមស្របខាងលើគណនាតាមកម្រិតអប្បបរមា ({_fmt_money(avail_min_val, cur_c)}) ដោយមិនសន្មតថាអ្នកមានចំនួនអតិបរមាទេ។"
                if km else
                f"\nBudget range note ({_fmt_money(rec_profile['budget_min'], cur_c)} – {_fmt_money(rec_profile['budget_max'], cur_c)}, reserve {_fmt_money(r_c, cur_c)} → available {_fmt_money(avail_min_val, cur_c)} – {_fmt_money(avail_max_val, cur_c)}): "
                f"Eligible options above are verified at the conservative minimum available capital ({_fmt_money(avail_min_val, cur_c)}); upper bound is never assumed confirmed."
            )
            if upper_only:
                u_names = ", ".join((x.get("business_name_km") if km else x.get("business_name")) or x["business_id"] for x in upper_only[:3])
                range_note += (
                    f"\n• ជម្រើសមានលក្ខខណ្ឌប្រសិនបើមានទុនប្រើបានដល់ {_fmt_money(avail_max_val, cur_c)}៖ {u_names}។"
                    if km else
                    f"\n• Conditional options requiring up to {_fmt_money(avail_max_val, cur_c)} available capital: {u_names}."
                )
            answer_text = _format_recs_answer(
                rec_res,
                km=km,
                mode=response_mode,
                is_hypothetical=is_hyp,
                corrections=mem_update["corrections"],
                extra_risk_note=range_note.strip(),
            )
        else:
            rec_res = recommend_v75(
                profile=_build_v75_profile_payload(rec_profile, out_lang),
                top_n=requested_top_n,
                include_rag_evidence=True,
            )
            recommendations_out = rec_res["recommendations"]
            structured_out["recommendation_meta"] = {
                "status": rec_res["recommendation_status"],
                "eligible_count": rec_res["eligible_count"],
                "conditional_count": rec_res["conditional_count"],
                "min_additional_capital_usd": rec_res["empty_result_guidance"]["min_additional_capital_usd"],
            }
            if not is_hyp and primary != "ALTERNATIVE_BUSINESS":
                record_recommendations_v76(mem, recommendations_out, rec_res.get("conditional_alternatives") or [], rec_profile)
            for r in recommendations_out:
                for cl in r.get("claim_verification", {}).get("claims", [])[:2]:
                    claims.append(cl)
            answer_text = _format_recs_answer(
                rec_res,
                km=km,
                mode=response_mode,
                is_hypothetical=is_hyp,
                corrections=mem_update["corrections"],
            )

    # 4K. Fallback: Search Advanced RRF Hybrid RAG or abstain honestly
    else:
        rag = search_rag_v76(norm["normalized_text"], method="rrf_filtered", k=3)
        tools_used.append("rag_rrf_fallback")
        citations = rag["items"]
        if not rag["insufficient_evidence"]:
            top_hit = rag["items"][0]
            answer_text = (
                f"ផ្អែកលើប្រភពក្នុងប្រព័ន្ធ ({top_hit['title']})៖\n{top_hit['text']}"
                if km else
                f"From SmartRobor Knowledge Base ({top_hit['title']}):\n{top_hit['text']}"
            )
        else:
            answer_text = rag["abstention_message_km"] if km else rag["abstention_message_en"]

    # 5. Optional Local Ollama Qwen3 4B Natural Language Polishing (numbers locked by verified draft!)
    provider = "deterministic"
    model_used = None
    gen_mode = "deterministic_grounded"
    fallback_reason = None
    llm_lat = None
    token_usage: dict[str, Any] = {"prompt_tokens": 0, "completion_tokens": 0}

    if use_llm and answer_text:
        tools_used.append("ollama_qwen3_polish")
        combined_prompt = (
            "You are SmartRobor AI, a practical, honest Cambodian business advisor. "
            f"Summarize the grounded advisory facts below into 2 to 4 concise, natural, polite sentences in "
            f"{'Khmer (ភាសាខ្មែរធម្មជាតិ)' if km else 'English'} ({response_mode} style). "
            "STRICT RULES: Keep EVERY number, currency, and business name EXACTLY identical. "
            "NEVER guarantee profitability, NEVER invent GPS coordinates, phone numbers, or prices.\n\n"
            f"User asked: {message}\n\nVerified SmartRobor facts:\n{answer_text[:950]}"
        )
        llm_res = generate_structured_answer(
            prompt=combined_prompt,
            language="km" if km else "en",
            model=model,
            num_predict=520 if km else 280,
            timeout=28.0,
            fallback_text=answer_text,
        )
        llm_lat = llm_res.get("latency_ms")
        token_usage = {
            "prompt_tokens": int(llm_res.get("prompt_eval_count") or 0),
            "completion_tokens": int(llm_res.get("eval_count") or 0),
        }
        if llm_res.get("generation_mode") == "llm" and llm_res.get("text"):
            # Verify LLM output did not trigger hallucination flags before accepting
            allowed_nums = {
                float(m.replace(",", ""))
                for m in re.findall(r"\b\d{1,3}(?:,\d{3})*(?:\.\d+)?\b|\b\d+(?:\.\d+)?\b", answer_text)
            }
            llm_gate = validate_response_for_hallucinations(
                response_text=llm_res["text"],
                confirmed_profile=mem["confirmed_profile"],
                allowed_numbers=allowed_nums,
                is_llm_output=True,
            )
            if llm_gate["passed"]:
                answer_text = llm_gate["cleaned_text"]
                provider = "ollama"
                model_used = llm_res.get("model") or model
                gen_mode = "llm_generated"
            else:
                gen_mode = "fallback_response"
                fallback_reason = f"llm_blocked_by_hallucination_gate:{','.join(llm_gate['issues'])}"
        else:
            gen_mode = "fallback_response"
            fallback_reason = llm_res.get("fallback_reason") or "ollama_unavailable"

    return _pack(
        answer_text,
        recommendations=recommendations_out,
        citations=citations,
        claims=claims,
        tool_calls=tools_used,
        structured_data=structured_out,
        is_hypothetical=is_hyp,
        generation_mode=gen_mode,
        provider=provider,
        model_used=model_used,
        fallback_reason=fallback_reason,
        llm_latency_ms=llm_lat,
        token_usage=token_usage,
    )
