"""Deterministic, pure normalization helpers.

Every function here is side-effect free and returns the same output for the
same input, which keeps the whole pipeline deterministic & explainable.
Unknown / unparseable values return None (never invented).
"""
