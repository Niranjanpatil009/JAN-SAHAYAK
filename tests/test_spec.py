"""Tests for the profile specification itself (the single source of truth)."""
import re
from datetime import date
import pytest
from django.utils import translation
from apps.profiles import spec
from apps.profiles.models import CitizenProfile

LEGACY_KEYS = "full_name date_of_birth gender marital_status is_disabled disability_type disability_percentage state district taluka village_city area_type maharashtra_domicile caste_category vjnt_group sub_caste caste_cert caste_validity ncl_cert annual_family_income monthly_personal_income family_members bpl ration_card occupation education_level currently_studying current_course academic_year college_type land_ownership land_acres owns_business business_type business_registration business_years business_employees documents".split()
REQUESTED = "pincode minority_community ews_cert income_source income_cert dependents udid_available bocw_registered farmer_registration irrigation project_cost loan_required skill_training employment_registered course_stream institution_name score_type score_value admission_status receiving_scholarship hostel_status shg_member previous_benefits".split()


def refs(rule):
    if not rule: return set()
    if "all" in rule or "any" in rule: return set().union(*(refs(r) for r in rule.get("all", rule.get("any"))))
    return {rule["f"]}


def test_rule_evaluator_semantics():
    assert spec.evaluate(None, {}) and spec.evaluate(spec.is_(" a", "x"), {" a": "x"})
    assert not spec.evaluate(spec.is_("a", "x"), {}) and spec.evaluate(spec.not_("a", "x"), {})          # missing value == ""
    assert spec.evaluate(spec.in_("a", "x", "y"), {"a": "y"}) and not spec.evaluate(spec.in_("a", "x"), {"a": None})
    assert spec.evaluate(spec.all_(spec.is_("a", "1"), spec.is_("b", "2")), {"a": 1, "b": 2})              # numbers compare as strings
    assert spec.evaluate(spec.any_(spec.is_("a", "1"), spec.is_("b", "2")), {"b": "2"})


def test_spec_is_internally_consistent():
    keys = [f.key for f in spec.FIELDS]
    assert len(keys) == len(set(keys))
    for f in spec.FIELDS:
        assert 0 <= f.step < len(spec.STEPS)
        assert (f.kind == "select" or f.kind == "checks") == bool(f.options), f.key
        assert len({v for v, _l in f.options}) == len(f.options), f"duplicate option values in {f.key}"
        for r in refs(f.show):                                                  # parents must be defined BEFORE children (rules.js updates in one pass)
            assert r in spec.BY_KEY and keys.index(r) < keys.index(f.key), f"{f.key} depends on {r}"
            assert spec.BY_KEY[r].step == f.step, f"{f.key} depends on a field in another step"


def test_rule_values_are_valid_options():
    def walk(rule):
        if "all" in rule or "any" in rule:
            for r in rule.get("all", rule.get("any")): walk(r)
        else:
            vals = rule["v"] if isinstance(rule["v"], list) else [rule["v"]]
            allowed = {v for v, _l in spec.BY_KEY[rule["f"]].options}
            assert set(vals) <= allowed, f"rule on {rule['f']} uses unknown value {set(vals) - allowed}"
    for f in spec.FIELDS:
        if f.show: walk(f.show)


def test_model_and_spec_agree():
    model_fields = {f.name: f for f in CitizenProfile._meta.get_fields() if hasattr(f, "column")}
    system = {"id", "user", "completed", "completed_at", "updated_at"}
    spec_model_keys = {f.key for f in spec.FIELDS if f.storage == "model"}
    assert spec_model_keys == set(model_fields) - system
    for f in spec.FIELDS:
        if f.kind == "select":
            assert [c[0] for c in model_fields[f.key].choices] == [v for v, _l in f.options], f.key


def test_no_legacy_field_was_lost_and_new_spec_fields_exist():
    for k in LEGACY_KEYS + REQUESTED: assert k in spec.BY_KEY, k
    assert len(spec.FIELDS) >= 60 and len(spec.STEPS) == 7


def test_privacy_no_sensitive_identifiers_are_collected():
    assert not [k for k in spec.BY_KEY if re.search(r"aadhaar_?n|aadhar|otp|account_?n|ifsc|pan_?n|password|card_?n", k)]


def test_maharashtra_has_36_districts_and_all_states_listed():
    assert len(spec.MH_DISTRICTS) == 36 and len(spec.get("state").options) == 36


def test_every_label_option_and_help_has_hindi():
    keep = {"VJ (A)", "NT (B)", "NT (C)", "NT (D)"}              # same in both scripts
    texts = []
    for f in spec.FIELDS:
        texts += [f.label, f.help] + [l for _v, l in f.options]
    texts += [t for _k, t in spec.STEPS] + [l for _v, l in spec.MH_DISTRICTS]
    with translation.override("en"): en = [str(t) for t in texts]
    with translation.override("hi"): hi = [str(t) for t in texts]
    untranslated = {e for e, h in zip(en, hi) if e and e == h and e not in keep}
    assert not untranslated, untranslated


def test_age_calculation():
    assert spec.age_from_dob(date(2000, 2, 29), date(2026, 2, 28)) == 25 and spec.age_from_dob(date(2000, 2, 29), date(2026, 3, 1)) == 26
    assert spec.age_from_dob(date(2003, 5, 14), date(2026, 5, 14)) == 23 and spec.age_from_dob(date(2003, 5, 14), date(2026, 5, 13)) == 22
    assert spec.age_from_dob(None) is None


def test_missing_required_respects_conditions():
    base = {"is_disabled": "no", "currently_studying": "no", "caste_category": "general", "occupation": "other"}
    miss = spec.missing_required(base)
    assert "disability_type" not in miss and "current_course" not in miss and "vjnt_group" not in miss and "land_ownership" not in miss
    assert "disability_type" in spec.missing_required({**base, "is_disabled": "yes"})
