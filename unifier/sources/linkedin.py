"""LinkedIn profile (unstructured).

Reads a saved profile JSON fixture (scraping/auth is explicitly out of scope
per the task); the mapping is what matters.
"""
from __future__ import annotations

import json
from typing import List

from .base import RawRecord, make_record


def load(path: str) -> List[RawRecord]:
    with open(path, encoding="utf-8") as f:
        data = json.load(f)

    fields = {}
    if data.get("name"):
        fields["full_name"] = data["name"]
    if data.get("headline"):
        fields["headline"] = data["headline"]
    if data.get("profileUrl") or data.get("url"):
        fields["links"] = {"linkedin": data.get("profileUrl") or data.get("url")}
    if data.get("location"):
        parts = [p.strip() for p in str(data["location"]).split(",") if p.strip()]
        fields["location"] = {
            "city": parts[0] if len(parts) >= 1 else None,
            "region": parts[1] if len(parts) >= 2 else None,
            "country": parts[2] if len(parts) >= 3 else None,
        }

    exp = []
    for e in data.get("experience", []) or []:
        exp.append({
            "company": e.get("company"),
            "title": e.get("title"),
            "start": e.get("start"),
            "end": e.get("end"),
            "summary": e.get("summary"),
        })
    if exp:
        fields["experience"] = exp

    edu = []
    for e in data.get("education", []) or []:
        edu.append({
            "institution": e.get("school") or e.get("institution"),
            "degree": e.get("degree"),
            "field": e.get("field"),
            "end_year": e.get("end_year") or e.get("endYear"),
        })
    if edu:
        fields["education"] = edu

    if data.get("skills"):
        fields["skills"] = list(data["skills"])

    return [make_record("linkedin", fields)]
