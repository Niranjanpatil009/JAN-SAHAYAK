"""The citizen-facing flow: CHECK MY ELIGIBILITY -> results -> explanation -> update profile -> recalculate. Fake (test) schemes unless noted."""
from datetime import date
import pytest
from django.test import Client
from django.urls import reverse
from apps.eligibility.models import EligibilityResult
from .factories import add_rule, make_citizen, published
from .helpers import complete_profile, post_step

pytestmark = pytest.mark.django_db
ADULT = date(2000, 1, 1)


def logged_in(profile):
    c = Client(); c.force_login(profile.user); return c


@pytest.fixture
def scenario():
    """TEST DATA: one scheme the citizen passes, one they fail, one with a missing answer, one with a manual check."""
    ok = published(slug="t-ok", name_en="Test Scheme OK"); add_rule(ok, "age", "gte", 18, description="You must be an adult")
    bad = published(slug="t-bad", name_en="Test Scheme BAD"); add_rule(bad, "annual_family_income", "lte", 100000, description="Family income up to 1 lakh", description_hi="पारिवारिक आय 1 लाख तक")
    miss = published(slug="t-miss", name_en="Test Scheme MISSING"); add_rule(miss, "gender", "eq", "female", description="Applicant must be a woman"); add_rule(miss, "age", "gte", 18, description="Adult")
    man = published(slug="t-man", name_en="Test Scheme MANUAL"); add_rule(man, "age", "gte", 18, description="Adult"); add_rule(man, "other", "manual", description="Not in an excluded group")
    man.documents.create(doc_code="aadhaar", name_en="Aadhaar"); man.documents.create(doc_code="bank", name_en="Bank account"); man.documents.create(doc_code="", name_en="Undertaking", name_hi="वचनपत्र")
    return logged_in(make_citizen(date_of_birth=ADULT, annual_family_income=500000, documents=["aadhaar"]))


# ---------------------------------------------------------------- access
@pytest.mark.parametrize("url", ["/find-schemes/", "/find-schemes/some-scheme/"])
def test_login_is_required(client, url):
    r = client.get(url)
    assert r.status_code == 302 and r.url.startswith("/login/?next=")


def test_recalculate_requires_login_post_and_csrf(client, scenario):
    assert client.post("/find-schemes/recalculate/").status_code == 302 and "/login/" in client.post("/find-schemes/recalculate/").url
    assert scenario.get("/find-schemes/recalculate/").status_code == 405
    c = Client(enforce_csrf_checks=True); c.force_login(EligibilityResult.objects.first().profile.user)
    assert c.post("/find-schemes/recalculate/").status_code == 403


def test_home_button_leads_anonymous_visitors_to_login_then_back(client):
    assert 'href="/find-schemes/"' in client.get("/").content.decode()
    r = client.get("/find-schemes/", follow=True)
    assert r.redirect_chain[-1][0] == "/login/?next=/find-schemes/" and "Login" in r.content.decode()


# ---------------------------------------------------------------- results page
def test_results_page_shows_three_groups_with_counts(scenario):
    r = scenario.get("/find-schemes/")
    page = r.content.decode()
    assert r.status_code == 200 and r.context["counts"] == {"green": 1, "yellow": 2, "red": 1} and r.context["total"] == 4
    assert {x.scheme.slug for x in r.context["groups"]["green"]} == {"t-ok"} and {x.scheme.slug for x in r.context["groups"]["red"]} == {"t-bad"}
    assert {x.scheme.slug for x in r.context["groups"]["yellow"]} == {"t-miss", "t-man"}
    for text in ("Your eligibility check", "Eligible", "Possibly eligible", "Not eligible", "Test Scheme OK", "Recalculate eligibility", "Update my profile", "Last calculated"):
        assert text in page
    assert 'href="/find-schemes/t-bad/"' in page and "not an official government decision" in page


def test_results_page_explains_each_card_in_a_line(scenario):
    r = scenario.get("/find-schemes/")
    page = r.content.decode()
    assert "Family income up to 1 lakh" in page and "1 answer(s) needed from you." in page


def test_incomplete_profile_banner(scenario):
    assert "Your profile is not complete" in scenario.get("/find-schemes/").content.decode()


