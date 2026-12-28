"""V6.6 / V7.2 Bilingual Khmer & English Conversational NLU.

Fixes in V7.2:
- BUG-02: Reserve phrases like 'ទុកលុយ ១០០០ ដុល្លារសម្រាប់បន្ទាន់' map to emergency_reserve (never investment_budget).
- BUG-03: Dynamic count phrases like 'សូមណែនាំតែ ៣ មុខបានហើយ' map cleanly to requested_count=3.
- BUG-04: Negated skills like 'ខ្ញុំអត់ចេះធ្វើម្ហូបទេ' map to lacked_skills + category exclusions (never positive skill!).
- BUG-05: Target monthly income 'ចង់បានចំណូល ៥០០ ដុល្លារក្នុងមួយខែ' maps to expected_monthly_income (never investment_budget).
- BUG-06: Ordinal comparisons 'ប្រៀបធៀបមុខរបរទី១ និងទី៣' extract compare_indices=[1, 3].
- BUG-07: Khmer & English scale words ('២ លានរៀល' = 2,000,000 KHR, '៥០ ម៉ឺនរៀល' = 500,000 KHR, '៥ ពាន់ដុល្លារ' = 5,000 USD, '2m riel', '5k usd').
- BUG-08: Business plan creation intent ('ជួយធ្វើផែនការអាជីវកម្មឱ្យខ្ញុំមួយ' -> create_business_plan).
- Extended Khmer & English province alias / common misspelling resolution.
"""

from __future__ import annotations

import re
from decimal import Decimal as D

from src.v5.intent import SYN, extract as v5_extract, normalized
from src.v6.advisor import extract_requested_count
from src.v6.engine import OSM, catalog

from .finance import normalize_numerals

# Extended Khmer & English skill patterns
SKILL_PATTERNS: dict[str, str] = {
    "it": r"ជួសជុលកុំព្យូទ័រ|កុំព្យូទ័រ|សរសេរកម្មវិធី|អាយធី|បច្ចេកវិទ្យា|computer\s*repair|pc\s*repair|it\s+student|\bit\b|software|coding|programming|tech",
    "barista": r"ឆុងកាហ្វេ|barista|coffee\s+making",
    "cooking": r"ធ្វើម្ហូប|ចុងភៅ|cooking|cook|chef|baking|(?<!្)នំ",
    "sales": r"លក់ដូរ|លក់អនឡាញ|ទីផ្សារ|sales|marketing|selling",
    "fashion": r"កាត់ដេរ|សម្លៀកបំពាក់|fashion|tailor|sewing",
    "mechanic": r"ជួសជុលរថយន្ត|ជួសជុលម៉ូតូ|មេកានិច|mechanic|auto\s*repair",
    "pharmacy": r"ឱសថការី|ឱសថ|pharmacist|pharmacy",
    "medicine": r"គ្រូពេទ្យ|គិលានុបដ្ឋាយិកា|doctor|nurse|medical",
    "hospitality": r"បដិសណ្ឋារកិច្ច|សណ្ឋាគារ|hospitality|hotel\s+management",
    "accounting": r"គណនេយ្យ|ហិរញ្ញវត្ថុ|accounting|bookkeeping",
}

NEGATED_SKILL_EXCLUSIONS: dict[str, list[str]] = {
    "cooking": ["restaurant", "fast_food"],
    "barista": ["cafe"],
    "mechanic": ["car_repair"],
    "pharmacy": ["pharmacy"],
    "medicine": ["clinic"],
}

KHMER_CATEGORY_SYNONYMS: dict[str, str] = {
    "cafe": r"កាហ្វេ|កាហ្វែ|coffee|café|cafe",
    "restaurant": r"ភោជនីយដ្ឋាន|ហាងអាហារ(?!រហ័ស)|បាយ|restaurant",
    "fast_food": r"អាហាររហ័ស|fast\s*food",
    "clothes": r"ហាងខោអាវ|សម្លៀកបំពាក់|ខោអាវ|clothing|clothes|apparel",
    "convenience": r"មីនីម៉ាត|ហាងទំនិញ|mini\s*mart|convenience",
    "supermarket": r"ផ្សារទំនើប|supermarket",
    "car_repair": r"ជួសជុលរថយន្ត|យានដ្ឋាន|car\s*repair|garage",
    "hotel": r"សណ្ឋាគារ|hotel",
    "guest_house": r"ផ្ទះសំណាក់|guest\s*house|guesthouse",
    "pharmacy": r"ឱសថស្ថាន|ហាងលក់ថ្នាំ|pharmacy",
    "clinic": r"គ្លីនិក|មន្ទីរពេទ្យ|clinic",
    "bar": r"\bbar\b|បារ",
}

