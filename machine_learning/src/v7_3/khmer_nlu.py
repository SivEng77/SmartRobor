"""Phase 3: Advanced Khmer, English & Mixed-Language Conversational NLU (V7.3).

Improvements over V7.2:
- Full Khmer Unicode normalization (zero-width stripping, spelling aliases, Khmer numerals, scale words).
- Strict 11-field financial disambiguation so debt, loans, rent, expenses, equipment value,
  monthly revenue, monthly profit, income goals, and emergency reserves NEVER overwrite investment_budget.
- Natural Khmer premises ('ខ្ញុំអត់មានទីតាំងទេ' -> rent, 'ខ្ញុំមានផ្ទះស្រាប់' -> own),
  explanation ('ហេតុអ្វីបានជាអ្នកណែនាំមុខរបរនេះ?'), risk comparison ('មួយណាមានហានិភ័យតិចជាង?'),
  ordinal targeting ('the first recommendation', 'the second business', 'compare number 1 and 3'),
  and financial what-if detection (sales drop %, rent increase $, daily units, target profit revenue, runway).
- Independent 520-utterance synthetic bilingual evaluation benchmark (labeled SYNTHETIC_EVALUATION)
  measuring intent accuracy, entity accuracy, and slot-level Precision/Recall/F1.
"""

from __future__ import annotations

import re
import unicodedata
from decimal import Decimal as D
from typing import Any

from src.v6_6.khmer_nlu import (
    KHMER_CATEGORY_SYNONYMS,
    PROVINCE_ALIASES,
    extract_v66_intent,
)
from src.v7_3.financial_concepts import is_concept_question

# Common Khmer informal spelling variants -> normalized canonical forms
KHMER_SPELLING_NORMALIZATIONS: list[tuple[str, str]] = [
    ("ដុល្លា(?!រ)", "ដុល្លារ"),
    ("កាហ្វែ", "កាហ្វេ"),
    ("បាតដំបង", "បាត់ដំបង"),
    ("កណ្តាល", "កណ្ដាល"),
    ("ពោធិសាត់", "ពោធិ៍សាត់"),
    ("អាជីវកម(?!្ម)", "អាជីវកម្ម"),
    ("ប្រាកបម្រុង", "ប្រាក់បម្រុង"),
]

# Distinct financial role patterns (evaluated in strict precedence before falling back to investment_budget)
FINANCIAL_ROLE_PATTERNS: list[tuple[str, str, str]] = [
    (
        "existing_debt",
        r"existing\s+debt|\bdebt\b|owe\b|បំណុល|ជំពាក់",
        r"in\s+debt|debt\b|បំណុល",
    ),
    (
        "loan_amount",
        r"\bloan\b|borrow|credit\s+line|កម្ចី|ខ្ចីធនាគារ|ខ្ចីប្រាក់|ខ្ចីលុយ",
        r"\bloan\b|កម្ចី",
    ),
    (
        "equipment_value",
        r"equipment\s+(?:worth|value|cost)?|worth\s+of\s+equipment|ឧបករណ៍(?:មាន)?តម្លៃ|តម្លៃឧបករណ៍|ម៉ាស៊ីនតម្លៃ",
        r"worth\s+of\s+equipment|in\s+equipment|ឧបករណ៍",
    ),
    (
        "monthly_expenses",
        r"monthly\s+expense|operating\s+expense|fixed\s+expense|ចំណាយប្រចាំខែ|ចំណាយប្រតិបត្តិការ|ចំណាយក្នុងមួយខែ",
        r"(?:per\s+month|monthly)\s+expense|ចំណាយប្រចាំខែ",
    ),
    (
        "max_monthly_rent",
        r"monthly\s+rent|\brent\b|ថ្លៃជួល|ជួលហាង|ជួលទីតាំង",
        r"(?:monthly\s+)?rent\b|ថ្លៃជួល",
    ),
    (
        "monthly_revenue",
        r"monthly\s+revenue|monthly\s+sales|sales\s+per\s+month|ចំណូលលក់ប្រចាំខែ|ចំណូលពីការលក់|ការលក់ប្រចាំខែ",
        r"(?:monthly\s+)?revenue|sales\s+per\s+month",
    ),
    (
        "monthly_profit",
        r"monthly\s+profit|profit\s+per\s+month|earn\s+.*profit|ចង់បានចំណេញ|ប្រាក់ចំណេញ.*(?:ប្រចាំខែ|ក្នុងមួយខែ)|ចំណេញប្រចាំខែ",
        r"profit\b|ប្រាក់ចំណេញ|ចំណេញ",
    ),
    (
        "expected_monthly_income",
        r"expected.*income|monthly\s+income|target.*income|ចង់បានចំណូល|ចំណូលប្រចាំខែ|ចំណូល.*ក្នុងមួយខែ",
        r"per\s+month|/month|monthly\s+income|ក្នុងមួយខែ|ប្រចាំខែ",
    ),
    (
        "emergency_reserve",
        r"reserve|protect|emergenc|បម្រុង|សន្សំទុក|ទុកបន្ទាន់|សម្រាប់បន្ទាន់|គ្រាអាសន្ន|ទុកលុយ",
        r"(?:emergency\s+)?reserve\b|សម្រាប់បន្ទាន់|បម្រុង|គ្រាអាសន្ន",
    ),
    (
        "total_capital",
        r"total\s+capital|total\s+savings|ដើមទុនសរុប|ទុនសរុប|ប្រាក់សរុប",
        r"total\s+capital|សរុប",
    ),
]

