from unifier.normalize.country import to_iso_country
from unifier.normalize.dates import to_year, to_year_month
from unifier.normalize.emails import normalize_email
from unifier.normalize.phones import to_e164
from unifier.normalize.skills import canonical_skill


def test_phone_e164():
    assert to_e164("(415) 555-0137") == "+14155550137"
    assert to_e164("415-555-0137") == "+14155550137"
    assert to_e164("415.555.0137") == "+14155550137"
    assert to_e164("not a phone") is None


def test_dates():
    assert to_year_month("Jun 2018") == "2018-06"
    assert to_year_month("2021-03") == "2021-03"
    assert to_year_month("02/2021") == "2021-02"
    assert to_year_month("Present") is None
    assert to_year_month("2018") == "2018"      # year only, month not invented
    assert to_year("Class of 2018") == 2018


def test_skills_canonical():
    assert canonical_skill("JS") == "JavaScript"
    assert canonical_skill("postgres") == "PostgreSQL"
    assert canonical_skill("k8s") == "Kubernetes"


def test_country_iso():
    assert to_iso_country("United States") == "US"
    assert to_iso_country("us") == "US"
    assert to_iso_country("India") == "IN"
    assert to_iso_country("Nowhereland") is None


def test_email_validation():
    assert normalize_email("  Maya.Patel@Example.com ") == "maya.patel@example.com"
    assert normalize_email("garbage") is None
