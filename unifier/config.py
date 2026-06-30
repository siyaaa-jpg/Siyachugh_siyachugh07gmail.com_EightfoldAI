"""Runtime output config (the 'configurable output' twist).

A config reshapes the canonical record without any code change:
  * select a subset of fields
  * rename / remap a field from a canonical path (the "from" key)
  * per-field normalization (e.g. E164, canonical)
  * toggle provenance / confidence
  * choose missing-value behaviour: null | omit | error
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import List, Optional

_VALID_ON_MISSING = {"null", "omit", "error"}


@dataclass
class FieldSpec:
    path: str                       # output key (supports dotted nesting)
    from_: Optional[str] = None     # canonical source path (default: path)
    type: Optional[str] = None      # string | number | boolean | string[] | object
    required: bool = False
    normalize: Optional[str] = None  # E164 | canonical | ...


@dataclass
class OutputConfig:
    fields: List[FieldSpec] = field(default_factory=list)
    include_confidence: bool = False
    include_provenance: bool = False
    on_missing: str = "null"


def parse_config(data: dict) -> OutputConfig:
    on_missing = data.get("on_missing", "null")
    if on_missing not in _VALID_ON_MISSING:
        raise ValueError(
            f"on_missing must be one of {_VALID_ON_MISSING}, got {on_missing!r}"
        )
    fields = [
        FieldSpec(
            path=fd["path"],
            from_=fd.get("from"),
            type=fd.get("type"),
            required=bool(fd.get("required", False)),
            normalize=fd.get("normalize"),
        )
        for fd in data.get("fields", [])
    ]
    return OutputConfig(
        fields=fields,
        include_confidence=bool(data.get("include_confidence", False)),
        include_provenance=bool(data.get("include_provenance", False)),
        on_missing=on_missing,
    )


def load_config(path: str) -> OutputConfig:
    with open(path, encoding="utf-8") as f:
        return parse_config(json.load(f))
