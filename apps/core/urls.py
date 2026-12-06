from django.urls import path
from .pages import IMPLEMENTED, PAGES
from .views import HomeView, PageView

urlpatterns = [path("", HomeView.as_view(), name="home")]
urlpatterns += [path(f"{p.slug}/", PageView.as_view(page=p), name=p.url_name) for p in PAGES if p.slug not in IMPLEMENTED]
