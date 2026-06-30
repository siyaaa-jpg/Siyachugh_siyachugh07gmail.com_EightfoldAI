"""ATS JSON blob (semi-structured, field names that do NOT match ours)."""
from __future__ import annotations

import json
from typing import List

from .base import RawRecord, make_record


def load(path: str) -> List[RawRecord]:
    with open(path, encoding="utf-8") as f:
        data = json.load(f)

    app = data.get("applicant", data)
    fields = {}

    name = app.get("fullName") or app.get("name")
    if name:
        fields["full_name"] = name
    email = app.get("contactEmail") or app.get("email")
    if email:
        fields["emails"] = [email]
    phone = app.get("mobile") or app.get("phone")
    if phone:
        fields["phones"] = [phone]

    title = app.get("currentTitle") or app.get("title")
    company = app.get("employer") or app.get("company")
    if title:
        fields["headline"] = title
    if company or title:
        fields["experience"] = [{"company": company, "title": title}]

    loc = {}
    if app.get("city"):
        loc["city"] = app["city"]
    if app.get("state") or app.get("region"):
        loc["region"] = app.get("state") or app.get("region")
    if app.get("country"):
        loc["country"] = app["country"]
    if loc:
        fields["location"] = loc

    skills = data.get("skills") or app.get("skills")
    if skills:
        fields["skills"] = list(skills)

    ye = data.get("totalYearsExp", app.get("yearsExperience"))
    if ye is not None:
        fields["years_experience"] = ye

    return [make_record("ats_json", fields)]
