"""Source adapter primitives.

Each adapter parses one source file/type and emits one or more `RawRecord`s,
mapping the source's native fields onto canonical-ish field names. Records are
left UN-normalized here; normalization + merging happens later so the logic
lives in one place.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List

# source -> (kind, base_confidence, provenance_method)
#   base_confidence encodes how much we trust a field from this source by default.
SOURCE_META: Dict[str, tuple] = {
    "recruiter_csv": ("structured", 0.90, "csv_field"),
    "ats_json":      ("structured", 0.85, "json_field_map"),
    "github":        ("unstructured", 0.90, "api_fetch"),
    "linkedin":      ("unstructured", 0.80, "profile_parse"),
    "resume":        ("unstructured", 0.70, "text_extract"),
    "notes":         ("unstructured", 0.50, "nlp_heuristic"),
}


@dataclass
class RawRecord:
    source: str
    source_kind: str          # "structured" | "unstructured"
    confidence_hint: float
    fields: Dict[str, Any] = field(default_factory=dict)


def make_record(source: str, fields: Dict[str, Any]) -> RawRecord:
    kind, conf, _method = SOURCE_META[source]
    # Drop empty values so downstream "is present" checks stay simple.
    clean = {k: v for k, v in fields.items() if v not in (None, "", [], {})}
    return RawRecord(source=source, source_kind=kind,
                     confidence_hint=conf, fields=clean)
