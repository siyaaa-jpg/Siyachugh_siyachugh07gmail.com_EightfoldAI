"""End-to-end orchestration: detect -> extract -> merge -> project.

A single garbage/missing source never crashes the run: it is logged and
skipped, and the rest of the inputs still produce a profile.
"""
from __future__ import annotations

import logging
from typing import Dict, List, Optional, Tuple

from .canonical import CanonicalProfile
from .config import OutputConfig
from .merge import build_profile, group_records
from .projection import project
from .sources import detect_source, load_source

logger = logging.getLogger("unifier")


def run(
    input_paths: List[str],
    config: Optional[OutputConfig] = None,
    source_overrides: Optional[Dict[str, str]] = None,
) -> Tuple[List[dict], List[CanonicalProfile]]:
    """Return (projected_outputs, canonical_profiles)."""
    overrides = source_overrides or {}
    records = []
    for path in input_paths:
        kind = overrides.get(path) or detect_source(path)
        try:
            records.extend(load_source(path, kind))
        except Exception as exc:  # robustness: bad source must not crash run
            logger.warning("Skipping source %s (%s): %s", path, kind, exc)

    profiles = [build_profile(group) for group in group_records(records)]
    outputs = [project(p, config) for p in profiles]
    return outputs, profiles