def test_page_with_no_published_schemes(client):
    c = logged_in(make_citizen())
    assert "There are no published schemes to check yet." in c.get("/find-schemes/").content.decode()


def test_recalculate_button_updates_time_and_shows_message(scenario):
    before = EligibilityResult.objects.get(scheme__slug="t-ok").evaluated_at
    r = scenario.post("/find-schemes/recalculate/", follow=True)
    assert r.redirect_chain[-1][0] == "/find-schemes/" and "Your eligibility has been recalculated." in r.content.decode()
    assert EligibilityResult.objects.get(scheme__slug="t-ok").evaluated_at > before


# ---------------------------------------------------------------- explanation page
def test_green_detail_page(scenario):
    r = scenario.get("/find-schemes/t-ok/")
    page = r.content.decode()
    assert r.status_code == 200 and "Conditions you meet" in page and "You must be an adult" in page and "17 years" not in page
    assert "Your answer" in page and "26 years" in page and "preliminary self-check" in page
    assert "Conditions you do not meet" not in page and "Information we still need" not in page


def test_red_detail_page_shows_failed_conditions_with_the_citizens_answer(scenario):
    page = scenario.get("/find-schemes/t-bad/").content.decode()
    assert "Conditions you do not meet" in page and "Family income up to 1 lakh" in page and "₹5,00,000" in page            # family income, in Indian format
    assert "probably not eligible" in page and "Information we still need" not in page


def test_yellow_detail_page_shows_missing_information_with_a_link_to_the_right_profile_step(scenario):
    page = scenario.get("/find-schemes/t-miss/").content.decode()
    assert "Information we still need" in page and "Applicant must be a woman" in page and "We do not have your answer yet." in page
    assert 'href="/profile/step/1/"' in page and "Update: Gender" in page and "Recalculate eligibility" in page


def test_manual_conditions_and_documents_on_the_detail_page(scenario):
    page = scenario.get("/find-schemes/t-man/").content.decode()
    assert "Conditions you must confirm yourself" in page and "Not in an excluded group" in page and "Software cannot check this" in page
    assert "Documents required" in page and "Having a document does not mean you are eligible" in page
    assert page.index("Aadhaar") < page.index("Bank account") and "In your profile" in page and "Not ticked in your profile" in page and "Check yourself" in page
    assert "You meet every condition we can check automatically" in page


def test_detail_page_links_to_official_sources_safely(scenario):
    page = scenario.get("/find-schemes/t-ok/").content.decode()
    assert 'href="https://example.gov.in/apply"' in page and 'rel="noopener noreferrer"' in page and 'href="/schemes/t-ok/"' in page


@pytest.mark.parametrize("status", ["draft", "verification_pending", "verified", "closed", "archived"])
def test_unpublished_schemes_have_no_eligibility_page(scenario, status):
    from .factories import make_scheme
    s = make_scheme(slug="zz-unpublished", status=status, rules=False, name_en="Zzq Unpublished Scheme"); add_rule(s, "age", "gte", 18)
    assert scenario.get("/find-schemes/zz-unpublished/").status_code == 404
    assert "Zzq Unpublished Scheme" not in scenario.get("/find-schemes/").content.decode()


def test_unknown_scheme_is_404(scenario):
    assert scenario.get("/find-schemes/nope/").status_code == 404


# ---------------------------------------------------------------- Hindi
def test_results_and_detail_pages_in_hindi(scenario):
    scenario.cookies["django_language"] = "hi"
    results = scenario.get("/find-schemes/").content.decode()
    assert "आपकी पात्रता जाँच" in results and "पात्र" in results and "संभवतः पात्र" in results and "पात्र नहीं" in results and "पात्रता की फिर से गणना करें" in results
    detail = scenario.get("/find-schemes/t-bad/").content.decode()
    assert "पारिवारिक आय 1 लाख तक" in detail and "वे शर्तें जो आप पूरी नहीं करते" in detail and "आपका उत्तर" in detail and "यह परिणाम क्यों?" in detail
    miss = scenario.get("/find-schemes/t-miss/").content.decode()
    assert "Applicant must be a woman" in miss and "जो जानकारी हमें अभी चाहिए" in miss              # no Hindi text for that rule -> English fallback
    assert "वचनपत्र" in scenario.get("/find-schemes/t-man/").content.decode()                          # Hindi document name


