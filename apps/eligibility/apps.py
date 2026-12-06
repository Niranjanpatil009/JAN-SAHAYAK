from django.apps import AppConfig
from django.db.models.signals import post_save


class EligibilityConfig(AppConfig):
    name = "apps.eligibility"

    def ready(self):
        from apps.profiles.models import CitizenProfile
        from .signals import recalculate_on_profile_save
        post_save.connect(recalculate_on_profile_save, sender=CitizenProfile, dispatch_uid="recalculate_eligibility_on_profile_save")
