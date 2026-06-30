"""GitHub profile (unstructured).

Reads a saved GitHub API response (a JSON fixture) so runs are deterministic
and offline. The same mapping would work against the live REST/GraphQL API.
"""
from __future__ import annotations

import json
from typing import List

from .base import RawRecord, make_record


def _split_location(raw):
    parts = [p.strip() for p in str(raw).split(",") if p.strip()]
    return {
        "city": parts[0] if len(parts) >= 1 else None,
        "region": parts[1] if len(parts) >= 2 else None,
        "country": parts[2] if len(parts) >= 3 else None,
    }


def load(path: str) -> List[RawRecord]:
    with open(path, encoding="utf-8") as f:
        data = json.load(f)

    fields = {}
    if data.get("name"):
        fields["full_name"] = data["name"]
    if data.get("bio"):
        fields["headline"] = data["bio"]
    if data.get("email"):
        fields["emails"] = [data["email"]]

    links = {}
    if data.get("html_url"):
        links["github"] = data["html_url"]
    if data.get("blog"):
        links["portfolio"] = data["blog"]
    if links:
        fields["links"] = links

    if data.get("location"):
        fields["location"] = _split_location(data["location"])

    # Repo languages are a strong, verifiable skill signal.
    langs = data.get("languages") or []
    if langs:
        fields["skills"] = list(langs)

    return [make_record("github", fields)]
