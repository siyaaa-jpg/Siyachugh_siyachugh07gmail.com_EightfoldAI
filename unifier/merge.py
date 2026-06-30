"""Merge + conflict resolution.

Groups raw records that belong to the same person, then resolves each
canonical field with an explicit policy, recording provenance and confidence.

Policy summary
--------------
* Scalars (full_name, headline, location, ...): pick the value from the
  highest-trust source; agreement across sources raises confidence.
* Lists (emails, phones, skills, experience, education): union + dedupe,
  with per-item confidence/sources where the schema asks for it.
* Confidence: base trust of the winning source(s), boosted when independent
  sources agree. Nothing is ever invented — absent => absent.
"""
from __future__ import annotations

import hashlib
import re
from typing import Dict, List

from .canonical import (CanonicalProfile, Education, Experience, Links,
                        Location, Provenance, Skill)
from .normalize import country as co
from .normalize import dates as dt
from .normalize import emails as em
from .normalize import phones as ph
from .normalize import skills as sk
from .normalize import text as tx
from .sources.base import SOURCE_META, RawRecord

# Core fields and their weight in the overall_confidence roll-up.
_CORE_WEIGHTS = {
    "full_name": 0.20, "emails": 0.20, "phones": 0.10,
    "location": 0.10, "skills": 0.20, "experience": 0.20,
}
_COMPANY_SUFFIX = re.compile(
    r"\b(corp|corporation|inc|incorporated|llc|ltd|limited|co|gmbh|plc)\b\.?",
    re.IGNORECASE,
)
def _company_key(name: str) -> str:
    """Normalize a company name for dedup ('Globex Corp' ~ 'Globex')."""
    s = _COMPANY_SUFFIX.sub("", (name or "").lower())
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


_TITLE_QUALIFIER = re.compile(
    r"\b(senior|sr\.?|junior|jr\.?|lead|staff|principal|chief|head|vp|intern"
    r"|backend|frontend|fullstack|full-stack|full stack|software|platform"
    r"|infrastructure|devops|site reliability|sre|data|ml|ai)\b",
    re.IGNORECASE,
)


def _title_key(title: str) -> str:
    """Normalize a job title for dedup ('Senior Backend Engineer' ~ 'Software Engineer')."""
    s = _TITLE_QUALIFIER.sub("", (title or "").lower())
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def _method(source: str) -> str:
    return SOURCE_META[source][2]


def _conf(base: float, agree_count: int) -> float:
    boost = min(0.05 * (agree_count - 1), 0.12) if agree_count >= 2 else 0.0
    return round(min(0.99, base + boost), 2)


# --------------------------------------------------------------------------- #
# Grouping: which raw records describe the same candidate?
# --------------------------------------------------------------------------- #
def _email_set(rec: RawRecord):
    out = set()
    for e in rec.fields.get("emails", []) or []:
        ne = em.normalize_email(e)
        if ne:
            out.add(ne)
    return out


