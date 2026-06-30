"""Small text helpers used across sources."""
from __future__ import annotations

from typing import Optional


def clean_name(raw) -> Optional[str]:
    if not raw:
        return None
    cleaned = " ".join(str(raw).split()).strip()
    return cleaned or None