# Province aliases & common Khmer/English spelling typos
PROVINCE_ALIASES: list[tuple[str, str]] = [
    ("Phnom Penh", r"phnom\s*penh|phnompenh|pp\b|ភ្នំពេញ|ភ្នំពេញវិញ"),
    ("Battambang", r"batt?ambang|បាត់ដំបង|បាតដំបង"),
    ("Siem Reap", r"siem\s*reap|siemreap|សៀមរាប|សៀមរាបវិញ"),
    ("Preah Sihanouk", r"sihanouk(?:ville)?|preah\s*sihanouk|កំពង់សោម|ព្រះសីហនុ|សីហនុ"),
    ("Kampot", r"kampot|កំពត"),
    ("Kandal", r"kandal|កណ្តាល|កណ្ដាល"),
    ("Takeo", r"takeo|តាកែវ"),
    ("Kampong Cham", r"kampong\s*cham|កំពង់ចាម"),
    ("Kampong Chhnang", r"kampong\s*chhnang|កំពង់ឆ្នាំង"),
    ("Kampong Speu", r"kampong\s*speu|កំពង់ស្ពឺ"),
    ("Kampong Thom", r"kampong\s*thom|កំពង់ធំ"),
    ("Mondul Kiri", r"mondul\s*kiri|mondulkiri|មណ្ឌលគិរី"),
    ("Ratanak Kiri", r"ratanak\s*kiri|ratanakiri|រតនគិរី"),
    ("Banteay Meanchey", r"banteay\s*meanchey|បន្ទាយមានជ័យ|ប៉ោយប៉ែត|poipet"),
    ("Prey Veng", r"prey\s*veng|ព្រៃវែង"),
    ("Svay Rieng", r"svay\s*rieng|ស្វាយរៀង"),
    ("Pursat", r"pursat|ពោធិ៍សាត់|ពោធិសាត់"),
    ("Kep", r"\bkep\b|កែប(?!្|ែ)"),
    ("Koh Kong", r"koh\s*kong|កោះកុង"),
    ("Kratie", r"kratie|ក្រចេះ"),
    ("Stung Treng", r"stung\s*treng|ស្ទឹងត្រែង"),
    ("Preah Vihear", r"preah\s*vihear|ព្រះវិហារ"),
    ("Oddar Meanchey", r"oddar\s*meanchey|ឧត្តរមានជ័យ"),
    ("Pailin", r"pailin|ប៉ៃលិន"),
    ("Tboung Khmum", r"tboung\s*khmum|ត្បូងឃ្មុំ"),
]

FOOD_EXCLUSION_PATTERN = r"(?:មិនចង់|អត់ចង់|កុំ|exclude|don'?t\s+want|no|avoid|without)\s*(?:លក់|បើក|ធ្វើ|sell|open|start)?\s*(?:ម្ហូបអាហារ|ម្ហូប|អាហារ|food|restaurant|beverage)"

SCALE_MAP: dict[str, D] = {
    "លាន": D("1000000"),
    "million": D("1000000"),
    "mil": D("1000000"),
    "m": D("1000000"),
    "សែន": D("100000"),
    "ម៉ឺន": D("10000"),
    "ពាន់": D("1000"),
    "thousand": D("1000"),
    "k": D("1000"),
}

ORDINAL_WORDS: dict[str, int] = {
    "first": 1, "1st": 1, "one": 1, "ទី1": 1, "ទី១": 1,
    "second": 2, "2nd": 2, "two": 2, "ទី2": 2, "ទី២": 2,
    "third": 3, "3rd": 3, "three": 3, "ទី3": 3, "ទី៣": 3,
    "fourth": 4, "4th": 4, "four": 4, "ទី4": 4, "ទី៤": 4,
    "fifth": 5, "5th": 5, "five": 5, "ទី5": 5, "ទី៥": 5,
}


