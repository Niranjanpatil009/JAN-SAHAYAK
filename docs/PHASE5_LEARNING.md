# Phase 5 — the eligibility engine: what you learned

## The journey of one result (backend → frontend)
```
CitizenProfile (database)  --as_values()-->  dict of answers
        │                                          │ engine.build_facts()   (computes age, cleans blanks, flags invalid data)
        ▼                                          ▼
GovernmentScheme + SchemeEligibilityRule (database) --services.to_engine_scheme()--> engine.Scheme (plain dataclasses)
                                                   │ engine.evaluate_scheme(scheme, facts, issues)      <-- PURE PYTHON, no Django
                                                   ▼
                                       EvaluationResult (GREEN / YELLOW / RED + matched / failed / missing / manual / unverified)
                                                   │ services.evaluate_for_profile()  saves it
                                                   ▼
                              EligibilityResult (database row per citizen + scheme)
                                                   │ views.find_schemes / result_detail
                                                   ▼
                      explain.present()  (gettext: English or Hindi)  -->  template  -->  HTML in the browser
```
**Trigger points:** saving a profile → a Django *signal* recalculates; viewing the page → stale results (rules or engine changed) are recalculated; the *Recalculate* button forces it.

## What each file does
| File | Role |
|---|---|
| `engine/types.py` | Dataclasses + Enums: `Rule`, `Scheme`, `ConditionResult`, `EvaluationResult`, `Status`, `Outcome` |
| `engine/operators.py` | `apply_operator()`: gte, lte, between, eq, ne, in, not_in. The **one** comparison function (also used by the API filters) |
| `engine/facts.py` | `build_facts()`: age from date of birth, Decimal→float, blank→None, flags impossible values |
| `engine/evaluate.py` | `evaluate_rule` → `evaluate_condition` (AND/OR) → `evaluate_scheme` (the 3-way decision) |
| `services.py` | ORM ↔ engine bridge, scope rules, fingerprint hash, saving results |
| `signals.py` | Recalculate when a profile is saved (never blocks saving) |
| `explain.py` | Plain-language, translated sentences; Indian ₹ formatting; links to the right profile step |
| `views.py`, `templates/eligibility/` | Results page, explanation page, Recalculate |

## The decision rules (all tested)
* **RED** — a *verified, mandatory* condition is not met.
* **GREEN** — at least one verified mandatory condition, **all** met, nothing left to confirm.
* **YELLOW** — anything else: missing, "Not sure", certificate pending, invalid data, a condition software cannot check, an unverified rule, or no usable conditions.
* "Not sure" / "Prefer not to say" is **never** a match and **never** a mismatch. Family income and personal income are separate fields and are never swapped. Documents never change the result. Unverified rules never decide anything.

## Python concepts used
| Concept | Where |
|---|---|
| `dataclass`, `Enum` (`class Status(str, Enum)`) | `types.py` — structured data that is also JSON-friendly |
| Pure functions / separation of concerns | the engine takes data in and returns data out; no database, no web |
| Dictionary dispatch + lambdas for lazy evaluation | `rules.evaluate_rule` / `operators.py` (the Phase 4 bug: eager dict evaluation) |
| Exceptions as signals | `apply_operator` raises `ValueError`; the engine turns it into `Outcome.INVALID` |
| `itertools.product` | the 1,728-case differential test |
| `hashlib` + `json.dumps(sort_keys=True)` | a stable fingerprint to detect stale results |
| `ast` module | a test that proves the engine never imports Django |
| Django ORM: `prefetch_related`, `update_or_create`, `JSONField`, `UniqueConstraint`, `transaction.atomic` | `services.py`, `models.py` |
| Signals | `post_save` on `CitizenProfile` |

## Design decisions worth explaining in an interview
1. **Why pure Python, not "ask the AI"?** Eligibility affects real people. Deterministic code can be unit-tested, audited and explained; an LLM cannot guarantee the same answer twice.
2. **Why can't real schemes show GREEN today?** Every verified scheme has a condition software cannot check (PM-KISAN's exclusion list, PM Vishwakarma's trade list, the 80th-percentile rule). "Never assume" means the best honest answer is *Possibly eligible — confirm these*. A future phase could let citizens tick "I confirm" for such conditions.
3. **Why is a State scheme's scope a derived rule?** A Maharashtra scheme is for people connected to Maharashtra; this comes from the scheme record, is labelled "synthetic", and can be OR-ed with a Maharashtra domicile.
4. **Why store structured JSON, not just text?** So the same stored result can be shown in English *or* Hindi, and rendered differently later.
5. **Why a hash instead of recalculating every time?** Cheap staleness check: the hash covers only the answers this scheme's rules use, the rules themselves and the engine version.
6. **Differential testing:** an independent 6-line "oracle" re-implements the decision table; 1,728 generated schemes must agree with the engine.

## Bugs found by tests
* The Phase 4 rule comparison evaluated every operator eagerly (crashed on `between`) — now one shared lazy implementation.
* An API `?lang=hi` request leaked its language into later code on the same thread — now scoped with `translation.override`.
* A gettext "fuzzy match" tried to translate new text wrongly again — every flagged entry is now overwritten from an explicit list.

## Commands to try
```
python manage.py seed_schemes --publish
python manage.py shell
>>> from apps.profiles.models import CitizenProfile as P; from apps.eligibility import services
>>> p = P.objects.first(); [(r.scheme.slug, r.status, r.summary_code) for r in services.evaluate_for_profile(p, force=True)]
>>> r = p.eligibility_results.first(); r.matched, r.failed, r.missing, r.explanation
python -m pytest -q tests/test_engine.py            # pure engine, runs in a fraction of a second
python -m pytest -q -k "oracle or real_schemes"
```

## Interview questions
1. Why must the eligibility engine not import Django? How do you prove it?
2. Explain the difference between "missing", "unclear", "pending" and "invalid" — and why none may count as "met".
3. What is a differential test? What does the oracle give you that example-based tests do not?
4. How do you represent AND and OR conditions in a relational database? (`or_group`)
5. How does the app know a stored result is stale? What could go wrong with caching decisions?
6. Why store the *evaluation inputs hash* instead of a timestamp?
7. Why is it important that a failing signal handler never stops a profile from being saved?
8. A user answers "Not sure" for BPL and a scheme requires BPL. What should happen, and why not RED?
