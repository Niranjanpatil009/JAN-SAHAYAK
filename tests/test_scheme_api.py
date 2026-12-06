import pytest
from apps.schemes.models import SchemeEligibilityRule, SchemeStatus as S
from .factories import make_scheme

pytestmark = pytest.mark.django_db


def results(client, url="/api/schemes/"):
    r = client.get(url)
    assert r.status_code == 200, r.content
    return r.json()["results"]


def rule(s, field, op, value, verified=True, mandatory=True):
    return SchemeEligibilityRule.objects.create(scheme=s, field=field, operator=op, value=value, description_en="d", is_verified=verified, is_mandatory=mandatory)


def test_api_returns_only_published_by_default_and_unpublished_are_hidden(client):
    for st in S: make_scheme(slug=f"s-{st.value.replace('_', '-')}", status=st)
    assert {s["slug"] for s in results(client)} == {"s-published"}
    assert {s["slug"] for s in results(client, "/api/schemes/?include_closed=true")} == {"s-published", "s-closed"}
    got = {s["slug"]: s for s in results(client, "/api/schemes/?include_unverified=true&include_closed=1")}
    assert set(got) == {"s-published", "s-closed", "s-verification-pending"} and "draft" not in str(set(got))
    assert got["s-verification-pending"]["is_verified"] is False and "Verification Pending" in got["s-verification-pending"]["notice"]
    assert got["s-published"]["is_verified"] is True and got["s-published"]["notice"] == ""


def test_api_detail_visibility(client):
    make_scheme(slug="pub", status=S.PUBLISHED); make_scheme(slug="draft", status=S.DRAFT); make_scheme(slug="pend", status=S.VERIFICATION_PENDING)
    assert client.get("/api/schemes/pub/").status_code == 200
    assert client.get("/api/schemes/draft/").status_code == 404 and client.get("/api/schemes/nope/").status_code == 404
    assert client.get("/api/schemes/pend/").status_code == 404 and client.get("/api/schemes/pend/?include_unverified=true").status_code == 200


def test_api_response_shape(client):
    s = make_scheme(slug="pub", status=S.PUBLISHED, last_verified_on="2026-12-02")
    s.documents.create(doc_code="bank", name_en="Bank account")
    d = client.get("/api/schemes/pub/").json()
    assert {"slug", "name", "name_en", "name_hi", "summary", "level", "state", "category", "department", "status", "is_verified", "application_status", "apply_url",
            "web_url", "description", "beneficiaries", "eligibility_summary", "benefits", "rules", "documents", "sources", "updates", "guidelines_url"} <= set(d)
    assert d["category"]["slug"] == "agriculture" and d["rules"][0]["field"] == "age" and d["documents"][0]["doc_code"] == "bank" and d["sources"][0]["url"].startswith("https://")
    assert d["web_url"].endswith("/schemes/pub/")


def test_api_filters_state_level_category_search(client):
    make_scheme(slug="c1", status=S.PUBLISHED, name_en="Alpha Farm", category="agriculture")
    make_scheme(slug="m1", status=S.PUBLISHED, name_en="Beta Loan", category="loans-subsidies", level="state", state="Maharashtra")
    assert [s["slug"] for s in results(client, "/api/schemes/?state=Maharashtra")] == ["m1"]
    assert [s["slug"] for s in results(client, "/api/schemes/?level=central")] == ["c1"]
    assert [s["slug"] for s in results(client, "/api/schemes/?category=loans-subsidies")] == ["m1"]
    assert [s["slug"] for s in results(client, "/api/schemes/?q=alpha")] == ["c1"]


@pytest.mark.parametrize("qs", ["state=Atlantis", "level=galaxy", "category=nope", "age=abc", "age=-1", "age=200", "income=lots", "occupation=astronaut", "gender=x"])
def test_api_rejects_bad_filter_values_with_400(client, qs):
    r = client.get(f"/api/schemes/?{qs}")
    assert r.status_code == 400 and r.json()