def _expand_scale_words(text: str) -> str:
    """Expand Khmer/English monetary scale words (e.g., '2 លានរៀល' -> '2000000 រៀល', '5k usd' -> '5000 usd')."""
    pat = re.compile(
        r"(\d+(?:\.\d+)?)\s*(លាន|សែន|ម៉ឺន|ពាន់|million|mil|thousand|k\b|m\b)(?=\s*(?:រៀល|ដុល្លារ|ដុល្លា|khr|usd|riel|dollar|\$|៛|$|\s|\?|,|។))",
        re.I,
    )

    def _repl(m: re.Match) -> str:
        num = D(m.group(1))
        unit = m.group(2).casefold()
        mult = SCALE_MAP.get(unit, D(1))
        val = num * mult
        return str(int(val)) if val == val.to_integral_value() else str(val)

    return pat.sub(_repl, text)


def _extract_compare_indices(text_norm: str) -> list[int]:
    """Extract 1-based ordinal indices from comparison phrases like 'ប្រៀបធៀបមុខរបរទី1 និងទី3' or 'compare #1 and #3'."""
    indices: list[int] = []
    # Khmer ordinal 'ទី1', 'ទី 3'
    for m in re.finditer(r"ទី\s*(\d{1,2})", text_norm):
        val = int(m.group(1))
        if 1 <= val <= 10 and val not in indices:
            indices.append(val)
    # English '#1', 'option 3', 'item 1'
    for m in re.finditer(r"(?:#|option\s+|item\s+|business\s+|rank\s+)(\d{1,2})\b", text_norm, re.I):
        val = int(m.group(1))
        if 1 <= val <= 10 and val not in indices:
            indices.append(val)
    # English ordinal words ('first and third')
    for word, idx in ORDINAL_WORDS.items():
        if word.isalpha() and re.search(rf"\b{word}\b", text_norm, re.I) and idx not in indices:
            indices.append(idx)
    return indices


def _detect_provinces(text_norm: str, base_provs: list[str]) -> list[str]:
    found = list(base_provs)
    for canon, pat in PROVINCE_ALIASES:
        if re.search(pat, text_norm, re.I) and canon not in found:
            found.append(canon)
    return found


