from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone, translation
from django.utils.translation import gettext_lazy as _
from apps.profiles import spec
from . import rules as rulelib
from .validators import validate_official_url


def pick(obj, field):
    """Returns the Hindi text when the active language is Hindi AND a translation exists, else English."""
    if (translation.get_language() or "en")[:2] == "hi":
        value = getattr(obj, f"{field}_hi", "")
        if value:
            return value
    return getattr(obj, f"{field}_en")


class Level(models.TextChoices):
    CENTRAL = "central", _("Central Government")
    STATE = "state", _("State Government")
    UT = "ut", _("Union Territory")


class SchemeStatus(models.TextChoices):
    DRAFT = "draft", _("Draft")
    VERIFICATION_PENDING = "verification_pending", _("Verification Pending")
    VERIFIED = "verified", _("Verified")
    PUBLISHED = "published", _("Published")
    CLOSED = "closed", _("Closed")
    ARCHIVED = "archived", _("Archived")


CONFIRMED_STATUSES = (SchemeStatus.PUBLISHED, SchemeStatus.CLOSED)           # citizens see these as confirmed (closed = clearly labelled)
PUBLIC_STATUSES = CONFIRMED_STATUSES + (SchemeStatus.VERIFICATION_PENDING,)   # pending ones are shown only with a prominent warning


class Localized(models.Model):
    class Meta:
        abstract = True

    def t(self, field):
        return pick(self, field)


class SchemeCategory(Localized):
    slug = models.SlugField(unique=True)
    name_en = models.CharField(max_length=100)
    name_hi = models.CharField(max_length=100, blank=True)
    sort_order = models.PositiveSmallIntegerField(default=100)

    class Meta:
        ordering = ("sort_order", "name_en")
        verbose_name_plural = "scheme categories"

    @property
    def name(self): return self.t("name")
    def __str__(self): return self.name_en


class GovernmentDepartment(Localized):
    name_en = models.CharField(max_length=200)
    name_hi = models.CharField(max_length=200, blank=True)
    level = models.CharField(max_length=10, choices=Level.choices)
    state = models.CharField(max_length=50, choices=spec.get("state").options, blank=True)
    website = models.URLField(blank=True, validators=[validate_official_url])

    class Meta:
        ordering = ("level", "name_en")
        constraints = [models.UniqueConstraint(fields=["name_en", "level", "state"], name="unique_department")]

    @property
    def name(self): return self.t("name")

    def clean(self):
        if self.level != Level.CENTRAL and not self.state:
            raise ValidationError({"state": _("State or Union Territory is required for state-level bodies.")})
        if self.level == Level.CENTRAL and self.state:
            raise ValidationError({"state": _("Leave state empty for Central Government bodies.")})

    def __str__(self): return self.name_en


class SchemeQuerySet(models.QuerySet):
    def confirmed(self): return self.filter(status__in=CONFIRMED_STATUSES)
    def published(self): return self.filter(status=SchemeStatus.PUBLISHED)
    def public(self): return self.filter(status__in=PUBLIC_STATUSES)


CONTENT_FIELDS = ("name_en", "name_hi", "summary_en", "summary_hi", "description_en", "description_hi", "level", "state", "department", "category",
                  "beneficiaries_en", "beneficiaries_hi", "eligibility_summary_en", "eligibility_summary_hi", "benefits_en", "benefits_hi",
                  "how_to_apply_en", "how_to_apply_hi", "apply_url", "guidelines_url", "deadline", "application_status")


