"""Database integration of the engine. Every scheme here is TEST DATA (fake) unless a test says it uses the real seed data."""
from datetime import date
from decimal import Decimal
import pytest
from django.db import IntegrityError
from apps.eligibility import services, signals
from apps.eligibility.models import EligibilityResult
from apps.schemes.models import SchemeStatus as S
from .factories import add_rule, make_citizen, make_scheme, published

pytestmark = pytest.mark.django_db
ADULT = date(2000, 1, 1)


def result(profile, scheme):
    services.evaluate_for_profile(profile)
    return EligibilityResult.objects.get(profile=profile, scheme=scheme)


# ---------------------------------------------------------------- conditions come from the database
def test_conditions_are_read_from_the_database_not_hardcoded():
    s = published(); add_rule(s, "annual_family_income", "lte", 100000)
    p = make_citizen(annual_family_income=150000)
    assert result(p, s).status == "red"
    s.rules.update(value=200000)                                   # an administrator edits the rule...
    assert result(p, s).status == "green"                          # ...and the very same code now gives a different answer


def test_only_published_schemes_are_evaluated():
    p = make_citizen(date_of_birth=ADULT)
    for st in S:
        add_rule(make_scheme(slug=f"s-{st.value}", status=st, rules=False), "age", "gte", 18)
    services.evaluate_for_profile(p)
    assert set(EligibilityResult.objects.filter(profile=p).values_list("scheme__slug", flat=True)) == {"s-published"}


def test_a_scheme_that_stops_being_published_disappears_from_results():
    s = published(); add_rule(s, "age", "gte", 18)
    p = make_citizen(date_of_birth=ADULT)
    assert result(p, s).status == "green"
    s.status = S.ARCHIVED; s.save()
    services.evaluate_for_profile(p)
    assert not EligibilityResult.objects.filter(profile=p).exists()


# ---------------------------------------------------------------- what is saved
def test_result_row_stores_everything_the_spec_asks_for():
    s = published(); add_rule(s, "age", "gte", 18, description="Adult"); add_rule(s, "annual_family_income", "lte", 100000, description="Low income"); add_rule(s, "gender", "eq", "female", description="Woman")
    add_rule(s, "other", "manual", description="Check exclusions"); add_rule(s, "bpl", "eq", "yes", verified=False, description="BPL (unconfirmed)")
    s.documents.create(doc_code="aadhaar", name_en="Aadhaar"); s.documents.create(doc_code="", name_en="Undertaking")
    p = make_citizen(date_of_birth=ADULT, annual_family_income=500000, documents=["aadhaar"])
    r = result(p, s)
    assert (r.profile, r.scheme, r.status) == (p, s, "red") and r.evaluated_at and len(r.inputs_hash) == 64 and r.engine_version == 1
    assert [c["description_en"] for c in r.matched] == ["Adult"] and [c["description_en"] for c in r.failed] == ["Low income"]
    assert [c["description_en"] for c in r.missing] == ["Woman"] and [c["description_en"] for c in r.manual] == ["Check exclusions"] and [c["description_en"] for c in r.unverified] == ["BPL (unconfirmed)"]
    assert [d["state"] for d in r.documents] == ["have", "manual"]
    assert "not eligible" in r.explanation.lower() and r.summary_code == "blocked"


def test_one_row_per_citizen_and_scheme_updated_in_place():
    s = published(); add_rule(s, "age", "gte", 18)
    p = make_citizen(date_of_birth=ADULT)
    services.evaluate_for_profile(p); services.evaluate_for_profile(p, force=True); services.evaluate_for_profile(p, force=True)
    assert EligibilityResult.objects.filter(profile=p, scheme=s).count() == 1
    with pytest.raises(IntegrityError):
        EligibilityResult.objects.create(profile=p, scheme=s, status="red", summary_code="x", inputs_hash="x")


