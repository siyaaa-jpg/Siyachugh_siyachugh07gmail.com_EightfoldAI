
"""Projection layer: canonical record -> caller-requested output schema."""
from __future__ import annotations

import re
from typing import Any, Optional

from .canonical import CanonicalProfile
from .config import OutputConfig
from .normalize import phones as ph
from .normalize import skills as sk

_INDEX = re.compile(r"^(\w+)\[(\d+)\]$")
_LISTMAP = re.compile(r"^(\w+)\[\]$")


class ProjectionError(ValueError):
    pass


def resolve_path(record, path):
    # Supports 'location.city', 'emails[0]', and 'skills[].name'.
    return _resolve(record, path.split("."))


def _resolve(cur, parts):
    for i, part in enumerate(parts):
        if cur is None:
            return None
        m = _LISTMAP.match(part)
        if m:
            lst = cur.get(m.group(1)) if isinstance(cur, dict) else None
            if not isinstance(lst, list):
                return None
            rest = parts[i + 1:]
            if not rest:
                return lst
            return [_resolve(item, rest) for item in lst]
        m = _INDEX.match(part)
        if m:
            lst = cur.get(m.group(1)) if isinstance(cur, dict) else None
            if not isinstance(lst, list):
                return None
            idx = int(m.group(2))
            cur = lst[idx] if idx < len(lst) else None
            continue
        cur = cur.get(part) if isinstance(cur, dict) else None
    return cur


def _apply_norm(value, kind):
    if value is None:
        return None
    if kind == "E164":
        if isinstance(value, list):
            return [ph.to_e164(v) for v in value]
        return ph.to_e164(value)
    if kind == "canonical":
        if isinstance(value, list):
            return [sk.canonical_skill(v) for v in value]
        return sk.canonical_skill(value)
    return value


def _coerce(value, t):
    if value is None:
        return None, True
    if t == "string":
        return (value if isinstance(value, str) else str(value)), True
    if t == "number":
        if isinstance(value, bool):
            return value, False
        if isinstance(value, (int, float)):
            return value, True
        try:
            return float(value), True
        except (TypeError, ValueError):
            return value, False
    if t == "boolean":
        if isinstance(value, str):
            return value.lower() in ("true", "1", "yes"), True
        return bool(value), True
    if t == "string[]":
        if isinstance(value, list):
            return [str(v) for v in value if v is not None], True
        return [str(value)], True
    if t == "object":
        return value, isinstance(value, dict)
    return value, True


def _set_path(obj, path, value):
    parts = path.split(".")
    cur = obj
    for p in parts[:-1]:
        cur = cur.setdefault(p, {})
    cur[parts[-1]] = value


def _is_missing(value):
    if value is None:
        return True
    if isinstance(value, (list, str, dict)) and len(value) == 0:
        return True
    return False


def project(profile, config):
    record = profile.model_dump()
    if config is None:
        return record
    out = {}
    for fs in config.fields:
        value = resolve_path(record, fs.from_ or fs.path)
        if fs.normalize:
            value = _apply_norm(value, fs.normalize)
        if _is_missing(value):
            if fs.required:
                raise ProjectionError("Required field '" + fs.path + "' is missing")
            if config.on_missing == "error":
                raise ProjectionError("Field '" + fs.path + "' is missing")
            if config.on_missing == "omit":
                continue
            value = None
        if fs.type and value is not None:
            value, ok = _coerce(value, fs.type)
            if not ok:
                raise ProjectionError("Field '" + fs.path + "' failed type '" + str(fs.type) + "'")
        _set_path(out, fs.path, value)
    if config.include_confidence:
        out["overall_confidence"] = profile.overall_confidence
    if config.include_provenance:
        out["provenance"] = [p.model_dump() for p in profile.provenance]
    return out