class GovernmentScheme(Localized):
    class ApplicationStatus(models.TextChoices):
        OPEN = "open", _("Applications open")
        CLOSED = "closed", _("Applications closed")
        UPCOMING = "upcoming", _("Opening soon")
        SEASONAL = "seasonal", _("Seasonal / periodic windows")
        UNKNOWN = "unknown", _("Not confirmed - check the official portal")

    slug = models.SlugField(max_length=120, unique=True)
    name_en = models.CharField(max_length=200)
    name_hi = models.CharField(max_length=200, blank=True)
    summary_en = models.CharField(max_length=300, help_text="One sentence shown on scheme cards.")
    summary_hi = models.CharField(max_length=300, blank=True)
    description_en = models.TextField()
    description_hi = models.TextField(blank=True)

    level = models.CharField(max_length=10, choices=Level.choices)
    state = models.CharField(max_length=50, choices=spec.get("state").options, blank=True, help_text="Required for State / UT schemes; leave empty for Central.")
    department = models.ForeignKey(GovernmentDepartment, on_delete=models.PROTECT, related_name="schemes")
    category = models.ForeignKey(SchemeCategory, on_delete=models.PROTECT, related_name="schemes")

    beneficiaries_en = models.TextField(help_text="Who the scheme is for.")
    beneficiaries_hi = models.TextField(blank=True)
    eligibility_summary_en = models.TextField(help_text="Plain-language eligibility conditions (the structured rules below are what software checks).")
    eligibility_summary_hi = models.TextField(blank=True)
    benefits_en = models.TextField()
    benefits_hi = models.TextField(blank=True)
    how_to_apply_en = models.TextField(blank=True)
    how_to_apply_hi = models.TextField(blank=True)

    apply_url = models.URLField(blank=True, max_length=500, validators=[validate_official_url])
    guidelines_url = models.URLField(blank=True, max_length=500, validators=[validate_official_url])
    deadline = models.DateField(null=True, blank=True)
    application_status = models.CharField(max_length=10, choices=ApplicationStatus.choices, default=ApplicationStatus.UNKNOWN)

    status = models.CharField(max_length=25, choices=SchemeStatus.choices, default=SchemeStatus.DRAFT, db_index=True)
    verified_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    verified_at = models.DateTimeField(null=True, blank=True)
    last_verified_on = models.DateField(null=True, blank=True)
    verification_notes = models.TextField(blank=True, help_text="Internal: what was checked, what is still doubtful.")
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    last_edited_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = SchemeQuerySet.as_manager()

    class Meta:
        ordering = ("name_en",)
        permissions = [("verify_scheme", "Can verify schemes"), ("publish_scheme", "Can publish, close and archive schemes")]
        indexes = [models.Index(fields=["level", "state"]), models.Index(fields=["status", "category"])]

    # ---- display helpers
    @property
    def name(self): return self.t("name")
    @property
    def summary(self): return self.t("summary")
    @property
    def description(self): return self.t("description")
    @property
    def beneficiaries(self): return self.t("beneficiaries")
    @property
    def eligibility_summary(self): return self.t("eligibility_summary")
    @property
    def benefits(self): return self.t("benefits")
    @property
    def how_to_apply(self): return self.t("how_to_apply")
    @property
    def is_confirmed(self): return self.status == SchemeStatus.PUBLISHED
    @property
    def is_pending_public(self): return self.status == SchemeStatus.VERIFICATION_PENDING
    @property
    def lacks_hindi(self): return (translation.get_language() or "en")[:2] == "hi" and not (self.name_hi and self.description_hi)

    def __str__(self): return self.name_en

    def clean(self):
        if self.level == Level.CENTRAL and self.state:
            raise ValidationError({"state": _("Leave state empty for Central Government schemes.")})
        if self.level != Level.CENTRAL and not self.state:
            raise ValidationError({"state": _("State or Union Territory is required for state-level schemes.")})

    def verification_problems(self):
        """Everything that must be true before a scheme may be marked Verified. Empty list = ready."""
        problems = []
        for f in ("name_en", "summary_en", "description_en", "beneficiaries_en", "eligibility_summary_en", "benefits_en"):
            if not getattr(self, f).strip(): problems.append(f"{f} is empty")
        if (self.level == Level.CENTRAL) == bool(self.state): problems.append("level and state do not agree")
        if not (self.apply_url or self.guidelines_url): problems.append("add an official application URL or guidelines URL")
        if self.application_status == self.ApplicationStatus.OPEN and not self.apply_url: problems.append("applications are 'open' but there is no application URL")
        if not self.sources.exists(): problems.append("add at least one official source")
        unverified = self.rules.filter(is_verified=False).count()
        if unverified: problems.append(f"{unverified} eligibility rule(s) are not marked verified")
        return problems


class SchemeEligibilityRule(models.Model):
    scheme = models.ForeignKey(GovernmentScheme, on_delete=models.CASCADE, related_name="rules")
    field = models.CharField(max_length=40, choices=rulelib.RULE_FIELD_CHOICES)
    operator = models.CharField(max_length=10, choices=rulelib.OPERATORS)
    value = models.JSONField(null=True, blank=True, help_text='JSON: a number (450000), a list (["obc","sc"]) or two numbers for "between" ([21, 60]). Leave empty for manual checks.')
    description_en = models.CharField(max_length=300, help_text="Plain-language statement of this condition.")
    description_hi = models.CharField(max_length=300, blank=True)
    or_group = models.CharField(max_length=40, blank=True, help_text="Optional. Rules that share the same group name are OR-ed (any one is enough). Rules with no group are AND-ed.")
    is_mandatory = models.BooleanField(default=True)
    is_verified = models.BooleanField(default=False, help_text="Tick only after confirming this exact condition on an official source.")
    source = models.ForeignKey("OfficialSchemeSource", null=True, blank=True, on_delete=models.SET_NULL, related_name="rules")
    note = models.TextField(blank=True)

    class Meta:
        ordering = ("id",)

    def clean(self):
        rulelib.validate_rule(self.field, self.operator, self.value)
        if self.source_id and self.scheme_id and self.source.scheme_id != self.scheme_id:
            raise ValidationError({"source": _("The source must belong to the same scheme.")})

    @property
    def description(self): return pick(self, "description")
    def __str__(self): return f"{self.field} {self.operator} {self.value}"


