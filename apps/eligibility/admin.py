from django.contrib import admin
from .models import EligibilityResult


@admin.register(EligibilityResult)
class EligibilityResultAdmin(admin.ModelAdmin):
    """Read-only: results are produced by the engine, never edited by hand."""
    list_display = ("scheme", "status", "summary_code", "evaluated_at")
    list_filter = ("status", "summary_code", "scheme")
    def has_add_permission(self, request): return False
    def has_change_permission(self, request, obj=None): return False
    def has_delete_permission(self, request, obj=None): return request.user.is_superuser