def test_api_narrowing_filters_use_only_verified_mandatory_rules(client):
    adult = make_scheme(slug="adult", status=S.PUBLISHED, rules=False); rule(adult, "age", "gte", 18)
    young = make_scheme(slug="young", status=S.PUBLISHED, rules=False); rule(young, "age", "between", [5, 17])         # exercises the 'between' bug fixed earlier
    soft = make_scheme(slug="soft", status=S.PUBLISHED, rules=False); rule(soft, "age", "gte", 99, verified=False)     # unverified: ignored
    opt = make_scheme(slug="opt", status=S.PUBLISHED, rules=False); rule(opt, "age", "gte", 99, mandatory=False)       # optional: ignored
    none = make_scheme(slug="none", status=S.PUBLISHED, rules=False)                                                   # no rule on age: stays
    got = lambda q: {s["slug"] for s in results(client, f"/api/schemes/?{q}")}
    assert got("age=30") == {"adult", "soft", "opt", "none"} and got("age=10") == {"young", "soft", "opt", "none"} and got("age=17") == {"young", "soft", "opt", "none"} and got("age=18") == {"adult", "soft", "opt", "none"}
    inc = make_scheme(slug="inc", status=S.PUBLISHED, rules=False); rule(inc, "annual_family_income", "lte", 450000)
    assert "inc" not in got("income=500000") and "inc" in got("income=450000")
    occ = make_scheme(slug="occ", status=S.PUBLISHED, rules=False); rule(occ, "occupation", "in", ["farmer"])
    assert "occ" in got("occupation=farmer") and "occ" not in got("occupation=student")
    edu = make_scheme(slug="edu", status=S.PUBLISHED, rules=False); rule(edu, "education_level", "in", ["graduate", "postgraduate"])
    assert "edu" in got("education=graduate") and "edu" not in got("education=ssc")
    assert "inc" not in got("age=30&income=900000") and "occ" in got("age=30&occupation=farmer")


def test_api_is_read_only(client):
    s = make_scheme(slug="pub", status=S.PUBLISHED)
    for method in ("post", "put", "patch", "delete"):
        assert getattr(client, method)("/api/schemes/").status_code == 405
        assert getattr(client, method)(f"/api/schemes/{s.slug}/").status_code == 405


def test_api_language_switch_and_fallback(client):
    make_scheme(slug="h", status=S.PUBLISHED, name_hi="हिन्दी नाम", summary_hi="")
    en, hi = results(client)[0], results(client, "/api/schemes/?lang=hi")[0]
    assert en["name"] == "Scheme h" and hi["name"] == "हिन्दी नाम" and hi["summary"] == "One line." and hi["name_en"] == "Scheme h" and hi["name_hi"] == "हिन्दी नाम"
    assert results(client, "/api/categories/".replace("categories/", "schemes/?lang=en"))[0]["name"] == "Scheme h"


def test_categories_endpoint_counts_published_schemes_only(client):
    make_scheme(slug="a", status=S.PUBLISHED, category="agriculture"); make_scheme(slug="b", status=S.DRAFT, category="agriculture")
    cats = {c["slug"]: c for c in client.get("/api/categories/").json()}
    assert len(cats) == 11 and cats["agriculture"]["published_schemes"] == 1 and cats["healthcare"]["published_schemes"] == 0
    assert client.get("/api/categories/?lang=hi").json()[0]["name"]


def test_api_pagination(client):
    for i in range(25): make_scheme(slug=f"s{i:02d}", status=S.PUBLISHED, rules=False, source=False)
    page1 = client.get("/api/schemes/").json()
    assert page1["count"] == 25 and len(page1["results"]) == 20 and page1["next"]
    assert len(client.get("/api/schemes/?page=2").json()["results"]) == 5


def test_api_throttling_is_configured(settings):
    from rest_framework.settings import api_settings
    assert api_settings.DEFAULT_THROTTLE_RATES["anon"] and "AnonRateThrottle" in str(api_settings.DEFAULT_THROTTLE_CLASSES)


def test_api_never_leaks_internal_fields(client):
    make_scheme(slug="pub", status=S.PUBLISHED, verification_notes="INTERNAL ONLY")
    raw = client.get("/api/schemes/pub/").content.decode()
    assert "INTERNAL ONLY" not in raw and "verified_by" not in raw and "created_by" not in raw and "email" not in raw


def test_api_language_option_does_not_leak_into_later_code(client):
    from django.utils import translation
    make_scheme(slug="h", status=S.PUBLISHED, name_hi="हिन्दी नाम")
    with translation.override("en"):
        client.get("/api/schemes/?lang=hi")
        assert translation.get_language() == "en"           # the Hindi request did not change the surrounding language
