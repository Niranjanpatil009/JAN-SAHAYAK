from django.contrib import admin
from .models import CitizenProfile


@admin.register(CitizenProfile)
class CitizenProfileAdmin(admin.ModelAdmin):
    """Read-only: staff can see completion status but cannot edit or create citizens' personal data."""
    list_display = ("user", "state", "completed", "updated_at")
    list_filter = ("completed", "state")
    search_fields = ("user__email",)
    def get_readonly_fields(self, request, obj=None): return [f.name for f in self.model._meta.fields]
    def has_add_permission(self, request): return False
