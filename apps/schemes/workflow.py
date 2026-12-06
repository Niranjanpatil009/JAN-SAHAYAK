"""The scheme verification workflow:  Draft -> Verification Pending -> Verified -> Published -> Closed / Archived.
Every status change goes through transition(): it checks the allowed path, the user's permission, the verification checklist,
the optional maker-checker rule, and writes an audit-trail row - all in one database transaction."""
from django.conf import settings
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.utils import timezone
from .models import SchemeStatus as S, SchemeVerificationHistory

ALLOWED = {
    S.DRAFT: {S.VERIFICATION_PENDING, S.ARCHIVED},
    S.VERIFICATION_PENDING: {S.VERIFIED, S.DRAFT, S.ARCHIVED},
    S.VERIFIED: {S.PUBLISHED, S.VERIFICATION_PENDING, S.ARCHIVED},
    S.PUBLISHED: {S.CLOSED, S.VERIFICATION_PENDING, S.ARCHIVED},
    S.CLOSED: {S.VERIFICATION_PENDING, S.ARCHIVED},          # re-opening a closed scheme requires fresh verification
    S.ARCHIVED: {S.DRAFT},
}
PERMISSION_FOR = {S.DRAFT: "schemes.change_governmentscheme", S.VERIFICATION_PENDING: "schemes.change_governmentscheme",
                  S.VERIFIED: "schemes.verify_scheme", S.PUBLISHED: "schemes.publish_scheme", S.CLOSED: "schemes.publish_scheme", S.ARCHIVED: "schemes.publish_scheme"}


class WorkflowError(Exception):
    """A status change was refused for a business reason (not allowed path, checklist failed, maker-checker)."""
    def __init__(self, message, problems=None):
        super().__init__(message)
        self.problems = problems or []


def available_transitions(scheme, user):
    return [to for to in ALLOWED[scheme.status] if user.has_perm(PERMISSION_FOR[to])]


@transaction.atomic
def transition(scheme, to_status, user=None, note="", system=False):
    """Moves `scheme` to `to_status`. `system=True` (used only by the seed command) skips permission and maker-checker checks."""
    to_status = S(to_status)
    frm = S(scheme.status)
    if to_status not in ALLOWED[frm]:
        raise WorkflowError(f"A scheme cannot go from '{frm.label}' to '{to_status.label}'.")
    if not system:
        if user is None or not user.has_perm(PERMISSION_FOR[to_status]):
            raise PermissionDenied(f"You do not have permission to move a scheme to '{to_status.label}'.")
    if to_status == S.VERIFIED:
        problems = scheme.verification_problems()
        if problems:
            raise WorkflowError("The verification checklist is not complete.", problems)
        if not system and settings.SCHEME_MAKER_CHECKER and user.pk in {scheme.created_by_id, scheme.last_edited_by_id}:
            raise WorkflowError("Maker-checker rule: you wrote or edited this scheme, so someone else must verify it.")
        scheme.verified_by, scheme.verified_at, scheme.last_verified_on = (None if system else user), timezone.now(), timezone.localdate()
    elif to_status in (S.DRAFT, S.VERIFICATION_PENDING):
        scheme.verified_by = scheme.verified_at = scheme.last_verified_on = None   # no longer verified; history keeps the record
    scheme.status = to_status
    scheme.save(update_fields=["status", "verified_by", "verified_at", "last_verified_on", "updated_at"])
    SchemeVerificationHistory.objects.create(scheme=scheme, from_status=frm, to_status=to_status, changed_by=None if system else user, note=note)
    return scheme
