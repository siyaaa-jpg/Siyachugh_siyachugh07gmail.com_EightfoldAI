"""Candidate profile unification engine.

Turns many messy candidate sources into one clean, canonical profile with
provenance + confidence, and projects it to any requested output schema.
"""
from .canonical import CanonicalProfile

__all__ = ["CanonicalProfile"]
__version__ = "0.1.0"