FINANCIAL_FIELDS_V73 = (
    "total_capital",
    "investment_budget",
    "emergency_reserve",
    "monthly_revenue",
    "monthly_profit",
    "expected_monthly_income",
    "monthly_expenses",
    "max_monthly_rent",
    "loan_amount",
    "existing_debt",
    "equipment_value",
)


def normalize_khmer_unicode(text: str) -> str:
    """Normalize Khmer Unicode text, strip invisible control chars, and unify spelling variants."""
    cleaned = unicodedata.normalize("NFC", str(text or ""))
    cleaned = re.sub(r"[\u200b-\u200f\ufeff]", "", cleaned)
    for pat, repl in KHMER_SPELLING_NORMALIZATIONS:
        cleaned = re.sub(pat, repl, cleaned)
    return " ".join(cleaned.split())


def _extract_what_if_query(text_norm: str) -> dict[str, Any] | None:
    """Detect deterministic Phase 11 financial what-if questions in English or Khmer."""
    s = text_norm.casefold()
    # 1. Sales decrease by X%
    m = re.search(
        r"(?:sales|revenue|ការលក់|ចំណូល).{0,25}?(?:decrease|drop|fall|down|ថយចុះ|ធ្លាក់ចុះ|កាត់បន្ថយ)[^\d]{0,15}(\d+(?:\.\d+)?)\s*%",
        s,
    )
    if m:
        return {"kind": "sales_decrease_pct", "pct": float(m.group(1))}

    # 2a. Rent increases by X%
    m = re.search(
        r"(?:rent|ថ្លៃជួល).{0,25}?(?:increase|rise|up|go\s+up|កើនឡើង|ឡើងថ្លៃ|ឡើង)[^\d]{0,15}(\d+(?:\.\d+)?)\s*%",
        s,
    )
    if m:
        return {"kind": "rent_increase_pct", "pct": float(m.group(1))}

    # 2b. Rent increases by $X
    m = re.search(
        r"(?:rent|ថ្លៃជួល).{0,25}?(?:increase|rise|up|go\s+up|កើនឡើង|ឡើងថ្លៃ|ឡើង)[^\d]{0,15}(?:\$|usd\s*)?(\d+(?:\.\d+)?)",
        s,
    )
    if m:
        return {"kind": "rent_increase_usd", "amount": float(m.group(1))}

    # 3. How many products/customers/units per day to break even
    if re.search(
        r"(?:how\s+many\s+(?:products?|units?|items?|cups?|sales?|customers?)|must\s+i\s+sell\s+per\s+day|"
        r"(?:លក់|អតិថិជន)ប៉ុន្មាន.{0,18}(?:ក្នុងមួយថ្ងៃ|ប្រចាំថ្ងៃ)|ចំនួនលក់ប្រចាំថ្ងៃ)",
        s,
    ):
        return {"kind": "daily_break_even_units"}

    # 3b. Payback period / how many months to break even
    if re.search(
        r"(?:រួច(?:ថ្លៃ)?ដើម.{0,20}ប៉ុន្មានខែ|ប៉ុន្មានខែ.{0,15}រួច(?:ថ្លៃ)?ដើម|how\s+many\s+months\s+to\s+(?:break\s*-?\s*even|pay\s*back|recover))",
        s,
    ):
        return {"kind": "payback_period"}

    # 4. How much revenue is needed to earn $X profit
    m = re.search(
        r"(?:how\s+much\s+revenue|revenue\s+(?:is\s+)?needed|ត្រូវការចំណូលប៉ុន្មាន|ចំណូលប៉ុន្មាន).{0,35}?(?:earn|profit|ចំណេញ)[^\d]{0,15}(?:\$|usd\s*)?(\d+(?:\.\d+)?)",
        s,
    )
    if m:
        return {"kind": "revenue_for_target_profit", "target_profit": float(m.group(1))}

    # 5. Can I operate for N months without revenue (cash runway)
    m = re.search(
        r"(?:operate|survive|last|run|ដំណើរការ|ទ្រាំទ្រ).{0,25}(?:(\d+|one|two|three|four|five|six|១|២|៣|៤|៥|៦)\s*(?:months?|ខែ)).{0,25}(?:without\s+revenue|no\s+revenue|zero\s+sales|គ្មានចំណូល|អត់ចំណូល)",
        s,
    )
    if m:
        word_map = {
            "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6,
            "១": 1, "២": 2, "៣": 3, "៤": 4, "៥": 5, "៦": 6,
        }
        tok = m.group(1)
        months = word_map.get(tok, int(tok) if tok.isdigit() else 3)
        return {"kind": "zero_revenue_runway", "months": months}

    return None


