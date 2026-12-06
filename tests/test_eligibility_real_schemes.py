"""Scenarios on the REAL seeded schemes (PM-KISAN, PMFBY, PM Vishwakarma, PM MUDRA, PM-USP Scholarship; rules researched 2026-12-02).
The CITIZENS below are invented test personas; the SCHEME rules are the verified ones from seed_data.py."""
from datetime import date
from decimal import Decimal
import pytest
from django.core.management import call_command
from apps.eligibility import services
from apps.eligibility.models import EligibilityResult
from apps.schemes.models import GovernmentScheme, SchemeStatus as S
from .factories import make_citizen

pytestmark = pytest.mark.django_db
KISAN, PMFBY, VISH, MUDRA, CSSS = "pm-kisan", "pm-fasal-bima-yojana", "pm-vishwakarma", "pm-mudra-yojana", "pm-usp-central-sector-scholarship"
LADKI = "mukhyamantri-majhi-ladki-bahin-yojana"


@pytest.fixture(autouse=True)
def seeded():
    call_command("seed_schemes", "--publish")


def run(**values):
    p = make_citizen(**values)
    services.evaluate_for_profile(p)
    return {r.scheme.slug: r for r in EligibilityResult.objects.filter(profile=p).select_related("scheme")}


def test_only_the_five_verified_published_schemes_are_evaluated():
    res = run()
    assert set(res) == {KISAN, PMFBY, VISH, MUDRA, CSSS}
    assert LADKI not in res                                          # Verification Pending: never evaluated, never presented as a result


def test_an_empty_profile_gets_possibly_eligible_or_better_never_a_false_green():
    res = run()
    assert {r.status for r in res.values()} == {"yellow"} and all(r.missing or r.manual for r in res.values())


def test_farmer_who_owns_land():
    res = run(date_of_birth=date(1986, 1, 1), occupation="farmer", land_ownership="owner", land_acres=Decimal("3"), state="Maharashtra", annual_family_income=300000,
              owns_business="no", currently_studying="no", gender="male", marital_status="married")
    assert res[KISAN].status == "yellow" and res[KISAN].summary_code == "manual_check" and [c["fields"] for c in res[KISAN].matched] == [["land_ownership"]]
    assert "exclusion categories" in res[KISAN].manual[0]["description_en"]                          # the official exclusion list must be confirmed by the farmer
    assert res[PMFBY].status == "yellow" and res[PMFBY].matched
    assert res[VISH].status == "yellow" and len(res[VISH].matched) == 2                              # adult, not a government employee; the trade must be checked manually
    assert res[CSSS].status == "red" and res[CSSS].failed[0]["fields"] == ["currently_studying"]
    assert res[MUDRA].status == "red" and res[MUDRA].failed[0]["fields"] == ["owns_business"]


def test_tenant_and_landless_farmers():
    assert run(land_ownership="tenant")[PMFBY].status == "yellow" and run(land_ownership="tenant")[KISAN].status == "red"          # PMFBY covers tenants; PM-KISAN needs land in your own name
    r = run(land_ownership="landless")
    assert r[KISAN].status == "red" and r[PMFBY].status == "red"


@pytest.mark.parametrize("income,studying,scholarship,expected", [
    (400000, "yes", "no", "yellow"),       # all checkable conditions met; the 80th-percentile condition still needs confirming
    (450000, "yes", "no", "yellow"),       # exactly at the ceiling is allowed
    (450001, "yes", "no", "red"), (900000, "yes", "no", "red"),
    (400000, "no", "no", "red"), (400000, "yes", "yes", "red"),     # already receiving another scholarship
    (None, "yes", "no", "yellow"), (400000, None, "no", "yellow"), (400000, "yes", None, "yellow")])
def test_central_scholarship_conditions(income, studying, scholarship, expected):
    res = run(annual_family_income=income, currently_studying=studying, receiving_scholarship=scholarship)
    assert res[CSSS].status == expected


def test_scholarship_uses_family_income_not_personal_income():
    assert run(monthly_personal_income=1000, currently_studying="yes", receiving_scholarship="no")[CSSS].status == "yellow"      # family income unanswered
    assert run(monthly_personal_income=1000, annual_family_income=900000, currently_studying="yes", receiving_scholarship="no")[CSSS].status == "red"


