import pytest

from unifier.canonical import CanonicalProfile, Links, Skill
from unifier.config import parse_config
from unifier.projection import ProjectionError, project, resolve_path


def make_profile():
    return CanonicalProfile(
        candidate_id="cand_test",
        full_name="Maya Patel",
        emails=["a@b.com", "c@d.com"],
        phones=["+14155550137"],
        links=Links(linkedin="https://linkedin.com/in/maya"),
        skills=[Skill(name="Python"), Skill(name="Go")],
        overall_confidence=0.9,
    )


def test_resolve_path_variants():
    rec = make_profile().model_dump()
    assert resolve_path(rec, "emails[0]") == "a@b.com"
    assert resolve_path(rec, "skills[].name") == ["Python", "Go"]
    assert resolve_path(rec, "links.linkedin") == "https://linkedin.com/in/maya"
    assert resolve_path(rec, "emails[9]") is None


def test_custom_minimal_projection():
    cfg = parse_config({
        "fields": [
            {"path": "full_name", "type": "string", "required": True},
            {"path": "primary_email", "from": "emails[0]", "type": "string", "required": True},
            {"path": "phone", "from": "phones[0]", "type": "string", "normalize": "E164"},
            {"path": "skills", "from": "skills[].name", "type": "string[]", "normalize": "canonical"},
        ],
        "include_confidence": True,
        "on_missing": "null",
    })
    out = project(make_profile(), cfg)
    assert out["full_name"] == "Maya Patel"
    assert out["primary_email"] == "a@b.com"
    assert out["phone"] == "+14155550137"
    assert out["skills"] == ["Python", "Go"]
    assert out["overall_confidence"] == 0.9
    assert "provenance" not in out


def test_required_missing_raises():
    cfg = parse_config({"fields": [
        {"path": "x", "from": "headline", "type": "string", "required": True}
    ]})
    with pytest.raises(ProjectionError):
        project(make_profile(), cfg)


def test_on_missing_omit_vs_null():
    omit = parse_config({"fields": [{"path": "headline", "type": "string"}],
                         "on_missing": "omit"})
    assert "headline" not in project(make_profile(), omit)

    null = parse_config({"fields": [{"path": "headline", "type": "string"}],
                         "on_missing": "null"})
    assert project(make_profile(), null)["headline"] is None


def test_default_projection_is_full_record():
    out = project(make_profile(), None)
    assert out["candidate_id"] == "cand_test"
    assert "provenance" in out and "overall_confidence" in out
