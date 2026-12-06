"""Turns the engine's structured results into simple, translated sentences. Nothing here decides anything."""
from django.urls import reverse
from django.utils.translation import get_language, gettext as _, gettext_lazy
from apps.profiles import spec

REASONS = {
    "met": gettext_lazy("You meet this condition."),
    "not_met": gettext_lazy("You do not meet this condition."),
    "missing": gettext_lazy("We do not have your answer yet."),
    "unclear": gettext_lazy("You answered \"Not sure\" or chose not to say, so we cannot tell."),
    "pending": gettext_lazy("You have applied but have not received it yet, so we cannot count it."),
    "invalid": gettext_lazy("The saved answer could not be understood. Please check it."),
    "manual": gettext_lazy("Software cannot check this. Please confirm it yourself or with the official office."),
}
SUMMARIES = {
    "all_met": gettext_lazy("You meet every verified condition we hold for this scheme. This is only a preliminary self-check, not a government approval."),
    "blocked": gettext_lazy("You do not meet at least one verified mandatory condition, so you are probably not eligible."),
    "missing_info": gettext_lazy("We need more information from you before we can say. Update your profile and recalculate."),
    "manual_check": gettext_lazy("You meet every condition we can check automatically. A few conditions must still be confirmed by you or by the official office."),
    "unverified_rules": gettext_lazy("Some conditions of this scheme are not yet confirmed from official sources, so we cannot give a firm result."),
    "no_rules": gettext_lazy("The conditions of this scheme are not recorded in enough detail yet, so we cannot give a firm result."),
}


def summary_text(code, data=None):
    return str(SUMMARIES.get(code, ""))


def inr(n):
    """Indian digit grouping: 500000 -> ₹5,00,000"""
    n = int(round(float(n)))
    s, head, tail = str(abs(n)), str(abs(n))[:-3], str(abs(n))[-3:]
    if head:
        parts = []
        while len(head) > 2:
            parts.insert(0, head[-2:]); head = head[:-2]
        if head: parts.insert(0, head)
        s = ",".join(parts + [tail])
    return ("-" if n < 0 else "") + "₹" + s


def spec_key(field):
    return "date_of_birth" if field == "age" else field


def field_label(field):
    if field == "age":
        return _("Age (years)")
    return str(spec.get(field).label) if field in spec.BY_KEY else field


def format_value(field, value):
    if value is None or value == "":
        return _("not answered")
    if field == "age":
        return _("%(n)s years") % {"n": value}
    sf = spec.BY_KEY.get(field)
    if sf is None:
        return str(value)
    if isinstance(value, list):
        labels = dict(sf.options)
        return ", ".join(str(labels.get(v, v)) for v in value)
    if sf.options:
        return str(dict(sf.options).get(str(value), value))
    if sf.money:
        return inr(value)
    return f"{value:g}" if isinstance(value, float) else str(value)


def step_url(field):
    key = spec_key(field)
    return reverse("profile_step", args=[spec.get(key).step + 1]) if key in spec.BY_KEY else reverse("profile")


def present(item, values=None):
    """One stored condition -> everything the template needs, in the active language.
    `values` = the citizen's current profile answers: used to notice questions their profile does not show them (conditional questions)."""
    hi = (get_language() or "en")[:2] == "hi"
    description = (item.get("description_hi") if hi else "") or item.get("description_en") or ""
    members = [m for m in item["members"] if m["operator"] != "manual"]
    unknown = [m for m in members if m["outcome"] in ("missing", "unclear", "pending", "invalid")]
    hidden = [m for m in unknown if _hidden_in_profile(m["field"], values)]
    return {
        "description": description, "outcome": item["outcome"], "reason": str(REASONS[item["outcome"]]), "optional": item.get("optional", False),
        "synthetic": item.get("synthetic", False), "verified": item.get("verified", True),
        "answers": [(str(field_label(m["field"])), str(format_value(m["field"], m["actual"]))) for m in members],
        "fix": [{"label": str(field_label(m["field"])), "url": step_url(m["field"])} for m in unknown if m not in hidden],
        "hidden_question": bool(hidden),
    }


def _hidden_in_profile(field, values):
    """True when the profile form does not currently ask this question (e.g. land details for someone who is not a farmer)."""
    sf = spec.BY_KEY.get(spec_key(field))
    return bool(values is not None and sf is not None and sf.show and not spec.visible(sf, values))


def headline(result):
    """A short one-line reason for the list page."""
    if result.status == "red" and result.failed:
        first = next((c for c in result.failed if not c.get("optional")), result.failed[0])
        return present(first)["description"]
    if result.status == "yellow" and result.missing:
        return _("%(n)s answer(s) needed from you.") % {"n": len(result.missing)}
    return str(SUMMARIES.get(result.summary_code, ""))