def birthday_offset(years, days):
    """A date of birth that makes someone exactly `years` old today, shifted by `days` (+1 = one day younger)."""
    t = date.today()
    try: base = t.replace(year=t.year - years)
    except ValueError: base = t.replace(year=t.year - years, day=28)           # 29 February
    return date.fromordinal(base.toordinal() + days)


@pytest.mark.parametrize("years,days,expected", [(18, 1, "red"), (18, 0, "yellow"), (18, -1, "yellow"), (45, 0, "yellow")])
def test_pm_vishwakarma_minimum_age(years, days, expected):
    """The scheme needs applicants to be at least 18 on the registration date: one day short = Not eligible; the 18th birthday itself = OK."""
    assert run(date_of_birth=birthday_offset(years, days))[VISH].status == expected


def test_pm_vishwakarma_with_no_birth_date_is_possibly_eligible():
    assert run()[VISH].status == "yellow"


def test_government_employee_is_excluded_from_pm_vishwakarma():
    assert run(date_of_birth=date(1990, 1, 1), occupation="govt_job")[VISH].status == "red"
    assert run(date_of_birth=date(1990, 1, 1), occupation="artisan")[VISH].status == "yellow"


@pytest.mark.parametrize("owns,loan,expected", [("yes", 1500000, "yellow"), ("planning", 50000, "yellow"), ("yes", 2000000, "yellow"), ("yes", 2000001, "red"), ("no", 100000, "red"), (None, None, "yellow")])
def test_mudra_conditions(owns, loan, expected):
    assert run(owns_business=owns, loan_required=loan)[MUDRA].status == expected


def test_no_real_scheme_can_be_green_today_because_each_has_a_manual_condition():
    """A deliberate, honest design decision: every verified scheme has at least one condition software cannot check
    (exclusion lists, trade membership, percentile...). 'Never assume' means the best real result is Possibly eligible."""
    perfect = run(date_of_birth=date(1990, 1, 1), state="Maharashtra", maharashtra_domicile="yes", occupation="farmer", land_ownership="owner", land_acres=Decimal("2"),
                  annual_family_income=200000, currently_studying="yes", receiving_scholarship="no", owns_business="yes", loan_required=500000)
    assert {r.status for r in perfect.values()} == {"yellow"} and all(r.summary_code == "manual_check" for r in perfect.values())
    for slug in (KISAN, PMFBY, VISH, MUDRA, CSSS):
        assert GovernmentScheme.objects.get(slug=slug).rules.filter(operator="manual").exists()


def test_documents_of_real_schemes_are_listed_but_do_not_change_results():
    with_docs = run(documents=["aadhaar", "bank", "land_record"], land_ownership="owner")
    without = run(land_ownership="owner")
    assert with_docs[KISAN].status == without[KISAN].status == "yellow"
    assert [d["state"] for d in with_docs[KISAN].documents] == ["have", "have", "have"] and [d["state"] for d in without[KISAN].documents] == ["not_listed"] * 3
    assert "Aadhaar" in with_docs[KISAN].documents[0]["name_en"]


def test_closing_or_unpublishing_a_real_scheme_removes_it_from_results():
    p = make_citizen(date_of_birth=date(1990, 1, 1)); services.evaluate_for_profile(p)
    assert EligibilityResult.objects.filter(profile=p).count() == 5
    GovernmentScheme.objects.filter(slug=MUDRA).update(status=S.CLOSED)
    services.evaluate_for_profile(p)
    assert EligibilityResult.objects.filter(profile=p).count() == 4 and not EligibilityResult.objects.filter(profile=p, scheme__slug=MUDRA).exists()


def test_editing_a_published_scheme_in_the_admin_flow_changes_results_via_pending():
    """If someone edits a rule, the scheme goes back to Verification Pending (Phase 4) and therefore stops being evaluated."""
    p = make_citizen(annual_family_income=300000, currently_studying="yes", receiving_scholarship="no"); services.evaluate_for_profile(p)
    from apps.schemes import workflow
    workflow.transition(GovernmentScheme.objects.get(slug=CSSS), S.VERIFICATION_PENDING, system=True, note="rule edited")
    services.evaluate_for_profile(p)
    assert not EligibilityResult.objects.filter(profile=p, scheme__slug=CSSS).exists()
