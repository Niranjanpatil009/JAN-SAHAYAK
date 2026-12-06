import logging
from .services import evaluate_for_profile

log = logging.getLogger(__name__)
BOOKKEEPING = {"completed", "completed_at", "updated_at"}


def recalculate_on_profile_save(sender, instance, created, update_fields=None, **kwargs):
    """Whenever a citizen saves profile answers, their eligibility is recalculated automatically."""
    if update_fields and set(update_fields) <= BOOKKEEPING:
        return                                  # only completion bookkeeping changed - no answers changed
    try:
        evaluate_for_profile(instance)
    except Exception:                           # never let an eligibility problem stop a citizen from saving their profile
        log.exception("Could not recalculate eligibility for profile %s", instance.pk)
