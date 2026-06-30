"""Email normalization + lightweight validation."""
from __future__ import annotations

import re
from typing import Optional

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def normalize_email(raw) -> Optional[str]:
    if not raw:
        return None
    e = str(raw).strip().lower()
    return e if _EMAIL_RE.match(e) else None
