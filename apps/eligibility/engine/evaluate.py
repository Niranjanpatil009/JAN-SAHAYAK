"""The decision logic.   condition outcomes  ->  one of three statuses.

Rules of the game (all covered by tests):
  * Only VERIFIED, MANDATORY conditions can decide.  A verified mandatory condition that is NOT met  => RED.
  * Anything we cannot confirm (missing / "Not sure" / pending / invalid / manual check / unverified rule)  => YELLOW, never GREEN.
  * GREEN needs at least one verified mandatory condition, and ALL of them met, and nothing left to confirm.
  * Optional conditions are reported but never change the status.
  * Document availability never changes the status (holding a paper is not proof of eligibility)."""
from .operators import apply_operator
from .types import (ConditionResult, DocumentCheck, EvaluationResult, MemberResult, Outcome, Rule, Status)

UNKNOWN_VALUES = {"unsure"}                                   # "Not sure" answers: neither a match nor a mismatch
UNKNOWN_BY_FIELD = {"caste_category": {"other"}}              # "Other / prefer not to say"
PENDING_VALUES = {"applied"}                                  # "Applied, not received yet"
PENDING_FIELDS = {"caste_cert", "caste_validity", "ncl_cert", "ews_cert", "income_cert", "udid_available", "farmer_registration", "bocw_registered"}


def _mentioned(rule, actual):
    """True when the rule itself names this answer (e.g. a rule that accepts 'applied' certificates)."""
    exp = rule.value if isinstance(rule.value, (list, tuple)) else [rule.value]
    return str(actual) in [str(e) for e in exp]


def evaluate_rule(rule, facts, issues=None):
    """Checks ONE rule. Never assumes anything: a blank, unsure, pending or invalid answer is never treated as a match."""
    issues = issues or {}
    base = dict(rule_id=rule.id, field=rule.field, operator=rule.operator, expected=rule.value)
    if rule.operator == "manual":
        return MemberResult(actual=None, outcome=Outcome.MANUAL, **base)
    actual = facts.get(rule.field)
    if rule.field in issues:
        return MemberResult(actual=actual, outcome=Outcome.INVALID, **base)
    if actual is None or actual == "" or actual == []:
        return MemberResult(actual=None, outcome=Outcome.MISSING, **base)
    if isinstance(actual, str) and not _mentioned(rule, actual):
        if actual in UNKNOWN_VALUES or actual in UNKNOWN_BY_FIELD.get(rule.field, ()):
            return MemberResult(actual=actual, outcome=Outcome.UNCLEAR, **base)
        if actual in PENDING_VALUES and rule.field in PENDING_FIELDS:
            return MemberResult(actual=actual, outcome=Outcome.PENDING, **base)
    try:
        ok = apply_operator(rule.operator, rule.value, actual)
    except (ValueError, TypeError, IndexError):
        return MemberResult(actual=actual, outcome=Outcome.INVALID, **base)
    return MemberResult(actual=actual, outcome=Outcome.MET if ok else Outcome.NOT_MET, **base)


_WEAKNESS_ORDER = [Outcome.MISSING, Outcome.INVALID, Outcome.UNCLEAR, Outcome.PENDING, Outcome.MANUAL]


def _combine_or(members):
    """OR-group: any member MET => MET. All NOT_MET => NOT_MET. Otherwise we cannot tell, so report the most blocking uncertainty."""
    outcomes = [m.outcome for m in members]
    if Outcome.MET in outcomes:
        return Outcome.MET
    if all(o == Outcome.NOT_MET for o in outcomes):
        return Outcome.NOT_MET
    return next(o for o in _WEAKNESS_ORDER if o in outcomes)


def evaluate_condition(rules, facts, issues=None):
    """A condition = one rule, or several rules OR-ed together (same `group`)."""
    members = [evaluate_rule(r, facts, issues) for r in rules]
    outcome = members[0].outcome if len(members) == 1 else _combine_or(members)
    descs_en = [r.description_en for r in rules if r.description_en]
    descs_hi = [r.description_hi or r.description_en for r in rules if r.description_en]
    return ConditionResult(
        ids=[r.id for r in rules], fields=[r.field for r in rules], operator=rules[0].operator if len(rules) == 1 else "any", outcome=outcome,
        mandatory=any(r.mandatory for r in rules), verified=all(r.verified for r in rules), synthetic=any(r.synthetic for r in rules),
        description_en=(" OR ".join(descs_en) if len(rules) > 1 else (descs_en[0] if descs_en else "")),
        description_hi=(" या ".join(descs_hi) if len(rules) > 1 else (descs_hi[0] if descs_hi else "")), members=members,
        optional=not any(r.mandatory for r in rules))


def _group(rules):
    """Ungrouped rules stand alone (AND); rules sharing a group name become one OR-condition."""
    conditions, by_group = [], {}
    for r in rules:
        if r.group:
            if r.group not in by_group:
                by_group[r.group] = []
                conditions.append(by_group[r.group])
            by_group[r.group].append(r)
        else:
            conditions.append([r])
    return conditions


def check_documents(documents, owned_codes):
    """For display only. 'have' = ticked in the profile; 'not_listed' = not ticked; 'manual' = cannot be matched automatically."""
    owned = set(owned_codes or [])
    out = []
    for d in documents:
        state = "manual" if not d.code else ("have" if d.code in owned else "not_listed")
        out.append(DocumentCheck(code=d.code, name_en=d.name_en, name_hi=d.name_hi or d.name_en, mandatory=d.mandatory, state=state))
    return out


def evaluate_scheme(scheme, facts, issues=None):
    results = [evaluate_condition(c, facts, issues) for c in _group(scheme.rules)]
    r = EvaluationResult(status=Status.YELLOW, summary_code="no_rules", documents=check_documents(scheme.documents, facts.get("documents")))
    deciding = 0
    for c in results:
        if not c.verified:
            if c.mandatory:
                r.unverified.append(c)                  # shown, never used to decide - and it stops the result from being GREEN
            # an optional AND unverified condition is simply ignored: it can neither help nor hurt
        elif not c.mandatory:
            if c.outcome in (Outcome.MET, Outcome.NOT_MET):
                (r.matched if c.outcome == Outcome.MET else r.failed).append(c)      # informative only (c.optional is True)
        else:
            deciding += 1
            if c.outcome == Outcome.MET:
                r.matched.append(c)
            elif c.outcome == Outcome.NOT_MET:
                r.failed.append(c)
            elif c.outcome == Outcome.MANUAL:
                r.manual.append(c)
            else:
                r.missing.append(c)                     # missing / unclear / pending / invalid
    blocking = [c for c in r.failed if not c.optional]
    if blocking:
        r.status, r.summary_code = Status.RED, "blocked"
    elif deciding == 0:
        r.status, r.summary_code = Status.YELLOW, ("unverified_rules" if r.unverified else "no_rules")
    elif r.missing:
        r.status, r.summary_code = Status.YELLOW, "missing_info"
    elif r.manual:
        r.status, r.summary_code = Status.YELLOW, "manual_check"
    elif r.unverified:
        r.status, r.summary_code = Status.YELLOW, "unverified_rules"
    else:
        r.status, r.summary_code = Status.GREEN, "all_met"
    return r
