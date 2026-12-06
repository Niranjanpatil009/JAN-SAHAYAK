"""Turns the citizen's saved profile answers into clean 'facts' for the rules."""
from datetime import date, datetime
from decimal import Decimal


def build_facts(values, today=None):
    """values: dict of profile answers (date_of_birth may be a date). Returns (facts, issues).
    facts  = cleaned answers plus a computed 'age';   issues = {field: 'invalid'} for answers that cannot be trusted.
    Blank answers become None (= missing). Nothing is ever guessed or defaulted."""
    today = today or date.today()
    facts, issues = {}, {}
    for key, v in (values or {}).items():
        if isinstance(v, Decimal):
            v = float(v)
        elif isinstance(v, str):
            v = v.strip() or None
        elif isinstance(v, (list, tuple)):
            v = list(v) or None
        if isinstance(v, (int, float)) and not isinstance(v, bool) and v < 0:
            issues[key] = "invalid"                           # a negative income / land size / count is not believable
        facts[key] = v
    dob = facts.get("date_of_birth")
    if isinstance(dob, str):
        try:
            dob = datetime.strptime(dob, "%Y-%m-%d").date()
        except ValueError:
            dob, issues["age"] = None, "invalid"
    if isinstance(dob, datetime):
        dob = dob.date()
    if isinstance(dob, date):
        age = today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))
        if 0 <= age <= 120:
            facts["age"] = age
        else:
            facts["age"], issues["age"] = None, "invalid"     # born in the future / over 120 years ago
    else:
        facts.setdefault("age", None)
    return facts, issues
