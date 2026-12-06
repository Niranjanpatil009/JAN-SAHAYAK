"""Eligibility-rule vocabulary and validation. (The full eligibility ENGINE that uses these rules is Phase 5.)
A rule is: <profile field> <operator> <value>, e.g.  annual_family_income lte 450000   or   occupation in ["farmer"]."""
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _
from apps.eligibility.engine.operators import apply_operator
from apps.profiles import spec

OPERATORS = (("eq", _("equals")), ("ne", _("does not equal")), ("in", _("is one of")), ("not_in", _("is none of")),
             ("gte", _("at least")), ("lte", _("at most")), ("between", _("between (inclusive)")), ("manual", _("manual check (cannot be automated)")))

RULE_PROFILE_FIELDS = ("gender", "state", "area_type", "maharashtra_domicile", "caste_category", "minority_community", "annual_family_income",
    "monthly_personal_income", "family_members", "dependents", "bpl", "ration_card", "occupation", "education_level", "currently_studying", "college_type",
    "academic_year", "receiving_scholarship", "hostel_status", "is_disabled", "disability_percentage", "marital_status", "land_ownership", "land_acres",
    "owns_business", "business_type", "business_registration", "business_years", "project_cost", "loan_required", "shg_member", "income_source",
    "skill_training", "employment_registered", "previous_benefits",
    "caste_cert", "caste_validity", "ncl_cert", "ews_cert", "income_cert", "udid_available", "farmer_registration", "bocw_registered")   # certificates a scheme may require
RULE_FIELD_CHOICES = [("age", _("Age (years)"))] + [(k, spec.get(k).label) for k in RULE_PROFILE_FIELDS] + [("other", _("Other condition (manual check)"))]
NUMERIC_FIELDS = {"age"} | {k for k in RULE_PROFILE_FIELDS if spec.get(k).kind in ("number", "decimal")}
SELECT_FIELDS = {k for k in RULE_PROFILE_FIELDS if spec.get(k).kind == "select"}


def _num(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def validate_rule(field, operator, value):
    """Raises ValidationError unless (field, operator, value) is a meaningful, well-formed rule."""
    if field == "other" or operator == "manual":
        if field != "other" or operator != "manual":
            raise ValidationError(_("Use field 'Other condition' together with operator 'manual check' (and no other combination)."))
        return
    if field in NUMERIC_FIELDS:
        if operator not in ("eq", "ne", "gte", "lte", "between"):
            raise ValidationError(_("Numeric fields support: equals, does not equal, at least, at most, between."))
        if operator == "between":
            if not (isinstance(value, list) and len(value) == 2 and all(_num(v) for v in value) and value[0] <= value[1]):
                raise ValidationError(_("'Between' needs a list of two numbers, smallest first, e.g. [21, 60]."))
        elif not _num(value):
            raise ValidationError(_("This operator needs a single number."))
    elif field in SELECT_FIELDS:
        allowed = {v for v, _l in spec.get(field).options}
        if operator in ("eq", "ne"):
            vals = [value]
        elif operator in ("in", "not_in"):
            if not (isinstance(value, list) and value):
                raise ValidationError(_("This operator needs a non-empty list of values."))
            vals = value
        else:
            raise ValidationError(_("Choice fields support: equals, does not equal, is one of, is none of."))
        bad = [v for v in vals if v not in allowed]
        if bad:
            raise ValidationError(_("Unknown value(s) for this field: %(bad)s. Allowed: %(ok)s") % {"bad": ", ".join(map(str, bad)), "ok": ", ".join(sorted(allowed))})
    else:
        raise ValidationError(_("Unknown rule field."))


def evaluate_rule(field, operator, value, actual):
    """True / False, or None when the citizen's answer is missing, invalid or the rule cannot be automated.
    (Thin wrapper: the comparison itself lives in apps/eligibility/engine/operators.py so there is ONE implementation.)"""
    if operator == "manual" or actual is None or actual == "":
        return None
    try:
        return apply_operator(operator, value, actual)
    except (ValueError, TypeError, IndexError):
        return None
