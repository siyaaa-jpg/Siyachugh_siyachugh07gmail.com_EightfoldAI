"""Source registry: detection + dispatch."""
from __future__ import annotations

import os
from typing import List

from . import ats_json, csv_source, github, linkedin, notes, resume
from .base import SOURCE_META, RawRecord, make_record  # re-exported

_LOADERS = {
    "recruiter_csv": csv_source.load,
    "ats_json": ats_json.load,
    "github": github.load,
    "linkedin": linkedin.load,
    "resume": resume.load,
    "notes": notes.load,
}


def detect_source(path: str) -> str:
    """Best-effort source detection from filename + extension."""
    name = os.path.basename(path).lower()
    if name.endswith(".csv"):
        return "recruiter_csv"
    if name.endswith(".json"):
        if "github" in name:
            return "github"
        if "linkedin" in name:
            return "linkedin"
        return "ats_json"
    if name.endswith((".pdf", ".docx")):
        return "resume"
    if name.endswith(".txt"):
        return "notes" if "note" in name else "resume"
    return "notes"


def load_source(path: str, kind: str) -> List[RawRecord]:
    if kind not in _LOADERS:
        raise ValueError(f"Unknown source kind: {kind}")
    return _LOADERS[kind](path)


__all__ = ["detect_source", "load_source", "SOURCE_META",
           "RawRecord", "make_record"]
