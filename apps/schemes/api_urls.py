from django.urls import path
from . import api

urlpatterns = [
    path("schemes/", api.SchemeListAPI.as_view(), name="api_scheme_list"),
    path("schemes/<slug:slug>/", api.SchemeDetailAPI.as_view(), name="api_scheme_detail"),
    path("categories/", api.CategoryListAPI.as_view(), name="api_category_list"),
]
