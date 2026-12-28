"""Privacy, anonymity, withdrawal hashing, PII scanning, small-cell suppression,
spreadsheet formula-injection protection, and researcher admin authentication.
"""

from __future__ import annotations

import hashlib
import hmac
import os
import re
import secrets
from typing import Any

# Patterns to warn/scrub if a participant accidentally types personal data in free text
_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
_PHONE_RE = re.compile(r"(?:\+?855[\s\-]?|0)(?:\d[\s\-]?){7,9}\d\b")
_ID_RE = re.compile(r"\b\d{9,12}\b")

# Characters that trigger Excel/Calc formula execution when at the start of a cell
_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


def generate_participant_id() -> str:
    """Return an anonymous non-identifying participant code (e.g., P-7A9C4E2B10)."""
    return f"P-{secrets.token_hex(5).upper()}"


def generate_session_id() -> str:
    """Return a unique evaluation session identifier."""
    return f"SES-{secrets.token_hex(6).upper()}"


def generate_withdrawal_code() -> str:
    """Generate a high-entropy private withdrawal code shown once to the participant."""
    alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    parts = ["".join(secrets.choice(alphabet) for _ in range(4)) for _ in range(3)]
    return f"WDR-{'-'.join(parts)}"


def generate_resume_token() -> str:
    """Generate a non-identifying session resume token."""
    return f"RSM-{secrets.token_hex(12).upper()}"


def hash_secret(secret_value: str, salt: str | None = None) -> tuple[str, str]:
    """Hash a withdrawal code or resume token with SHA-256 + per-record salt."""
    actual_salt = salt or secrets.token_hex(16)
    normalized = secret_value.strip().upper()
    digest = hashlib.sha256(f"{actual_salt}:{normalized}".encode("utf-8")).hexdigest()
    return digest, actual_salt


def verify_secret(secret_value: str, stored_hash: str, salt: str) -> bool:
    """Constant-time verification of a withdrawal code or resume token."""
    if not secret_value or not stored_hash or not salt:
        return False
    digest, _ = hash_secret(secret_value, salt=salt)
    return hmac.compare_digest(digest, stored_hash)


def detect_pii_warnings(text: str | None) -> list[str]:
    """Detect likely accidental PII in open-ended responses without storing identifiers."""
    if not text:
        return []
    warnings: list[str] = []
    if _EMAIL_RE.search(text):
        warnings.append("possible_email_detected")
    if _PHONE_RE.search(text):
        warnings.append("possible_phone_number_detected")
    if _ID_RE.search(text):
        warnings.append("possible_numeric_id_detected")
    return warnings


def scrub_pii_for_export(text: str | None) -> str:
    """Redact accidental email/phone/long-ID strings in exported free text."""
    if not text:
        return ""
    cleaned = _EMAIL_RE.sub("[REDACTED_EMAIL]", str(text))
    cleaned = _PHONE_RE.sub("[REDACTED_PHONE]", cleaned)
    cleaned = _ID_RE.sub("[REDACTED_ID]", cleaned)
    return cleaned


def sanitize_spreadsheet_cell(value: Any) -> Any:
    """Prevent CSV/Excel formula injection (=, +, -, @, tab, CR) on string cells."""
    if value is None or isinstance(value, (int, float, bool)):
        return value
    s = str(value)
    if not s:
        return s
    stripped = s.lstrip(" ")
    if stripped and stripped[0] in _FORMULA_PREFIXES:
        return "'" + s
    return s


def suppress_small_cells(
    counts: dict[str, int],
    *,
    threshold: int = 5,
) -> dict[str, Any]:
    """Suppress demographic/group counts below `threshold` to reduce re-identification risk.

    Returns both a display-safe mapping (values < threshold replaced with '<5' when > 0)
    and a suppression summary flag.
    """
    suppressed_keys: list[str] = []
    safe_counts: dict[str, int | str] = {}
    for k, v in counts.items():
        iv = int(v)
        if 0 < iv < threshold:
            safe_counts[k] = f"<{threshold}"
            suppressed_keys.append(k)
        else:
            safe_counts[k] = iv
    return {
        "counts": safe_counts,
        "suppression_threshold": threshold,
        "suppressed_categories": suppressed_keys,
        "has_suppressed_cells": bool(suppressed_keys),
    }


def get_configured_admin_token() -> str | None:
    """Return configured researcher admin token from environment (fail-closed if unset)."""
    tok = os.environ.get("SMARTROBOR_EVAL_ADMIN_TOKEN", "").strip()
    return tok if len(tok) >= 8 else None


def verify_admin_token(provided_token: str | None) -> tuple[bool, str]:
    """Verify researcher admin token in constant time; fail-closed if unconfigured."""
    expected = get_configured_admin_token()
    if not expected:
        return (
            False,
            "Researcher admin access is disabled until SMARTROBOR_EVAL_ADMIN_TOKEN (min 8 chars) is configured in environment.",
        )
    if not provided_token:
        return False, "Missing researcher authentication token."
    candidate = provided_token.strip()
    if candidate.lower().startswith("bearer "):
        candidate = candidate[7:].strip()
    if hmac.compare_digest(candidate, expected):
        return True, "ok"
    return False, "Invalid researcher authentication token."
