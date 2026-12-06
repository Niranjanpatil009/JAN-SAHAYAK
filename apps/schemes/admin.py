from django.contrib import admin, messages
from django.core.exceptions import PermissionDenied
from django.utils.html import format_html
from django.utils.translation import gettext_lazy as _
from . import workflow
from .models import (CONTENT_FIELDS, GovernmentDepartment, GovernmentScheme, OfficialSchemeSource, SchemeCategory, SchemeDocument,
                     SchemeEligibilityRule, SchemeStatus as S, SchemeUpdate, SchemeVerificationHistory)

BADGE = {S.DRAFT: "#6c757d", S.VERIFICATION_PENDING: "#b7791f", S.VERIFIED: "#0b6bcb", S.PUBLISHED: "#138808", S.CLOSED: "#8a1c1c", S.ARCHIVED: "#444"}


class RuleInline(admin.StackedInline):
    model = SchemeEligibilityRule
    extra = 0
    fields = (("field", "operator", "value"), "or_group", "description_en", "description_hi", ("is_mandatory", "is_verified", "source"), "note")

    def formfield_for_foreignkey(self, db_field, request, **kw):
        if db_field.name == "source":                   # only offer sources of THIS scheme
            scheme_id = request.resolver_match.kwargs.get("object_id")
            kw["queryset"] = OfficialSchemeSource.objects.filter(scheme_id=scheme_id) if scheme_id else OfficialSchemeSource.objects.none()
        return super().formfield_for_foreignkey(db_field, request, **kw)


class DocumentInline(admin.TabularInline):
    model = SchemeDocument
    extra = 0


class SourceInline(admin.StackedInline):
    model = OfficialSchemeSource
    extra = 0
    fields = ("title", "url", "source_type", "retrieved_on", "note")


class UpdateInline(admin.StackedInline):
    model = SchemeUpdate
    extra = 0
    exclude = ("created_by",)


class HistoryInline(admin.TabularInline):
    model = SchemeVerificationHistory
    extra = 0
    can_delete = False
    fields = readonly_fields = ("changed_at", "from_status", "to_status", "changed_by", "note")
    def has_add_permission(self, request, obj=None): return False
    def has_change_permission(self, request, obj=None): return False


@admin.register(SchemeCategory)
class SchemeCategoryAdmin(admin.ModelAdmin):
    list_display = ("name_en", "name_hi", "slug", "sort_order")
    prepopulated_fields = {"slug": ("name_en",)}


@admin.register(GovernmentDepartment)
class GovernmentDepartmentAdmin(admin.ModelAdmin):
    list_display = ("name_en", "level", "state", "website")
    list_filter = ("level", "state")
    search_fields = ("name_en", "name_hi")


