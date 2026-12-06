"""The bridge between Django (database) and the pure-Python engine:
   ORM objects  ->  engine dataclasses  ->  engine decides  ->  results saved back to the database."""
import hashlib
import json
from dataclasses import asdict

from django.db import transaction
from django.db.models import Count
from django.utils import timezone, translation
from django.utils.translation import gettext as _

from apps.profiles import spec
from apps.schemes.models import GovernmentScheme
from . import engine
from .explain import summary_text
from .models import EligibilityResult


def scope_rules(scheme):
    """A State / UT scheme is for people connected to that State. This is derived from the scheme record itself (not invented):
    live in the State - or, for Maharashtra, hold a Maharashtra domicile. The two rules form an OR-group."""
    if scheme.level == "central" or not scheme.state:
        return []
    def text(lang):
        with translation.override(lang):
            name = str(dict(spec.get("state").options)[scheme.state])
            if scheme.state == "Maharashtra":
                return _("This scheme is offered by the Government of %(state)s. You should live in %(state)s or hold a %(state)s domicile.") % {"state": name}
            return _("This scheme is offered by the Government of %(state)s. You should live in %(state)s.") % {"state": name}
    en, hi = text("en"), text("hi")
    rules = [engine.Rule(id="scope-state", field="state", operator="eq", value=scheme.state, mandatory=True, verified=True, group="scope", synthetic=True, description_en=en, description_hi=hi)]
    if scheme.state == "Maharashtra":
        rules.append(engine.Rule(id="scope-domicile", field="maharashtra_domicile", operator="eq", value="yes", mandatory=True, verified=True, group="scope", synthetic=True))
    return rules


def to_engine_scheme(scheme):
    """Reads the scheme's conditions and documents FROM THE DATABASE - nothing about any scheme is hard-coded in Python."""
    rules = scope_rules(scheme) + [engine.Rule(id=r.id, field=r.field, operator=r.operator, value=r.value, mandatory=r.is_mandatory, verified=r.is_verified, group=r.or_group,
                                               description_en=r.description_en, description_hi=r.description_hi) for r in scheme.rules.all()]
    docs = [engine.DocumentReq(code=d.doc_code, name_en=d.name_en, name_hi=d.name_hi, mandatory=d.is_mandatory) for d in scheme.documents.all()]
    return engine.Scheme(key=scheme.pk, rules=tuple(rules), documents=tuple(docs))


def profile_facts(profile):
    return engine.build_facts(profile.as_values())


def inputs_hash(es, facts, issues):
    """Fingerprint of everything this result depends on. If it changes, the stored result is out of date."""
    fields = sorted({r.field for r in es.rules if r.operator != "manual"})
    payload = {"engine": engine.ENGINE_VERSION, "facts": {f: facts.get(f) for f in fields}, "issues": {f: issues[f] for f in fields if f in issues},
               "documents": sorted(facts.get("documents") or []) if es.documents else [], "rules": [asdict(r) for r in es.rules], "required_documents": [asdict(d) for d in es.documents]}
    return hashlib.sha256(json.dumps(payload, sort_keys=True, default=str).encode()).hexdigest()


def _jsonable(obj):
    return json.loads(json.dumps(obj, default=str))      # enums / decimals -> plain JSON types


def published_schemes():
    return GovernmentScheme.objects.published().select_related("department", "category").prefetch_related("rules", "documents")


@transaction.atomic
def evaluate_for_profile(profile, force=False):
    """Checks the profile against every PUBLISHED scheme and saves the results. Unchanged results are kept unless force=True."""
    facts, issues = profile_facts(profile)
    stored = {r.scheme_id: r for r in profile.eligibility_results.all()}
    seen = set()
    for scheme in published_schemes():
        seen.add(scheme.pk)
        es = to_engine_scheme(scheme)
        digest = inputs_hash(es, facts, issues)
        old = stored.get(scheme.pk)
        if old and not force and old.inputs_hash == digest and old.engine_version == engine.ENGINE_VERSION:
            continue
        result = engine.evaluate_scheme(es, facts, issues)
        data = _jsonable(result.to_dict())
        with translation.override("en"):
            sentence = summary_text(result.summary_code, data)
        EligibilityResult.objects.update_or_create(profile=profile, scheme=scheme, defaults=dict(
            status=result.status.value, summary_code=result.summary_code, evaluated_at=timezone.now(), matched=data["matched"], failed=data["failed"],
            missing=data["missing"], manual=data["manual"], unverified=data["unverified"], documents=data["documents"], explanation=sentence,
            inputs_hash=digest, engine_version=engine.ENGINE_VERSION))
    profile.eligibility_results.exclude(scheme_id__in=seen).delete()      # schemes that are no longer published disappear from results
    return results_for(profile)


def results_for(profile):
    return profile.eligibility_results.select_related("scheme", "scheme__category", "scheme__department")


def counts(profile):
    """{'green': n, 'yellow': n, 'red': n, 'total': n} after making sure results are up to date."""
    evaluate_for_profile(profile)
    c = {"green": 0, "yellow": 0, "red": 0}
    c.update({row["status"]: row["n"] for row in profile.eligibility_results.values("status").annotate(n=Count("id"))})
    c["total"] = c["green"] + c["yellow"] + c["red"]
    return c
