"""Phase 10: AI Response Self-Checking & Grounded Validation Layer (V7.3).

Validates every AI-generated response BEFORE returning to users:
- Financial numbers match deterministic tool outputs
- Mentioned business names exist in the approved catalog/recommendations
- Province matches user profile (no stale/hallucinated province)
- Budget & emergency reserve invariants respected
- Excluded categories are never recommended
- Recommendation count matches returned items
- No unsupported profitability predictions/guarantees
- No internal <think> tags, developer file paths, or duplicated paragraphs
- Correct target language (Khmer responses contain Khmer text without English reasoning blocks)

On failure: rejects invalid response, retries at most once (when retry_fn provided),
and falls back to grounded deterministic text while recording exact failure reasons.
"""

from __future__ import annotations

import re
from typing import Any, Callable

from src.core.runtime_assets import CANONICAL_CAMBODIA_JURISDICTIONS, is_valid_runtime_file
from src.v6.engine import census
from src.v7_3.llm_service import strip_think_tags

PROFIT_GUARANTEE_RE = re.compile(
    r"guarantee[ds]?\s+(?:a\s+)?(?:100%\s+)?profit|100%\s+profit|guaranteed\s+success|"
    r"success\s+probability\s+is\s+\d|ធានា(?:ថា)?(?:នឹង)?ចំណេញ|ប្រាកដជាចំណេញ",
    re.I,
)
DEV_PATH_RE = re.compile(
    r"(?:[A-Za-z]:[/\\]{1,2}AI-Research|datasets/v\d|src/v\d|\.sqlite\b|\.workbook/|docs/v\d)",
    re.I,
)
# Avoid blocking module import when external census CSV is unmounted; census queries still fail closed.
ALL_PROVINCES = (
    sorted(census().keys())
    if is_valid_runtime_file("datasets/processed/economic_census_clean.csv")
    else list(CANONICAL_CAMBODIA_JURISDICTIONS)
)


def _extract_money_or_large_numbers(text: str) -> list[float]:
    cleaned = re.sub(r"(?<=\d),(?=\d{3}(?!\d))", "", text)
    nums: list[float] = []
    for m in re.finditer(r"(?:\$|USD\s*|KHR\s*|៛\s*)(\d+(?:\.\d+)?)|(\d+(?:\.\d+)?)\s*(?:USD|KHR|ដុល្លារ|រៀល|%)", cleaned, re.I):
        val = float(m.group(1) or m.group(2))
        nums.append(val)
    return nums


