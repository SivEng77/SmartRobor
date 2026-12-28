"""Phase 4 + Phase 10 + Phase 11: V7.3 Intelligent Conversation Memory & Grounded Bilingual Advisor.

Combines:
- V7.3 Advanced Khmer/English NLU (11 distinct financial fields, natural Khmer premises/risk/explain/what-if)
- V7.3 15-Factor Personalized Recommendations with Sector Diversity
- V7.3 Deterministic Financial What-If Q&A
- V7.3 Hybrid RAG with Clean Readable Citations
- V7.3 Local LLM (qwen3:4b Structured JSON) + Phase 10 Response Self-Checking (with single retry + fallback)
- Full compatibility with V7.2 session memory (`sr6` cookie, consent rules, reset, financial deletion)
"""

from __future__ import annotations

import uuid
from decimal import Decimal as D
from typing import Any

from pydantic import ValidationError

from src.v6.advisor import risks as v6_risks, suppliers as v6_suppliers
from src.v6.engine import Profile as BaseProfile, financial as FINANCIAL_FIELDS, summary as profile_summary
from src.v6_6.advisor import FRIENDLY_FOLLOWUPS, patch_profile_v66
from src.v6_6.rag import EvidenceSearchRequestV66
from src.v6_6.scoring import RecommendationRequestV66
from src.v7_3.financial_concepts import build_concept_answer
from src.v7_3.financial_qa import answer_financial_what_if, build_default_assumptions_for_category, serialize_money
from src.v7_3.khmer_nlu import extract_v73_intent
from src.v7_3.llm_service import BASELINE_MODEL, generate_structured_answer
from src.v7_3.rag_v73 import search_evidence_v73
from src.v7_3.recommendations import recommend_v73
from src.v7_3.self_check import validate_and_finalize_response

V73_EXTRA_PROFILE_KEYS = (
    "total_capital",
    "monthly_revenue",
    "monthly_profit",
    "monthly_expenses",
    "loan_amount",
    "existing_debt",
    "equipment_value",
    "risk_tolerance",
)


def _build_profile_summary(p, state: dict, info: dict, todo: list[str], currency_clarification: bool) -> dict[str, Any]:
    cur = p.currency or "USD"
    extras_v73 = state.get("v73_financial_slots", {})
    avail = (
        float(p.investment_budget - (p.emergency_reserve or D(0)))
        if p.investment_budget is not None
        else None
    )
    return {
        "investment_budget": float(p.investment_budget) if p.investment_budget is not None else None,
        "total_capital": extras_v73.get("total_capital"),
        "emergency_reserve": float(p.emergency_reserve) if p.emergency_reserve is not None else 0.0,
        "available_capital": avail,
        "currency": p.currency,
        "currency_clarification_required": currency_clarification,
        "province": p.province,
        "district": p.district,
        "commune": p.commune,
        "premises": p.premises,
        "skills": p.skills,
        "lacked_skills": state.get("lacked_skills", []),
        "experience_years": p.experience_years,
        "hours_per_week": p.hours_per_week,
        "schedule": p.schedule,
        "equipment": p.equipment,
        "risk_tolerance": extras_v73.get("risk_tolerance"),
        "expected_monthly_income": float(p.expected_monthly_income) if p.expected_monthly_income is not None else None,
        "monthly_profit": extras_v73.get("monthly_profit"),
        "monthly_revenue": extras_v73.get("monthly_revenue"),
        "monthly_expenses": extras_v73.get("monthly_expenses"),
        "max_monthly_rent": float(p.max_monthly_rent) if p.max_monthly_rent is not None else None,
        "loan_amount": extras_v73.get("loan_amount"),
        "existing_debt": extras_v73.get("existing_debt"),
        "equipment_value": extras_v73.get("equipment_value"),
        "preferred_categories": p.preferred_categories,
        "excluded_categories": p.excluded_categories,
        "goals": p.goals,
        "completeness_pct": info["completeness"],
        "missing_fields": todo,
        "monetary_contract": {
            "investment_budget": serialize_money(p.investment_budget, cur),
            "emergency_reserve": serialize_money(p.emergency_reserve or D(0), cur),
            "available_capital": serialize_money(avail, cur),
            "expected_monthly_income": serialize_money(p.expected_monthly_income, cur),
            "max_monthly_rent": serialize_money(p.max_monthly_rent, cur),
        },
    }


