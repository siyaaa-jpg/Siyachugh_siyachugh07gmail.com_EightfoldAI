"""Resume parsing (unstructured): .txt / .pdf / .docx.

Heuristic, header-driven section parsing. .pdf and .docx support is optional
(guarded imports); .txt always works so the sample run needs no extra deps.
"""
from __future__ import annotations

import os
import re
from typing import List

from .base import RawRecord, make_record

_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
_PHONE_RE = re.compile(r"(\+?\d[\d\-\s().]{7,}\d)")
_HEADERS = ["summary", "skills", "experience", "education", "projects"]


def _read_text(path: str) -> str:
    ext = os.path.splitext(path)[1].lower()
    if ext == ".txt":
        with open(path, encoding="utf-8") as f:
            return f.read()
    if ext == ".pdf":
        try:
            from pypdf import PdfReader  # type: ignore

            return "\n".join((pg.extract_text() or "") for pg in PdfReader(path).pages)
        except Exception:
            return ""
    if ext == ".docx":
        try:
            import docx  # type: ignore

            return "\n".join(p.text for p in docx.Document(path).paragraphs)
        except Exception:
            return ""
    return ""


def _sections(text: str) -> dict:
    positions = []
    for h in _HEADERS:
        m = re.search(r"(?im)^\s*" + h + r"\s*:?\s*$", text)
        if m:
            positions.append((m.start(), m.end(), h))
    positions.sort()
    out = {}
    for i, (_s, e, h) in enumerate(positions):
        end = positions[i + 1][0] if i + 1 < len(positions) else len(text)
        out[h] = text[e:end].strip()
    return out


def _looks_like_name(line: str) -> bool:
    if "@" in line or any(ch.isdigit() for ch in line):
        return False
    words = line.split()
    return 1 < len(words) <= 4 and all(w[:1].isupper() for w in words if w[:1].isalpha())


def load(path: str) -> List[RawRecord]:
    text = _read_text(path)
    fields = {}
    if not text.strip():
        return [make_record("resume", fields)]

    nonempty = [ln.strip() for ln in text.splitlines() if ln.strip()]

    for line in nonempty[:3]:
        if _looks_like_name(line):
            fields["full_name"] = line
            break

    emails = list(dict.fromkeys(_EMAIL_RE.findall(text)))
    if emails:
        fields["emails"] = emails
    phones = list(dict.fromkeys(_PHONE_RE.findall(text)))
    if phones:
        fields["phones"] = phones[:2]

    sections = _sections(text)

    if "skills" in sections:
        chunks = re.split(r"[\n,;•|]+", sections["skills"])
        skills = [re.sub(r"^[\-\*\s]+", "", c).strip() for c in chunks]
        skills = [s for s in skills if s]
        if skills:
            fields["skills"] = skills

    if "experience" in sections:
        exp = []
        for block in re.split(r"\n\s*\n", sections["experience"]):
            block = block.strip()
            if not block:
                continue
            first = block.splitlines()[0]
            # "Title — Company (start - end)" / "Title @ Company (...)"
            m = re.match(r"(.+?)\s+(?:—|@|at|-)\s+(.+?)\s*\(([^)]+)\)", first)
            if not m:
                continue
            title, company, span = (m.group(1).strip(),
                                    m.group(2).strip(), m.group(3))
            parts = re.split(r"\s+(?:-|–|to)\s+", span)
            start = parts[0].strip() if parts else None
            end = parts[1].strip() if len(parts) > 1 else None
            summary = " ".join(block.splitlines()[1:]).strip() or None
            exp.append({"company": company, "title": title,
                        "start": start, "end": end, "summary": summary})
        if exp:
            fields["experience"] = exp

    if "education" in sections:
        edu = []
        for line in sections["education"].splitlines():
            line = line.strip()
            if not line:
                continue
            m = re.match(
                r"(.+?)\s+(?:—|-)\s+(.+?)(?:,\s*(.+?))?\s*\((\d{4})\)", line
            )
            if m:
                edu.append({
                    "institution": m.group(1).strip(),
                    "degree": m.group(2).strip(),
                    "field": (m.group(3) or "").strip() or None,
                    "end_year": int(m.group(4)),
                })
        if edu:
            fields["education"] = edu

    return [make_record("resume", fields)]