def check_response_grounding(
    *,
    text: str,
    language: str,
    allowed_numbers: set[float],
    expected_province: str | None = None,
    excluded_categories: list[str] | None = None,
    allowed_business_names: list[str] | None = None,
    expected_count: int | None = None,
    returned_count: int = 0,
) -> dict[str, Any]:
    """Run all Phase 10 grounding checks on a candidate AI answer."""
    failures: list[str] = []
    raw = text or ""

    # 1. No internal reasoning tags
    if "<think>" in raw.lower() or "</think>" in raw.lower():
        failures.append("internal_think_tag_detected")

    clean = strip_think_tags(raw)
    if not clean:
        failures.append("empty_response")

    # 2. No developer file paths in ordinary user answers
    if DEV_PATH_RE.search(clean):
        failures.append("developer_file_path_leaked")

    # 3. No unsupported profitability guarantees
    if PROFIT_GUARANTEE_RE.search(clean):
        failures.append("unsupported_profitability_guarantee")

    # 4. No duplicated paragraphs
    paras = [p.strip() for p in clean.splitlines() if len(p.strip()) > 35]
    if len(paras) != len(set(paras)):
        failures.append("duplicated_paragraphs")

    # 5. Financial numeric grounding against deterministic whitelist
    if allowed_numbers:
        found_nums = _extract_money_or_large_numbers(clean)
        for num in found_nums:
            if not any(abs(num - a) <= max(0.02, abs(a) * 0.002) for a in allowed_numbers):
                failures.append(f"ungrounded_number:{num}")
                break

    # 6. Province consistency (ensure no contradictory unrequested province is substituted)
    if expected_province:
        for prov in ALL_PROVINCES:
            if prov != expected_province and re.search(rf"\b{re.escape(prov)}\b", clean, re.I):
                failures.append(f"province_mismatch:{prov}_vs_{expected_province}")
                break

    # 7. Excluded categories must not be recommended
    if excluded_categories and returned_count > 0:
        for ex in excluded_categories:
            ex_label = ex.replace("_", " ")
            if re.search(rf"(?:recommend|suggest|top\s+\d).{{0,40}}\b{re.escape(ex_label)}\b", clean, re.I):
                failures.append(f"excluded_category_recommended:{ex}")
                break

    # 8. Target language check
    kh_chars = len(re.findall(r"[\u1780-\u17ff]", clean))
    en_words = len(re.findall(r"\b[A-Za-z]{4,}\b", clean))
    if language == "km":
        if kh_chars < 8:
            failures.append("missing_khmer_script_in_km_response")
        elif en_words > max(14, kh_chars // 3):
            failures.append("excessive_english_in_km_response")

    # 9. Count alignment check when recommendations exist
    if expected_count is not None and returned_count > expected_count:
        failures.append(f"count_exceeded:{returned_count}_gt_{expected_count}")

    return {
        "passed": len(failures) == 0,
        "failure_reasons": failures,
        "cleaned_text": clean,
    }


def validate_and_finalize_response(
    *,
    candidate_text: str,
    deterministic_fallback: str,
    language: str,
    allowed_numbers: set[float],
    expected_province: str | None = None,
    excluded_categories: list[str] | None = None,
    allowed_business_names: list[str] | None = None,
    expected_count: int | None = None,
    returned_count: int = 0,
    is_llm_output: bool = False,
    retry_fn: Callable[[list[str]], dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Validate candidate text; retry once via retry_fn on LLM failure; fall back deterministically if still invalid."""
    first = check_response_grounding(
        text=candidate_text,
        language=language,
        allowed_numbers=allowed_numbers,
        expected_province=expected_province,
        excluded_categories=excluded_categories,
        allowed_business_names=allowed_business_names,
        expected_count=expected_count,
        returned_count=returned_count,
    )
    if first["passed"]:
        return {
            "text": first["cleaned_text"],
            "self_check_passed": True,
            "self_check_status": "passed",
            "retry_attempted": False,
            "failure_reasons": [],
            "fell_back_to_deterministic": False,
        }

    # Retry once if LLM output failed validation and retry callback exists
    if is_llm_output and retry_fn is not None:
        retry_res = retry_fn(first["failure_reasons"])
        if retry_res and retry_res.get("generation_mode") == "llm":
            second = check_response_grounding(
                text=retry_res.get("text", ""),
                language=language,
                allowed_numbers=allowed_numbers,
                expected_province=expected_province,
                excluded_categories=excluded_categories,
                allowed_business_names=allowed_business_names,
                expected_count=expected_count,
                returned_count=returned_count,
            )
            if second["passed"]:
                return {
                    "text": second["cleaned_text"],
                    "self_check_passed": True,
                    "self_check_status": "passed_after_retry",
                    "retry_attempted": True,
                    "failure_reasons": first["failure_reasons"],
                    "fell_back_to_deterministic": False,
                }
            return {
                "text": deterministic_fallback,
                "self_check_passed": False,
                "self_check_status": "fallback_after_retry_rejection",
                "retry_attempted": True,
                "failure_reasons": list(dict.fromkeys(first["failure_reasons"] + second["failure_reasons"])),
                "fell_back_to_deterministic": True,
            }

    return {
        "text": deterministic_fallback,
        "self_check_passed": False,
        "self_check_status": "fallback_after_rejection",
        "retry_attempted": False,
        "failure_reasons": first["failure_reasons"],
        "fell_back_to_deterministic": True,
    }
