"""Phase 1 (V7.6.1): Robust Khmer, English & Mixed-Language Text Normalization,
Compound Magnitude Expansion, Financial Range Parsing & Contextual Qualifier Detection.

Guarantees:
- Preserves the original user message verbatim (`original_text`).
- Supports all Khmer magnitude scales: រយ (100), ពាន់ (1,000), ម៉ឺន (10,000),
  សែន (100,000), លាន (1,000,000), ពាន់លាន (1,000,000,000) — including compound sums
  like `២លាន ៥សែនរៀល` -> `2500000 KHR`.
- Supports English & mixed shorthands: `$1.5k` -> `1500 USD`, `2.5M KHR` -> `2500000 KHR`.
- Accurately parses ranges in Khmer & English (`ចន្លោះ ៥០០ និង ៨០០ ដុល្លារ`,
  `ពី ៥០០ ទៅ ៨០០ ដុល្លារ`, `Between $500 and $800`, `500–800 USD`) returning explicit
  `budget_min`, `budget_max`, `currency`, and `qualifier = "range"` WITHOUT ever assuming
  the upper bound is confirmed available capital.
"""

from __future__ import annotations

import re
import unicodedata
from decimal import Decimal as D
from typing import Any

_KH_DIGITS = str.maketrans("០១២៣៤៥៦៧៨៩", "0123456789")
_ZW_RE = re.compile(r"[\u200b\u200c\u200d\ufeff]")

# Common Khmer informal spelling variants, missing-space repairs & transliterations (meaning-preserving)
_SPELLING_RULES: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"ដុល្លា(?!រ)"), "ដុល្លារ"),
    (re.compile(r"ដុលា្លរ|ដុលា្ល"), "ដុល្លារ"),
    (re.compile(r"កាហ្វែ|កាហ្វេរ"), "កាហ្វេ"),
    (re.compile(r"បាតដំបង"), "បាត់ដំបង"),
    (re.compile(r"កណ្តាល"), "កណ្ដាល"),
    (re.compile(r"ពោធិសាត់"), "ពោធិ៍សាត់"),
    (re.compile(r"សៀមរាបវិញ"), "សៀមរាប វិញ"),
    (re.compile(r"ភ្នំពេញវិញ"), "ភ្នំពេញ វិញ"),
    (re.compile(r"កំពតវិញ"), "កំពត វិញ"),
    (re.compile(r"បាត់ដំបងវិញ"), "បាត់ដំបង វិញ"),
    (re.compile(r"អាជីវកម(?!្ម)"), "អាជីវកម្ម"),
    (re.compile(r"ប្រាកបម្រុង"), "ប្រាក់បម្រុង"),
    (re.compile(r"វិដេអូ"), "វីដេអូ"),
    (re.compile(r"\bphnompenh\b", re.I), "Phnom Penh"),
    (re.compile(r"\bsiemreap\b", re.I), "Siem Reap"),
    (re.compile(r"\bkompot\b", re.I), "Kampot"),
    (re.compile(r"\bbatambang\b", re.I), "Battambang"),
    (re.compile(r"\bkafe\b", re.I), "cafe"),
    (re.compile(r"\bdollars?\b|\busd\b", re.I), "USD"),
    (re.compile(r"\briels?\b|\bkhr\b", re.I), "KHR"),
]

# Spoken Khmer number words (longest-first)
_KH_SPOKEN_NUMS: list[tuple[str, str]] = [
    ("ប្រាំបួន", "9"),
    ("ប្រាំបី", "8"),
    ("ប្រាំពីរ", "7"),
    ("ប្រាំមួយ", "6"),
    ("ប្រាំ", "5"),
    ("បួន", "4"),
    ("បី", "3"),
    ("ពីរ", "2"),
    ("មួយ", "1"),
    ("ដប់", "10"),
    ("ម្ភៃ", "20"),
    ("សាមសិប", "30"),
    ("សែសិប", "40"),
    ("ហាសិប", "50"),
]

