from django.conf import settings
from django.views.generic import TemplateView
from .pages import HOME_CATEGORIES, HOW_IT_WORKS, OFFICIAL_SOURCES, SCHEME_DETAIL


class HomeView(TemplateView):
    template_name = "core/home.html"

    def get_context_data(self, **kw):
        return super().get_context_data(categories=HOME_CATEGORIES, steps=HOW_IT_WORKS, **kw)


class PageView(TemplateView):
    """Serves any entry of PAGES. `page` is supplied in urls.py via as_view(page=...)."""
    page = None

    def get_template_names(self):
        return [self.page.template]

    def get_context_data(self, **kw):
        return super().get_context_data(page=self.page, official_sources=OFFICIAL_SOURCES, policy_version=settings.PRIVACY_POLICY_VERSION, **kw)


class SchemeDetailView(TemplateView):
    template_name = "core/placeholder.html"      # replaced by the real scheme page in Phase 4

    def get_context_data(self, **kw):               # kw already contains `slug` from the URL
        return super().get_context_data(page=SCHEME_DETAIL, **kw)
