import re
import pytest
from django.conf import settings
from django.test import Client
from django.urls import reverse
from apps.core.pages import PAGES

pytestmark = pytest.mark.django_db       # scheme list pages read the database
DEVANAGARI = re.compile("[\u0900-\u097F]")
REQUIRED_17 = ["home", "find_schemes", "schemes", "student_schemes", "business_loan_schemes", "farmer_schemes", "women_child_welfare", "employment_skills",
               "senior_citizen_schemes", "disability_social_welfare", "ai_assistant", "scheme_detail", "login", "dashboard", "admin_dashboard", "about", "contact"]
ALL_URLS = [reverse("home")] + [reverse(p.url_name) for p in PAGES if p.slug not in ("dashboard", "find-schemes")]   # dashboard and find-schemes need login (test_profile_flow, test_eligibility_views); scheme detail needs a real scheme (test_scheme_public)


def hindi_client():
    c = Client()
    c.cookies[settings.LANGUAGE_COOKIE_NAME] = "hi"
    return c


def test_all_17_required_pages_exist():
    for name in REQUIRED_17:
        assert reverse(name, args=["x"] if name == "scheme_detail" else None)


@pytest.mark.parametrize("url", ALL_URLS)
def test_page_renders_in_english(client, url):
    r = client.get(url)
    assert r.status_code == 200
    assert '<html lang="en">' in r.content.decode()


@pytest.mark.parametrize("url", ALL_URLS)
def test_page_renders_in_hindi(url):
    r = hindi_client().get(url)
    body = r.content.decode()
    assert r.status_code == 200 and '<html lang="hi">' in body and DEVANAGARI.search(body)


def test_english_is_default_and_has_no_hindi_headline(client):
    body = client.get("/").content.decode()
    assert "Discover Government Schemes You Are Eligible For" in body and "जानिए कौन-सी" not in body


def test_language_switch_persists_across_pages(client):
    r = client.post(reverse("set_language"), {"language": "hi", "next": "/about/"}, follow=True)
    assert "जन सहायक के बारे में" in r.content.decode()
    assert "सभी सरकारी योजनाएँ" in client.get("/schemes/").content.decode()       # a different page, still Hindi
    client.post(reverse("set_language"), {"language": "en", "next": "/"})
    assert "All Government Schemes" in client.get("/schemes/").content.decode()     # and back again


def test_language_cannot_be_changed_by_a_get_request(client):
    r = client.get(reverse("set_language"), {"language": "hi"})        # GET must never change state
    assert settings.LANGUAGE_COOKIE_NAME not in r.cookies


def test_language_switch_has_csrf_protection():
    assert Client(enforce_csrf_checks=True).post(reverse("set_language"), {"language": "hi"}).status_code == 403


def test_language_switch_blocks_open_redirect(client):
    r = client.post(reverse("set_language"), {"language": "hi", "next": "https://evil.example/phish"})
    assert r.status_code == 302 and "evil.example" not in r.url


def test_branded_404_in_both_languages(client):
    assert "Page not found" in client.get("/no-such-page/").content.decode()
    r = hindi_client().get("/no-such-page/")
    assert r.status_code == 404 and "पेज नहीं मिला" in r.content.decode()


def test_scheme_detail_rejects_unsafe_slugs(client):
    assert client.get("/schemes/<script>alert(1)</script>/").status_code == 404


def test_accessibility_basics(client):
    body = client.get("/").content.decode()
    assert body.count("<h1") == 1 and 'id="main"' in body and 'href="#main"' in body
    assert 'aria-label="Main navigation"' in body and 'role="img"' in body


def test_homepage_makes_no_false_coverage_claim(client):
    body = client.get("/").content.decode()
    assert "checked against official government sources" in body and "all schemes in India" not in body.lower()


def test_bootstrap_is_served_locally():
    from django.contrib.staticfiles import finders
    assert finders.find("vendor/bootstrap/bootstrap.min.css") and finders.find("vendor/bootstrap/bootstrap.bundle.min.js")
