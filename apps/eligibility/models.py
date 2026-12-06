from django.db import models
from django.utils import timezone
from apps.profiles.models import CitizenProfile
from apps.schemes.models import GovernmentScheme


class EligibilityResult(models.Model):
    """The latest eligibility result of ONE citizen profile for ONE published scheme (re-calculated in place - history is not kept)."""
    class Status(models.TextChoices):
        GREEN = "green", "Eligible"
        YELLOW = "yellow", "Possibly eligible"
        RED = "red", "Not eligible"

    profile = models.ForeignKey(CitizenProfile, on_delete=models.CASCADE, related_name="eligibility_results")
    scheme = models.ForeignKey(GovernmentScheme, on_delete=models.CASCADE, related_name="eligibility_results")
    status = models.CharField(max_length=6, choices=Status.choices, db_index=True)
    summary_code = models.CharField(max_length=20)
    evaluated_at = models.DateTimeField(default=timezone.now)
    # Structured, language-neutral detail (rendered in English or Hindi when displayed)
    matched = models.JSONField(default=list)       # conditions the citizen meets
    failed = models.JSONField(default=list)        # verified mandatory conditions the citizen does NOT meet
    missing = models.JSONField(default=list)       # unanswered / "Not sure" / pending / invalid answers
    manual = models.JSONField(default=list)        # conditions that need a human check
    unverified = models.JSONField(default=list)    # conditions not confirmed from official sources (shown, never used to decide)
    documents = models.JSONField(default=list)     # required documents and whether the profile lists them
    explanation = models.TextField(blank=True)     # English sentence kept for audit / admin
    # Staleness detection: recalculate when the citizen's relevant answers OR the scheme's rules change
    inputs_hash = models.CharField(max_length=64)
    engine_version = models.PositiveSmallIntegerField(default=1)

    class Meta:
        ordering = ("scheme__name_en",)
        constraints = [models.UniqueConstraint(fields=["profile", "scheme"], name="one_result_per_profile_and_scheme")]
        indexes = [models.Index(fields=["profile", "status"])]

    def __str__(self):
        return f"{self.profile.user.email} / {self.scheme.slug}: {self.status}"
