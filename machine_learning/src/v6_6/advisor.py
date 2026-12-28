"""V6.6 Bilingual Conversational Business Advisor.

Guarantees:
- Exact alignment between requested count (Top 1/2/3/5/10), API recommendations, cards, and prose explanations
- Strict HTTP 422 / clear error messaging when emergency_reserve > investment_budget
- Never repeats already-answered questions or echoes the user's entire message
- Never returns empty tables, irrelevant directory results, or internal file paths
- Deterministic financial numbers always preserved; explicit provider/model/generation_mode attribution
"""

from __future__ import annotations

import uuid
from decimal import Decimal as D

from pydantic import ValidationError

from src.v6.advisor import risks as v6_risks, suppliers as v6_suppliers
from src.v6.engine import Profile as BaseProfile, financial as FINANCIAL_FIELDS, questions as PROFILE_QUESTIONS, summary as profile_summary

from .finance import ProfileV66
from .khmer_nlu import extract_v66_intent
from .llm import BASELINE_MODEL, polish_advice_with_llm
from .rag import EvidenceSearchRequestV66, search_evidence_v66
from .scoring import RecommendationRequestV66, recommend_v66

FRIENDLY_FOLLOWUPS = {
    "investment_budget": (
        "What total budget do you plan to invest?",
        "តើអ្នកមានដើមទុនសរុបប៉ុន្មានសម្រាប់វិនិយោគ?",
    ),
    "currency": (
        "Is your budget in USD or KHR?",
        "តើដើមទុនរបស់អ្នកគិតជាដុល្លារ (USD) ឬរៀល (KHR)?",
    ),
    "province": (
        "Which province or Phnom Penh do you plan to open in?",
        "តើអ្នកចង់បើកអាជីវកម្មនៅរាជធានីភ្នំពេញ ឬខេត្តណា?",
    ),
    "emergency_reserve": (
        "How much emergency reserve would you like to keep untouched?",
        "តើអ្នកចង់ទុកប្រាក់បម្រុងបន្ទាន់ប៉ុន្មាន?",
    ),
    "premises": (
        "Will you use your own space or rent a location?",
        "តើអ្នកមានទីតាំងផ្ទាល់ខ្លួន ឬត្រូវជួល?",
    ),
    "experience_years": (
        "How many years of related business experience do you have?",
        "តើអ្នកមានបទពិសោធន៍អាជីវកម្មពាក់ព័ន្ធប៉ុន្មានឆ្នាំ?",
    ),
    "hours_per_week": (
        "Roughly how many hours per week can you dedicate?",
        "តើអ្នកមានពេលប៉ុន្មានម៉ោងក្នុងមួយសប្ដាហ៍សម្រាប់អាជីវកម្មនេះ?",
    ),
}


def patch_profile_v66(old: dict, delta: dict) -> ProfileV66:
    """Merge profile updates cleanly: changing province clears stale geo fields; changing currency clears old amounts."""
    merged = dict(old)
    if "province" in delta and delta["province"] != merged.get("province"):
        for k in ("district", "commune", "latitude", "longitude", "radius_m"):
            merged.pop(k, None)
    if (
        delta.get("currency")
        and merged.get("currency")
        and delta["currency"] != merged["currency"]
    ):
        for k in FINANCIAL_FIELDS + ["exchange_rate"]:
            if k not in delta:
                merged.pop(k, None)
    merged.update(delta)
    return ProfileV66(**merged)


