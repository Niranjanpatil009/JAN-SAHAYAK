"""What citizens can and cannot see - the heart of 'only verified and published schemes are confirmed'."""
import pytest
from django.test import Client
from apps.schemes.models import SchemeStatus as S
from .factories import make_scheme

pytestmark = pytest.mark.django_db


def body(client, url): return client.get(url).content.decode()


def make_all_statuses():
    return {st: make_scheme(slug=f"s-{st.value.replace('_', '-')}", status=st, name_en=f"Name {st.value}") for st in S}


def test_only_the_right_statuses_are_visible_to_citizens(client):
    make_all_statuses()
    page = body(client, "/schemes/")
    for visible in ("published", "closed", "verification_pending"): assert f"Name {visible}" in page
    for hidden in ("draft", "verified", "archived"): assert f"Name {hidden}" not in page          # 'verified' is not yet published


@pytest.mark.parametrize("status,code", [(S.PUBLISHED, 200), (S.CLOSED, 200), (S.VERIFICATION_PENDING, 200), (S.DRAFT, 404), (S.VERIFIED, 404), (S.ARCHIVED, 404)])
def test_detail_page_visibility(client, status, code):
    s = make_scheme(slug="x", status=status)
    assert client.get(f"/schemes/{s.slug}/").status_code == code


def test_confirmed_and_pending_are_clearly_labelled(client):
    make_scheme(slug="ok", status=S.PUBLISHED, last_verified_on="2026-12-02"); make_scheme(slug="maybe", status=S.VERIFICATION_PENDING)
    page = body(client, "/schemes/")
    assert page.index("Confirmed schemes") < page.index("Under verification - not yet confirmed")             # confirmed first
    assert "Verified and published" in page and "Verification Pending" in page and "NOT been fully confirmed" in page
    ok, maybe = body(client, "/schemes/ok/"), body(client, "/schemes/maybe/")
    assert "Checked against official sources on 2 December 2026" in ok and "NOT been fully confirmed" not in ok
    assert "NOT been fully confirmed" in maybe and "Do not rely on it" in maybe and "Checked against official sources" not in maybe


def test_closed_scheme_is_labelled_closed(client):
    make_scheme(slug="old", status=S.CLOSED)
    assert "This scheme is closed." in body(client, "/schemes/old/")


def test_unverified_rules_are_flagged_on_the_detail_page(client):
    from apps.schemes.models import SchemeEligibilityRule
    s = make_scheme(slug="p", status=S.VERIFICATION_PENDING)
    SchemeEligibilityRule.objects.create(scheme=s, field="gender", operator="eq", value="female", description_en="Women only", is_verified=False)
    page = body(client, "/schemes/p/")
    assert "Women only" in page and "Unconfirmed" in page and "Verified" in page


def test_detail_page_shows_sources_and_official_links_safely(client):
    make_scheme(slug="ok", status=S.PUBLISHED, last_verified_on="2026-12-02", guidelines_url="https://example.gov.in/guide.pdf")
    page = body(client, "/schemes/ok/")
    assert 'href="https://example.gov.in/apply"' in page and 'rel="noopener noreferrer"' in page and "Official guidelines" in page and "Sources we checked" in page and "Official page" in page


def test_search_and_filters(client):
    make_scheme(slug="farm", status=S.PUBLISHED, name_en="Farm Support", category="agriculture")
    make_scheme(slug="loan", status=S.PUBLISHED, name_en="Small Loan", category="loans-subsidies", level="state", state="Maharashtra")
    assert "Farm Support" in body(client, "/schemes/?q=farm") and "Small Loan" not in body(client, "/schemes/?q=farm")
    assert "Small Loan" in body(client, "/schemes/?state=Maharashtra") and "Farm Support" not in body(client, "/schemes/?state=Maharashtra")
    assert "Farm Support" in body(client, "/schemes/?level=central") and "Small Loan" not in body(client, "/schemes/?level=central")
    assert "Farm Support" in body(client, "/schemes/?category=agriculture") and "Small Loan" not in body(client, "/schemes/?category=agriculture")
    assert "No schemes match" in body(client, "/schemes/?q=zzzzzz")
    assert client.get("/schemes/?state=Atlantis&level=bogus&category=%27%3B--").status_code == 200       # junk filters are ignored, not errors


def test_category_pages_show_only_their_categories(client):
    make_scheme(slug="farm", status=S.PUBLISHED, name_en="Farm Support", category="agriculture")
    make_scheme(slug="loan", status=S.PUBLISHED, name_en="Small Loan", category="loans-subsidies")
    make_scheme(slug="edu", status=S.PUBLISHED, name_en="Study Grant", category="education-scholarships")
    assert "Farm Support" in body(client, "/farmer-schemes/") and "Study Grant" not in body(client, "/farmer-schemes/")
    assert "Study Grant" in body(client, "/student-schemes/") and "Small Loan" not in body(client, "/student-schemes/")
    assert "Small Loan" in body(client, "/business-loan-schemes/")


def test_user_text_in_scheme_fields_is_escaped(client):
    make_scheme(slug="x", status=S.PUBLISHED, name_en="<script>alert(1)</script>", description_en="<img src=x onerror=alert(2)>")
    page = body(client, "/schemes/x/")
    assert "<script>alert(1)</script>" not in page and "<img src=x" not in page and "&lt;script&gt;" in page


def test_pages_in_hindi_use_hindi_content_and_fallback_notice(client):
    make_scheme(slug="h", status=S.PUBLISHED, name_hi="हिन्दी योजना", summary_hi="सारांश", last_verified_on="2026-12-02")
    client.cookies["django_language"] = "hi"
    page = body(client, "/schemes/h/")
    assert "हिन्दी योजना" in page and "सारांश" in page and "पूरा हिन्दी अनुवाद अभी उपलब्ध नहीं" in page and "सत्यापित और प्रकाशित" in page
    assert "पुष्ट योजनाएँ" in body(client, "/schemes/")


def test_home_category_cards_link_to_filtered_lists(client):
    page = body(client, "/")
    assert 'href="/schemes/?category=healthcare"' in page and 'href="/farmer-schemes/"' in page


def test_scheme_pages_and_api_work_for_anonymous_visitors_without_login(client):
    s = make_scheme(slug="ok", status=S.PUBLISHED)
    assert client.get("/schemes/").status_code == 200 and client.get(f"/schemes/{s.slug}/").status_code == 200 and client.get("/api/schemes/").status_code == 200
