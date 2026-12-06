"""PURE engine tests: no database, no Django. All schemes here are TEST DATA - not real schemes."""
import ast, itertools, json
from datetime import date
from pathlib import Path
import pytest
from apps.eligibility.engine import (DocumentReq, Outcome, Rule, Scheme, Status, apply_operator, build_facts, check_documents, evaluate_rule, evaluate_scheme)

TODAY = date(2026, 12, 3)


def R(id, field, op, value=None, mandatory=True, verified=True, group="", **kw):
    return Rule(id, field, op, value, mandatory, verified, group, **kw)


def run(rules, values=None, docs=()):
    facts, issues = build_facts(values or {}, TODAY)
    return evaluate_scheme(Scheme("t", tuple(rules), tuple(docs)), facts, issues)


def one(rule, values):
    facts, issues = build_facts(values, TODAY)
    return evaluate_rule(rule, facts, issues).outcome


# ---------------------------------------------------------------- operators: minimum, maximum, exact, multiple values, ranges
@pytest.mark.parametrize("op,expected,actual,result", [
    ("gte", 18, 18, True), ("gte", 18, 17, False), ("gte", 18, 17.99, False), ("lte", 450000, 450000, True), ("lte", 450000, 450001, False),
    ("between", [21, 60], 21, True), ("between", [21, 60], 60, True), ("between", [21, 60], 20, False), ("between", [21, 60], 61, False),
    ("eq", "female", "female", True), ("eq", "female", "male", False), ("ne", "landless", "owner", True), ("ne", "landless", "landless", False),
    ("in", ["farmer", "artisan"], "artisan", True), ("in", ["farmer"], "student", False), ("not_in", ["govt_job"], "farmer", True), ("not_in", ["govt_job"], "govt_job", False),
    ("eq", 5, 5.0, True), ("eq", 5, "5", True), ("in", [1, 2, 3], 2, True), ("in", [1, 2, 3], 4, False), ("gte", 1.5, "2", True)])
def test_operators(op, expected, actual, result):
    assert apply_operator(op, expected, actual) is result


@pytest.mark.parametrize("op,expected,actual", [("gte", 18, "abc"), ("lte", 5, True), ("between", [1, 2], None), ("eq", 5, "five"), ("in", [1, 2], "x"), ("frobnicate", 1, 1)])
def test_operators_refuse_values_they_cannot_compare(op, expected, actual):
    with pytest.raises(ValueError): apply_operator(op, expected, actual)


# ---------------------------------------------------------------- facts: age, cleaning, invalid information
def test_age_is_calculated_from_date_of_birth():
    for dob, age in [(date(2000, 12, 3), 26), (date(2000, 12, 4), 25), (date(2008, 12, 3), 18), (date(2008, 12, 4), 17), (date(2000, 2, 29), 26)]:
        assert build_facts({"date_of_birth": dob}, TODAY)[0]["age"] == age, dob


def test_future_or_impossible_birth_dates_are_flagged_invalid_not_guessed():
    for dob in (date(2999, 1, 1), date(1800, 1, 1), "not-a-date"):
        facts, issues = build_facts({"date_of_birth": dob}, TODAY)
        assert facts["age"] is None and issues["age"] == "invalid"


def test_missing_birth_date_means_missing_age_not_invalid():
    facts, issues = build_facts({}, TODAY)
    assert facts["age"] is None and "age" not in issues


def test_facts_cleaning():
    from decimal import Decimal
    facts, issues = build_facts({"land_acres": Decimal("2.50"), "state": "  Maharashtra ", "district": "   ", "documents": [], "annual_family_income": -5, "date_of_birth": "1990-01-01"}, TODAY)
    assert facts["land_acres"] == 2.5 and facts["state"] == "Maharashtra" and facts["district"] is None and facts["documents"] is None and facts["age"] == 36
    assert issues == {"annual_family_income": "invalid"}


# ---------------------------------------------------------------- a single condition
def test_single_rule_outcomes():
    income = R(1, "annual_family_income", "lte", 450000)
    assert one(income, {"annual_family_income": 400000}) == Outcome.MET
    assert one(income, {"annual_family_income": 500000}) == Outcome.NOT_MET
    assert one(income, {}) == Outcome.MISSING and one(income, {"annual_family_income": None}) == Outcome.MISSING
    assert one(income, {"annual_family_income": -1}) == Outcome.INVALID                # negative income cannot be trusted
    assert one(income, {"annual_family_income": "lots"}) == Outcome.INVALID           # wrong type
    assert one(R(2, "other", "manual"), {}) == Outcome.MANUAL


