"""Small helpers that build valid schemes for tests."""
from apps.schemes.models import (GovernmentDepartment, GovernmentScheme, OfficialSchemeSource, SchemeCategory, SchemeEligibilityRule, SchemeStatus)


def make_department(name="Test Department", level="central", state=""):
    return GovernmentDepartment.objects.get_or_create(name_en=name, level=level, state=state)[0]


def make_scheme(slug="test-scheme", status=SchemeStatus.DRAFT, level="central", state="", category="agriculture", rules=True, source=True, **extra):
    data = dict(slug=slug, name_en=f"Scheme {slug}", name_hi="", summary_en="One line.", description_en="About.", beneficiaries_en="Farmers.",
                eligibility_summary_en="Be a farmer.", benefits_en="Money.", level=level, state=state, apply_url="https://example.gov.in/apply",
                department=make_department(level=level, state=state), category=SchemeCategory.objects.get(slug=category), status=status)
    data.update(extra)
    scheme = GovernmentScheme.objects.create(**data)
    if source:
        OfficialSchemeSource.objects.create(scheme=scheme, title="Official page", url="https://example.gov.in/page", note="read")
    if rules:
        SchemeEligibilityRule.objects.create(scheme=scheme, field="age", operator="gte", value=18, description_en="Adult.", is_verified=True)
    return scheme


def add_rule(scheme, field, operator, value=None, verified=True, mandatory=True, group="", description="Test condition", description_hi=""):
    from apps.schemes.models import SchemeEligibilityRule
    return SchemeEligibilityRule.objects.create(scheme=scheme, field=field, operator=operator, value=value, is_verified=verified, is_mandatory=mandatory,
                                                or_group=group, description_en=description, description_hi=description_hi)


_citizen_counter = [0]


def make_citizen(email=None, **values):
    """A citizen with a profile holding exactly `values` (anything not given stays empty = unanswered)."""
    from django.contrib.auth import get_user_model
    from apps.profiles.models import CitizenProfile
    if email is None:                       # unique by default, so a test can create several citizens
        _citizen_counter[0] += 1
        email = f"citizen{_citizen_counter[0]}@example.com"
    user = get_user_model().objects.create_user(email, "S3cure-pass!", full_name="Test Citizen")
    profile = CitizenProfile.objects.create(user=user)
    for k, v in values.items():
        if v is not None:                   # None = "leave unanswered"
            setattr(profile, k, v)
    profile.save()
    return profile


def published(slug="test-scheme", **kw):
    """A published TEST scheme (fake data) with no rules unless asked."""
    from apps.schemes.models import SchemeStatus
    kw.setdefault("rules", False)
    return make_scheme(slug=slug, status=SchemeStatus.PUBLISHED, **kw)
