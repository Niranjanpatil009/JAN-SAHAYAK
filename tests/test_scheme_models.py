import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.utils import translation
from apps.schemes import rules as rulelib
from apps.schemes.models import (GovernmentDepartment, GovernmentScheme, OfficialSchemeSource, SchemeCategory, SchemeDocument, SchemeEligibilityRule,
                                 SchemeStatus as S, SchemeUpdate, SchemeVerificationHistory)
from apps.schemes.validators import is_official_url
from .factories import make_department, make_scheme

pytestmark = pytest.mark.django_db


def test_eleven_required_categories_exist_with_hindi_names():
    slugs = set(SchemeCategory.objects.values_list("slug", flat=True))
    assert len(slugs) == 11 and {"education-scholarships", "loans-subsidies", "healthcare", "housing", "other-welfare", "disability-social-welfare"} <= slugs
    assert not SchemeCategory.objects.filter(name_hi="").exists()


def test_scheme_creation_and_relationships():
    s = make_scheme(slug="a")
    SchemeDocument.objects.create(scheme=s, doc_code="aadhaar", name_en="Aadhaar")
    SchemeUpdate.objects.create(scheme=s, title_en="New")
    assert s.rules.count() == 1 and s.sources.count() == 1 and s.documents.count() == 1 and s.updates.count() == 1
    assert s.department.schemes.get() == s and s.category.schemes.get() == s


def test_deleting_a_scheme_deletes_its_children_but_departments_and_categories_are_protected():
    s = make_scheme(slug="a")
    with pytest.raises(Exception):
        s.department.delete()                       # PROTECT: a department that still has schemes cannot be deleted
    s.delete()
    assert not SchemeEligibilityRule.objects.exists() and not OfficialSchemeSource.objects.exists()


def test_scheme_editing_persists():
    s = make_scheme(slug="a")
    s.benefits_en = "New benefit"; s.save()
    assert GovernmentScheme.objects.get(slug="a").benefits_en == "New benefit"


def test_slug_is_unique():
    make_scheme(slug="a")
    with pytest.raises(IntegrityError):
        make_scheme(slug="a")


@pytest.mark.parametrize("level,state,ok", [("central", "", True), ("central", "Maharashtra", False), ("state", "Maharashtra", True), ("state", "", False), ("ut", "Delhi", True)])
def test_level_and_state_must_agree(level, state, ok):
    s = GovernmentScheme(level=level, state=state)
    if ok: s.clean()
    else:
        with pytest.raises(ValidationError): s.clean()


def test_department_state_rules():
    with pytest.raises(ValidationError): GovernmentDepartment(name_en="x", level="state").clean()
    GovernmentDepartment(name_en="x", level="state", state="Maharashtra").clean()
    with pytest.raises(IntegrityError):
        GovernmentDepartment.objects.create(name_en="Dup", level="central"); GovernmentDepartment.objects.create(name_en="Dup", level="central")


# ---------------------------------------------------------------- official URLs
@pytest.mark.parametrize("url,ok", [
    ("https://pmkisan.gov.in/", True), ("https://static.pib.gov.in/x.pdf", True), ("https://eparlib.nic.in/a.pdf", True), ("https://www.mudra.org.in/", True),
    ("https://jansamarth.in/page", True), ("http://scholarships.gov.in", True),
    ("https://evil.com/gov.in", False), ("https://notgov.in/", False), ("https://gov.in.evil.com/", False), ("https://pmkisan.gov.in@evil.com/", False),
    ("https://buddy4study.com/scheme", False), ("ftp://x.gov.in/", False), ("javascript:alert(1)", False), ("", False)])
def test_only_official_urls_are_accepted(url, ok):
    assert is_official_url(url) is ok


def test_non_official_source_is_rejected_by_validation():
    s = make_scheme(slug="a", source=False)
    with pytest.raises(ValidationError): OfficialSchemeSource(scheme=s, title="Blog", url="https://blog.example.com/x").full_clean()
    with pytest.raises(ValidationError): GovernmentScheme(apply_url="https://example.com").full_clean()


