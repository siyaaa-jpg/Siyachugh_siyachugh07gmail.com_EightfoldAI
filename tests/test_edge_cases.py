"""Edge cases: robustness to garbage/missing sources."""
from unifier.pipeline import run


def test_garbage_source_does_not_crash(tmp_path):
    bad = tmp_path / "ats_blob.json"   # name -> ats_json loader, content is invalid
    bad.write_text("{ this is not valid json ", encoding="utf-8")
    outputs, profiles = run([str(bad)])
    assert profiles == [] and outputs == []


def test_garbage_plus_good_still_builds_profile(tmp_path):
    bad = tmp_path / "ats_blob.json"
    bad.write_text("{ broken", encoding="utf-8")
    good = tmp_path / "recruiter_export.csv"
    good.write_text(
        "name,email,phone,current_company,title\n"
        "Maya Patel,maya@example.com,4155550137,Globex,Engineer\n",
        encoding="utf-8",
    )
    _outputs, profiles = run([str(bad), str(good)])
    assert len(profiles) == 1
    assert profiles[0].full_name == "Maya Patel"
    assert "+14155550137" in profiles[0].phones


def test_missing_file_is_skipped(tmp_path):
    _outputs, profiles = run([str(tmp_path / "does_not_exist.csv")])
    assert profiles == []