def test_not_sure_is_never_a_match_and_never_a_mismatch():
    assert one(R(1, "bpl", "eq", "yes"), {"bpl": "unsure"}) == Outcome.UNCLEAR
    assert one(R(1, "bpl", "ne", "yes"), {"bpl": "unsure"}) == Outcome.UNCLEAR         # even 'not equal' must not assume
    assert one(R(1, "bpl", "in", ["no", "yes"]), {"bpl": "unsure"}) == Outcome.UNCLEAR
    assert one(R(1, "maharashtra_domicile", "eq", "yes"), {"maharashtra_domicile": "unsure"}) == Outcome.UNCLEAR
    assert one(R(1, "caste_category", "in", ["sc", "st"]), {"caste_category": "other"}) == Outcome.UNCLEAR     # "prefer not to say"
    assert one(R(1, "caste_category", "in", ["sc", "st"]), {"caste_category": "obc"}) == Outcome.NOT_MET


def test_certificate_applied_but_not_received_is_pending_unless_the_scheme_accepts_it():
    assert one(R(1, "caste_cert", "eq", "yes"), {"caste_cert": "applied"}) == Outcome.PENDING
    assert one(R(1, "caste_cert", "in", ["yes", "applied"]), {"caste_cert": "applied"}) == Outcome.MET
    assert one(R(1, "caste_cert", "eq", "yes"), {"caste_cert": "no"}) == Outcome.NOT_MET
    assert one(R(1, "caste_cert", "eq", "yes"), {"caste_cert": "yes"}) == Outcome.MET


def test_a_rule_that_names_unsure_explicitly_is_compared_normally():
    assert one(R(1, "bpl", "eq", "unsure"), {"bpl": "unsure"}) == Outcome.MET


def test_age_rules_at_the_boundary():
    adult = R(1, "age", "gte", 18)
    assert one(adult, {"date_of_birth": date(2008, 12, 4)}) == Outcome.NOT_MET           # 17 years, one day before the 18th birthday
    assert one(adult, {"date_of_birth": date(2008, 12, 3)}) == Outcome.MET               # exactly 18 today
    assert one(adult, {"date_of_birth": date(2999, 1, 1)}) == Outcome.INVALID
    assert one(adult, {}) == Outcome.MISSING


def test_family_income_and_personal_income_are_never_confused():
    family = R(1, "annual_family_income", "lte", 450000)
    assert one(family, {"monthly_personal_income": 1000}) == Outcome.MISSING             # personal income is NOT a substitute
    assert one(R(2, "monthly_personal_income", "lte", 5000), {"annual_family_income": 100}) == Outcome.MISSING
    assert one(family, {"annual_family_income": 900000, "monthly_personal_income": 100}) == Outcome.NOT_MET


# ---------------------------------------------------------------- the three results
def test_green_when_every_verified_mandatory_condition_is_met():
    r = run([R(1, "age", "gte", 18), R(2, "annual_family_income", "lte", 450000), R(3, "gender", "eq", "female")],
            {"date_of_birth": date(2000, 1, 1), "annual_family_income": 300000, "gender": "female"})
    assert r.status == Status.GREEN and r.summary_code == "all_met" and len(r.matched) == 3 and not (r.failed or r.missing or r.manual or r.unverified)


def test_red_when_one_verified_mandatory_condition_fails_even_if_others_are_missing_or_met():
    r = run([R(1, "age", "gte", 18), R(2, "annual_family_income", "lte", 450000), R(3, "gender", "eq", "female")], {"date_of_birth": date(2000, 1, 1), "annual_family_income": 900000})
    assert r.status == Status.RED and r.summary_code == "blocked" and [c.ids for c in r.failed] == [[2]] and len(r.matched) == 1 and len(r.missing) == 1


def test_yellow_when_information_is_missing():
    r = run([R(1, "age", "gte", 18), R(2, "gender", "eq", "female")], {"date_of_birth": date(2000, 1, 1)})
    assert r.status == Status.YELLOW and r.summary_code == "missing_info" and [c.fields for c in r.missing] == [["gender"]]


