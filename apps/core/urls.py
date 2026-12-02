from django.urls import path
from .pages import IMPLEMENTED, PAGES
from .views import HomeView, PageView, SchemeDetailView

urlpatterns = [path("", HomeView.as_view(), name="home"),
               path("schemes/<slug:slug>/", SchemeDetailView.as_view(), name="scheme_detail")]
urlpatterns += [path(f"{p.slug}/", PageView.as_view(page=p), name=p.url_name) for p in PAGES if p.slug not in IMPLEMENTED]