def respond_v73(
    state: dict,
    message: str,
    lang: str | None = None,
    use_llm: bool = False,
    model: str = BASELINE_MODEL,
) -> dict[str, Any]:
    """Handle one V7.3 conversational turn with intelligent memory, 15-factor ranking, what-if QA & self-checking."""
    old = {**state.get("v66_profile_extras", {}), **state.get("profile", {})}
    nlu = extract_v73_intent(message, current_profile=old, lang_hint=lang)
    km = nlu["language"] == "km"

    def t(en: str, kh: str) -> str:
        return kh if km else en

    # 1. Control commands (cleanly clearing all V6.6 + V7.3 ephemeral keys)
    if "new_conversation" in nlu["intents"]:
        if state.get("history"):
            archives = state.setdefault("archives", {})
            archives[uuid.uuid4().hex] = {k: state.get(k, []) for k in ("history", "scenarios", "last")}
            if len(archives) > 10:
                archives.pop(next(iter(archives)))
        for k in (
            "history", "scenarios", "last", "last_nonempty", "profile",
            "v66_profile_extras", "v73_financial_slots", "lacked_skills",
            "pending", "skips", "previous_ids",
        ):
            state.pop(k, None)
        return {
            "engine": "7.3",
            "language": nlu["language"],
            "primary_intent": "new_conversation",
            "answer": t("Started a new conversation.", "បានចាប់ផ្តើមការសន្ទនាថ្មី។"),
            "provider": "deterministic",
            "model": None,
            "generation_mode": "deterministic_fallback",
            "self_check": {"passed": True, "status": "passed", "failure_reasons": []},
            "recommendations": [],
            "requested_count": None,
            "returned_count": 0,
        }

    if "start_over" in nlu["intents"]:
        state.clear()
        return {
            "engine": "7.3",
            "language": nlu["language"],
            "primary_intent": "start_over",
            "answer": t("All conversation memory cleared.", "បានសម្អាតព័ត៌មានសន្ទនាទាំងអស់។"),
            "provider": "deterministic",
            "model": None,
            "generation_mode": "deterministic_fallback",
            "self_check": {"passed": True, "status": "passed", "failure_reasons": []},
            "recommendations": [],
            "requested_count": None,
            "returned_count": 0,
        }

    if "forget_finances" in nlu["intents"]:
        for k in FINANCIAL_FIELDS + ["exchange_rate"]:
            state.get("profile", {}).pop(k, None)
        state.get("v66_profile_extras", {}).pop("working_capital_months", None)
        for fk in V73_EXTRA_PROFILE_KEYS:
            if fk != "risk_tolerance":
                state.get("v73_financial_slots", {}).pop(fk, None)
        for k in ("last", "last_nonempty", "scenarios", "previous_ids", "pending"):
            state.pop(k, None)
        return {
            "engine": "7.3",
            "language": nlu["language"],
            "primary_intent": "forget_finances",
            "answer": t("Financial details removed from this session.", "បានលុបព័ត៌មានហិរញ្ញវត្ថុចេញពីវគ្គសន្ទនានេះ។"),
            "provider": "deterministic",
            "model": None,
            "generation_mode": "deterministic_fallback",
            "self_check": {"passed": True, "status": "passed", "failure_reasons": []},
            "recommendations": [],
            "requested_count": None,
            "returned_count": 0,
        }

    if "multiple_provinces" in nlu["warnings"]:
        return {
            "engine": "7.3",
            "language": nlu["language"],
            "answer": t("Please choose one province at a time.", "សូមជ្រើសរើសខេត្ត ឬរាជធានីម្តងមួយ។"),
            "provider": "deterministic",
            "model": None,
            "generation_mode": "deterministic_fallback",
            "self_check": {"passed": True, "status": "passed", "failure_reasons": []},
            "recommendations": [],
            "requested_count": nlu["requested_count"],
            "returned_count": 0,
        }

    if "mixed_currencies" in nlu["warnings"]:
        return {
            "engine": "7.3",
            "language": nlu["language"],
            "answer": t("Please use one currency (USD or KHR) per profile.", "សូមប្រើរូបិយប័ណ្ណតែមួយ (USD ឬ KHR) ក្នុងព័ត៌មានផ្ទាល់ខ្លួនមួយ។"),
            "provider": "deterministic",
            "model": None,
            "generation_mode": "deterministic_fallback",
            "self_check": {"passed": True, "status": "passed", "failure_reasons": []},
            "recommendations": [],
            "requested_count": nlu["requested_count"],
            "returned_count": 0,
        }

    if "unsupported_profit_guarantee" in nlu["intents"]:
        ans = t(
            "SmartRobor AI does not predict or guarantee startup profitability because historical models failed geographic holdout validation. I can instead evaluate simulated startup costs, break-even thresholds, and stress tests.",
            "SmartRobor AI មិនព្យាករណ៍ ឬធានាប្រាក់ចំណេញសម្រាប់អាជីវកម្មថ្មីទេ ព្រោះគំរូទិន្នន័យចាស់មិនទាន់ឆ្លងផុតការផ្ទៀងផ្ទាត់ឆ្លងខេត្ត។ ខ្ញុំអាចជួយគណនាដើមទុនសន្មត ចំណុចរួចថ្លៃដើម និងការសាកល្បងសម្ពាធហិរញ្ញវត្ថុជំនួសវិញ។",
        )
        return {
            "engine": "7.3",
            "language": nlu["language"],
            "primary_intent": "unsupported_profit_guarantee",
            "answer": ans,
            "provider": "deterministic",
            "model": None,
            "generation_mode": "deterministic_fallback",
            "profitability_prediction_enabled": False,
            "self_check": {"passed": True, "status": "passed", "failure_reasons": []},
            "recommendations": [],
            "requested_count": nlu["requested_count"],
            "returned_count": 0,
        }

    # 2. Separate V7.3 extra financial slots (debt/loan/expenses/equipment/revenue/profit/risk_tolerance)
    v73_slots = dict(state.get("v73_financial_slots", {}))
    for fk in ("total_capital", "monthly_revenue", "monthly_profit", "monthly_expenses", "loan_amount", "existing_debt", "equipment_value"):
        if fk in nlu["financial_slots"]:
            v73_slots[fk] = nlu["financial_slots"][fk]
    delta_for_profile = dict(nlu["delta"])
    if "risk_tolerance" in delta_for_profile:
        v73_slots["risk_tolerance"] = delta_for_profile.pop("risk_tolerance")

    # 3. Validate financial & profile update cleanly (never dumping Pydantic tracebacks)
    try:
        p = patch_profile_v66(old, delta_for_profile)
    except ValidationError as err:
        msgs = [e.get("msg", "").removeprefix("Value error, ") for e in err.errors()]
        clean_err = "; ".join(m for m in msgs if m) or "Invalid financial input."
        return {
            "engine": "7.3",
            "language": nlu["language"],
            "validation_error": True,
            "answer": t(f"Financial validation error: {clean_err}", f"កំហុសផ្ទៀងផ្ទាត់ហិរញ្ញវត្ថុ៖ {clean_err}"),
            "provider": "deterministic",
            "model": None,
            "generation_mode": "deterministic_fallback",
            "self_check": {"passed": True, "status": "passed", "failure_reasons": []},
            "recommendations": [],
            "requested_count": nlu["requested_count"],
            "returned_count": 0,
        }
    except ValueError as err:
        return {
            "engine": "7.3",
            "language": nlu["language"],
            "validation_error": True,
            "answer": t(f"Financial validation error: {err}", f"កំហុសផ្ទៀងផ្ទាត់ហិរញ្ញវត្ថុ៖ {err}"),
            "provider": "deterministic",
            "model": None,
            "generation_mode": "deterministic_fallback",
            "self_check": {"passed": True, "status": "passed", "failure_reasons": []},
            "recommendations": [],
            "requested_count": nlu["requested_count"],
            "returned_count": 0,
        }

    # Persist updated profile & V7.3 slots
    dumped = p.model_dump(mode="json", exclude_none=True)
    base_fields = set(BaseProfile.model_fields)
    state["profile"] = {k: v for k, v in dumped.items() if k in base_fields}
    state["v66_profile_extras"] = {k: v for k, v in dumped.items() if k not in base_fields}
    state["v73_financial_slots"] = v73_slots
    if nlu.get("lacked_skills"):
        state["lacked_skills"] = sorted(set(state.get("lacked_skills", []) + nlu["lacked_skills"]))
    if ("change_location" in nlu["intents"]) or (
        delta_for_profile.get("currency") and old.get("currency") and delta_for_profile["currency"] != old.get("currency")
    ):
        state.pop("last_nonempty", None)

    info = profile_summary(p)
    answered_keys = {k for k, v in state["profile"].items() if v is not None}
    skipped = set(state.get("skips", []))
    todo = [k for k in info["missing"] if k not in skipped and k not in answered_keys]
    state["pending"] = todo[0] if todo else None

    currency_clarification = p.investment_budget is not None and p.currency is None
    prof_summary = _build_profile_summary(p, state, info, todo, currency_clarification)
    pool_prev = state.get("last_nonempty") or state.get("last") or []

    # Helper to pick targeted recommendation by ordinal (e.g., "the first recommendation", "the second business")
    target_ord = nlu.get("target_ordinal")
    targeted_rec = (
        pool_prev[target_ord - 1]
        if (target_ord and 1 <= target_ord <= len(pool_prev))
        else (pool_prev[0] if pool_prev else None)
    )

    # 4. Deterministic Phase 11 Financial What-If Question Handler
    if nlu["primary_intent"] == "financial_what_if" and nlu.get("what_if"):
        bid = targeted_rec["business_id"] if targeted_rec else next(iter(p.preferred_categories), "cafe")
        bname = (
            (targeted_rec["business_name_km"] if km else targeted_rec["business_name"])
            if targeted_rec
            else bid.replace("_", " ").title()
        )
        assump = build_default_assumptions_for_category(
            business_id=bid,
            premises=p.premises or "rent",
            currency=p.currency or "USD",
        )
        wif_res = answer_financial_what_if(
            what_if=nlu["what_if"],
            assumptions=assump,
            investment_budget=float(p.investment_budget or 5000),
            emergency_reserve=float(p.emergency_reserve or 1000),
            premises=p.premises or "rent",
            language=nlu["language"],
            business_label=bname,
        )
        state.setdefault("history", []).append({
            "question": message, "answer": wif_res["answer"],
            "provider": "deterministic", "model": None, "generation_mode": "deterministic_fallback",
            "returned_count": 0,
        })
        return {
            "engine": "7.3",
            "language": nlu["language"],
            "primary_intent": "financial_what_if",
            "intents": nlu["intents"],
            "provider": "deterministic",
            "model": None,
            "generation_mode": "deterministic_fallback",
            "profitability_prediction_enabled": False,
            "answer": wif_res["answer"],
            "what_if_calculation": wif_res["calculation"],
            "profile_summary": prof_summary,
            "self_check": {"passed": True, "status": "passed", "failure_reasons": []},
            "recommendations": [],
            "requested_count": None,
            "returned_count": 0,
            "sources": [],
        }

    # 4a-bis. MoC Registered Business Directory Search Handler (V7.3.1 fix)
    if nlu["primary_intent"] == "directory_search":
        from src.v7_3.data_intelligence import search_moc_fast

        kw = nlu.get("directory_query") or ""
        moc_res = search_moc_fast(keyword=kw, province=p.province, size=5)
        items = moc_res.get("items", [])
        total_found = moc_res.get("total", 0)
        if items:
            lines = [
                f"- {it.get('name_en') or it.get('name_km') or it.get('id')} ({it.get('province') or 'Cambodia'} — MoC registered, no GPS)"
                for it in items[:5]
            ]
            ans_dir = (
                f"រកឃើញក្រុមហ៊ុនចុះបញ្ជីនៅក្រសួងពាណិជ្ជកម្ម (MoC) ចំនួន {total_found:,} សម្រាប់ '{kw or p.province or 'Cambodia'}' (ឧទាហរណ៍ ៥ ដំបូង — មិនមានកូអរដោនេ GPS និងត្រូវផ្ទៀងផ្ទាត់ស្ថានភាពប្រតិបត្តិការដោយផ្ទាល់)៖\n"
                + "\n".join(lines)
                if nlu["language"] == "km"
                else f"Found {total_found:,} Ministry of Commerce (MoC) registered businesses matching '{kw or p.province or 'Cambodia'}' (showing top 5; MoC administrative records have no GPS coordinates and unverified operating status):\n"
                + "\n".join(lines)
            )
        else:
            ans_dir = (
                f"មិនរកឃើញក្រុមហ៊ុនចុះបញ្ជី MoC ដែលត្រូវនឹង '{kw}' នៅ {p.province or 'កម្ពុជា'} ទេ។"
                if nlu["language"] == "km"
                else f"No MoC registered companies matched '{kw}' in {p.province or 'Cambodia'}."
            )
        state.setdefault("history", []).append({
            "question": message, "answer": ans_dir,
            "provider": "deterministic", "model": None, "generation_mode": "deterministic_fallback",
            "returned_count": 0,
        })
        return {
            "engine": "7.3",
            "language": nlu["language"],
            "primary_intent": "directory_search",
            "intents": nlu["intents"],
            "provider": "deterministic",
            "model": None,
            "generation_mode": "deterministic_fallback",
            "profitability_prediction_enabled": False,
            "answer": ans_dir,
            "directory_results": moc_res,
            "profile_summary": prof_summary,
            "self_check": {"passed": True, "status": "passed", "failure_reasons": []},
            "recommendations": [],
            "requested_count": None,
            "returned_count": 0,
            "sources": [{"source_name": "Ministry of Commerce (MoC) Cambodia Company Registry (has_gps=False)"}],
        }

    # 4b. General Financial & Business Concept / Definition Handler (Phase 9 fix!)
    # Answers the latest concept question directly while preserving the user's saved session profile untouched.
    if nlu["primary_intent"] == "concept_question":
        topic = nlu.get("concept_topic") or "general_business_knowledge"
        rag_hits = []
        try:
            ev = search_evidence_v73(EvidenceSearchRequestV66(query=message, mode="reranked", k=3))
            rag_hits = ev["items"]
        except Exception:
            rag_hits = []

        det_concept, allowed_cnums = build_concept_answer(
            topic=topic,
            question=message,
            language=nlu["language"],
            rag_items=rag_hits,
        )
        c_provider = "deterministic"
        c_model = None
        c_mode = "deterministic_fallback"
        c_latency = None
        c_fb_reason = None
        c_candidate = det_concept

        if use_llm:
            rag_ctx = "\n".join(f"- {h['text']} ({h['source_name']})" for h in rag_hits[:2])
            c_prompt = (
                "You are SmartRobor AI, a clear and helpful Cambodian business & finance educator.\n"
                f"User's current question: {message}\n"
                "STRICT RULES:\n"
                "- Answer ONLY the user's current conceptual/definition question clearly and concisely.\n"
                "- Do NOT repeat any previous budget recommendation or dollar amount from earlier turns.\n"
                "- Do NOT guarantee profits or mention internal file paths.\n"
                f"Verified reference definition:\n{det_concept}\n"
                + (f"Retrieved knowledge context:\n{rag_ctx}\n" if rag_ctx else "")
            )
            llm_c = generate_structured_answer(
                prompt=c_prompt,
                language=nlu["language"],
                model=model,
                fallback_text=det_concept,
            )
            c_latency = llm_c.get("latency_ms")
            c_fb_reason = llm_c.get("fallback_reason")
            if llm_c["generation_mode"] == "llm":
                c_candidate = llm_c["text"]
                c_provider = "ollama"
                c_model = llm_c["model"]
                c_mode = "llm"

        def _retry_concept(reasons: list[str]) -> dict[str, Any]:
            rp = (
                f"Previous draft failed grounding checks ({', '.join(reasons)}). "
                f"Answer ONLY '{message}' cleanly using this verified definition:\n{det_concept}"
            )
            return generate_structured_answer(
                prompt=rp, language=nlu["language"], model=model, max_retries=0, fallback_text=det_concept
            )

        checked_c = validate_and_finalize_response(
            candidate_text=c_candidate,
            deterministic_fallback=det_concept,
            language=nlu["language"],
            allowed_numbers=allowed_cnums,
            expected_province=None,  # General concept questions are location-independent
            excluded_categories=None,
            is_llm_output=(c_mode == "llm"),
            retry_fn=_retry_concept if c_mode == "llm" else None,
        )
        final_c = checked_c["text"]
        if checked_c["fell_back_to_deterministic"] and c_mode == "llm":
            c_provider = "deterministic"
            c_model = None
            c_mode = "deterministic_fallback"
            c_fb_reason = "self_check_rejected:" + ",".join(checked_c["failure_reasons"])

        state.setdefault("history", []).append({
            "question": message, "answer": final_c, "provider": c_provider,
            "model": c_model, "generation_mode": c_mode, "returned_count": 0,
        })
        state["history"] = state["history"][-30:]
        return {
            "engine": "7.3",
            "language": nlu["language"],
            "primary_intent": "concept_question",
            "intents": nlu["intents"],
            "concept_topic": topic,
            "provider": c_provider,
            "model": c_model,
            "generation_mode": c_mode,
            "llm_latency_ms": c_latency,
            "fallback_reason": c_fb_reason,
            "profitability_prediction_enabled": False,
            "answer": final_c,
            "profile_summary": prof_summary,
            "self_check": {
                "passed": checked_c["self_check_passed"],
                "status": checked_c["self_check_status"],
                "retry_attempted": checked_c["retry_attempted"],
                "failure_reasons": checked_c["failure_reasons"],
                "fell_back_to_deterministic": checked_c["fell_back_to_deterministic"],
            },
            "recommendations": [],
            "requested_count": None,
            "returned_count": 0,
            "sources": rag_hits,
        }

    # 5. Business Plan Handoff (respecting target ordinal like "generate a plan for the second business")
    if nlu["primary_intent"] == "create_business_plan":
        suggested_cat = (targeted_rec["business_id"] if targeted_rec else None) or next(iter(p.preferred_categories), "cafe")
        suggested_name = (
            (targeted_rec["business_name_km"] if km else targeted_rec["business_name"])
            if targeted_rec
            else suggested_cat.replace("_", " ").title()
        )
        ans_bp = t(
            f"Ready to create a structured 17-section business plan for {suggested_name} in {p.province or 'Cambodia'}. Open the Business Plan Wizard or POST /api/v7/projects.",
            f"រួចរាល់សម្រាប់ការបង្កើតផែនការអាជីវកម្ម ១៧ ផ្នែកសម្រាប់ {suggested_name} នៅ{p.province or 'កម្ពុជា'}។ សូមបើកកម្មវិធីបង្កើតផែនការអាជីវកម្ម ឬប្រើ API /api/v7/projects។",
        )
        handoff = {
            "business_category": suggested_cat,
            "business_name": suggested_name,
            "province": p.province or "Phnom Penh",
            "investment_budget": float(p.investment_budget) if p.investment_budget is not None else None,
            "emergency_reserve": float(p.emergency_reserve or 0),
            "currency": p.currency or "USD",
            "available_premises": p.premises or "rent",
            "preferred_language": nlu["language"],
            "wizard_url": "/ui#wizard7",
            "api_endpoint": "/api/v7/projects",
        }
        state.setdefault("history", []).append({
            "question": message, "answer": ans_bp, "provider": "deterministic", "model": None,
            "generation_mode": "deterministic_fallback", "returned_count": 0,
        })
        return {
            "engine": "7.3",
            "language": nlu["language"],
            "primary_intent": "create_business_plan",
            "intents": nlu["intents"],
            "provider": "deterministic",
            "model": None,
            "generation_mode": "deterministic_fallback",
            "profitability_prediction_enabled": False,
            "answer": ans_bp,
            "business_plan_handoff": handoff,
            "profile_summary": prof_summary,
            "self_check": {"passed": True, "status": "passed", "failure_reasons": []},
            "recommendations": [],
            "requested_count": None,
            "returned_count": 0,
            "sources": [],
        }

    # 6. Explain Recommendation Intent ("ហេតុអ្វីបានជាអ្នកណែនាំមុខរបរនេះ?" / "Why did you recommend the first business?")
    if nlu["primary_intent"] == "explain_recommendation" and targeted_rec is not None:
        bname = targeted_rec["business_name_km"] if km else targeted_rec["business_name"]
        req_cap = targeted_rec["financial"]["total_required"]
        rem_cap = targeted_rec["financial"]["remaining_available_budget"]
        score = targeted_rec["suitability_score"]
        reasons_for = targeted_rec.get("reasons_for") or targeted_rec.get("advantages") or []
        reasons_against = targeted_rec.get("reasons_against") or targeted_rec.get("disadvantages") or []
        ans_exp = t(
            f"Why {bname} was recommended (Suitability {score:.1f}/100 — not a success probability): "
            f"Required simulated capital is ${req_cap:,.2f} leaving ${rem_cap:,.2f} buffer. "
            f"Strengths: {'; '.join(reasons_for[:2]) or 'Fits available capital'}. "
            f"Watch-outs: {'; '.join(reasons_against[:2]) or 'Customer demand is unverified'}.",
            f"មូលហេតុដែលណែនាំ {bname} (ពិន្ទុភាពសមស្រប {score:.1f}/100 · មិនមែនជាប្រូបាប៊ីលីតេជោគជ័យទេ)៖ "
            f"ទុនចាប់ផ្តើមសន្មតគឺ ${req_cap:,.2f} នៅសល់ប្រាក់បម្រុងប្រតិបត្តិការ ${rem_cap:,.2f}។ "
            f"ចំណុចគាំទ្រ៖ ត្រូវនឹងដើមទុន និងលក្ខខណ្ឌរបស់អ្នក។ ចំណុចត្រូវផ្ទៀងផ្ទាត់៖ តម្រូវការអតិថិជន និងថ្លៃជួលជាក់ស្តែងនៅមូលដ្ឋាន។",
        )
        state.setdefault("history", []).append({
            "question": message, "answer": ans_exp, "provider": "deterministic", "model": None,
            "generation_mode": "deterministic_fallback", "returned_count": 1,
        })
        return {
            "engine": "7.3",
            "language": nlu["language"],
            "primary_intent": "explain_recommendation",
            "intents": nlu["intents"],
            "provider": "deterministic",
            "model": None,
            "generation_mode": "deterministic_fallback",
            "profitability_prediction_enabled": False,
            "answer": ans_exp,
            "explained_business": targeted_rec,
            "profile_summary": prof_summary,
            "self_check": {"passed": True, "status": "passed", "failure_reasons": []},
            "recommendations": [targeted_rec],
            "requested_count": 1,
            "returned_count": 1,
            "sources": [],
        }

    # 7. Compare Risk Intent ("មួយណាមានហានិភ័យតិចជាង?" / "Which one has lower risk?")
    if nlu["primary_intent"] == "compare_risk" and pool_prev:
        risk_rank = {"low": 1, "medium": 2, "high": 3}
        ordered = sorted(
            pool_prev,
            key=lambda r: (
                risk_rank.get(r.get("risk_level", "medium"), 2),
                r["financial"]["total_required"],
            ),
        )
        safest = ordered[0]
        sname = safest["business_name_km"] if km else safest["business_name"]
        sreq = safest["financial"]["total_required"]
        srem = safest["financial"]["remaining_available_budget"]
        ans_risk = t(
            f"Among your eligible options, {sname} has the lowest relative capital/operational risk profile "
            f"(risk level: {safest.get('risk_level', 'medium')}, required: ${sreq:,.2f}, remaining buffer: ${srem:,.2f}). "
            f"Note: lower relative risk does NOT guarantee profitability.",
            f"ក្នុងចំណោមជម្រើសដែលសមស្រប {sname} មានកម្រិតហានិភ័យទាបជាងគេដោយប្រៀបធៀប "
            f"(ទុនត្រូវការ ${sreq:,.2f} · ប្រាក់សល់ ${srem:,.2f})។ "
            f"សម្គាល់៖ ហានិភ័យទាបជាងមិនមានន័យថាធានាប្រាក់ចំណេញទេ សូមផ្ទៀងផ្ទាត់តម្រូវការទីផ្សារជាក់ស្តែង។",
        )
        state.setdefault("history", []).append({
            "question": message, "answer": ans_risk, "provider": "deterministic", "model": None,
            "generation_mode": "deterministic_fallback", "returned_count": len(ordered),
        })
        return {
            "engine": "7.3",
            "language": nlu["language"],
            "primary_intent": "compare_risk",
            "intents": nlu["intents"],
            "provider": "deterministic",
            "model": None,
            "generation_mode": "deterministic_fallback",
            "profitability_prediction_enabled": False,
            "answer": ans_risk,
            "lowest_risk_option": safest,
            "profile_summary": prof_summary,
            "self_check": {"passed": True, "status": "passed", "failure_reasons": []},
            "recommendations": ordered,
            "requested_count": len(ordered),
            "returned_count": len(ordered),
            "sources": [],
        }

    # 8. Standard 15-Factor Personalized Ranking + Diversity
    req_count = nlu["requested_count"]
    compare_indices = nlu.get("compare_indices") or []
    effective_top = req_count if req_count in (1, 2, 3, 5, 10) else (
        max(compare_indices) if compare_indices else (2 if nlu["is_compare"] else 5)
    )
    if effective_top not in (1, 2, 3, 5, 10):
        effective_top = 5 if effective_top <= 5 else 10

    eval_profile = p
    if "alternatives" in nlu["intents"] and state.get("previous_ids"):
        eval_profile = p.model_copy(
            update={"excluded_categories": sorted(set(p.excluded_categories + state["previous_ids"]))}
        )

    # Inject risk_tolerance onto eval_profile dynamically (safe read via getattr in recommend_v73)
    rec_result = None
    if eval_profile.investment_budget is not None and (
        eval_profile.currency == "USD"
        or (eval_profile.currency == "KHR" and eval_profile.exchange_rate is not None)
    ):
        rec_result = recommend_v73(
            RecommendationRequestV66(
                profile=eval_profile,
                top_n=effective_top,
                cheap=nlu["cheap"],
            )
        )

    rows = rec_result["recommendations"] if rec_result else []
    discoverable = rec_result["discovery_only_categories"] if rec_result else []

    if nlu["is_compare"]:
        only_lang = set(delta_for_profile) <= {"language"}
        pool = pool_prev if (only_lang and pool_prev) else rows
        if compare_indices and pool:
            picked = [pool[idx - 1] for idx in compare_indices if 1 <= idx <= len(pool)]
            rows = picked if picked else pool[: (req_count or 2)]
        else:
            rows = pool[: (req_count or 2)]
        if rec_result is not None:
            rec_result["recommendations"] = rows
            rec_result["returned_count"] = len(rows)

    state["last"] = rows
    if rows:
        if not nlu["is_compare"]:
            state["last_nonempty"] = rows
        state["previous_ids"] = [r["business_id"] for r in rows]

    # Build grounded deterministic answer
    lines: list[str] = []
    allowed_nums: set[float] = set()
    if p.investment_budget is not None:
        allowed_nums.add(float(p.investment_budget))
    if p.emergency_reserve is not None:
        allowed_nums.add(float(p.emergency_reserve))
    if prof_summary["available_capital"] is not None:
        allowed_nums.add(float(prof_summary["available_capital"]))

    if currency_clarification:
        lines.append(
            t(
                f"You provided a budget of {float(p.investment_budget):,.2f} without specifying currency. Please specify USD ($) or KHR (៛ / រៀល).",
                f"អ្នកបានបញ្ចូលដើមទុន {float(p.investment_budget):,.2f} ដោយមិនទាន់បញ្ជាក់រូបិយប័ណ្ណ។ សូមបញ្ជាក់ថាជា ដុល្លារ (USD/$) ឬ រៀល (KHR/៛)។",
            )
        )
    elif p.investment_budget is not None and p.currency == "KHR" and p.exchange_rate is None:
        lines.append(
            t(
                "You entered a KHR budget. Please provide a dated KHR/USD exchange rate for USD catalog screening, or use the Financial Simulator directly in KHR.",
                "អ្នកបានបញ្ចូលដើមទុនជាប្រាក់រៀល (KHR)។ សូមផ្តល់អត្រាប្តូរប្រាក់រៀលទៅដុល្លារ ឬប្រើកម្មវិធីគណនាហិរញ្ញវត្ថុជាប្រាក់រៀលដោយផ្ទាល់។",
            )
        )
    elif rows:
        avail_v = float(prof_summary["available_capital"] or 0)
        resv_v = float(prof_summary["emergency_reserve"] or 0)
        lines.append(
            t(
                f"Based on available capital of ${avail_v:,.2f} (reserve ${resv_v:,.2f} protected; simulated USD templates — not a profitability probability):",
                f"ផ្អែកលើទុនប្រើប្រាស់បាន ${avail_v:,.2f} (ប្រាក់បម្រុង ${resv_v:,.2f} ត្រូវបានការពារ · ថ្លៃដើមសន្មតជាដុល្លារ មិនមែនជាប្រូបាប៊ីលីតេចំណេញទេ)៖",
            )
        )
        if req_count is not None and len(rows) < req_count:
            lines.append(
                t(
                    f"Only {len(rows)} eligible simulated option(s) fit your constraints out of {req_count} requested.",
                    f"មានជម្រើសអាជីវកម្មសមស្របតាមលក្ខខណ្ឌតែ {len(rows)} ក្នុងចំណោម {req_count} ដែលបានស្នើសុំ។",
                )
            )
        for i, r in enumerate(rows, 1):
            name = r["business_name_km"] if km else r["business_name"]
            req_cap = r["financial"]["total_required"]
            rem_cap = r["financial"]["remaining_available_budget"]
            score = r["suitability_score"]
            cov = r["evidence_coverage_pct"]
            allowed_nums.update({float(req_cap), float(rem_cap), float(score), float(cov)})
            lines.append(
                t(
                    f"{i}. {name} ({r['category']}) — Required: ${req_cap:,.2f} | Remaining: ${rem_cap:,.2f} | Fit: {score:.1f}/100 (Evidence {cov:.0f}%)",
                    f"{i}. {name} — ទុនត្រូវការ៖ ${req_cap:,.2f} | ប្រាក់សល់៖ ${rem_cap:,.2f} | ភាពសមស្រប៖ {score:.1f}/100 (ទិន្នន័យគ្របដណ្តប់ {cov:.0f}%)",
                )
            )
    elif p.investment_budget is not None and p.currency == "USD":
        avail_v = float(prof_summary["available_capital"] or 0)
        lines.append(
            t(
                f"No simulated physical template fits within ${avail_v:,.2f} available capital and current filters. You can explore discovery-only categories or model your own costs in the Financial Assumption Builder.",
                f"គ្មានគំរូហាងផ្ទាល់ណាដែលត្រូវនឹងទុនប្រើប្រាស់បាន ${avail_v:,.2f} និងលក្ខខណ្ឌបច្ចុប្បន្នទេ។ អ្នកអាចស្វែងរកប្រភេទអាជីវកម្មផ្សេង ឬបញ្ចូលការសន្មតចំណាយផ្ទាល់ខ្លួនក្នុងកម្មវិធីគណនាហិរញ្ញវត្ថុ។",
            )
        )

    if discoverable:
        d_names = ", ".join((d["business_name_km"] if km else d["business_name"]) for d in discoverable[:3])
        lines.append(
            t(
                f"Discovery-only ideas without pre-built cost templates: {d_names}.",
                f"គំនិតអាជីវកម្មបន្ថែម (មិនទាន់មានគំរូថ្លៃដើមស្រាប់)៖ {d_names}។",
            )
        )

    # Intelligent minimal clarification: ask ONLY one material missing field
    material_missing = [k for k in todo if k in ("investment_budget", "currency", "province", "premises", "emergency_reserve")]
    if material_missing and not rows:
        lines.append(FRIENDLY_FOLLOWUPS[material_missing[0]][int(km)])
    elif material_missing and len(lines) < 7 and material_missing[0] in ("province", "premises"):
        lines.append(
            t("Helpful next detail: ", "ព័ត៌មានបន្ថែមដែលមានប្រយោជន៍៖ ")
            + FRIENDLY_FOLLOWUPS[material_missing[0]][int(km)]
        )

    deterministic_text = "\n".join(lines) or t(
        "Tell me your budget, province, or skills so I can help you evaluate options.",
        "សូមប្រាប់ខ្ញុំអំពីដើមទុន ខេត្ត ឬជំនាញរបស់អ្នក ដើម្បីឱ្យខ្ញុំជួយវិភាគជម្រើសអាជីវកម្មជូន។",
    )

    # Clean RAG retrieval (never exposing developer paths)
    evidence_hits = []
    if nlu["primary_intent"] in ("retrieve_business_knowledge", "finance_explain", "risk", "recommend", "discover_ideas"):
        try:
            ev = search_evidence_v73(
                EvidenceSearchRequestV66(
                    query=message,
                    mode="reranked",
                    province=p.province if nlu["primary_intent"] == "retrieve_business_knowledge" else None,
                    k=3,
                )
            )
            evidence_hits = ev["items"]
        except Exception:
            evidence_hits = []

    # Optional local Qwen3 4B grounded generation + Phase 10 Self-Checking with single retry & fallback
    provider = "deterministic"
    used_model = None
    gen_mode = "deterministic_fallback"
    llm_latency_ms = None
    fallback_reason = None
    candidate_text = deterministic_text

    if use_llm:
        llm_prompt = (
            "You are SmartRobor AI, a trustworthy Cambodian business advisor.\n"
            f"User message: {message}\n"
            f"User province: {p.province or 'Unspecified'}\n"
            "STRICT RULES:\n"
            "- Keep EVERY financial number identical to the verified deterministic summary below.\n"
            "- NEVER guarantee profit or invent business statistics or file paths.\n"
            "- NEVER recommend excluded categories.\n"
            f"Verified deterministic summary:\n{deterministic_text}"
        )
        llm_res = generate_structured_answer(
            prompt=llm_prompt,
            language=nlu["language"],
            model=model,
            fallback_text=deterministic_text,
        )
        llm_latency_ms = llm_res.get("latency_ms")
        fallback_reason = llm_res.get("fallback_reason")
        if llm_res["generation_mode"] == "llm":
            candidate_text = llm_res["text"]
            provider = "ollama"
            used_model = llm_res["model"]
            gen_mode = "llm"

    def _retry_llm(reasons: list[str]) -> dict[str, Any]:
        retry_prompt = (
            f"Previous draft failed grounding checks: {', '.join(reasons)}.\n"
            "Fix ALL issues strictly. Use ONLY numbers from the verified summary below and never guarantee profit.\n"
            f"Verified summary:\n{deterministic_text}"
        )
        return generate_structured_answer(
            prompt=retry_prompt,
            language=nlu["language"],
            model=model,
            max_retries=0,
            fallback_text=deterministic_text,
        )

    checked = validate_and_finalize_response(
        candidate_text=candidate_text,
        deterministic_fallback=deterministic_text,
        language=nlu["language"],
        allowed_numbers=allowed_nums,
        expected_province=p.province,
        excluded_categories=p.excluded_categories,
        allowed_business_names=[r["business_name"] for r in rows],
        expected_count=req_count,
        returned_count=len(rows),
        is_llm_output=(gen_mode == "llm"),
        retry_fn=_retry_llm if gen_mode == "llm" else None,
    )
    final_answer = checked["text"]
    if checked["fell_back_to_deterministic"] and gen_mode == "llm":
        provider = "deterministic"
        used_model = None
        gen_mode = "deterministic_fallback"
        fallback_reason = "self_check_rejected:" + ",".join(checked["failure_reasons"])

    extra: dict[str, Any] = {}
    if "risk" in nlu["intents"]:
        extra["risks"] = v6_risks(p, rows[0]["financial"] if rows else None, rows[0]["business_id"] if rows else None)
    if "supplier" in nlu["intents"]:
        cat_id = next(iter(p.preferred_categories), rows[0]["business_id"] if rows else "cafe")
        sup = v6_suppliers(p, cat_id)
        if any(sup.values()):
            extra["suppliers"] = sup

    state.setdefault("history", []).append({
        "question": message,
        "answer": final_answer,
        "provider": provider,
        "model": used_model,
        "generation_mode": gen_mode,
        "returned_count": len(rows),
    })
    state["history"] = state["history"][-30:]

    return {
        "engine": "7.3",
        "language": nlu["language"],
        "primary_intent": nlu["primary_intent"],
        "intents": nlu["intents"],
        "provider": provider,
        "model": used_model,
        "generation_mode": gen_mode,
        "llm_latency_ms": llm_latency_ms,
        "fallback_reason": fallback_reason,
        "profitability_prediction_enabled": False,
        "requested_count": req_count,
        "returned_count": len(rows),
        "eligible_count": rec_result["eligible_count"] if rec_result else 0,
        "distinct_sectors_returned": rec_result["distinct_sectors_returned"] if rec_result else 0,
        "answer": final_answer,
        "profile_summary": prof_summary,
        "compare_indices": compare_indices,
        "target_ordinal": target_ord,
        "self_check": {
            "passed": checked["self_check_passed"],
            "status": checked["self_check_status"],
            "retry_attempted": checked["retry_attempted"],
            "failure_reasons": checked["failure_reasons"],
            "fell_back_to_deterministic": checked["fell_back_to_deterministic"],
        },
        "recommendations": rows,
        "discovery_only_categories": discoverable,
        "excluded": rec_result["excluded"] if rec_result else {},
        "sources": evidence_hits,
        **extra,
    }
