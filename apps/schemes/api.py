"""Read-only public API for schemes. Only published schemes are returned unless the caller explicitly asks for more
(?include_closed=true, ?include_unverified=true) - and unverified ones are always flagged is_verified=false with a notice.

IMPORTANT: age/income/occupation/education/gender/caste filters here are NARROWING filters, not eligibility decisions. A scheme is hidden only
when one of its VERIFIED, MANDATORY rules definitely rejects the value. Schemes with no rule on that field stay in the list.
The real eligibility engine (green / yellow / red with reasons) is Phase 5."""
from django.db.models import Count, Q
from django.utils import translation
from rest_framework import serializers
from rest_framework.generics import ListAPIView, RetrieveAPIView
from rest_framework.response import Response
from rest_framework.views import APIView
from apps.profiles import spec
from . import rules as rulelib
from .models import GovernmentScheme, Level, SchemeCategory, SchemeEligibilityRule, SchemeStatus
from .serializers import CategorySerializer, SchemeDetailSerializer, SchemeListSerializer

TRUE = {"1", "true", "yes", "on"}
CHOICE_PARAMS = {"occupation": "occupation", "education": "education_level", "gender": "gender", "caste_category": "caste_category"}


def _bad(param, message):
    raise serializers.ValidationError({param: message})


class LanguageMixin:
    def dispatch(self, request, *args, **kwargs):
        lang = request.GET.get("lang")
        if lang in ("en", "hi"):                         # ?lang=hi returns Hindi text where a translation exists
            with translation.override(lang):              # ...for this request only: the previous language is restored afterwards
                return super().dispatch(request, *args, **kwargs)
        return super().dispatch(request, *args, **kwargs)


class SchemeQueryMixin(LanguageMixin):
    def visible_statuses(self):
        p = self.request.query_params
        statuses = [SchemeStatus.PUBLISHED]
        if p.get("include_closed", "").lower() in TRUE: statuses.append(SchemeStatus.CLOSED)
        if p.get("include_unverified", "").lower() in TRUE: statuses.append(SchemeStatus.VERIFICATION_PENDING)
        return statuses

    def get_queryset(self):
        qs = GovernmentScheme.objects.filter(status__in=self.visible_statuses()).select_related("department", "category")
        p = self.request.query_params
        if p.get("state"):
            if p["state"] not in {v for v, _l in spec.get("state").options}: _bad("state", "Unknown State or Union Territory name.")
            qs = qs.filter(state=p["state"])
        if p.get("level"):
            if p["level"] not in Level.values: _bad("level", f"Must be one of: {', '.join(Level.values)}.")
            qs = qs.filter(level=p["level"])
        if p.get("category"):
            if not SchemeCategory.objects.filter(slug=p["category"]).exists(): _bad("category", "Unknown category slug.")
            qs = qs.filter(category__slug=p["category"])
        if p.get("q"):
            q = p["q"][:100]
            qs = qs.filter(Q(name_en__icontains=q) | Q(name_hi__icontains=q) | Q(summary_en__icontains=q) | Q(summary_hi__icontains=q))
        return self.narrow(qs, p)

    def narrow(self, qs, p):
        values = {}
        for param, field, lo, hi in (("age", "age", 0, 120), ("income", "annual_family_income", 0, 10**9)):
            if p.get(param) not in (None, ""):
                try: n = int(p[param])
                except ValueError: _bad(param, "Must be a whole number.")
                if not lo <= n <= hi: _bad(param, f"Must be between {lo} and {hi}.")
                values[field] = n
        for param, field in CHOICE_PARAMS.items():
            if p.get(param):
                if p[param] not in {v for v, _l in spec.get(field).options}: _bad(param, "Unknown value for this field.")
                values[field] = p[param]
        if not values:
            return qs
        rejected = set()
        for r in SchemeEligibilityRule.objects.filter(scheme__in=qs, is_verified=True, is_mandatory=True, field__in=values.keys()):
            if rulelib.evaluate_rule(r.field, r.operator, r.value, values[r.field]) is False:
                rejected.add(r.scheme_id)
        return qs.exclude(pk__in=rejected)


class SchemeListAPI(SchemeQueryMixin, ListAPIView):
    serializer_class = SchemeListSerializer


class SchemeDetailAPI(SchemeQueryMixin, RetrieveAPIView):
    serializer_class = SchemeDetailSerializer
    lookup_field = "slug"

    def get_queryset(self):            # filters other than visibility do not apply to a direct lookup
        return GovernmentScheme.objects.filter(status__in=self.visible_statuses()).select_related("department", "category").prefetch_related("rules", "documents", "sources")


class CategoryListAPI(LanguageMixin, APIView):
    def get(self, request):
        cats = SchemeCategory.objects.annotate(n=Count("schemes", filter=Q(schemes__status=SchemeStatus.PUBLISHED)))
        return Response([{**CategorySerializer(c).data, "published_schemes": c.n} for c in cats])
