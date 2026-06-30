from pathlib import Path

from unifier.pipeline import run

ROOT = Path(__file__).resolve().parents[1]
INP = ROOT / "samples" / "inputs"
FILES = [str(INP / f) for f in (
    "recruiter_export.csv",
    "ats_blob.json",
    "github_maya.json",
    "linkedin_maya.json",
    "resume_maya.txt",
    "notes_recruiter.txt",
)]


def test_six_sources_merge_into_one_profile():
    _outputs, profiles = run(FILES)
    assert len(profiles) == 1
    p = profiles[0]

    assert p.full_name == "Maya Patel"
    assert "maya.patel@example.com" in p.emails          # deduped across CSV/ATS/resume
    assert "+14155550137" in p.phones                    # all phone formats -> one E.164
    assert len(p.phones) == 1
    assert p.location.country == "US"                    # "United States" -> ISO alpha-2

    skill_names = {s.name for s in p.skills}
    assert {"Python", "Go", "JavaScript", "Kubernetes", "PostgreSQL", "AWS"} <= skill_names

    assert 0.0 < p.overall_confidence <= 1.0
    assert any(pr.field == "emails" for pr in p.provenance)
    assert p.candidate_id.startswith("cand_")


def test_skill_agreement_raises_confidence():
    _outputs, profiles = run(FILES)
    by_name = {s.name: s for s in profiles[0].skills}
    # Python appears in nearly every source -> high confidence, many sources.
    assert by_name["Python"].confidence >= 0.9
    assert len(by_name["Python"].sources) >= 3


def test_deterministic_output():
    a, _ = run(FILES)
    b, _ = run(FILES)
    assert a == b
