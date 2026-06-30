"""Recruiter notes (.txt) — free text, lowest-trust source."""
from __future__ import annotations

import re
from typing import List

from .base import RawRecord, make_record

_PHONE_RE = re.compile(r"(\+?\d[\d\-\s().]{7,}\d)")


def load(path: str) -> List[RawRecord]:
    with open(path, encoding="utf-8") as f:
        text = f.read()

    fields = {}

    m = re.search(r"(?i:spoke with|candidate|re:|name:)\s+"
                  r"([A-Z][a-z]+(?:\s+[A-Z]\.?)?\s+[A-Z][a-z]+)", text)
    if m:
        fields["full_name"] = m.group(1).strip()

    phones = _PHONE_RE.findall(text)
    if phones:
        fields["phones"] = [phones[0]]

    m = re.search(r"(\d+)\s*\+?\s*years", text, re.I)
    if m:
        fields["years_experience"] = int(m.group(1))

    m = re.search(r"skills?\s*:\s*(.+)", text, re.I)
    if m:
        skills = [s.strip() for s in re.split(r"[,/]", m.group(1)) if s.strip()]
        if skills:
            fields["skills"] = skills

    return [make_record("notes", fields)]