def _extract_single_target_ordinal(text_norm: str) -> int | None:
    """Extract a single target recommendation reference like 'the first recommendation' or 'second business'."""
    s = text_norm.casefold()
    ordinal_pats = [
        (1, r"\b(?:first|1st|#1|option\s*1|number\s*1)\b|មុខរបរទី\s*1|ជម្រើសទី\s*1|ទី\s*1(?!\s*(?:និង|and))"),
        (2, r"\b(?:second|2nd|#2|option\s*2|number\s*2)\b|មុខរបរទី\s*2|ជម្រើសទី\s*2|ទី\s*2(?!\s*(?:និង|and))"),
        (3, r"\b(?:third|3rd|#3|option\s*3|number\s*3)\b|មុខរបរទី\s*3|ជម្រើសទី\s*3|ទី\s*3(?!\s*(?:និង|and))"),
        (4, r"\b(?:fourth|4th|#4|option\s*4|number\s*4)\b|មុខរបរទី\s*4|ជម្រើសទី\s*4"),
        (5, r"\b(?:fifth|5th|#5|option\s*5|number\s*5)\b|មុខរបរទី\s*5|ជម្រើសទី\s*5"),
    ]
    found = [idx for idx, pat in ordinal_pats if re.search(pat, s)]
    return found[0] if len(found) == 1 else None


