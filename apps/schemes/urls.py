from django.urls import path
from .views import PAGE_BY_SLUG, SchemeDetailView, SchemeListView

CATEGORY_PAGES = {   # page slug -> scheme category slugs shown on that page
    "student-schemes": ["education-scholarships"], "business-loan-schemes": ["business-entrepreneurship", "loans-subsidies"],
    "farmer-schemes": ["agriculture"], "women-child-welfare": ["women-child-welfare"], "employment-skills": ["employment-skill-development"],
    "senior-citizen-schemes": ["senior-citizens"], "disability-social-welfare": ["disability-social-welfare"],
}
urlpatterns = [path("schemes/", SchemeListView.as_view(page=PAGE_BY_SLUG["schemes"]), name="schemes"),
               path("schemes/<slug:slug>/", SchemeDetailView.as_view(), name="scheme_detail")]
urlpatterns += [path(f"{slug}/", SchemeListView.as_view(page=PAGE_BY_SLUG[slug], category_slugs=cats), name=PAGE_BY_SLUG[slug].url_name) for slug, cats in CATEGORY_PAGES.items()]
