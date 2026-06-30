"""Recruiter CSV export (structured)."""
from __future__ import annotations

import csv
from typing import List

from .base import RawRecord, make_record


def load(path: str) -> List[RawRecord]:
    records: List[RawRecord] = []
    with open(path, newline="", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            row = {(k or "").strip().lower(): (v or "").strip()
                   for k, v in row.items()}
            fields = {}
            name = row.get("name") or row.get("full_name")
            if name:
                fields["full_name"] = name
            if row.get("email"):
                fields["emails"] = [row["email"]]
            if row.get("phone"):
                fields["phones"] = [row["phone"]]
            company = row.get("current_company") or row.get("company")
            title = row.get("title")
            if title:
                fields["headline"] = title
            if company or title:
                fields["experience"] = [{"company": company, "title": title}]
            rec = make_record("recruiter_csv", fields)
            if rec.fields:
                records.append(rec)
    return records