# Full Khmer + English magnitude table (longest-first so ពាន់លាន matches before ពាន់/លាន)
_SCALE_WORDS: dict[str, D] = {
    "ពាន់លាន": D("1000000000"),
    "billion": D("1000000000"),
    "bn": D("1000000000"),
    "b": D("1000000000"),
    "លាន": D("1000000"),
    "million": D("1000000"),
    "mil": D("1000000"),
    "m": D("1000000"),
    "សែន": D("100000"),
    "ម៉ឺន": D("10000"),
    "ពាន់": D("1000"),
    "thousand": D("1000"),
    "k": D("1000"),
    "រយ": D("100"),
    "hundred": D("100"),
}

_SPOKEN_SCALE_RE = re.compile(
    r"(ប្រាំបួន|ប្រាំបី|ប្រាំពីរ|ប្រាំមួយ|ប្រាំ|បួន|បី|ពីរ|មួយ|ដប់|ម្ភៃ|សាមសិប|សែសិប|ហាសិប)\s*(ពាន់លាន|លាន|សែន|ម៉ឺន|ពាន់|រយ)"
)

# Matches `$1.5k`, `2.5M KHR`, `2លាន`, `5សែនរៀល`, `3k USD`
_DOLLAR_SCALE_RE = re.compile(
    r"\$\s*(\d+(?:\.\d+)?)\s*(billion|million|thousand|hundred|bn|mil|k|m|b)\b",
    re.I,
)
_NUM_SCALE_RE = re.compile(
    r"(\d+(?:\.\d+)?)\s*(ពាន់លាន|លាន|សែន|ម៉ឺន|ពាន់|រយ|billion|million|mil|thousand|hundred|bn\b|k\b|m\b|b\b)(?=\s*(?:\d|រៀល|ដុល្លារ|KHR|USD|\$|៛|ក្នុង|មួយ|$|\s|\?|,|។|វិញ|ទេ|ហើយ|និង|ទៅ|ដល់))",
    re.I,
)

# Compound descending-scale number merger: e.g. `2000000 500000` -> `2500000` (from `២លាន ៥សែន`)
# Guards against merging two unrelated numbers by requiring the first number to be a clean power-of-10 multiple >= 1000
# and the second number to be strictly smaller in order of magnitude (e.g., millions + hundred-thousands/ten-thousands/thousands).
_COMPOUND_MAG_RE = re.compile(
    r"\b([1-9]\d*000)\s+([1-9]\d*00)\b"
)

# Contextual qualifier keywords
QUALIFIER_PATTERNS: dict[str, re.Pattern[str]] = {
    "range": re.compile(
        r"ចន្លោះ(?:ពី)?|ពី\s*(?:\$|USD\s*)?\d+(?:\.\d+)?\s*(?:ទៅ|ដល់)|between\s+(?:\$|USD\s*)?\d+|from\s+(?:\$|USD\s*)?\d+\s+to\s+(?:\$|USD\s*)?\d+|\d+(?:\.\d+)?\s*[–—-]\s*\d+(?:\.\d+)?\s*(?:USD|KHR|\$|៛|ដុល្លារ|រៀល)",
        re.I,
    ),
    "approximate": re.compile(r"ប្រហែល|ប្រហាក់ប្រហែល|ប្រមាណ|ជុំវិញ|about|around|roughly|approx(?:imately)?|~", re.I),
    "max_cap": re.compile(
        r"មិនលើស(?:ពី)?|តិចជាង|ក្រោម|អតិបរមា|មិនចង់ចំណាយលើស(?:ពី)?|តែ\s*\d+(?:\.\d+)?\s*(?:USD|KHR|\$|៛|ដុល្លារ|រៀល)?\s*ប៉ុណ្ណោះ|no\s+more\s+than|not\s+more\s+than|at\s+most|under|less\s+than|max(?:imum)?|up\s+to|ceiling|refuse\s+to\s+spend\s+beyond|only\s+(?:\$|USD\s*)?\d+",
        re.I,
    ),
    "min_floor": re.compile(r"យ៉ាងហោចណាស់|យ៉ាងតិច|ច្រើនជាង|លើសពី|អប្បបរមា|at\s+least|more\s+than|over|min(?:imum)?", re.I),
}