@admin.register(GovernmentScheme)
class GovernmentSchemeAdmin(admin.ModelAdmin):
    list_display = ("name_en", "level", "state", "category", "status_badge", "application_status", "last_verified_on")
    list_filter = ("status", "level", "state", "category", "application_status")
    search_fields = ("name_en", "name_hi", "slug", "summary_en")
    prepopulated_fields = {"slug": ("name_en",)}
    inlines = [SourceInline, RuleInline, DocumentInline, UpdateInline, HistoryInline]
    readonly_fields = ("status", "verified_by", "verified_at", "last_verified_on", "created_by", "last_edited_by", "created_at", "updated_at")
    fieldsets = (
        (_("Identity"), {"fields": ("name_en", "name_hi", "slug", "summary_en", "summary_hi")}),
        (_("Classification"), {"fields": ("level", "state", "department", "category")}),
        (_("English content"), {"fields": ("description_en", "beneficiaries_en", "eligibility_summary_en", "benefits_en", "how_to_apply_en")}),
        (_("Hindi content (optional - English is shown where Hindi is empty)"), {"classes": ("collapse",),
            "fields": ("description_hi", "beneficiaries_hi", "eligibility_summary_hi", "benefits_hi", "how_to_apply_hi")}),
        (_("Official links and dates"), {"fields": ("apply_url", "guidelines_url", "deadline", "application_status")}),
        (_("Verification (changed only through the workflow actions above the list)"), {"fields": ("status", "verified_by", "verified_at", "last_verified_on", "verification_notes", "created_by", "last_edited_by", "created_at", "updated_at")}),
    )
    actions = ["submit_for_verification", "mark_verified", "publish", "close", "send_back_to_draft", "archive", "restore_from_archive"]

    @admin.display(description=_("Status"), ordering="status")
    def status_badge(self, obj):
        return format_html('<b style="color:#fff;background:{};padding:2px 9px;border-radius:10px;font-size:11px">{}</b>', BADGE[obj.status], obj.get_status_display())

    # ---- permissions (Django admin hides an action when its has_<x>_permission returns False)
    def has_verify_permission(self, request): return request.user.has_perm("schemes.verify_scheme")
    def has_publish_permission(self, request): return request.user.has_perm("schemes.publish_scheme")
    def has_delete_permission(self, request, obj=None): return request.user.is_superuser      # normal staff archive instead of deleting
    def get_actions(self, request):
        actions = super().get_actions(request)
        actions.pop("delete_selected", None)
        return actions

    # ---- saving: remember who wrote/edited; a verified or published scheme that is edited goes back to Verification Pending
    def save_model(self, request, obj, form, change):
        if not change:
            obj.created_by = request.user
        obj.last_edited_by = request.user
        super().save_model(request, obj, form, change)

    def save_related(self, request, form, formsets, change):
        super().save_related(request, form, formsets, change)
        obj = form.instance
        content_changed = change and (bool(set(form.changed_data) & set(CONTENT_FIELDS)) or any(fs.has_changed() for fs in formsets if fs.model is not SchemeVerificationHistory))
        if content_changed and obj.status in (S.VERIFIED, S.PUBLISHED):
            workflow.transition(obj, S.VERIFICATION_PENDING, request.user, "Content was edited after verification - it must be verified again.", system=True)
            self.message_user(request, _("Because the content changed, this scheme is back at 'Verification Pending' and is no longer shown as confirmed."), messages.WARNING)

    def _apply(self, request, queryset, target, note):
        done = 0
        for scheme in queryset:
            try:
                workflow.transition(scheme, target, request.user, note)
                done += 1
            except PermissionDenied as e:
                self.message_user(request, f"{scheme.name_en}: {e}", messages.ERROR)
            except workflow.WorkflowError as e:
                detail = "; ".join(e.problems)
                self.message_user(request, f"{scheme.name_en}: {e}" + (f" ({detail})" if detail else ""), messages.ERROR)
        if done:
            self.message_user(request, _("%(n)s scheme(s) moved to '%(s)s'.") % {"n": done, "s": S(target).label}, messages.SUCCESS)

    @admin.action(description=_("1. Submit for verification"))
    def submit_for_verification(self, request, queryset): self._apply(request, queryset, S.VERIFICATION_PENDING, "Submitted for verification")

    @admin.action(description=_("2. Mark as VERIFIED (checks the verification checklist)"), permissions=["verify"])
    def mark_verified(self, request, queryset): self._apply(request, queryset, S.VERIFIED, "Verified against the official sources listed")

    @admin.action(description=_("3. PUBLISH verified schemes"), permissions=["publish"])
    def publish(self, request, queryset): self._apply(request, queryset, S.PUBLISHED, "Published")

    @admin.action(description=_("Close (applications ended / scheme discontinued)"), permissions=["publish"])
    def close(self, request, queryset): self._apply(request, queryset, S.CLOSED, "Closed")

    @admin.action(description=_("Send back to Draft"))
    def send_back_to_draft(self, request, queryset): self._apply(request, queryset, S.DRAFT, "Sent back to draft")

    @admin.action(description=_("Archive (hide from citizens)"), permissions=["publish"])
    def archive(self, request, queryset): self._apply(request, queryset, S.ARCHIVED, "Archived")

    @admin.action(description=_("Restore archived scheme to Draft"), permissions=["publish"])
    def restore_from_archive(self, request, queryset): self._apply(request, queryset, S.DRAFT, "Restored from archive")


@admin.register(SchemeVerificationHistory)
class SchemeVerificationHistoryAdmin(admin.ModelAdmin):
    """Read-only audit trail."""
    list_display = ("changed_at", "scheme", "from_status", "to_status", "changed_by")
    list_filter = ("to_status",)
    def has_add_permission(self, request): return False
    def has_change_permission(self, request, obj=None): return False
    def has_delete_permission(self, request, obj=None): return False