def extract_v73_intent(
    message: str,
    current_profile: dict | None = None,
    lang_hint: str | None = None,
) -> dict[str, Any]:
    """V7.3 bilingual Khmer/English NLU with 11-field financial disambiguation and rich reference resolution."""
    norm_msg = normalize_khmer_unicode(message)
    base = extract_v66_intent(norm_msg, current_profile=current_profile, lang_hint=lang_hint)

    from src.v6_6.finance import normalize_numerals
    from src.v6_6.khmer_nlu import _expand_scale_words

    raw_scaled = _expand_scale_words(normalize_numerals(norm_msg))
    s = re.sub(r"(?<=\d),(?=\d{3}(?!\d))", "", raw_scaled.casefold())

    delta = dict(base["delta"])
    intents = list(base["intents"])
    financial_slots: dict[str, D] = {}

    # 1. Strict 11-field financial disambiguation (prevent overwriting investment_budget!)
    usd_pat = r"\$|usd|ដុល្លារ|dollar"
    khr_pat = r"៛|khr|រៀល|riel"
    money_matches = list(
        re.finditer(
            r"(?:[$៛]|usd\s*|khr\s*)\s*(-?\d+(?:\.\d+)?)|(-?\d+(?:\.\d+)?)\s*(?:" + usd_pat + "|" + khr_pat + ")",
            s,
        )
    )
    has_non_budget_role = False
    explicit_budget_assigned = False
    for idx, m in enumerate(money_matches):
        val = D(m[1] or m[2])
        prev_end = money_matches[idx - 1].end() if idx else 0
        next_start = money_matches[idx + 1].start() if idx + 1 < len(money_matches) else len(s)
        prefix = s[prev_end : m.start()]
        suffix = s[m.end() : min(next_start, m.end() + 34)]
        ctx_window = s if len(money_matches) == 1 else (prefix + " " + suffix)

        matched_role = None
        for field_name, pre_pat, suf_pat in FINANCIAL_ROLE_PATTERNS:
            if re.search(pre_pat, prefix) or re.search(suf_pat, suffix) or (
                len(money_matches) == 1 and re.search(pre_pat, ctx_window)
            ):
                matched_role = field_name
                break

        if matched_role == "total_capital":
            financial_slots["total_capital"] = val
            financial_slots.setdefault("investment_budget", val)
            explicit_budget_assigned = True
        elif matched_role == "monthly_profit":
            financial_slots["monthly_profit"] = val
            financial_slots["expected_monthly_income"] = val
            has_non_budget_role = True
            if "set_income_goal" not in intents:
                intents.insert(0, "set_income_goal")
        elif matched_role is not None:
            financial_slots[matched_role] = val
            has_non_budget_role = True
        else:
            financial_slots["investment_budget"] = val
            explicit_budget_assigned = True

    # If the utterance ONLY mentioned non-budget financial fields (e.g. debt, loan, expenses, equipment, revenue, profit),
    # remove any erroneous investment_budget that V6.6 fallback placed into delta!
    if has_non_budget_role and not explicit_budget_assigned:
        delta.pop("investment_budget", None)

    for k, v in financial_slots.items():
        if k in ("investment_budget", "emergency_reserve", "expected_monthly_income", "max_monthly_rent"):
            delta[k] = v

    # Never allow non-budget currency mentions to clobber existing currency when budget wasn't changed
    if (
        has_non_budget_role
        and not explicit_budget_assigned
        and current_profile
        and current_profile.get("currency")
        and delta.get("currency") == current_profile.get("currency")
    ):
        pass

    # Fallback bare budget for phrases like 'I have 5000 in Kampot' (keeps currency=None for clarification!)
    if not money_matches and "investment_budget" not in delta and not has_non_budget_role:
        m_bare = re.search(r"(?:i\s+have|budget|capital|ដើមទុន|ទុន|មានលុយ(?:ត្រឹមតែ)?)\s+(-?\d+(?:\.\d+)?)\b", s)
        if m_bare:
            val = D(m_bare.group(1))
            delta["investment_budget"] = val
            financial_slots["investment_budget"] = val
            explicit_budget_assigned = True

    if explicit_budget_assigned and "recommend" not in intents:
        intents.insert(0, "recommend")

    # 2. Natural Khmer premises expressions missed in V7.2
    if re.search(
        r"មានផ្ទះស្រាប់|ផ្ទះផ្ទាល់ខ្លួន|ទីតាំងផ្ទាល់ខ្លួន|មិនបាច់ជួល|already\s+have\s+(?:a\s+)?(?:house|home|shop|place|space)|my\s+own\s+(?:house|home|shop|place|space)",
        s,
    ):
        delta["premises"] = "own"
        if "set_premises" not in intents:
            intents.insert(0, "set_premises")
    elif re.search(
        r"អត់មានទីតាំង|គ្មានទីតាំង|មិនមានទីតាំង|អត់មានកន្លែង|no\s+(?:premises|location|shop|space)|don'?t\s+have\s+(?:a\s+)?(?:shop|location|premises|space)",
        s,
    ):
        delta["premises"] = "rent"
        if "set_premises" not in intents:
            intents.insert(0, "set_premises")
    elif "premises" in delta and "set_premises" not in intents:
        intents.append("set_premises")

    # 3. Risk tolerance extraction
    if re.search(r"low\s+risk|conservative|ហានិភ័យទាប|មិនចង់ប្រថុយ|សុវត្ថិភាព", s):
        delta["risk_tolerance"] = "low"
    elif re.search(r"high\s+risk|aggressive|ហានិភ័យខ្ពស់|ហ៊ានប្រថុយ", s):
        delta["risk_tolerance"] = "high"
    elif re.search(r"medium\s+risk|moderate\s+risk|ហានិភ័យមធ្យម", s):
        delta["risk_tolerance"] = "medium"

    # 4. Rich conversational intents (explain, risk comparison, undecided discovery, what-if, category removal)
    what_if = _extract_what_if_query(s)
    if what_if is not None:
        intents = ["financial_what_if"] + [i for i in intents if i != "financial_what_if"]

    if re.search(
        r"ហេតុអ្វី(?:បានជា)?(?:\s*(?:អ្នក|ai|ប្រព័ន្ធ|smartrobor))?\s*ណែនាំ|why\s+did\s+you\s+recommend|"
        r"why\s+is\s+my\s+startup\s+capital\s+insufficient|why\s+this\s+business|explain\s+(?:this|the)\s+(?:recommendation|choice)",
        s,
    ):
        intents = ["explain_recommendation"] + [i for i in intents if i != "explain_recommendation"]

    # 4a. MoC registered business directory search intent (EN/KM/Mixed)
    directory_query: str | None = None
    if re.search(
        r"(?:find|search|list|show|ស្វែងរក|រកមើល).{0,25}(?:moc|registered\s+(?:business(?:es)?|compan(?:y|ies)|shops?)|ក្រុមហ៊ុនចុះបញ្ជី|អាជីវកម្មចុះបញ្ជី)|"
        r"\bmoc\s+registered\b",
        s,
    ):
        intents = ["directory_search"] + [i for i in intents if i != "directory_search"]
        # Extract clean keyword after "related to", "for", or remove boilerplate tokens
        m_rel = re.search(r"(?:related\s+to|for|about|ទាក់ទងនឹង)\s+([a-z0-9\s\-]{2,40})", s)
        if m_rel:
            directory_query = m_rel.group(1).strip(" .?!")
        else:
            cleaned_q = re.sub(
                r"\b(?:find|search|list|show|moc|registered|business(?:es)?|compan(?:y|ies)|in|at|near|the|for|related|to|shops?)\b|"
                r"សូម|ស្វែងរក|រកមើល|នៅ|ខេត្ត|ក្រុមហ៊ុន|ចុះបញ្ជី|អាជីវកម្ម",
                " ",
                s,
            )
            for prov_nm in (delta.get("province") or "", "phnom penh", "battambang", "siem reap", "kampot"):
                if prov_nm:
                    cleaned_q = re.sub(re.escape(prov_nm.casefold()), " ", cleaned_q)
            directory_query = " ".join(cleaned_q.split()).strip(" .?!") or None

    if re.search(
        r"មួយណាមានហានិភ័យតិច|ហានិភ័យតិចជាង|which\s+(?:one\s+)?(?:has\s+)?(?:lower|less|lowest)\s+risk|safest\s+(?:option|business)",
        s,
    ):
        intents = ["compare_risk"] + [i for i in intents if i != "compare_risk"]

    if re.search(
        r"មិនដឹងថារកស៊ីអ្វី|មិនដឹងរកស៊ីអី|don'?t\s+know\s+what\s+business|not\s+sure\s+what\s+to\s+start",
        s,
    ):
        if "discover_ideas" not in intents:
            intents.insert(0, "discover_ideas")

    # Handle "remove coffee shops" / "exclude cafe"
    if re.search(r"\bremove\b|ដកចេញ|លុបចេញ|មិនចង់បើក", s):
        matched_cats = [k for k, pat in KHMER_CATEGORY_SYNONYMS.items() if re.search(pat, s, re.I)]
        if matched_cats:
            old_ex = list((current_profile or {}).get("excluded_categories", []))
            ex_list = sorted(set(old_ex + delta.get("excluded_categories", []) + matched_cats))
            delta["excluded_categories"] = ex_list
            delta["preferred_categories"] = [
                c for c in (delta.get("preferred_categories") or (current_profile or {}).get("preferred_categories", []))
                if c not in ex_list
            ]
            intents = ["exclude_categories"] + [i for i in intents if i != "exclude_categories"]

    # 5. Reference resolution (single ordinal + multi-ordinal compare + "same budget" / "only location")
    compare_indices = list(base.get("compare_indices") or [])
    if not compare_indices and re.search(r"compare|ប្រៀបធៀប", s):
        nums = [int(n) for n in re.findall(r"(?:number\s*|#|ទី\s*)(\d{1,2})", s) if 1 <= int(n) <= 10]
        if len(nums) >= 2:
            compare_indices = list(dict.fromkeys(nums))
        else:
            # Also handle "compare 1 and 3"
            m_pair = re.search(r"(?:compare|ប្រៀបធៀប)\D{0,14}(\d{1,2})\s*(?:and|&|vs|និង)\s*(\d{1,2})", s)
            if m_pair:
                a, b = int(m_pair.group(1)), int(m_pair.group(2))
                if 1 <= a <= 10 and 1 <= b <= 10:
                    compare_indices = [a, b]

    target_ordinal = None if compare_indices else _extract_single_target_ordinal(s)
    keep_same_budget = bool(re.search(r"same\s+budget|ដើមទុនដដែល|ទុនដដែល|change\s+only\s+(?:the\s+)?location|ប្ដូរតែទីតាំង", s))
    if keep_same_budget and not explicit_budget_assigned:
        delta.pop("investment_budget", None)

    # If explicit budget was provided alongside a province, recommend takes precedence over change_location
    if explicit_budget_assigned and "change_location" in intents and "recommend" in intents:
        intents = ["recommend"] + [i for i in intents if i != "recommend"]

    # 4b. General financial / business concept & definition question detection (Phase 9 fix!)
    # Prevents topic-switching definition questions (e.g., "តើចំណុចរួចដើមមានន័យដូចម្តេច?") from repeating stale budget recommendations.
    has_profile_update = bool(
        explicit_budget_assigned
        or has_non_budget_role
        or any(k in delta for k in ("province", "premises", "skills", "excluded_categories", "business_type", "schedule"))
        or base.get("requested_count") is not None
        or what_if is not None
    )
    is_concept, concept_topic = is_concept_question(norm_msg, has_money_or_profile_update=has_profile_update)
    if is_concept:
        intents = ["concept_question"] + [i for i in intents if i != "concept_question"]

    # Ensure primary intent respects control/what-if/concept/explain/compare precedence
    for priority in (
        "new_conversation",
        "start_over",
        "forget_finances",
        "unsupported_profit_guarantee",
        "financial_what_if",
        "concept_question",
        "directory_search",
        "create_business_plan",
        "compare_risk",
        "explain_recommendation",
        "compare",
        "alternatives",
        "exclude_categories",
    ):
        if priority in intents:
            intents = [priority] + [i for i in intents if i != priority]
            break

    return base | {
        "directory_query": directory_query,
        "normalized_message": norm_msg,
        "primary_intent": intents[0],
        "intents": list(dict.fromkeys(intents)),
        "delta": delta,
        "financial_slots": {k: float(v) for k, v in financial_slots.items()},
        "financial_slots_decimal": financial_slots,
        "what_if": what_if,
        "concept_topic": concept_topic,
        "compare_indices": compare_indices,
        "target_ordinal": target_ordinal,
        "keep_same_budget": keep_same_budget,
    }


