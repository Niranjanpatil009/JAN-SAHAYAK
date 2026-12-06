from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("i18n/", include("django.conf.urls.i18n")),     # provides the POST-only `set_language` view
    path("", include("apps.accounts.urls")),
    path("", include("apps.profiles.urls")),
    path("", include("apps.eligibility.urls")),
    path("", include("apps.schemes.urls")),
    path("api/", include("apps.schemes.api_urls")),
    path("", include("apps.core.urls")),
]
