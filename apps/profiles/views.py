from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import Http404, JsonResponse
from django.shortcuts import redirect, render
from django.utils.translation import gettext as _
from . import spec
from .forms import step_form_class
from .models import CitizenProfile


def _profile(user):
    p, _created = CitizenProfile.objects.get_or_create(user=user)
    p.user = user
    return p


@login_required
def dashboard(request):
    p = _profile(request.user)
    status = p.step_status()
    steps = [{"n": i + 1, "title": t, "done": status[i]} for i, (_k, t) in enumerate(spec.STEPS)]
    from apps.eligibility import services        # imported here so the profiles app does not depend on eligibility at import time
    return render(request, "profiles/dashboard.html", {"profile": p, "steps": steps, "done_count": sum(status), "total": len(status),
                                                       "percent": round(100 * sum(status) / len(status)), "eligibility": services.counts(p)})


@login_required
def profile_start(request):
    """Send the citizen to the first step that still has missing answers (or step 1 when everything is done)."""
    status = _profile(request.user).step_status()
    return redirect("profile_step", step=next((i for i, done in enumerate(status) if not done), 0) + 1)


@login_required
def profile_step(request, step):
    total = len(spec.STEPS)
    if not 1 <= step <= total:
        raise Http404
    p, i = _profile(request.user), step - 1
    Form = step_form_class(i)
    if request.method == "POST":
        form = Form(request.POST, instance=p, user=request.user)
        if form.is_valid():
            form.save()
            done = p.refresh_completion()
            if step < total:
                return redirect("profile_step", step=step + 1)
            (messages.success if done else messages.warning)(request, _("Your profile is complete.") if done else _("Saved. Some required answers are still missing - see the checklist below."))
            return redirect("dashboard")
    else:
        form = Form(instance=p, user=request.user, initial={"full_name": request.user.full_name} if i == 0 else None)
    status = p.step_status()
    stepper = [{"n": k + 1, "title": t, "done": status[k], "current": k == i, "state": ("cur" if k == i else "done" if status[k] else "")} for k, (_key, t) in enumerate(spec.STEPS)]
    return render(request, "profiles/step.html", {"form": form, "profile": p, "step": step, "total": total, "step_title": spec.STEPS[i][1],
                                                  "stepper": stepper, "percent": round(100 * step / total), "last": step == total,
                                                  "mh_districts": spec.MH_DISTRICTS})


@login_required
def export_data(request):
    """'Download my data': everything we store about the logged-in user (and only them), as JSON."""
    p, u = _profile(request.user), request.user
    data = {"account": {"email": u.email, "full_name": u.full_name, "date_joined": u.date_joined, "consent_at": u.consent_at, "consent_version": u.consent_version},
            "profile_completed": p.completed, "profile": {k: v for k, v in p.as_values().items() if k != "full_name"}}
    resp = JsonResponse(data, json_dumps_params={"ensure_ascii": False, "indent": 2})
    resp["Content-Disposition"] = 'attachment; filename="jan-sahayak-my-data.json"'
    return resp