def group_records(records: List[RawRecord]) -> List[List[RawRecord]]:
    """Union-find grouping by shared email, then by exact full name."""
    parent = list(range(len(records)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    def union(i, j):
        ri, rj = find(i), find(j)
        if ri != rj:
            parent[ri] = rj

    email_owner: Dict[str, int] = {}
    name_owner: Dict[str, int] = {}
    for idx, rec in enumerate(records):
        for e in _email_set(rec):
            if e in email_owner:
                union(idx, email_owner[e])
            else:
                email_owner[e] = idx
        nm = tx.clean_name(rec.fields.get("full_name"))
        if nm:
            key = nm.lower()
            if key in name_owner:
                union(idx, name_owner[key])
            else:
                name_owner[key] = idx

    groups: Dict[int, List[RawRecord]] = {}
    for idx in range(len(records)):
        groups.setdefault(find(idx), []).append(records[idx])
    return list(groups.values())


# --------------------------------------------------------------------------- #
# Building one canonical profile from one group
# --------------------------------------------------------------------------- #
def build_profile(group: List[RawRecord]) -> CanonicalProfile:
    prov: List[Provenance] = []
    conf: Dict[str, float] = {}

    def pick_scalar(field: str):
        """Highest-trust value; provenance + confidence as a side effect."""
        cands = [(r.confidence_hint, r.source, r.fields[field])
                 for r in group if r.fields.get(field) not in (None, "")]
        if not cands:
            return None
        cands.sort(key=lambda t: -t[0])
        winner = cands[0]
        agree = [c for c in cands
                 if str(c[2]).strip().lower() == str(winner[2]).strip().lower()]
        for src in sorted({c[1] for c in agree}):
            prov.append(Provenance(field=field, source=src, method=_method(src)))
        conf[field] = _conf(winner[0], len(agree))
        return winner[2]

    full_name = tx.clean_name(pick_scalar("full_name"))
    headline = pick_scalar("headline")

    years_experience = None
    ye_raw = pick_scalar("years_experience")
    if ye_raw is not None:
        try:
            years_experience = float(ye_raw)
            if years_experience == int(years_experience):
                years_experience = int(years_experience)
        except (TypeError, ValueError):
            years_experience = None

    # Location: take the richest location from the highest-trust source.
    location = Location()
    loc_cands = [(r.confidence_hint, r.source, r.fields["location"])
                 for r in group if r.fields.get("location")]
    if loc_cands:
        loc_cands.sort(key=lambda t: -t[0])
        base = loc_cands[0]
        d = base[2]
        location = Location(
            city=d.get("city") or None,
            region=d.get("region") or None,
            country=co.to_iso_country(d.get("country")),
        )
        prov.append(Provenance(field="location", source=base[1],
                               method=_method(base[1])))
        conf["location"] = _conf(base[0], 1)

    # Links: merge sub-fields, first non-null per slot wins (by trust order).
    links = Links()
    other = set()
    link_srcs = set()
    for r in sorted(group, key=lambda r: -r.confidence_hint):
        d = r.fields.get("links") or {}
        if not d:
            continue
        for slot in ("linkedin", "github", "portfolio"):
            if d.get(slot) and not getattr(links, slot):
                setattr(links, slot, d[slot])
                link_srcs.add(r.source)
        for o in d.get("other", []) or []:
            other.add(o)
    links.other = sorted(other)
    if link_srcs:
        for src in sorted(link_srcs):
            prov.append(Provenance(field="links", source=src, method=_method(src)))
        conf["links"] = _conf(max(r.confidence_hint for r in group
                                  if r.fields.get("links")), 1)

    # Emails: union + dedupe + sort.
    email_src: Dict[str, set] = {}
    for r in group:
        for e in r.fields.get("emails", []) or []:
            ne = em.normalize_email(e)
            if ne:
                email_src.setdefault(ne, set()).add(r.source)
    emails = sorted(email_src)
    if emails:
        for src in sorted({s for ss in email_src.values() for s in ss}):
            prov.append(Provenance(field="emails", source=src, method=_method(src)))
        best = max(SOURCE_META[s][1] for ss in email_src.values() for s in ss)
        conf["emails"] = _conf(best, max(len(ss) for ss in email_src.values()))

    # Phones -> E.164, region hint from resolved country.
    region = location.country or "US"
    phone_src: Dict[str, set] = {}
    for r in group:
        for p in r.fields.get("phones", []) or []:
            e164 = ph.to_e164(p, default_region=region)
            if e164:
                phone_src.setdefault(e164, set()).add(r.source)
    phones = sorted(phone_src)
    if phones:
        for src in sorted({s for ss in phone_src.values() for s in ss}):
            prov.append(Provenance(field="phones", source=src, method=_method(src)))
        best = max(SOURCE_META[s][1] for ss in phone_src.values() for s in ss)
        conf["phones"] = _conf(best, max(len(ss) for ss in phone_src.values()))

    # Skills: canonical union, per-skill confidence + sources.
    skill_src: Dict[str, set] = {}
    for r in group:
        for s_raw in r.fields.get("skills", []) or []:
            cn = sk.canonical_skill(s_raw)
            if cn:
                skill_src.setdefault(cn, set()).add(r.source)
    skills = []
    for name in sorted(skill_src):
        srcs = sorted(skill_src[name])
        base = max(SOURCE_META[s][1] for s in srcs)
        skills.append(Skill(name=name, confidence=_conf(base, len(srcs)),
                            sources=srcs))
    if skills:
        for src in sorted({s for ss in skill_src.values() for s in ss}):
            prov.append(Provenance(field="skills", source=src, method=_method(src)))
        conf["skills"] = round(sum(s.confidence for s in skills) / len(skills), 2)

    # Experience: union, normalize dates, dedupe by (company, title).
    exp_map: Dict[tuple, Experience] = {}
    exp_srcs = set()
    for r in sorted(group, key=lambda r: -r.confidence_hint):
        for e in r.fields.get("experience", []) or []:
            company = (e.get("company") or "").strip()
            title = (e.get("title") or "").strip()
            if not company and not title:
                continue
            key = (_company_key(company), _title_key(title))
            cand = Experience(
                company=company or None, title=title or None,
                start=dt.to_year_month(e.get("start")),
                end=dt.to_year_month(e.get("end")),
                summary=(e.get("summary") or None),
            )
            cur = exp_map.get(key)
            if cur is None:
                exp_map[key] = cand
                exp_srcs.add(r.source)
            else:  # enrich missing fields from lower-trust duplicates
                cur.start = cur.start or cand.start
                cur.end = cur.end or cand.end
                cur.summary = cur.summary or cand.summary
    experience = list(exp_map.values())
    experience.sort(key=lambda e: (e.start or ""), reverse=True)
    if experience:
        for src in sorted(exp_srcs):
            prov.append(Provenance(field="experience", source=src,
                                   method=_method(src)))
        conf["experience"] = _conf(max(SOURCE_META[s][1] for s in exp_srcs), 1)

    # Education: union, dedupe by (institution, degree).
    edu_map: Dict[tuple, Education] = {}
    edu_srcs = set()
    for r in sorted(group, key=lambda r: -r.confidence_hint):
        for e in r.fields.get("education", []) or []:
            inst = (e.get("institution") or "").strip()
            deg = (e.get("degree") or "").strip()
            if not inst and not deg:
                continue
            key = (inst.lower(), deg.lower())
            cand = Education(
                institution=inst or None, degree=deg or None,
                field=(e.get("field") or None), end_year=dt.to_year(e.get("end_year")),
            )
            cur = edu_map.get(key)
            if cur is None:
                edu_map[key] = cand
                edu_srcs.add(r.source)
            else:
                cur.field = cur.field or cand.field
                cur.end_year = cur.end_year or cand.end_year
    education = list(edu_map.values())
    education.sort(key=lambda e: (e.end_year or 0), reverse=True)
    if education:
        for src in sorted(edu_srcs):
            prov.append(Provenance(field="education", source=src,
                                   method=_method(src)))
        conf["education"] = _conf(max(SOURCE_META[s][1] for s in edu_srcs), 1)

    # Deterministic candidate id from the strongest stable key.
    key = emails[0] if emails else (full_name or "unknown")
    candidate_id = "cand_" + hashlib.sha1(key.lower().encode("utf-8")).hexdigest()[:10]

    # Overall confidence = weighted mean over the core fields we actually have.
    num = sum(_CORE_WEIGHTS[f] * conf[f] for f in _CORE_WEIGHTS if f in conf)
    den = sum(_CORE_WEIGHTS[f] for f in _CORE_WEIGHTS if f in conf)
    overall = round(num / den, 2) if den else 0.0

    # Dedupe + stable-sort provenance.
    seen = set()
    uprov = []
    for p in prov:
        t = (p.field, p.source, p.method)
        if t not in seen:
            seen.add(t)
            uprov.append(p)
    uprov.sort(key=lambda p: (p.field, p.source))

    return CanonicalProfile(
        candidate_id=candidate_id,
        full_name=full_name,
        emails=emails,
        phones=phones,
        location=location,
        links=links,
        headline=headline,
        years_experience=years_experience,
        skills=skills,
        experience=experience,
        education=education,
        provenance=uprov,
        overall_confidence=overall,
    )
