"""Phone normalization to E.164 (e.g. +14155550137)."""
from __future__ import annotations

import re
from typing import Optional

try:  # optional, but strongly recommended for correct E.164
    import phonenumbers  # type: ignore

    _HAS_PHONENUMBERS = True
except Exception:  # pragma: no cover - import guard
    _HAS_PHONENUMBERS = False


def to_e164(raw, default_region: str = "US") -> Optional[str]:
    """Return an E.164 string or None if it can't be parsed confidently."""
    if raw is None:
        return None
    s = str(raw).strip()
    if not s:
        return None

    if _HAS_PHONENUMBERS:
        try:
            region = None if s.startswith("+") else (default_region or "US")
            num = phonenumbers.parse(s, region)
            if phonenumbers.is_valid_number(num):
                return phonenumbers.format_number(
                    num, phonenumbers.PhoneNumberFormat.E164
                )
        except Exception:
            pass  # fall through to heuristic

    # Heuristic fallback (deterministic) when the library is unavailable
    digits = re.sub(r"[^\d+]", "", s)
    if digits.startswith("+") and len(digits) >= 8:
        return digits
    if len(digits) == 10:  # assume the default region is +1 (US/CA)
        return "+1" + digits
    if len(digits) == 11 and digits.startswith("1"):
        return "+" + digits
    return None