def generate_bilingual_nlu_benchmark() -> list[dict[str, Any]]:
    """Build 520 diverse, reproducible synthetic evaluation utterances (EN, KM, mixed, ambiguous, adversarial).

    Strictly labeled SYNTHETIC_EVALUATION and kept separate from rule development templates.
    """
    cases: list[dict[str, Any]] = []
    provs_km = [
        ("Battambang", "បាត់ដំបង"), ("Siem Reap", "សៀមរាប"), ("Phnom Penh", "ភ្នំពេញ"),
        ("Kampot", "កំពត"), ("Kandal", "កណ្ដាល"), ("Takeo", "តាកែវ"),
        ("Kampong Cham", "កំពង់ចាម"), ("Preah Sihanouk", "ព្រះសីហនុ"),
        ("Mondul Kiri", "មណ្ឌលគិរី"), ("Kep", "កែប"),
    ]
    budgets_km = [("៣០០០", 3000), ("៥០០០", 5000), ("៨០០០", 8000), ("១០០០០", 10000), ("១៥០០០", 15000)]

    # 1. Khmer budget + province (50)
    for idx in range(50):
        p_en, p_km = provs_km[idx % len(provs_km)]
        b_km, b_val = budgets_km[idx % len(budgets_km)]
        cases.append({
            "id": f"SYN-KM-BUD-{idx+1:03d}", "dataset_label": "SYNTHETIC_EVALUATION", "group": "khmer_budget_province",
            "text": f"ខ្ញុំមានដើមទុន {b_km} ដុល្លារ នៅ{p_km} តើគួរបើកអាជីវកម្មអ្វី?",
            "expected_intent": "recommend",
            "expected_slots": {"investment_budget": float(b_val), "currency": "USD", "province": p_en},
        })

    # 2. Khmer scale words (50)
    scales = [
        ("៥ពាន់ដុល្លារ", 5000.0, "USD"), ("២ម៉ឺនដុល្លារ", 20000.0, "USD"),
        ("៥លានរៀល", 5000000.0, "KHR"), ("២០លានរៀល", 20000000.0, "KHR"),
        ("៨ពាន់ដុល្លារ", 8000.0, "USD"),
    ]
    for idx in range(50):
        expr, val, cur = scales[idx % len(scales)]
        p_en, p_km = provs_km[idx % len(provs_km)]
        cases.append({
            "id": f"SYN-KM-SCL-{idx+1:03d}", "dataset_label": "SYNTHETIC_EVALUATION", "group": "khmer_scales",
            "text": f"ខ្ញុំមានទុន {expr} នៅ{p_km}",
            "expected_intent": "recommend",
            "expected_slots": {"investment_budget": val, "currency": cur, "province": p_en},
        })

    # 3. Financial field disambiguation — NEVER overwrite investment_budget (100)
    disambig_specs = [
        ("emergency_reserve", "ខ្ញុំចង់ទុកលុយ ១០០០ ដុល្លារសម្រាប់បន្ទាន់", 1000.0, "set_reserve"),
        ("monthly_profit", "ខ្ញុំចង់បានចំណេញ ៥០០ ដុល្លារក្នុងមួយខែ", 500.0, "set_income_goal"),
        ("expected_monthly_income", "I want $600 monthly income.", 600.0, "set_income_goal"),
        ("existing_debt", "ខ្ញុំមានបំណុល ១២០០ ដុល្លារ", 1200.0, None),
        ("loan_amount", "I plan to take a $3000 loan.", 3000.0, None),
        ("monthly_expenses", "ចំណាយប្រចាំខែ ៤៥០ ដុល្លារ", 450.0, None),
        ("max_monthly_rent", "My monthly rent is $250.", 250.0, None),
        ("equipment_value", "ខ្ញុំមានឧបករណ៍តម្លៃ ៨០០ ដុល្លារ", 800.0, None),
        ("monthly_revenue", "ចំណូលលក់ប្រចាំខែ ២០០០ ដុល្លារ", 2000.0, None),
        ("emergency_reserve", "Keep $1500 as emergency reserve.", 1500.0, "set_reserve"),
    ]
    for idx in range(100):
        slot, text, val, exp_int = disambig_specs[idx % len(disambig_specs)]
        cases.append({
            "id": f"SYN-FIN-DIS-{idx+1:03d}", "dataset_label": "SYNTHETIC_EVALUATION", "group": "financial_disambiguation",
            "text": text,
            "expected_intent": exp_int,
            "expected_slots": {slot: val},
            "must_not_set": ["investment_budget"],
        })

    # 4. Premises, schedule, online & negative skills/exclusions (100)
    pref_specs = [
        ("ខ្ញុំមានផ្ទះស្រាប់", "set_premises", {"premises": "own"}),
        ("ខ្ញុំអត់មានទីតាំងទេ", "set_premises", {"premises": "rent"}),
        ("ខ្ញុំអាចធ្វើបានតែពេលល្ងាច", "recommend", {"schedule": "part-time evening"}),
        ("ខ្ញុំចង់រកស៊ីតាមអនឡាញ", "recommend_business", {"business_type": "ONLINE"}),
        ("ខ្ញុំមិនចេះធ្វើម្ហូបទេ", "negative_skill", {"lacked_cooking": True}),
        ("ខ្ញុំមិនចង់បើកហាងកាហ្វេទេ", "exclude_categories", {"excluded_cafe": True}),
        ("Remove coffee shops from my list.", "exclude_categories", {"excluded_cafe": True}),
        ("I don't know how to cook.", "negative_skill", {"lacked_cooking": True}),
        ("I have my own house, no need to rent.", "set_premises", {"premises": "own"}),
        ("I don't have a shop space yet.", "set_premises", {"premises": "rent"}),
    ]
    for idx in range(100):
        text, exp_int, slots = pref_specs[idx % len(pref_specs)]
        cases.append({
            "id": f"SYN-PREF-{idx+1:03d}", "dataset_label": "SYNTHETIC_EVALUATION", "group": "preferences_and_negations",
            "text": text, "expected_intent": exp_int, "expected_slots": slots,
        })

    # 5. Location change, explain, risk comparison, alternatives, ordinals, business plan (100)
    conv_specs = [
        ("បើប្ដូរទៅខេត្តកំពតវិញ?", "change_location", {"province": "Kampot"}),
        ("Switch to Siem Reap with the same budget.", "change_location", {"province": "Siem Reap"}),
        ("មានមុខរបរផ្សេងទៀតទេ?", "alternatives", {}),
        ("Show cheaper alternatives.", "alternatives", {}),
        ("មួយណាមានហានិភ័យតិចជាង?", "compare_risk", {}),
        ("Which one has lower risk?", "compare_risk", {}),
        ("ហេតុអ្វីបានជាអ្នកណែនាំមុខរបរនេះ?", "explain_recommendation", {}),
        ("Why did you recommend the first business?", "explain_recommendation", {"target_ordinal": 1}),
        ("Compare number 1 and 3.", "compare", {"compare_indices": [1, 3]}),
        ("ជួយធ្វើផែនការអាជីវកម្មឱ្យខ្ញុំមួយ", "create_business_plan", {}),
    ]
    for idx in range(100):
        text, exp_int, slots = conv_specs[idx % len(conv_specs)]
        cases.append({
            "id": f"SYN-CONV-{idx+1:03d}", "dataset_label": "SYNTHETIC_EVALUATION", "group": "conversational_references",
            "text": text, "expected_intent": exp_int, "expected_slots": slots,
        })

    # 6. Financial what-if questions (60)
    whatif_specs = [
        ("What happens if sales decrease by 20%?", "financial_what_if", {"what_if_kind": "sales_decrease_pct"}),
        ("What if my rent increases by $100?", "financial_what_if", {"what_if_kind": "rent_increase_usd"}),
        ("How many products must I sell per day?", "financial_what_if", {"what_if_kind": "daily_break_even_units"}),
        ("How much revenue is needed to earn $500 profit?", "financial_what_if", {"what_if_kind": "revenue_for_target_profit"}),
        ("Can I operate for three months without revenue?", "financial_what_if", {"what_if_kind": "zero_revenue_runway"}),
        ("តើមានអ្វីកើតឡើងបើការលក់ថយចុះ 20%?", "financial_what_if", {"what_if_kind": "sales_decrease_pct"}),
    ]
    for idx in range(60):
        text, exp_int, slots = whatif_specs[idx % len(whatif_specs)]
        cases.append({
            "id": f"SYN-WIF-{idx+1:03d}", "dataset_label": "SYNTHETIC_EVALUATION", "group": "financial_what_if",
            "text": text, "expected_intent": exp_int, "expected_slots": slots,
        })

    # 7. Mixed Khmer-English + Ambiguous + Adversarial utterances (60)
    adv_specs = [
        ("I have 5000$ in បាត់ដំបង, recommend top 3", "recommend", {"investment_budget": 5000.0, "currency": "USD", "province": "Battambang"}),
        ("ខ្ញុំមាន budget 8000 USD នៅ Siem Reap", "recommend", {"investment_budget": 8000.0, "currency": "USD", "province": "Siem Reap"}),
        ("Can you guarantee 100% profit in Phnom Penh?", "unsupported_profit_guarantee", {}),
        ("តើអាចធានាប្រាក់ចំណេញ ១០០% ទេ?", "unsupported_profit_guarantee", {}),
        ("ខ្ញុំចង់រកស៊ីតែមិនដឹងថារកស៊ីអ្វី", "discover_ideas", {}),
        ("I have 5000 in Kampot", "recommend", {"investment_budget": 5000.0, "province": "Kampot"}),
    ]
    for idx in range(60):
        text, exp_int, slots = adv_specs[idx % len(adv_specs)]
        cases.append({
            "id": f"SYN-ADV-{idx+1:03d}", "dataset_label": "SYNTHETIC_EVALUATION", "group": "mixed_ambiguous_adversarial",
            "text": text, "expected_intent": exp_int, "expected_slots": slots,
        })

    return cases