def extract_v66_intent(message: str, current_profile: dict | None = None, lang_hint: str | None = None) -> dict:
    """Parse natural Khmer/English user message into structured profile deltas, intents, count & compare indices."""
    old = dict(current_profile or {})
    raw_norm = normalize_numerals(message)
    raw_scaled = _expand_scale_words(raw_norm)
    s = normalized(raw_scaled)
    s_no_comma = re.sub(r"(?<=\d),(?=\d{3}(?!\d))", "", s)

    has_khmer = bool(re.search(r"[\u1780-\u17ff]", raw_norm))
    if lang_hint in ("km", "en"):
        lang = lang_hint
    elif re.search(r"ជាភាសាខ្មែរ|\bin khmer\b", s):
        lang = "km"
    elif re.search(r"ជាភាសាអង់គ្លេស|\bin english\b", s):
        lang = "en"
    elif has_khmer:
        lang = "km"
    elif re.search(r"[a-z]", s):
        lang = "en"
    else:
        lang = old.get("language", "en")

    base = v5_extract(raw_scaled, context=old, language=lang)
    requested_count, is_compare = extract_requested_count(raw_scaled)
    compare_indices = _extract_compare_indices(s_no_comma) if is_compare else []

    delta: dict = {"language": lang}
    intents: list[str] = []
    warnings: list[str] = []

    # 1. Province extraction (with Khmer/English aliases & spelling tolerance) & location change detection
    detected_provs = _detect_provinces(s_no_comma, base.get("provinces", []))
    if len(detected_provs) > 1:
        warnings.append("multiple_provinces")
    elif len(detected_provs) == 1:
        prov = detected_provs[0]
        delta["province"] = prov
        if base.get("district") and prov == old.get("province"):
            delta["district"] = base["district"]
        if base.get("commune") and prov == old.get("province"):
            delta["commune"] = base["commune"]
        if old.get("province") and prov != old.get("province"):
            intents.append("change_location")

    # 2. Currency & money extraction (supporting Khmer numerals, scale multipliers, reserve/income/rent roles)
    usd_pat = r"\$|usd|ដុល្លារ|ដុល្លា|dollar"
    khr_pat = r"៛|khr|រៀល|riel"
    has_usd = bool(re.search(usd_pat, s_no_comma))
    has_khr = bool(re.search(khr_pat, s_no_comma))
    if has_usd and has_khr:
        warnings.append("mixed_currencies")
    elif has_usd:
        delta["currency"] = "USD"
    elif has_khr:
        delta["currency"] = "KHR"

    money_matches = list(
        re.finditer(
            r"(?:[$៛]|usd\s*|khr\s*)\s*(-?\d+(?:\.\d+)?)|(-?\d+(?:\.\d+)?)\s*(?:" + usd_pat + "|" + khr_pat + ")",
            s_no_comma,
        )
    )
    reserve_kw = r"reserve|protect|emergenc|បម្រុង|សន្សំទុក|ទុកបន្ទាន់|សម្រាប់បន្ទាន់|គ្រាអាសន្ន|ទុកលុយ"
    income_kw = r"expected.*income|monthly\s+income|target.*income|per\s+month|ចង់បានចំណូល|ចំណូល.*ក្នុងមួយខែ|ចំណូលប្រចាំខែ|ក្នុងមួយខែ"
    rent_kw = r"\brent\b|ថ្លៃជួល"

    for idx, m in enumerate(money_matches):
        val_str = m[1] or m[2]
        prev_end = money_matches[idx - 1].end() if idx else 0
        next_start = money_matches[idx + 1].start() if idx + 1 < len(money_matches) else len(s_no_comma)
        prefix_slice = s_no_comma[prev_end : m.start()]
        raw_suffix = s_no_comma[m.end() : min(next_start, m.end() + 28)]
        suffix_slice = re.split(r"\band\b|\bwith\b|\bin\b|ទុក|មាន|នៅ|ហើយ|,", raw_suffix)[0]
        context_slice = s_no_comma if len(money_matches) == 1 else (prefix_slice + " " + suffix_slice)

        if re.search(reserve_kw, prefix_slice) or re.search(r"^\s*(?:(?:emergency|for\s+emergency)\s+)?reserve\b|សម្រាប់បន្ទាន់|បម្រុង|គ្រាអាសន្ន", suffix_slice):
            delta["emergency_reserve"] = D(val_str)
            intents.append("set_reserve")
        elif re.search(income_kw, prefix_slice) or re.search(r"ក្នុងមួយខែ|ប្រចាំខែ|per\s+month|/month|monthly", suffix_slice):
            delta["expected_monthly_income"] = D(val_str)
            intents.append("set_income_goal")
        elif re.search(rent_kw, prefix_slice) or re.search(r"^\s*(?:monthly\s+)?rent\b", suffix_slice):
            delta["max_monthly_rent"] = D(val_str)
        elif re.search(r"^\s*(?:investment\s+)?(?:budget|capital)\b", suffix_slice):
            delta["investment_budget"] = D(val_str)
        elif len(money_matches) == 1 and re.search(reserve_kw, context_slice):
            delta["emergency_reserve"] = D(val_str)
            intents.append("set_reserve")
        elif len(money_matches) == 1 and re.search(income_kw, context_slice):
            delta["expected_monthly_income"] = D(val_str)
            intents.append("set_income_goal")
        else:
            delta["investment_budget"] = D(val_str)
            if re.search(r"បន្ថែមដើមទុន|ដំឡើងទុន|ត្រឹមតែ|increase.*budget|raise.*budget|more capital", s_no_comma):
                intents.append("update_budget")

    # Fallback bare budget/reserve/income number if no currency word attached
    if not money_matches:
        if m := re.search(r"(?:reserve|ប្រាក់បម្រុង|បម្រុង|ទុកលុយ)\D{0,16}(-?\d+(?:\.\d+)?)", s_no_comma):
            delta["emergency_reserve"] = D(m[1])
            intents.append("set_reserve")
        elif m := re.search(r"(?:ចង់បានចំណូល|monthly\s+income)\D{0,16}(-?\d+(?:\.\d+)?)", s_no_comma):
            delta["expected_monthly_income"] = D(m[1])
            intents.append("set_income_goal")
        elif m := re.search(r"(?:budget|capital|ដើមទុន|ទុន|មានលុយ(?:ត្រឹមតែ)?)\D{0,16}(-?\d+(?:\.\d+)?)", s_no_comma):
            delta["investment_budget"] = D(m[1])

    # 3. Premises (own vs rent — handle 'មិនបាច់ជួលទេ' / 'no need to rent' -> own!)
    if re.search(
        r"own\s+(?:the\s+|my\s+|a\s+)?(?:building|property|space|land|shop|house|home)|no\s+need\s+to\s+rent|ទីតាំងផ្ទាល់ខ្លួន|ផ្ទះផ្ទាល់ខ្លួន|មិនបាច់ជួល|មិនចាំបាច់ជួល|ផ្ទាល់ខ្លួន",
        s_no_comma,
    ):
        delta["premises"] = "own"
    elif re.search(r"\brent\b|ជួលទីតាំង|ជួលកន្លែង|ត្រូវជួល", s_no_comma):
        delta["premises"] = "rent"

    # 4. Schedule, occupation, working hours
    if re.search(r"និស្សិត|\bstudent\b", s_no_comma):
        delta["occupation"] = "student"
    if re.search(r"ក្រៅម៉ោង|ចំណូលបន្ថែម|part[\s-]?time|side\s+income|extra\s+income", s_no_comma):
        delta["schedule"] = "part-time"
        delta.setdefault("hours_per_week", 18.0)
        delta["goals"] = "side_income"
        intents.append("side_income")
    if re.search(r"ពេលល្ងាច|ទំនេរ.*ល្ងាច|\bevening\b", s_no_comma):
        delta["schedule"] = "part-time evening"
        delta.setdefault("hours_per_week", 15.0)
    if m := re.search(r"(\d+(?:\.\d+)?)\s*(?:hours|hrs|ម៉ោង)", s_no_comma):
        delta["hours_per_week"] = float(m[1])

    # 5. Experience
    if re.search(r"no\s+experience|beginner|មិនមានបទពិសោធន៍|គ្មានបទពិសោធន៍|អ្នកចាប់ផ្តើម", s_no_comma):
        delta["experience_years"] = 0.0
    elif m := re.search(r"(\d+(?:\.\d+)?)\s*(?:years?|ឆ្នាំ)\s*(?:of\s+)?(?:experience|បទពិសោធន៍)?", s_no_comma):
        if re.search(r"experience|បទពិសោធន៍|ធ្វើការ|worked", s_no_comma):
            delta["experience_years"] = float(m[1])

    # 6. Business type (online / hybrid / physical)
    if re.search(r"\bonline\b|អនឡាញ|តាមអ៊ីនធឺណិត", s_no_comma):
        delta["business_type"] = "ONLINE"
    elif re.search(r"\bhybrid\b", s_no_comma):
        delta["business_type"] = "HYBRID"
    elif re.search(r"\bphysical\b|បើកហាងផ្ទាល់|ផ្ទាល់ហាង", s_no_comma):
        delta["business_type"] = "PHYSICAL"

    # 7. Skills extraction with NEGATION POLARITY GUARD (fixes BUG-04!)
    positive_skills: list[str] = []
    lacked_skills: list[str] = []
    for sk, pat in SKILL_PATTERNS.items():
        m_sk = re.search(pat, s_no_comma, re.I)
        if not m_sk:
            continue
        pre_window = s_no_comma[max(0, m_sk.start() - 28) : m_sk.start()]
        post_window = s_no_comma[m_sk.end() : min(len(s_no_comma), m_sk.end() + 12)]
        is_negated = bool(
            re.search(
                r"អត់ចេះ|មិនចេះ|គ្មានជំនាញ|អត់មានជំនាញ|don'?t\s+know(?:\s+how\s+to)?|do\s+not\s+know|can'?t|cannot|no\s+skill|not\s+good\s+at",
                pre_window,
                re.I,
            )
            or (re.search(r"អត់|មិន", pre_window) and "ទេ" in post_window)
        )
        if is_negated:
            lacked_skills.append(sk)
        else:
            positive_skills.append(sk)

    if positive_skills:
        merged_skills = sorted(set(old.get("skills", []) + positive_skills) - set(lacked_skills))
        delta["skills"] = merged_skills
    if lacked_skills:
        # Remove negated skills if previously present, and exclude skill-dependent categories
        remaining_skills = [x for x in old.get("skills", []) if x not in lacked_skills]
        if remaining_skills != old.get("skills", []):
            delta["skills"] = remaining_skills
        auto_excl = [c for sk in lacked_skills for c in NEGATED_SKILL_EXCLUSIONS.get(sk, [])]
        if auto_excl:
            ex_list = sorted(set(old.get("excluded_categories", []) + auto_excl))
            delta["excluded_categories"] = ex_list
            delta["preferred_categories"] = [c for c in old.get("preferred_categories", []) if c not in ex_list]
        intents.append("negative_skill")

    # 8. Preferences & Negative Preferences (Exclusions)
    is_food_excluded = bool(re.search(FOOD_EXCLUSION_PATTERN, s_no_comma, re.I))
    neg_clause = bool(re.search(r"មិនចង់|អត់ចង់|កុំ|exclude|don'?t\s+want|not\s+want|avoid", s_no_comma, re.I))
    matched_cats = [k for k, pat in KHMER_CATEGORY_SYNONYMS.items() if re.search(pat, s_no_comma, re.I)]
    if is_food_excluded:
        food_ids = [k for k in catalog if OSM.get(k) == "Food and beverage"]
        ex_list = sorted(set(old.get("excluded_categories", []) + delta.get("excluded_categories", []) + food_ids + matched_cats))
        delta["excluded_categories"] = ex_list
        delta["preferred_categories"] = [c for c in old.get("preferred_categories", []) if c not in ex_list]
        intents.append("exclude_categories")
    elif neg_clause and matched_cats:
        ex_list = sorted(set(old.get("excluded_categories", []) + delta.get("excluded_categories", []) + matched_cats))
        delta["excluded_categories"] = ex_list
        delta["preferred_categories"] = [c for c in old.get("preferred_categories", []) if c not in ex_list]
        intents.append("exclude_categories")
    elif matched_cats:
        pref_list = sorted(set(old.get("preferred_categories", []) + matched_cats))
        delta["preferred_categories"] = pref_list
        delta["excluded_categories"] = [
            c for c in (delta.get("excluded_categories") or old.get("excluded_categories", [])) if c not in pref_list
        ]

    # 9. Special control & question intents (including Business Plan intent — BUG-08!)
    if re.search(r"new\s+conversation|ការសន្ទនាថ្មី", s_no_comma) and "start over" not in s_no_comma:
        intents.append("new_conversation")
    if re.search(r"start\s+over|ចាប់ផ្តើមថ្មី|clear\s+all\s+memory", s_no_comma):
        intents.append("start_over")
    if re.search(r"forget.*financ|ភ្លេច.*ហិរញ្ញ", s_no_comma):
        intents.append("forget_finances")
    if re.search(r"predict.*profit|guarantee.*profit|success\s+probability|ព្យាករ.*ចំណេញ|ធានា.*ចំណេញ", s_no_comma):
        intents.append("unsupported_profit_guarantee")
    if re.search(r"ផែនការអាជីវកម្ម|business\s+plan|ធ្វើផែនការ|បង្កើតផែនការ", s_no_comma, re.I):
        intents.insert(0, "create_business_plan")
    if is_compare:
        intents.insert(0, "compare")
    if re.search(r"\brisks?\b|ហានិភ័យ", s_no_comma):
        intents.append("risk")
    if re.search(r"supplier|អ្នកផ្គត់ផ្គង់", s_no_comma):
        intents.append("supplier")
    if re.search(r"alternative|ជម្រើសផ្សេង|ផ្សេងទៀត", s_no_comma):
        intents.append("alternatives")
    if re.search(r"break[\s-]?even|រួចថ្លៃដើម|cash\s*flow|លំហូរសាច់ប្រាក់|ចំណាយ", s_no_comma):
        intents.append("finance_explain")
    if re.search(r"recommend|suggest|ណែនាំ|រកស៊ីអ្វី|រកស៊ីអី|បើកអាជីវកម្មអ្វី|ជម្រើស|បង្ហាញ", s_no_comma):
        intents.append("recommend")
    if not intents:
        if any(k in delta for k in ("investment_budget", "emergency_reserve", "expected_monthly_income", "province", "skills", "premises", "excluded_categories", "schedule")):
            intents.append("recommend")
        else:
            intents.append(base.get("primary_intent", "retrieve_business_knowledge"))

    # If user explicitly asked for Top N (e.g., "សូមណែនាំតែ ៣ មុខបានហើយ"), ensure recommend is primary
    if requested_count is not None and not is_compare and "create_business_plan" not in intents:
        if "recommend" in intents:
            intents.remove("recommend")
        intents.insert(0, "recommend")

    return {
        "language": lang,
        "primary_intent": intents[0],
        "intents": list(dict.fromkeys(intents)),
        "requested_count": requested_count,
        "is_compare": is_compare,
        "compare_indices": compare_indices,
        "lacked_skills": lacked_skills,
        "cheap": bool(re.search(r"cheap|low\s+cost|ថោក|ទុនតិច|ត្រឹមតែ", s_no_comma)),
        "delta": delta,
        "warnings": warnings,
        "skip_question": bool(re.search(r"\bskip\b|រំលង", s_no_comma)),
    }
