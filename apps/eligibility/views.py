from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.translation import gettext as _
from django.views.decorators.http import require_POST
from apps.profiles.models import CitizenProfile
from apps.schemes.models import GovernmentScheme
from . import explain, services


def _profile(user):
    p, _created = CitizenProfile.objects.get_or_create(user=user)
    p.user = user
    return p


@login_required
def find_schemes(request):
    """CHECK MY ELIGIBILITY: shows the saved results (recalculating any that are out of date) in three groups."""
    profile = _profile(request.user)
    results = list(services.evaluate_for_profile(profile))
    for r in results:
        r.headline = explain.headline(r)
    groups = {s: [r for r in results if r.status == s] for s in ("green", "yellow", "red")}
    return render(request, "eligibility/results.html", {
        "profile": profile, "groups": groups, "counts": {s: len(v) for s, v in groups.items()}, "total": len(results),
        "evaluated_at": max((r.evaluated_at for r in results), default=None)})


@login_required
@require_POST
def recalculate(request):
    services.evaluate_for_profile(_profile(request.user), force=True)
    messages.success(request, _("Your eligibility has been recalculated."))
    return redirect("find_schemes")


@login_required
def result_detail(request, slug):
    profile = _profile(request.user)
    scheme = get_object_or_404(GovernmentScheme.objects.published(), slug=slug)       # only published schemes are ever evaluated
    services.evaluate_for_profile(profile)
    result = get_object_or_404(profile.eligibility_results.select_related("scheme__department", "scheme__category"), scheme=scheme)
    values = profile.as_values()
    present = lambda items: [explain.present(i, values) for i in items]
    return render(request, "eligibility/detail.html", {
        "result": result, "scheme": scheme, "summary": explain.summary_text(result.summary_code),
        "matched": present(result.matched), "failed": present(result.failed), "missing": present(result.missing),
        "manual": present(result.manual), "unverified": present(result.unverified), "documents": result.documents,
        "profile_incomplete": not profile.completed})
