from django.db.models import Q
from django.views.generic import DetailView, ListView
from apps.core.pages import PAGES, SCHEME_DETAIL
from apps.profiles import spec
from .models import CONFIRMED_STATUSES, GovernmentScheme, Level, SchemeCategory

PAGE_BY_SLUG = {p.slug: p for p in PAGES}


class SchemeListView(ListView):
    """Lists schemes citizens may see: confirmed ones first, then (clearly labelled) ones still under verification."""
    template_name = "schemes/list.html"
    context_object_name = "schemes"
    page = None
    category_slugs = None          # set by urls.py for the category pages

    def get_queryset(self):
        qs = GovernmentScheme.objects.public().select_related("department", "category")
        g = self.request.GET
        if self.category_slugs:
            qs = qs.filter(category__slug__in=self.category_slugs)
        elif g.get("category"):
            qs = qs.filter(category__slug=g["category"])
        if g.get("level") in Level.values: qs = qs.filter(level=g["level"])
        if g.get("state") in {v for v, _l in spec.get("state").options}: qs = qs.filter(state=g["state"])
        q = g.get("q", "").strip()[:100]
        if q:
            qs = qs.filter(Q(name_en__icontains=q) | Q(name_hi__icontains=q) | Q(summary_en__icontains=q) | Q(summary_hi__icontains=q))
        return qs

    def get_context_data(self, **kw):
        ctx = super().get_context_data(**kw)
        schemes = list(ctx["schemes"])
        return {**ctx, "page": self.page or PAGE_BY_SLUG["schemes"], "confirmed": [s for s in schemes if s.status in CONFIRMED_STATUSES],
                "pending": [s for s in schemes if s.status not in CONFIRMED_STATUSES], "categories": SchemeCategory.objects.all(), "levels": Level.choices,
                "states": spec.get("state").options, "fixed_category": bool(self.category_slugs), "f": self.request.GET,
                "total_confirmed": GovernmentScheme.objects.confirmed().count()}


class SchemeDetailView(DetailView):
    template_name = "schemes/detail.html"
    context_object_name = "scheme"

    def get_queryset(self):             # draft, verified-but-unpublished and archived schemes give a 404: citizens never see them
        return GovernmentScheme.objects.public().select_related("department", "category").prefetch_related("rules", "documents", "sources")

    def get_context_data(self, **kw):
        s = self.object
        return {**super().get_context_data(**kw), "page": SCHEME_DETAIL, "updates": s.updates.filter(is_visible=True)[:5],
                "mandatory_docs": [d for d in s.documents.all() if d.is_mandatory], "optional_docs": [d for d in s.documents.all() if not d.is_mandatory]}