class SchemeDocument(models.Model):
    scheme = models.ForeignKey(GovernmentScheme, on_delete=models.CASCADE, related_name="documents")
    doc_code = models.CharField("Matches profile document", max_length=20, choices=spec.get("documents").options, blank=True,
                                help_text="Lets the dashboard tell the citizen which documents they are missing.")
    name_en = models.CharField(max_length=200)
    name_hi = models.CharField(max_length=200, blank=True)
    is_mandatory = models.BooleanField(default=True)
    notes_en = models.CharField(max_length=300, blank=True)

    class Meta:
        ordering = ("id",)

    @property
    def name(self): return pick(self, "name")
    def __str__(self): return self.name_en


class OfficialSchemeSource(models.Model):
    class SourceType(models.TextChoices):
        PORTAL = "portal", _("Official portal")
        GUIDELINES = "guidelines", _("Guidelines / operational guidelines")
        GR = "gr", _("Government Resolution (GR)")
        NOTIFICATION = "notification", _("Notification / circular")
        FAQ = "faq", _("Official FAQ")
        PRESS = "press", _("Press Information Bureau / official release")
        PARLIAMENT = "parliament", _("Parliament reply")
        OTHER = "other", _("Other official document")

    scheme = models.ForeignKey(GovernmentScheme, on_delete=models.CASCADE, related_name="sources")
    title = models.CharField(max_length=250)
    url = models.URLField(max_length=500, validators=[validate_official_url])
    source_type = models.CharField(max_length=15, choices=SourceType.choices, default=SourceType.PORTAL)
    retrieved_on = models.DateField(default=timezone.localdate, help_text="Date this source was read.")
    note = models.TextField(blank=True, help_text="What was confirmed from this source - and what was NOT.")

    class Meta:
        ordering = ("id",)
        constraints = [models.UniqueConstraint(fields=["scheme", "url"], name="unique_source_per_scheme")]

    def __str__(self): return self.title


class SchemeUpdate(models.Model):
    class UpdateType(models.TextChoices):
        NEW = "new", _("New scheme")
        CHANGED = "changed", _("Scheme changed")
        DEADLINE = "deadline", _("Deadline")
        CLOSED = "closed", _("Scheme closed")
        OTHER = "other", _("Other")

    scheme = models.ForeignKey(GovernmentScheme, on_delete=models.CASCADE, related_name="updates")
    update_type = models.CharField(max_length=10, choices=UpdateType.choices, default=UpdateType.OTHER)
    title_en = models.CharField(max_length=200)
    title_hi = models.CharField(max_length=200, blank=True)
    body_en = models.TextField(blank=True)
    body_hi = models.TextField(blank=True)
    published_on = models.DateField(default=timezone.localdate)
    is_visible = models.BooleanField(default=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")

    class Meta:
        ordering = ("-published_on", "-id")

    @property
    def title(self): return pick(self, "title")
    @property
    def body(self): return pick(self, "body")
    def __str__(self): return self.title_en


class SchemeVerificationHistory(models.Model):
    """Append-only audit trail: who moved which scheme from which status to which, when, and why."""
    scheme = models.ForeignKey(GovernmentScheme, on_delete=models.CASCADE, related_name="history")
    from_status = models.CharField(max_length=25, choices=SchemeStatus.choices, blank=True)
    to_status = models.CharField(max_length=25, choices=SchemeStatus.choices)
    changed_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    changed_at = models.DateTimeField(default=timezone.now)
    note = models.TextField(blank=True)

    class Meta:
        ordering = ("-changed_at", "-id")
        verbose_name_plural = "scheme verification history"

    def save(self, *args, **kwargs):
        if self.pk:
            raise ValueError("Verification history is append-only and cannot be edited.")
        super().save(*args, **kwargs)

    def __str__(self): return f"{self.scheme_id}: {self.from_status} -> {self.to_status}"