def test_deleting_the_citizen_deletes_their_results():
    s = published(); add_rule(s, "age", "gte", 18)
    p = make_citizen(date_of_birth=ADULT); services.evaluate_for_profile(p)
    p.user.delete()
    assert not EligibilityResult.objects.exists()


# ---------------------------------------------------------------- recalculation
def test_profile_changes_recalculate_automatically():
    s = published(); add_rule(s, "annual_family_income", "lte", 100000)
    p = make_citizen(annual_family_income=500000)
    services.evaluate_for_profile(p)
    assert EligibilityResult.objects.get(profile=p, scheme=s).status == "red"
    p.annual_family_income = 90000; p.save()                         # the citizen edits their profile - no explicit call
    assert EligibilityResult.objects.get(profile=p, scheme=s).status == "green"


def test_unchanged_results_are_kept_and_force_recalculates():
    s = published(); add_rule(s, "age", "gte", 18)
    p = make_citizen(date_of_birth=ADULT)
    first = result(p, s).evaluated_at
    assert result(p, s).evaluated_at == first                        # nothing changed: nothing recomputed
    services.evaluate_for_profile(p, force=True)
    assert EligibilityResult.objects.get(profile=p, scheme=s).evaluated_at > first


def test_scheme_criteria_changes_make_stored_results_stale_and_recalculated():
    s = published(); rule = add_rule(s, "annual_family_income", "lte", 100000)
    p = make_citizen(annual_family_income=150000)
    assert result(p, s).status == "red"
    rule.is_verified = False; rule.save()                            # the rule is no longer verified -> cannot decide any more
    assert result(p, s).status == "yellow"
    add_rule(s, "gender", "eq", "male", verified=True)
    assert result(p, s).status == "yellow" and result(p, s).summary_code in ("missing_info", "unverified_rules")


def test_a_new_scheme_is_picked_up_on_the_next_check():
    p = make_citizen(date_of_birth=ADULT)
    assert not services.evaluate_for_profile(p)
    s = published(); add_rule(s, "age", "gte", 18)
    assert [r.scheme for r in services.evaluate_for_profile(p)] == [s]


def test_an_older_engine_version_is_recalculated():
    s = published(); add_rule(s, "age", "gte", 18)
    p = make_citizen(date_of_birth=ADULT); result(p, s)
    EligibilityResult.objects.filter(profile=p).update(engine_version=0, status="red")
    assert result(p, s).status == "green" and EligibilityResult.objects.get(profile=p).engine_version == 1


def test_signal_ignores_bookkeeping_saves_and_never_blocks_saving(monkeypatch, caplog):
    calls = []
    monkeypatch.setattr(signals, "evaluate_for_profile", lambda profile: calls.append(profile.pk))
    p = make_citizen()
    n = len(calls)
    p.refresh_completion()                                           # only completed / completed_at / updated_at change
    assert len(calls) == n
    p.gender = "female"; p.save()
    assert len(calls) == n + 1
    monkeypatch.setattr(signals, "evaluate_for_profile", lambda profile: (_ for _ in ()).throw(RuntimeError("engine bug")))
    p.gender = "male"; p.save()                                      # must not raise
    p.refresh_from_db(); assert p.gender == "male" and "Could not recalculate eligibility" in caplog.text


# ---------------------------------------------------------------- State / domicile scope (derived from the scheme record)
def state_scheme(state, level="state"):
    s = published(slug=f"s-{state.lower()}", level=level, state=state); add_rule(s, "age", "gte", 18)
    return s


@pytest.mark.parametrize("citizen,expected", [
    (dict(state="Maharashtra", maharashtra_domicile="yes"), "green"), (dict(state="Maharashtra", maharashtra_domicile="no"), "green"),
    (dict(state="Gujarat", maharashtra_domicile="yes"), "green"),          # lives elsewhere but holds a Maharashtra domicile
    (dict(state="Gujarat", maharashtra_domicile="no"), "red"), (dict(state="Gujarat", maharashtra_domicile="unsure"), "yellow"),
    (dict(state="Gujarat"), "yellow"), (dict(), "yellow")])