def test_yellow_for_manual_checks_even_when_everything_else_matches():
    r = run([R(1, "age", "gte", 18), R(2, "other", "manual", description_en="Not in an excluded group")], {"date_of_birth": date(2000, 1, 1)})
    assert r.status == Status.YELLOW and r.summary_code == "manual_check" and len(r.manual) == 1 and len(r.matched) == 1


def test_unverified_rules_never_decide_red_or_green():
    met_but_unverified = run([R(1, "age", "gte", 18), R(2, "gender", "eq", "female", verified=False)], {"date_of_birth": date(2000, 1, 1), "gender": "female"})
    assert met_but_unverified.status == Status.YELLOW and met_but_unverified.summary_code == "unverified_rules" and len(met_but_unverified.unverified) == 1
    failing_but_unverified = run([R(1, "age", "gte", 18), R(2, "gender", "eq", "female", verified=False)], {"date_of_birth": date(2000, 1, 1), "gender": "male"})
    assert failing_but_unverified.status == Status.YELLOW                                  # an unconfirmed rule must not make anyone 'Not eligible'
    only_unverified = run([R(1, "gender", "eq", "female", verified=False)], {"gender": "female"})
    assert only_unverified.status == Status.YELLOW and only_unverified.summary_code == "unverified_rules"


def test_a_scheme_with_no_usable_conditions_can_only_be_yellow():
    assert run([], {}).status == Status.YELLOW and run([], {}).summary_code == "no_rules"
    assert run([R(1, "age", "gte", 99, mandatory=False)], {"date_of_birth": date(2000, 1, 1)}).summary_code == "no_rules"


def test_optional_conditions_are_reported_but_never_change_the_status():
    green = run([R(1, "age", "gte", 18), R(2, "gender", "eq", "female", mandatory=False)], {"date_of_birth": date(2000, 1, 1), "gender": "male"})
    assert green.status == Status.GREEN and green.failed[0].optional and not [c for c in green.failed if not c.optional]
    assert run([R(1, "age", "gte", 18), R(2, "gender", "eq", "female", mandatory=False)], {"date_of_birth": date(2000, 1, 1)}).status == Status.GREEN    # optional + missing: ignored
    assert run([R(1, "age", "gte", 18), R(2, "gender", "eq", "female", mandatory=False, verified=False)], {"date_of_birth": date(2000, 1, 1)}).status == Status.GREEN


def test_invalid_information_gives_yellow_never_an_assumption():
    r = run([R(1, "age", "gte", 18)], {"date_of_birth": date(2999, 1, 1)})
    assert r.status == Status.YELLOW and r.missing[0].outcome == Outcome.INVALID
    r2 = run([R(1, "annual_family_income", "lte", 450000)], {"annual_family_income": "unknown"})
    assert r2.status == Status.YELLOW and r2.missing[0].outcome == Outcome.INVALID


def test_empty_profile_is_yellow_for_every_checkable_scheme():
    assert run([R(1, "age", "gte", 18), R(2, "gender", "eq", "female")], {}).status == Status.YELLOW


# ---------------------------------------------------------------- AND / OR
def test_or_group_any_member_is_enough():
    state_or_domicile = [R(1, "state", "eq", "Maharashtra", group="g"), R(2, "maharashtra_domicile", "eq", "yes", group="g")]
    assert run(state_or_domicile, {"state": "Gujarat", "maharashtra_domicile": "yes"}).status == Status.GREEN
    assert run(state_or_domicile, {"state": "Maharashtra", "maharashtra_domicile": "no"}).status == Status.GREEN
    assert run(state_or_domicile, {"state": "Gujarat", "maharashtra_domicile": "no"}).status == Status.RED              # every member failed
    assert run(state_or_domicile, {"state": "Gujarat"}).status == Status.YELLOW                                          # one failed, one unanswered
    assert run(state_or_domicile, {"state": "Gujarat", "maharashtra_domicile": "unsure"}).status == Status.YELLOW
    assert run(state_or_domicile, {}).status == Status.YELLOW


def test_or_group_is_anded_with_other_rules():
    rules = [R(1, "occupation", "eq", "farmer", group="work"), R(2, "occupation", "eq", "artisan", group="work"), R(3, "age", "gte", 18)]
    assert run(rules, {"occupation": "artisan", "date_of_birth": date(2000, 1, 1)}).status == Status.GREEN
    assert run(rules, {"occupation": "student", "date_of_birth": date(2000, 1, 1)}).status == Status.RED
    assert run(rules, {"occupation": "artisan", "date_of_birth": date(2015, 1, 1)}).status == Status.RED


