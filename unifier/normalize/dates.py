"""Date normalization to YYYY-MM.

Design choice: when only a year is known we return "YYYY" rather than
inventing a month — the system never fabricates precision it doesn't have.
"""
from __future__ import annotations

import re
from typing import Optional

_MONTHS = {
    m: i
    for i, m in enumerate(
        ["jan", "feb", "mar", "apr", "may", "jun",
         "jul", "aug", "sep", "oct", "nov", "dec"],
        start=1,
    )
}

_PRESENT = {"", "present", "current", "now", "ongoing", "till date", "to date"}


def to_year_month(raw) -> Optional[str]:
    """Return 'YYYY-MM' (or 'YYYY' if month unknown). 'present' -> None."""
    if raw is None:
        return None
    s = str(raw).strip().lower()
    if s in _PRESENT:
        return None

    # YYYY-MM or YYYY/MM
    m = re.match(r"^(\d{4})[-/](\d{1,2})\b", s)
    if m:
        y, mo = int(m.group(1)), int(m.group(2))
        if 1 <= mo <= 12:
            return f"{y:04d}-{mo:02d}"

    # MM-YYYY or MM/YYYY
    m = re.match(r"^(\d{1,2})[-/](\d{4})$", s)
    if m:
        mo, y = int(m.group(1)), int(m.group(2))
        if 1 <= mo <= 12:
            return f"{y:04d}-{mo:02d}"

    # "Jan 2020" / "January 2020"
    m = re.match(r"^([a-z]{3,})\.?\s+(\d{4})$", s)
    if m and m.group(1)[:3] in _MONTHS:
        return f"{int(m.group(2)):04d}-{_MONTHS[m.group(1)[:3]]:02d}"

    # Bare year -> keep year only (do not invent a month)
    m = re.match(r"^(\d{4})$", s)
    if m:
        return f"{int(m.group(1)):04d}"

    return None


def to_year(raw) -> Optional[int]:
    """Return a 4-digit year as int, or None."""
    if raw is None:
        return None
    ym = to_year_month(raw)
    if ym:
        return int(ym[:4])
    m = re.search(r"(19|20)\d{2}", str(raw))
    return int(m.group(0)) if m else None