def test_maharashtra_scheme_scope(citizen, expected):
    s = state_scheme("Maharashtra")
    p = make_citizen(date_of_birth=ADULT, **citizen)
    r = result(p, s)
    assert r.status == expected
    if expected == "red": assert r.failed[0]["synthetic"] is True and "Government of Maharashtra" in r.failed[0]["description_en"]


def test_other_state_scheme_needs_residence_in_that_state():
    s = state_scheme("Gujarat")
    assert result(make_citizen("a@example.com", date_of_birth=ADULT, state="Gujarat"), s).status == "green"
    assert result(make_citizen("b@example.com", date_of_birth=ADULT, state="Maharashtra", maharashtra_domicile="yes"), s).status == "red"    # a Maharashtra domicile does not help here


def test_union_territory_scheme_scope():
    s = state_scheme("Delhi", level="ut")
    assert result(make_citizen(date_of_birth=ADULT, state="Delhi"), s).status == "green"


def test_central_schemes_have_no_scope_condition():
    s = published(); add_rule(s, "age", "gte", 18)
    r = result(make_citizen(date_of_birth=ADULT, state="Kerala"), s)
    assert r.status == "green" and not any(c["synthetic"] for c in r.matched)


# ---------------------------------------------------------------- OR groups stored in the database
def test_or_group_rules_from_the_database():
    s = published()
    add_rule(s, "occupation", "eq", "farmer", group="work"); add_rule(s, "occupation", "eq", "artisan", group="work"); add_rule(s, "age", "gte", 18)
    assert result(make_citizen("a@example.com", date_of_birth=ADULT, occupation="artisan"), s).status == "green"
    assert result(make_citizen("b@example.com", date_of_birth=ADULT, occupation="student"), s).status == "red"
    assert result(make_citizen("c@example.com", date_of_birth=ADULT), s).status == "yellow"


# ---------------------------------------------------------------- data types and invalid information coming from the database
def test_decimal_and_date_fields_from_the_database_work():
    s = published(); add_rule(s, "land_acres", "lte", 5); add_rule(s, "age", "between", [21, 60])
    p = make_citizen(land_acres=Decimal("2.50"), date_of_birth=date(1990, 6, 1))
    assert result(p, s).status == "green"
    p.land_acres = Decimal("5.01"); p.save()
    assert EligibilityResult.objects.get(profile=p, scheme=s).status == "red"


def test_invalid_birth_date_in_the_database_gives_possibly_eligible_not_a_guess():
    s = published(); add_rule(s, "age", "gte", 18)
    p = make_citizen(date_of_birth=date(2999, 1, 1))                # bypasses form validation, as a corrupted row would
    r = result(p, s)
    assert r.status == "yellow" and r.missing[0]["outcome"] == "invalid"


def test_family_income_is_not_replaced_by_personal_income_in_the_database():
    s = published(); add_rule(s, "annual_family_income", "lte", 450000)
    p = make_citizen(monthly_personal_income=1000)                  # only personal income answered
    assert result(p, s).status == "yellow"


def test_not_sure_answers_give_possibly_eligible():
    s = published(); add_rule(s, "bpl", "eq", "yes")
    assert result(make_citizen(bpl="unsure"), s).status == "yellow"
    assert result(make_citizen("b@example.com", bpl="no"), s).status == "red"
    assert result(make_citizen("c@example.com", bpl="yes"), s).status == "green"


def test_certificate_conditions():
    s = published(); add_rule(s, "caste_cert", "eq", "yes", description="Caste certificate required")
    assert result(make_citizen("a@example.com", caste_cert="yes"), s).status == "green"
    assert result(make_citizen("b@example.com", caste_cert="applied"), s).status == "yellow"
    assert result(make_citizen("c@example.com", caste_cert="no"), s).status == "red"