def test_or_group_is_only_as_verified_as_its_weakest_member():
    rules = [R(1, "occupation", "eq", "farmer", group="w", verified=True), R(2, "occupation", "eq", "artisan", group="w", verified=False)]
    assert run(rules, {"occupation": "student"}).status == Status.YELLOW                 # not RED: part of the group is unconfirmed


def test_or_group_description_joins_members():
    r = run([R(1, "occupation", "eq", "farmer", group="w", description_en="a farmer", description_hi="किसान"), R(2, "occupation", "eq", "artisan", group="w", description_en="an artisan", description_hi="कारीगर")], {"occupation": "student"})
    assert r.failed[0].description_en == "a farmer OR an artisan" and r.failed[0].description_hi == "किसान या कारीगर"


def test_exhaustive_differential_test_against_an_independent_oracle():
    """3 rules x every combination of (outcome, verified, mandatory) = 1,728 schemes. The engine must agree with a tiny, obviously-correct oracle."""
    OUT = {"met": ("x", "x"), "not_met": ("y", "x"), "missing": (None, "x")}                # (citizen's answer, expected value)
    options = list(itertools.product(OUT, (True, False), (True, False)))
    checked = 0
    for combo in itertools.product(options, repeat=3):
        rules, values = [], {}
        for i, (out, verified, mandatory) in enumerate(combo):
            actual, expected = OUT[out]
            rules.append(R(i, f"f{i}", "eq", expected, mandatory=mandatory, verified=verified)); values[f"f{i}"] = actual
        deciding = [c for c in combo if c[1] and c[2]]
        if any(c[0] == "not_met" for c in deciding): want = Status.RED
        elif not deciding or any(c[0] == "missing" for c in deciding) or any((not c[1]) and c[2] for c in combo): want = Status.YELLOW
        else: want = Status.GREEN
        assert run(rules, values).status == want, combo
        checked += 1
    assert checked == 1728


# ---------------------------------------------------------------- documents
def test_documents_are_reported_but_never_change_the_status():
    docs = [DocumentReq("aadhaar", "Aadhaar", "आधार"), DocumentReq("bank", "Bank account"), DocumentReq("", "Undertaking")]
    with_docs = run([R(1, "age", "gte", 18)], {"date_of_birth": date(2000, 1, 1), "documents": ["aadhaar"]}, docs)
    without = run([R(1, "age", "gte", 18)], {"date_of_birth": date(2000, 1, 1)}, docs)
    assert with_docs.status == without.status == Status.GREEN
    assert [d.state for d in with_docs.documents] == ["have", "not_listed", "manual"] and [d.state for d in without.documents] == ["not_listed", "not_listed", "manual"]
    failing = run([R(1, "age", "gte", 18)], {"date_of_birth": date(2015, 1, 1), "documents": ["aadhaar", "bank"]}, docs)
    assert failing.status == Status.RED                                                  # owning every document does not make anyone eligible
    assert check_documents(docs, None)[0].name_hi == "आधार"


# ---------------------------------------------------------------- structure
def test_result_is_json_serialisable_and_complete():
    r = run([R(1, "age", "gte", 18, description_en="Adult"), R(2, "other", "manual")], {"date_of_birth": date(2000, 1, 1)})
    d = json.loads(json.dumps(r.to_dict()))
    assert d["status"] == "yellow" and d["matched"][0]["members"][0]["outcome"] == "met" and set(d) >= {"matched", "failed", "missing", "manual", "unverified", "documents", "summary_code"}


def test_engine_package_never_imports_django():
    """The engine must stay framework-free so it can be tested and reused anywhere."""
    for path in (Path(__file__).resolve().parent.parent / "apps" / "eligibility" / "engine").glob("*.py"):
        for node in ast.walk(ast.parse(path.read_text())):
            names = [a.name for a in node.names] if isinstance(node, ast.Import) else [node.module or ""] if isinstance(node, ast.ImportFrom) else []
            assert not [n for n in names if n.split(".")[0] in ("django", "rest_framework")], f"{path.name} imports {names}"


def test_engine_does_not_modify_its_inputs():
    facts, issues = build_facts({"age_x": 1}, TODAY)
    before = dict(facts)
    evaluate_scheme(Scheme("t", (R(1, "age", "gte", 18),)), facts, issues)
    assert facts == before
