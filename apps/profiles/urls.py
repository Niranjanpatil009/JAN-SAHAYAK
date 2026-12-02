from django.urls import path
from . import views

urlpatterns = [
    path("dashboard/", views.dashboard, name="dashboard"),
    path("profile/", views.profile_start, name="profile"),
    path("profile/step/<int:step>/", views.profile_step, name="profile_step"),
    path("profile/export/", views.export_data, name="profile_export"),
]