# Comprehensive range regex covering Khmer `ចន្លោះ X និង Y`, `ពី X ទៅ Y`, `X ដល់ Y`,
# English `Between $500 and $800`, `From 500 to 800 USD`, and hyphen/dash `500–800 USD`!
_RANGE_NUM_RE = re.compile(
    r"(?:ចន្លោះ(?:ពី)?|ពី|between|from)?\s*"
    r"(\d+(?:\.\d+)?)\s*(USD|KHR)?\s*"
    r"(?:និង|ទៅ|ដល់|and|to|[–—-])\s*"
    r"(\d+(?:\.\d+)?)\s*(USD|KHR)?",
    re.I,
)


def _merge_compound_magnitudes(text: str) -> str:
    """Sum adjacent descending scale chunks produced from compound Khmer numbers (e.g., `2លាន 5សែន` -> `2500000`)."""
    def _repl(m: re.Match[str]) -> str:
        a = int(m.group(1))
        b = int(m.group(2))
        # Only merge if b is strictly smaller order of magnitude than a's lowest nonzero place
        # e.g., a=2_000_000 (lowest place 1_000_000) and b=500_000 < 1_000_000 -> 2_500_000!
        # Prevents merging ranges or two separate budgets like "3000 500" unless preceded by Khmer scale expansion.
        low_place = 1
        tmp = a
        while tmp % 10 == 0:
            low_place *= 10
            tmp //= 10
        if b < low_place:
            return str(a + b)
        return m.group(0)

    prev = None
    cur = text
    while cur != prev:
        prev = cur
        cur = _COMPOUND_MAG_RE.sub(_repl, cur)
    return cur


def detect_language_v76(text: str) -> str:
    """Detect 'km', 'en', or 'mixed' accurately."""
    has_km = bool(re.search(r"[\u1780-\u17ff]", text))
    en_words = [w for w in re.findall(r"[A-Za-z]{2,}", text) if w.upper() not in ("USD", "KHR")]
    has_en = len(en_words) >= 1
    if has_km and has_en:
        return "mixed"
    if has_km:
        return "km"
    return "en"


