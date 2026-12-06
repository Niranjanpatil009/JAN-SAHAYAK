from django.urls import path
from . import views

urlpatterns = [
    path("find-schemes/", views.find_schemes, name="find_schemes"),
    path("find-schemes/recalculate/", views.recalculate, name="eligibility_recalculate"),     # must come before the <slug> route
    path("find-schemes/<slug:slug>/", views.result_detail, name="eligibility_detail"),
]