# ---------------------------------------------------------------- the whole journey, and privacy
def test_changing_the_profile_changes_the_results_immediately(client):
    from apps.schemes.models import SchemeStatus
    s = published(slug="mh", level="state", state="Maharashtra"); add_rule(s, "age", "gte", 18)
    p = make_citizen(); c = logged_in(p)
    complete_profile(c)                                                              # a Maharashtra resident (Asha), through the real profile form
    assert [x.scheme.slug for x in c.get("/find-schemes/").context["groups"]["green"]] == ["mh"]
    post_step(c, 2, state="Gujarat", district="Surat", maharashtra_domicile="no")      # she moves; she edits her profile
    after = c.get("/find-schemes/")
    assert [x.scheme.slug for x in after.context["groups"]["red"]] == ["mh"] and not after.context["groups"]["green"]
    assert "Government of Maharashtra" in c.get("/find-schemes/mh/").content.decode()


def test_full_journey_register_profile_check(client):
    s = published(slug="adult", name_en="Adult Scheme"); add_rule(s, "age", "gte", 18, description="Adult")
    client.post("/register/", {"full_name": "Asha Patil", "email": "asha2@example.com", "password1": "Tr1cky-Horse-42", "password2": "Tr1cky-Horse-42", "consent": "on"})
    complete_profile(client)
    r = client.get("/find-schemes/")
    assert r.status_code == 200 and r.context["counts"]["green"] == 1 and "Adult Scheme" in r.content.decode()
    assert "Your profile is not complete" not in r.content.decode()
    assert "1 verified and published schemes" in client.get("/dashboard/").content.decode()


def test_citizens_only_ever_see_their_own_results(db):
    s = published(slug="s", name_en="Shared Scheme"); add_rule(s, "annual_family_income", "lte", 100000)
    a, b = make_citizen("a@example.com", annual_family_income=50000), make_citizen("b@example.com", annual_family_income=900000)
    ca, cb = logged_in(a), logged_in(b)
    assert ca.get("/find-schemes/").context["counts"]["green"] == 1 and cb.get("/find-schemes/").context["counts"]["red"] == 1
    assert "Conditions you meet" in ca.get("/find-schemes/s/").content.decode() and "Conditions you do not meet" in cb.get("/find-schemes/s/").content.decode()
    cb.post("/find-schemes/recalculate/")
    assert EligibilityResult.objects.get(profile=a).status == "green"


def test_dashboard_shows_counts_and_link(scenario):
    page = scenario.get("/dashboard/").content.decode()
    assert "Your eligibility results" in page and "Checked against 4 verified and published schemes." in page and 'href="/find-schemes/"' in page and "CHECK MY ELIGIBILITY" in page


def test_dashboard_in_hindi(scenario):
    scenario.cookies["django_language"] = "hi"
    assert "4 सत्यापित और प्रकाशित योजनाओं के विरुद्ध जाँचा गया।" in scenario.get("/dashboard/").content.decode()


def test_eligibility_admin_is_read_only(scenario, db):
    from django.contrib.auth import get_user_model
    root = get_user_model().objects.create_superuser("root@example.com", "S3cure-pass!", full_name="Root")
    c = logged_in(type("P", (), {"user": root}))
    assert c.get("/admin/eligibility/eligibilityresult/").status_code == 200 and c.get("/admin/eligibility/eligibilityresult/add/").status_code == 403


def test_questions_the_profile_does_not_show_are_explained_instead_of_linked():
    """A student is never asked about farm land, so 'Update: Agricultural land' would be a dead end. The page says why instead."""
    from django.core.management import call_command
    call_command("seed_schemes", "--publish")
    student = logged_in(make_citizen(occupation="student", date_of_birth=ADULT))
    page = student.get("/find-schemes/pm-kisan/").content.decode()
    assert "We do not have your answer yet." in page and "land details are asked only of farmers" in page and "Update: Agricultural land" not in page
    farmer = logged_in(make_citizen(occupation="farmer", date_of_birth=ADULT))                  # a farmer who has not answered the land question IS shown a link
    page = farmer.get("/find-schemes/pm-kisan/").content.decode()
    assert "Update: Agricultural land" in page and 'href="/profile/step/5/"' in page and "land details are asked only of farmers" not in page