def normalize_khmer_text(original_text: str) -> dict[str, Any]:
    """Normalize Khmer/English/mixed text while preserving the exact original message and extracting ranges/qualifiers."""
    raw = str(original_text or "")
    s = unicodedata.normalize("NFC", raw)
    s = _ZW_RE.sub("", s)
    s = s.translate(_KH_DIGITS)

    # Remove thousands commas inside numbers (e.g. 3,000 -> 3000, 1,000,000 -> 1000000)
    s = re.sub(r"(?<=\d),(?=\d{3}(?!\d))", "", s)

    # Apply meaning-preserving spelling & alias normalizations
    for pat, repl in _SPELLING_RULES:
        s = pat.sub(repl, s)

    # Track whether a Khmer/EN scale expansion happened so compound sum only fires on genuine scale expressions
    scale_expanded = False

    # 1. Expand `$1.5k` / `$2.5M` directly into `1500 USD`
    def _dollar_scale_repl(m: re.Match[str]) -> str:
        nonlocal scale_expanded
        scale_expanded = True
        num = D(m.group(1))
        mult = _SCALE_WORDS[m.group(2).casefold()]
        val = num * mult
        v_str = str(int(val)) if val == val.to_integral_value() else str(val.normalize())
        return f" {v_str} USD "

    s = _DOLLAR_SCALE_RE.sub(_dollar_scale_repl, s)

    # 2. Expand spoken Khmer numbers paired with scales ("បីពាន់" -> "3000", "ពីរលាន" -> "2000000")
    word_map = dict(_KH_SPOKEN_NUMS)

    def _spoken_repl(m: re.Match[str]) -> str:
        nonlocal scale_expanded
        scale_expanded = True
        base = D(word_map[m.group(1)])
        mult = _SCALE_WORDS[m.group(2)]
        val = base * mult
        return f" {int(val)} "

    s = _SPOKEN_SCALE_RE.sub(_spoken_repl, s)

    # 3. Expand digit + scale words ("3k USD" -> "3000 USD", "2លាន 5សែនរៀល" -> "2000000 500000 រៀល", "2.5M KHR" -> "2500000 KHR")
    def _num_scale_repl(m: re.Match[str]) -> str:
        nonlocal scale_expanded
        scale_expanded = True
        num = D(m.group(1))
        mult = _SCALE_WORDS[m.group(2).casefold()]
        val = num * mult
        v_str = str(int(val)) if val == val.to_integral_value() else str(val.normalize())
        return f" {v_str} "

    s = _NUM_SCALE_RE.sub(_num_scale_repl, s)
    s = re.sub(r"\s+", " ", s).strip()

    # 4. Merge compound descending Khmer magnitudes (e.g. `2000000 500000 រៀល` -> `2500000 រៀល`)
    if scale_expanded:
        s = _merge_compound_magnitudes(s)

    # 5. Normalize currency spacing with trailing space so space-less Khmer words never glue onto USD/KHR
    s = re.sub(r"\$\s*(\d+(?:\.\d+)?)", r" \1 USD ", s)
    s = re.sub(r"(\d+(?:\.\d+)?)\s*\$", r" \1 USD ", s)
    s = re.sub(r"(\d+(?:\.\d+)?)\s*៛", r" \1 KHR ", s)
    s = re.sub(r"(\d+(?:\.\d+)?)\s*ដុល្លារ", r" \1 USD ", s)
    s = re.sub(r"(\d+(?:\.\d+)?)\s*រៀល", r" \1 KHR ", s)
    s = re.sub(r"(\d+(?:\.\d+)?)\s*(USD|KHR)(?=[\u1780-\u17ff])", r"\1 \2 ", s, flags=re.I)

    # Clean repeated spaces
    s = re.sub(r"\s+", " ", s).strip()

    # 6. Detect contextual qualifiers
    qualifiers: list[str] = [k for k, pat in QUALIFIER_PATTERNS.items() if pat.search(s)]

    # 7. Detect explicit numeric ranges ("ចន្លោះ 500 និង 800 USD", "ពី 500 ទៅ 800 USD", "Between 500 USD and 800 USD", "500–800 USD")
    detected_range: dict[str, Any] | None = None
    # Guard against ordinal comparison pairs like "ទី1 និង ទី2" or explicit correction transitions "កែដើមទុនពី X ទៅ Y"
    is_ordinal_cmp = bool(re.search(r"ទី\s*\d|option\s*\d|number\s*\d|ប្រៀបធៀប", s, re.I))
    is_corr_from_to = bool(re.search(r"(?:កែ|ប្តូរ|change|update|adjust).{0,28}(?:ពី|from)\s*\d", s, re.I))
    if not is_ordinal_cmp and not is_corr_from_to:
        for rm in _RANGE_NUM_RE.finditer(s):
            span_txt = rm.group(0)
            v1, c1, v2, c2 = float(rm.group(1)), rm.group(2), float(rm.group(3)), rm.group(4)
            # Require either an explicit range cue ("ចន្លោះ", "ពី", "between", "from", "ទៅ", "ដល់", "to", "-", "–", "—")
            # OR currency on at least one bound, and v2 > v1 with v1 >= 10 (financial amount)
            has_range_cue = bool(re.search(r"ចន្លោះ|ពី|between|from|ទៅ|ដល់|\bto\b|[–—-]", span_txt, re.I))
            has_and_with_cue = bool(re.search(r"ចន្លោះ|between", s[: rm.start() + 12], re.I))
            cur = (c2 or c1 or "").upper() or None
            if v1 >= 10 and v2 > v1 and (has_range_cue or has_and_with_cue):
                # Do not swallow a separate reserve number as the upper bound ("មាន 500 USD និង ទុកបម្រុង 100 USD")
                if re.search(r"បម្រុង|reserve|emergenc", span_txt, re.I):
                    continue
                detected_range = {
                    "min": v1,
                    "max": v2,
                    "midpoint": round((v1 + v2) / 2.0, 2),
                    "currency": cur,
                    "span_text": span_txt.strip(),
                    "span": rm.span(),
                }
                if "range" not in qualifiers:
                    qualifiers.append("range")
                break

    lang_raw = detect_language_v76(raw)
    response_lang = "km" if lang_raw in ("km", "mixed") else "en"

    return {
        "original_text": raw,
        "normalized_text": s,
        "detected_language": lang_raw,
        "response_language": response_lang,
        "qualifiers": qualifiers,
        "detected_range": detected_range,
    }
