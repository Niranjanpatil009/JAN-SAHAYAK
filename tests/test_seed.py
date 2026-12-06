"""Guards on the initial dataset: no invented data, only official sources, honest statuses."""
import pytest
from django.core.management import call_command
from apps.schemes import seed_data
from apps.schemes.models import GovernmentScheme, OfficialSchemeSource, SchemeEligibilityRule, SchemeStatus as S, SchemeVerificationHistory
from apps.schemes.validators import is_official_url

pytestmark = pytest.mark.django_db
VERIFIED = [d["slug"] for d in seed_data.SCHEMES if d["target"] == "verified"]
PENDING = [d["slug"] for d in seed_data.SCHEMES if d["target"] == "pending"]


def test_dataset_covers_the_requested_schemes():
    names = " ".join(d["name_en"] for d in seed_data.SCHEMES).lower()
    for needle in ("kisan samman", "fasal bima", "scholarship", "mudra", "vishwakarma", "mahadbt", "ladki bahin", "annasaheb patil", "amrut"):
        assert needle in names, needle
    assert len(VERIFIED) == 5 and len(PENDING) == 4


def test_every_url_in_the_dataset_is_official():
    urls = [d[k] for d in seed_data.SCHEMES for k in ("apply_url", "guidelines_url") if d[k]] + [s[1] for d in seed_data.SCHEMES for s in d["sources"]] + [v["website"] for v in seed_data.DEPARTMENTS.values() if v["website"]]
    assert len(urls) > 30 and [u for u in urls if not is_official_url(u)] == []


def test_every_scheme_has_sources_and_notes_stating_what_was_not_confirmed():
    for d in seed_data.SCHEMES:
        assert d["sources"] and d["verification_notes"], d["slug"]
        for title, url, kind, note in d["sources"]: assert note.strip(), f"{d['slug']}: source '{title}' has no note"


def test_verified_schemes_have_all_rules_verified_and_cited():
    for d in seed_data.SCHEMES:
        if d["target"] == "verified":
            assert d["rules"] and all(r[4] is True and r[5] is not None for r in d["rules"]), d["slug"]


def test_pending_schemes_never_contain_verified_rules():
    for d in seed_data.SCHEMES:
        if d["target"] == "pending": assert all(r[4] is False for r in d["rules"]), d["slug"]


def test_seed_command_creates_expected_statuses_and_audit_trail():
    call_command("seed_schemes")
    assert set(GovernmentScheme.objects.filter(slug__in=VERIFIED).values_list("status", flat=True)) == {S.VERIFIED}
    assert set(GovernmentScheme.objects.filter(slug__in=PENDING).values_list("status", flat=True)) == {S.VERIFICATION_PENDING}
    kisan = GovernmentScheme.objects.get(slug="pm-kisan")
    assert kisan.last_verified_on and [h.to_status for h in kisan.history.order_by("id")] == ["verification_pending", "verified"]
    assert not GovernmentScheme.objects.filter(status=S.PUBLISHED).exists()          # nothing is published without --publish


def test_seed_publish_flag_and_idempotency(client):
    call_command("seed_schemes", "--publish")
    assert GovernmentScheme.objects.filter(status=S.PUBLISHED).count() == 5
    before = (GovernmentScheme.objects.count(), SchemeVerificationHistory.objects.count(), OfficialSchemeSource.objects.count())
    call_command("seed_schemes", "--publish")                                          # second run: nothing duplicated
    assert before == (GovernmentScheme.objects.count(), SchemeVerificationHistory.objects.count(), OfficialSchemeSource.objects.count())
    page = client.get("/schemes/").content.decode()
    assert page.count("Verified and published") == 5 and page.count("Verification Pending") >= 4


def test_seed_does_not_overwrite_admin_edits_unless_asked():
    call_command("seed_schemes")
    GovernmentScheme.objects.filter(slug="pm-kisan").update(benefits_en="EDITED BY ADMIN")
    call_command("seed_schemes")
    assert GovernmentScheme.objects.get(slug="pm-kisan").benefits_en == "EDITED BY ADMIN"
    call_command("seed_schemes", "--overwrite")
    assert GovernmentScheme.objects.get(slug="pm-kisan").benefits_en != "EDITED BY ADMIN"


def test_seeded_schemes_pass_the_verification_checklist_again():
    call_command("seed_schemes")
    for s in GovernmentScheme.objects.filter(slug__in=VERIFIED): assert s.verification_problems() == [], s.slug


def test_pending_schemes_are_never_presented_as_confirmed(client):
    call_command("seed_schemes", "--publish")
    for slug in PENDING:
        page = client.get(f"/schemes/{slug}/").content.decode()
        assert "NOT been fully confirmed" in page and "Checked against official sources" not in page and "Verified and published" not in page, slug
    assert client.get("/api/schemes/").json()["count"] == 5                              # API shows confirmed only
    assert client.get("/api/schemes/?include_unverified=true").json()["count"] == 9


def test_published_pages_state_facts_with_known_figures(client):
    call_command("seed_schemes", "--publish")
    page = client.get("/schemes/pm-kisan/").content.decode()
    assert "₹6,000" in page and "₹2,000" in page and "pmkisan.gov.in" in page
    assert "4.5 lakh" in client.get("/schemes/pm-usp-central-sector-scholarship/").content.decode()
    assert "₹20 lakh" in client.get("/schemes/pm-mudra-yojana/").content.decode()


def test_api_age_filter_on_real_data():
    call_command("seed_schemes", "--publish")
    from django.test import Client
    c = Client(HTTP_HOST="localhost")
    slugs = lambda q: {s["slug"] for s in c.get(f"/api/schemes/?{q}").json()["results"]}
    assert "pm-vishwakarma" not in slugs("age=17") and "pm-vishwakarma" in slugs("age=18")
    assert "pm-usp-central-sector-scholarship" not in slugs("income=500000") and "pm-usp-central-sector-scholarship" in slugs("income=400000")


def test_ladki_bahin_record_flags_the_conflict_instead_of_hiding_it():
    call_command("seed_schemes")
    s = GovernmentScheme.objects.get(slug="mukhyamantri-majhi-ladki-bahin-yojana")
    age = s.rules.get(field="age")
    assert age.is_verified is False and "65" in age.description_en and s.status == S.VERIFICATION_PENDING and "PENDING because" in s.verification_notes