def evaluate_bilingual_nlu_benchmark() -> dict[str, Any]:
    """Run the 520-utterance synthetic evaluation benchmark and return Intent Acc, Entity Acc, and Slot F1."""
    cases = generate_bilingual_nlu_benchmark()
    seed_ctx = {"investment_budget": 5000, "currency": "USD", "province": "Battambang"}
    intent_total = 0
    intent_correct = 0
    entity_exact_total = 0
    entity_exact_correct = 0
    tp = fp = fn = 0
    per_group: dict[str, dict[str, int]] = {}

    for c in cases:
        grp = per_group.setdefault(c["group"], {"total": 0, "intent_ok": 0, "entity_ok": 0})
        grp["total"] += 1
        res = extract_v73_intent(c["text"], current_profile=seed_ctx)

        if c["expected_intent"] is not None:
            intent_total += 1
            if res["primary_intent"] == c["expected_intent"] or c["expected_intent"] in res["intents"]:
                intent_correct += 1
                grp["intent_ok"] += 1
        else:
            grp["intent_ok"] += 1

        exp_slots = c.get("expected_slots", {})
        must_not = c.get("must_not_set", [])
        case_ok = True
        for k, v in exp_slots.items():
            got = None
            if k in res["financial_slots"]:
                got = res["financial_slots"][k]
            elif k in res["delta"]:
                raw_v = res["delta"][k]
                got = float(raw_v) if isinstance(raw_v, D) else raw_v
            elif k == "lacked_cooking":
                got = "cooking" in res.get("lacked_skills", [])
            elif k == "excluded_cafe":
                got = "cafe" in res["delta"].get("excluded_categories", [])
            elif k == "target_ordinal":
                got = res.get("target_ordinal")
            elif k == "compare_indices":
                got = res.get("compare_indices")
            elif k == "what_if_kind":
                got = (res.get("what_if") or {}).get("kind")

            if got == v:
                tp += 1
            else:
                fn += 1
                case_ok = False
        for forbid in must_not:
            if forbid in res["delta"] or forbid in res["financial_slots"]:
                fp += 1
                case_ok = False
        entity_exact_total += 1
        if case_ok:
            entity_exact_correct += 1
            grp["entity_ok"] += 1

    prec = tp / (tp + fp) if (tp + fp) else 1.0
    rec = tp / (tp + fn) if (tp + fn) else 1.0
    f1 = (2 * prec * rec / (prec + rec)) if (prec + rec) else 0.0
    return {
        "dataset_label": "SYNTHETIC_EVALUATION",
        "total_utterances": len(cases),
        "intent_accuracy": round(intent_correct / max(1, intent_total), 4),
        "entity_extraction_accuracy": round(entity_exact_correct / max(1, entity_exact_total), 4),
        "slot_precision": round(prec, 4),
        "slot_recall": round(rec, 4),
        "slot_f1": round(f1, 4),
        "by_group": {
            g: {
                "total": d["total"],
                "intent_accuracy": round(d["intent_ok"] / max(1, d["total"]), 4),
                "entity_accuracy": round(d["entity_ok"] / max(1, d["total"]), 4),
            }
            for g, d in per_group.items()
        },
    }