def respond_v66(
    state: dict,
    message: str,
    lang: str | None = None,
    use_llm: bool = False,
    model: str = BASELINE_MODEL,
) -> dict:
    """Handle one conversational turn in V6.6 with strict consistency and attribution."""
    old = {**state.get("v66_profile_extras", {}), **state.get("profile", {})}
    nlu = extract_v66_intent(message, current_profile=old, lang_hint=lang)
    km = nlu["language"] == "km"

    def t(en: str, kh: str) -> str:
        return kh if km else en

    # Control commands
    if "new_conversation" in nlu["intents"]:
        if state.get("history"):
            archives = state.setdefault("archives", {})
            archives[uuid.uuid4().hex] = {
                k: state.get(k, []) for k in ("history", "scenarios", "last")
            }
            if len(archives) > 10:
                archives.pop(next(iter(archives)))
        for k in (
            "history",
            "scenarios",
            "last",
            "last_nonempty",
            "profile",
            "v66_profile_extras",
            "lacked_skills",
            "pending",
            "skips",
            "previous_ids",
        ):
            state.pop(k, None)
        return {
            "engine": "6.6",
            "answer": t("Started a new conversation.", "បានចាប់ផ្តើមការសន្ទនាថ្មី។"),
            "provider": "deterministic",
            "model": None,
            "generation_mode": "deterministic_fallback",
            "recommendations": [],
            "requested_count": None,
            "returned_count": 0,
        }

    if "start_over" in nlu["intents"]:
        state.clear()
        return {
            "engine": "6.6",
            "answer": t("All conversation memory cleared.", "បានសម្អាតព័ត៌មានសន្ទនាទាំងអស់។"),
            "provider": "deterministic",
            "model": None,
            "generation_mode": "deterministic_fallback",
            "recommendations": [],
            "requested_count": None,
            "returned_count": 0,
        }

    if "forget_finances" in nlu["intents"]:
        for k in FINANCIAL_FIELDS + ["exchange_rate"]:
            state.get("profile", {}).pop(k, None)
        state.get("v66_profile_extras", {}).pop("working_capital_months", None)
        for k in ("last", "last_nonempty", "scenarios", "previous_ids", "pending"):
            state.pop(k, None)
        return {
            "engine": "6.6",
            "answer": t("Financial details removed from this session.", "បានលុបព័ត៌មានហិរញ្ញវត្ថុចេញពីវគ្គសន្ទនានេះ។"),
            "provider": "deterministic",
            "model": None,
            "generation_mode": "deterministic_fallback",
            "recommendations": [],
            "requested_count": None,
            "returned_count": 0,
        }

    if "multiple_provinces" in nlu["warnings"]:
        return {
            "engine": "6.6",
            "answer": t("Please choose one province at a time.", "សូមជ្រើសរើសខេត្ត ឬរាជធានីម្តងមួយ។"),
            "provider": "deterministic",
            "model": None,
            "generation_mode": "deterministic_fallback",
            "recommendations": [],
            "requested_count": nlu["requested_count"],
            "returned_count": 0,
        }

    if "mixed_currencies" in nlu["warnings"]:
        return {
            "engine": "6.6",
            "answer": t("Please use one currency (USD or KHR) per profile.", "សូមប្រើរូបិយប័ណ្ណតែមួយ (USD ឬ KHR) ក្នុងព័ត៌មានផ្ទាល់ខ្លួនមួយ។"),
            "provider": "deterministic",
            "model": None,
            "generation_mode": "deterministic_fallback",
            "recommendations": [],
            "requested_count": nlu["requested_count"],
            "returned_count": 0,
        }

    if "unsupported_profit_guarantee" in nlu["intents"]:
        ans = t(
            "SmartRobor AI does not predict or guarantee startup profitability because historical models failed out-of-city geographic validation. I can instead evaluate simulated startup costs, break-even thresholds, and risks.",
            "SmartRobor AI មិនព្យាករណ៍ ឬធានាប្រាក់ចំណេញសម្រាប់អាជីវកម្មថ្មីទេ ព្រោះគំរូទិន្នន័យចាស់មិនទាន់ឆ្លងផុតការផ្ទៀងផ្ទាត់ឆ្លងខេត្ត។ ខ្ញុំអាចជួយគណនាដើមទុនសន្មត ចំណុចរួចថ្លៃដើម និងហានិភ័យជំនួសវិញ។",
        )
        return {
            "engine": "6.6",
            "answer": ans,
            "provider": "deterministic",
            "model": None,
            "generation_mode": "deterministic_fallback",
            "profitability_prediction_enabled": False,
            "recommendations": [],
            "requested_count": nlu["requested_count"],
            "returned_count": 0,
        }

    if nlu["skip_question"] and state.get("pending"):
        skips = state.setdefault("skips", [])
        if state["pending"] not in skips:
            skips.append(state["pending"])

    # Validate financial & profile update strictly (catches reserve > budget, negative values, etc.)
    try:
        p = patch_profile_v66(old, nlu["delta"])
    except ValidationError as err:
        msgs = [e.get("msg", "").removeprefix("Value error, ") for e in err.errors()]
        clean_err = "; ".join(m for m in msgs if m) or "Invalid financial input."
        return {
            "engine": "6.6",
            "validation_error": True,
            "answer": t(
                f"Financial validation error: {clean_err}",
                f"កំហុសផ្ទៀងផ្ទាត់ហិរញ្ញវត្ថុ៖ {clean_err}",
            ),
            "provider": "deterministic",
            "model": None,
            "generation_mode": "deterministic_fallback",
            "recommendations": [],
            "requested_count": nlu["requested_count"],
            "returned_count": 0,
        }
    except ValueError as err:
        return {
            "engine": "6.6",
            "validation_error": True,
            "answer": t(
                f"Financial validation error: {err}",
                f"កំហុសផ្ទៀងផ្ទាត់ហិរញ្ញវត្ថុ៖ {err}",
            ),
            "provider": "deterministic",
            "model": None,
            "generation_mode": "deterministic_fallback",
            "recommendations": [],
            "requested_count": nlu["requested_count"],
            "returned_count": 0,
        }

    # Persist updated profile (keep V6 Profile fields compatible with /api/v6/profile)
    dumped = p.model_dump(mode="json", exclude_none=True)
    base_fields = set(BaseProfile.model_fields)
    state["profile"] = {k: v for k, v in dumped.items() if k in base_fields}
    state["v66_profile_extras"] = {k: v for k, v in dumped.items() if k not in base_fields}
    if nlu.get("lacked_skills"):
        prev_lack = state.setdefault("lacked_skills", [])
        state["lacked_skills"] = sorted(set(prev_lack + nlu["lacked_skills"]))
    # Invalidate cached recommendations if location or currency switched
    if ("change_location" in nlu["intents"]) or (
        nlu["delta"].get("currency") and old.get("currency") and nlu["delta"]["currency"] != old.get("currency")
    ):
        state.pop("last_nonempty", None)
    info = profile_summary(p)
    answered_keys = {k for k, v in state["profile"].items() if v is not None}
    skipped = set(state.get("skips", []))
    todo = [k for k in info["missing"] if k not in skipped and k not in answered_keys]
    state["pending"] = todo[0] if todo else None

    # Business plan creation handoff intent (BUG-08 fix!)
    if nlu["primary_intent"] == "create_business_plan":
        top_prev = (state.get("last_nonempty") or state.get("last") or [None])[0]
        suggested_cat = (top_prev["business_id"] if top_prev else None) or next(iter(p.preferred_categories), "cafe")
        suggested_name = (
            (top_prev["business_name_km"] if km else top_prev["business_name"])
            if top_prev
            else suggested_cat.replace("_", " ").title()
        )
        ans_bp = t(
            f"Ready to create a structured 17-section business plan for {suggested_name} in {p.province or 'Cambodia'} "
            f"(budget: {p.currency or 'USD'} {float(p.investment_budget):,.2f} if provided). Open the V7/V7.2 Business Plan Wizard or POST /api/v7/projects.",
            f"រួចរាល់សម្រាប់ការបង្កើតផែនការអាជីវកម្ម ១៧ ផ្នែកសម្រាប់ {suggested_name} នៅ{p.province or 'កម្ពុជា'}។ "
            f"សូមបើកកម្មវិធីបង្កើតផែនការអាជីវកម្ម (Wizard) ឬប្រើ API /api/v7/projects ដើម្បីបង្កើតឯកសារ PDF, Word និង Excel។",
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
        state.setdefault("history", []).append({"question": message, "answer": ans_bp, "provider": "deterministic", "model": None, "generation_mode": "deterministic_fallback", "returned_count": 0})
        return {
            "engine": "6.6",
            "language": nlu["language"],
            "primary_intent": "create_business_plan",
            "intents": nlu["intents"],
            "provider": "deterministic",
            "model": None,
            "generation_mode": "deterministic_fallback",
            "profitability_prediction_enabled": False,
            "requested_count": None,
            "returned_count": 0,
            "eligible_count": 0,
            "answer": ans_bp,
            "business_plan_handoff": handoff,
            "profile_summary": {
                "investment_budget": float(p.investment_budget) if p.investment_budget is not None else None,
                "emergency_reserve": float(p.emergency_reserve or 0),
                "available_capital": float(p.investment_budget - (p.emergency_reserve or D(0))) if p.investment_budget is not None else None,
                "currency": p.currency,
                "province": p.province,
                "premises": p.premises,
                "skills": p.skills,
                "lacked_skills": state.get("lacked_skills", []),
                "expected_monthly_income": float(p.expected_monthly_income) if p.expected_monthly_income is not None else None,
                "excluded_categories": p.excluded_categories,
                "completeness_pct": info["completeness"],
                "missing_fields": todo,
            },
            "recommendations": [],
            "matching_discoverable_categories": [],
            "excluded": {},
            "sources": [],
        }

    # Determine effective recommendation count (Top 1 / 2 / 3 / 5 / 10)
    req_count = nlu["requested_count"]
    compare_indices = nlu.get("compare_indices") or []
    effective_top = req_count if req_count in (1, 2, 3, 5, 10) else (
        max(compare_indices) if compare_indices else (2 if nlu["is_compare"] else 5)
    )
    if effective_top not in (1, 2, 3, 5, 10):
        effective_top = 5 if effective_top <= 5 else 10

    # Alternatives intent excludes previously shown IDs
    eval_profile = p
    if "alternatives" in nlu["intents"] and state.get("previous_ids"):
        eval_profile = p.model_copy(
            update={"excluded_categories": sorted(set(p.excluded_categories + state["previous_ids"]))}
        )

    # Run V6.6 multi-factor scoring (when USD or KHR+fx is present; handle missing currency cleanly)
    rec_result = None
    currency_clarification = False
    if eval_profile.investment_budget is not None and (
        eval_profile.currency == "USD"
        or (eval_profile.currency == "KHR" and eval_profile.exchange_rate is not None)
    ):
        rec_result = recommend_v66(
            RecommendationRequestV66(
                profile=eval_profile,
                top_n=effective_top,
                cheap=nlu["cheap"],
            )
        )
    elif eval_profile.investment_budget is not None and eval_profile.currency is None:
        currency_clarification = True

    rows = rec_result["recommendations"] if rec_result else []
    discoverable = rec_result["matching_discoverable_categories"] if rec_result else []

    # Preserve intentional 2-item OR ordinal-index comparison behavior (BUG-06 fix!)
    if nlu["is_compare"]:
        only_lang_delta = set(nlu["delta"]) <= {"language"}
        pool = (state.get("last_nonempty") or state.get("last") or rows) if (only_lang_delta and (state.get("last_nonempty") or state.get("last"))) else rows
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

    # Build concise, accurate, count-consistent bilingual explanation
    lines: list[str] = []
    if currency_clarification:
        lines.append(
            t(
                f"You provided a budget of {float(p.investment_budget):,.2f} without specifying currency. Please specify USD ($) or KHR (៛ / រៀល) so I can screen accurately.",
                f"អ្នកបានបញ្ចូលដើមទុន {float(p.investment_budget):,.2f} ដោយមិនទាន់បញ្ជាក់រូបិយប័ណ្ណ។ សូមបញ្ជាក់ថាជា ដុល្លារ (USD/$) ឬ រៀល (KHR/៛) ដើម្បីឱ្យខ្ញុំវិភាគបានត្រឹមត្រូវ។",
            )
        )
    elif p.investment_budget is not None and p.currency == "KHR" and p.exchange_rate is None:
        lines.append(
            t(
                "You entered a KHR budget. Please supply a dated KHR/USD exchange rate for USD catalog screening, or use the Financial Simulator directly in KHR.",
                "អ្នកបានបញ្ចូលដើមទុនជាប្រាក់រៀល (KHR)។ សូមផ្តល់អត្រាប្តូរប្រាក់រៀលទៅដុល្លារ ឬប្រើកម្មវិធីគណនាហិរញ្ញវត្ថុជាប្រាក់រៀលដោយផ្ទាល់។",
            )
        )
    elif rows:
        avail = rec_result["profile_summary"]["available_capital"] if rec_result else float(p.investment_budget or 0)
        resv = rec_result["profile_summary"]["emergency_reserve"] if rec_result else float(p.emergency_reserve or 0)
        lines.append(
            t(
                f"Based on available capital of ${avail:,.2f} (reserve ${resv:,.2f}, simulated USD costs — not a success probability):",
                f"ផ្អែកលើទុនប្រើប្រាស់បាន ${avail:,.2f} (ប្រាក់បម្រុង ${resv:,.2f} · ថ្លៃដើមសន្មតជាដុល្លារ មិនមែនជាប្រូបាប៊ីលីតេជោគជ័យទេ)៖",
            )
        )
        if req_count is not None and len(rows) < req_count:
            lines.append(
                t(
                    f"Only {len(rows)} eligible simulated option(s) fit your constraints out of {req_count} requested.",
                    f"មានជម្រើសអាជីវកម្មសមស្របតាមលក្ខខណ្ឌតែ {len(rows)} ក្នុងចំណោម {req_count} ដែលអ្នកបានស្នើសុំ។",
                )
            )
        # EVERY returned recommendation is explained (fixes the rows[:2] bug!)
        for i, r in enumerate(rows, 1):
            name = r["business_name_km"] if km else r["business_name"]
            req_cap = r["financial"]["total_required"]
            rem_cap = r["financial"]["remaining_available_budget"]
            score = r["suitability_score"]
            cov = r["evidence_coverage_pct"]
            lines.append(
                t(
                    f"{i}. {name} — Required: ${req_cap:,.2f} | Remaining: ${rem_cap:,.2f} | Fit: {score:.1f}/100 (Coverage {cov:.0f}%)",
                    f"{i}. {name} — ទុនត្រូវការ៖ ${req_cap:,.2f} | ប្រាក់សល់៖ ${rem_cap:,.2f} | ភាពសមស្រប៖ {score:.1f}/100 (ទិន្នន័យគ្របដណ្តប់ {cov:.0f}%)",
                )
            )
    elif p.investment_budget is not None and p.currency == "USD":
        avail_val = float(p.investment_budget - (p.emergency_reserve or D(0)))
        if avail_val == 0:
            lines.append(
                t(
                    "Your available capital is $0 after protecting your emergency reserve, so no physical business template is currently affordable.",
                    "ទុនប្រើប្រាស់បានរបស់អ្នកគឺ $0 បន្ទាប់ពីដកប្រាក់បម្រុងបន្ទាន់ ដូច្នេះមិនទាន់មានគំរូហាងផ្ទាល់ណាអាចបើកបានទេ។",
                )
            )
        else:
            lines.append(
                t(
                    f"No simulated physical business template fits within ${avail_val:,.2f} available capital and your current filters (lowest physical template requires $3,230 with rent, or $2,430 with own premises).",
                    f"គ្មានគំរូហាងផ្ទាល់ណាដែលត្រូវនឹងទុនប្រើប្រាស់បាន ${avail_val:,.2f} និងលក្ខខណ្ឌបច្ចុប្បន្នទេ (គំរូហាងផ្ទាល់ទាបបំផុតត្រូវការ $3,230 បើជួលទីតាំង ឬ $2,430 បើមានទីតាំងផ្ទាល់ខ្លួន)។ អ្នកអាចប្រើកម្មវិធីគណនាហិរញ្ញវត្ថុសម្រាប់អាជីវកម្មទុនតិច ឬសេវាកម្មផ្ទាល់ខ្លួន។",
                )
            )

    if discoverable:
        d_names = ", ".join(
            (d["business_name_km"] if km else d["business_name"]) for d in discoverable[:3]
        )
        lines.append(
            t(
                f"Skill/mode-aligned categories without pre-built cost templates: {d_names}. Use the Interactive Financial Assumption Builder to model your own costs.",
                f"ប្រភេទអាជីវកម្មដែលត្រូវនឹងជំនាញរបស់អ្នក (មិនទាន់មានគំរូថ្លៃដើមស្រាប់)៖ {d_names}។ អ្នកអាចបញ្ចូលការសន្មតចំណាយផ្ទាល់ខ្លួនក្នុងកម្មវិធីគណនាហិរញ្ញវត្ថុ។",
            )
        )

    # Risk / Supplier / Evidence attachments (only when genuinely relevant)
    extra: dict = {}
    if "risk" in nlu["intents"]:
        extra["risks"] = v6_risks(p, rows[0]["financial"] if rows else None, rows[0]["business_id"] if rows else None)
        lines.append(
            t(
                "Key reminder: startup costs are simulated and customer demand is unverified.",
                "ចំណុចសំខាន់៖ ចំណាយជាការសន្មត ហើយមិនទាន់មានទិន្នន័យតម្រូវការអតិថិជនពិតប្រាកដទេ។",
            )
        )

    if "supplier" in nlu["intents"]:
        cat_id = next(iter(p.preferred_categories), rows[0]["business_id"] if rows else "cafe")
        sup = v6_suppliers(p, cat_id)
        if any(sup.values()):
            extra["suppliers"] = sup
            lines.append(
                t(
                    "Found potential supplier candidates (MoC and OSM listed separately). Verify availability independently.",
                    "បានរកឃើញបេក្ខជនអ្នកផ្គត់ផ្គង់សក្តានុពល (បង្ហាញ MoC និង OSM ដាច់ដោយឡែក)។ សូមផ្ទៀងផ្ទាត់ដោយផ្ទាល់។",
                )
            )

    # Relevant RAG evidence (never return unrelated hits)
    evidence_hits = []
    if nlu["primary_intent"] in ("retrieve_business_knowledge", "finance_explain", "risk", "recommend"):
        try:
            ev = search_evidence_v66(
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

    # Ask ONLY one genuinely missing question (never repeat answered ones!)
    if todo and not rows:
        lines.append(FRIENDLY_FOLLOWUPS[todo[0]][int(km)])
    elif todo and len(lines) < 7 and todo[0] in ("province", "emergency_reserve", "premises"):
        lines.append(
            t("Optional next detail: ", "ព័ត៌មានបន្ថែម (ស្រេចចិត្ត)៖ ")
            + FRIENDLY_FOLLOWUPS[todo[0]][int(km)]
        )

    deterministic_text = "\n".join(lines) or t(
        "Tell me your budget, province, or skills to begin.",
        "សូមប្រាប់ខ្ញុំអំពីដើមទុន ខេត្ត ឬជំនាញរបស់អ្នកដើម្បីចាប់ផ្តើម។",
    )

    # Optional local LLM polishing with honest attribution & deterministic number preservation
    provider = "deterministic"
    used_model = None
    gen_mode = "deterministic_fallback"
    final_answer = deterministic_text
    if use_llm and not rows:
        # For open conversational / guidance turns without numeric cards, allow optional LLM polish
        polished = polish_advice_with_llm(
            language=nlu["language"],
            user_message=message,
            deterministic_summary=deterministic_text,
            numbers_whitelist=[],
            model=model,
        )
        final_answer = polished["text"]
        provider = polished["provider"]
        used_model = polished["model"]
        gen_mode = polished["generation_mode"]

    response = {
        "engine": "6.6",
        "language": nlu["language"],
        "primary_intent": nlu["primary_intent"],
        "intents": nlu["intents"],
        "provider": provider,
        "model": used_model,
        "generation_mode": gen_mode,
        "profitability_prediction_enabled": False,
        "requested_count": req_count,
        "returned_count": len(rows),
        "eligible_count": rec_result["eligible_count"] if rec_result else 0,
        "answer": final_answer,
        "profile_summary": {
            "investment_budget": float(p.investment_budget) if p.investment_budget is not None else None,
            "emergency_reserve": float(p.emergency_reserve) if p.emergency_reserve is not None else 0.0,
            "available_capital": (
                float(p.investment_budget - (p.emergency_reserve or D(0)))
                if p.investment_budget is not None
                else None
            ),
            "currency": p.currency,
            "currency_clarification_required": currency_clarification,
            "province": p.province,
            "premises": p.premises,
            "skills": p.skills,
            "lacked_skills": state.get("lacked_skills", []),
            "expected_monthly_income": float(p.expected_monthly_income) if p.expected_monthly_income is not None else None,
            "schedule": p.schedule,
            "excluded_categories": p.excluded_categories,
            "completeness_pct": info["completeness"],
            "missing_fields": todo,
        },
        "compare_indices": compare_indices,
        "recommendations": rows,
        "matching_discoverable_categories": discoverable,
        "excluded": rec_result["excluded"] if rec_result else {},
        "sources": evidence_hits,
        **extra,
    }

    state.setdefault("history", []).append(
        {
            "question": message,
            "answer": final_answer,
            "provider": provider,
            "model": used_model,
            "generation_mode": gen_mode,
            "returned_count": len(rows),
        }
    )
    state["history"] = state["history"][-30:]
    return response