# ---------------------------------------------------------------- rule validation
@pytest.mark.parametrize("field,op,value", [("age", "gte", 18), ("age", "between", [21, 60]), ("annual_family_income", "lte", 450000), ("occupation", "in", ["farmer", "artisan"]),
                                            ("gender", "eq", "female"), ("land_ownership", "ne", "landless"), ("other", "manual", None), ("land_acres", "lte", 5.5)])
def test_valid_rules(field, op, value):
    rulelib.validate_rule(field, op, value)


@pytest.mark.parametrize("field,op,value", [("age", "gte", "18"), ("age", "between", [60, 21]), ("age", "between", [21]), ("age", "in", [1]), ("age", "eq", True),
                                            ("occupation", "in", ["astronaut"]), ("occupation", "in", []), ("occupation", "gte", 3), ("gender", "eq", "x"),
                                            ("other", "eq", "x"), ("age", "manual", None), ("full_name", "eq", "x"), ("nonsense", "eq", 1)])
def test_invalid_rules_are_rejected(field, op, value):
    with pytest.raises(ValidationError): rulelib.validate_rule(field, op, value)


def test_rule_model_validates_on_full_clean_and_source_must_match_scheme():
    a, b = make_scheme(slug="a"), make_scheme(slug="b")
    with pytest.raises(ValidationError):
        SchemeEligibilityRule(scheme=a, field="age", operator="gte", value="x", description_en="d").full_clean()
    with pytest.raises(ValidationError):
        SchemeEligibilityRule(scheme=a, field="age", operator="gte", value=18, description_en="d", source=b.sources.first()).full_clean()


@pytest.mark.parametrize("field,op,value,actual,expected", [("age", "gte", 18, 17, False), ("age", "gte", 18, 18, True), ("age", "between", [21, 60], 60, True), ("age", "between", [21, 60], 61, False),
                                                           ("occupation", "in", ["farmer"], "farmer", True), ("occupation", "not_in", ["farmer"], "farmer", False), ("gender", "ne", "male", "female", True),
                                                           ("age", "gte", 18, None, None), ("age", "gte", 18, "", None), ("other", "manual", None, "x", None)])
def test_evaluate_rule(field, op, value, actual, expected):
    assert rulelib.evaluate_rule(field, op, value, actual) is expected


def test_every_rule_field_exists_in_the_profile_spec():
    from apps.profiles import spec
    assert set(rulelib.RULE_PROFILE_FIELDS) <= set(spec.BY_KEY)


# ---------------------------------------------------------------- bilingual content
def test_hindi_is_used_when_available_else_english():
    s = make_scheme(slug="a", name_hi="हिन्दी नाम", description_hi="")
    with translation.override("en"): assert s.name == "Scheme a"
    with translation.override("hi"):
        assert s.name == "हिन्दी नाम" and s.description == "About." and s.lacks_hindi          # description falls back to English
    s.description_hi = "विवरण"; s.save()
    with translation.override("hi"): assert s.description == "विवरण" and not s.lacks_hindi


def test_category_names_are_bilingual():
    c = SchemeCategory.objects.get(slug="agriculture")
    with translation.override("hi"): assert c.name == "कृषि"
    with translation.override("en"): assert c.name == "Agriculture"


def test_history_is_append_only():
    s = make_scheme(slug="a")
    h = SchemeVerificationHistory.objects.create(scheme=s, to_status=S.DRAFT)
    h.note = "changed"
    with pytest.raises(ValueError): h.save()


def test_state_choices_match_the_citizen_profile_so_phase_5_can_compare_them():
    from apps.profiles import spec
    assert [c[0] for c in GovernmentScheme._meta.get_field("state").choices] == [v for v, _l in spec.get("state").options]