# ---------------------------------------------------------------- many conditions, many categories
def test_multiple_conditions_across_scheme_categories():
    """TEST DATA: four fake schemes, one per category, each with several conditions."""
    edu = published(slug="t-edu", category="education-scholarships")
    for f, o, v in (("annual_family_income", "lte", 450000), ("currently_studying", "eq", "yes"), ("education_level", "in", ["hsc", "graduate"])): add_rule(edu, f, o, v)
    farm = published(slug="t-farm", category="agriculture")
    for f, o, v in (("land_ownership", "in", ["owner", "tenant"]), ("land_acres", "between", [0.5, 10]), ("occupation", "eq", "farmer")): add_rule(farm, f, o, v)
    biz = published(slug="t-biz", category="business-entrepreneurship")
    for f, o, v in (("owns_business", "in", ["yes", "planning"]), ("business_registration", "in", ["udyam", "gst"]), ("loan_required", "lte", 1000000)): add_rule(biz, f, o, v)
    wom = published(slug="t-women", category="women-child-welfare")
    for f, o, v in (("gender", "eq", "female"), ("marital_status", "in", ["widowed", "divorced"]), ("age", "between", [21, 60])): add_rule(wom, f, o, v)
    student = make_citizen("s@example.com", annual_family_income=300000, currently_studying="yes", education_level="hsc", date_of_birth=date(2005, 1, 1), gender="female", marital_status="single")
    services.evaluate_for_profile(student)
    got = {r.scheme.slug: r.status for r in EligibilityResult.objects.filter(profile=student)}
    assert got == {"t-edu": "green", "t-farm": "yellow", "t-biz": "yellow", "t-women": "red"}          # unmarried and 21 -> red on marital status
    farmer = make_citizen("f@example.com", occupation="farmer", land_ownership="owner", land_acres=Decimal("3"), gender="male", date_of_birth=date(1980, 1, 1))
    services.evaluate_for_profile(farmer)
    got = {r.scheme.slug: r.status for r in EligibilityResult.objects.filter(profile=farmer)}
    assert got["t-farm"] == "green" and got["t-edu"] == "yellow" and got["t-women"] == "red"


def test_results_for_two_citizens_never_mix():
    s = published(); add_rule(s, "age", "gte", 18)
    a, b = make_citizen("a@example.com", date_of_birth=ADULT), make_citizen("b@example.com", date_of_birth=date(2015, 1, 1))
    services.evaluate_for_profile(a); services.evaluate_for_profile(b)
    assert EligibilityResult.objects.get(profile=a).status == "green" and EligibilityResult.objects.get(profile=b).status == "red"


def test_counts_helper():
    for i, income in enumerate((100000, 900000, None)):
        add_rule(published(slug=f"c{i}"), "annual_family_income", "lte", 450000)
    p = make_citizen(annual_family_income=100000)
    assert services.counts(p) == {"green": 3, "yellow": 0, "red": 0, "total": 3}
    p.annual_family_income = 900000; p.save()
    assert services.counts(p) == {"green": 0, "yellow": 0, "red": 3, "total": 3}
    p.annual_family_income = None; p.save()
    assert services.counts(p) == {"green": 0, "yellow": 3, "red": 0, "total": 3}


def test_explanation_helpers_format_indian_money_and_labels():
    from django.utils import translation
    from apps.eligibility import explain
    with translation.override("en"):
        _check_explain(explain)


def _check_explain(explain):
    assert explain.inr(500000) == "₹5,00,000" and explain.inr(450000) == "₹4,50,000" and explain.inr(999) == "₹999" and explain.inr(12345678) == "₹1,23,45,678"
    assert explain.format_value("occupation", "farmer") == "Farmer" and explain.format_value("age", 17) == "17 years" and explain.format_value("bpl", None) == "not answered"
    assert explain.step_url("age") == "/profile/step/1/" and explain.step_url("state") == "/profile/step/2/" and explain.step_url("annual_family_income") == "/profile/step/4/"
