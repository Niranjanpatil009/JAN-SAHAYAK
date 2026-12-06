# Phase 4 — what you learned (and how to explain it)

## The new models and how they connect
```
GovernmentDepartment 1 ──< GovernmentScheme >── 1 SchemeCategory
                              │
        ┌──────────┬──────────┼───────────┬──────────────┐
        ▼          ▼          ▼           ▼              ▼
 SchemeEligibility  SchemeDocument  OfficialScheme   SchemeUpdate   SchemeVerificationHistory
      Rule (many)      (many)       Source (many)     (many)          (many, append-only)
        └──── optional FK ───────────►┘   (a rule can cite the source that proves it)
User ── created_by / last_edited_by / verified_by ──► GovernmentScheme
```
| Model | Purpose |
|---|---|
| `GovernmentScheme` | The scheme itself: bilingual text, level (Central/State/UT) + state, department, category, official URLs, deadline, **status** (workflow), verification fields |
| `GovernmentDepartment`, `SchemeCategory` | Lookup tables. `on_delete=PROTECT` stops deleting one that still has schemes. 11 categories are created by a **data migration** |
| `SchemeEligibilityRule` | One machine-readable condition: *profile field + operator + JSON value* (e.g. `annual_family_income lte 450000`), with `is_mandatory`, `is_verified`, optional source |
| `SchemeDocument` | Required documents; `doc_code` matches the citizen's profile checklist (for "missing documents" later) |
| `OfficialSchemeSource` | Every official page a fact came from, with the date read and a note of what was *not* confirmed |
| `SchemeUpdate` | News about a scheme (new / changed / deadline / closed) |
| `SchemeVerificationHistory` | **Audit trail**, append-only: who moved which scheme from which status to which, when, why |

## The verification workflow
`Draft → Verification Pending → Verified → Published → Closed / Archived` — implemented in `workflow.transition()`:
allowed paths only · permission per step · a **checklist** before Verified (sources, URLs, all rules verified…) · optional **maker–checker** · one database transaction · audit row.
Editing a verified/published scheme automatically sends it back to *Verification Pending*.
Citizens see: Published (✓ confirmed), Closed (labelled), Verification Pending (⚠ warning). Draft / Verified-not-yet-published / Archived give **404**.

## Concepts
| Concept | Where | Explanation |
|---|---|---|
| Relational design | `models.py` | One-to-many with `ForeignKey`, `related_name`, `on_delete` (CASCADE vs PROTECT vs SET_NULL) |
| Custom QuerySet / manager | `SchemeQuerySet` | `GovernmentScheme.objects.public()` puts the visibility rule in ONE place |
| Model validation | `clean()`, validators | `full_clean()` enforces level↔state agreement and **official-URL-only** (`.gov.in`, `.nic.in`, approved list; tricks like `x.gov.in@evil.com` are rejected) |
| JSONField | `SchemeEligibilityRule.value` | Flexible values (number, list, range) validated by `validate_rule()` |
| Data migration | `0002_seed_categories` | Reference data shipped with the schema |
| Signals | `apps.py` `post_migrate` | Creates the *Scheme Editors* / *Scheme Reviewers* groups after every migrate |
| Permissions | `Meta.permissions`, `has_perm` | Custom permissions `verify_scheme`, `publish_scheme`; admin hides actions you may not use |
| Customising Django admin | `admin.py` | Inlines, read-only status, bulk **actions**, badges, `save_related` hook, delete limited to superusers |
| Transactions | `@transaction.atomic` | Status + history change together or not at all (tested by forcing a failure) |
| DRF | `serializers.py`, `api.py` | Read-only `ListAPIView`/`RetrieveAPIView`, pagination, throttling, query-param validation → HTTP 400 |
| Bilingual data | `name_en` / `name_hi` + `pick()` | Show Hindi if present, else English (with a notice) |
| Management command | `seed_schemes` | Repeatable, idempotent data loading; validates every record with `full_clean()` |
| Honest data | `seed_data.py`, tests | Facts are sourced; unconfirmed ones stay *pending*; tests forbid unofficial URLs and "verified" rules without a source |

## What you saw about real-world data
Researching the 9 schemes showed why a workflow matters: some official pages couldn't be opened (robots.txt, JavaScript-only), some facts existed only in news, and Ladki Bahin's age limit **conflicts** between the 2024 GR (60) and later reports (65). Those stay *Verification Pending* — the software enforces the same honesty the research needed.

## Bug found by tests
`evaluate_rule` built a dictionary of **all** comparisons before choosing one, so `between` rules (list values) crashed. Lesson: don't evaluate branches eagerly; test every operator, including ones your data doesn't use yet.

## Commands to try
```
python manage.py seed_schemes --publish
python manage.py shell
>>> from apps.schemes.models import GovernmentScheme as S
>>> S.objects.public().count(); S.objects.published().filter(level="central")
>>> s = S.objects.get(slug="pm-kisan"); s.rules.all(); s.history.values_list("from_status","to_status")
python manage.py sqlmigrate schemes 0001 | head -40
curl "http://127.0.0.1:8000/api/schemes/?age=17"
python -m pytest -q tests/test_workflow_admin.py
```

## Interview questions
1. **Why `PROTECT` on department/category but `CASCADE` on rules and documents?** A scheme's children are meaningless without it; a department/category is shared data that must not vanish under schemes.
2. **Why a separate audit-history table instead of just a `status` column?** Accountability: who changed what, when and why — and it survives later edits.
3. **What is maker–checker and why optional here?** Two-person control for sensitive changes; a solo developer can't satisfy it, so it's a setting.
4. **Why make `status` read-only in the admin form?** Otherwise anyone with edit rights could skip the workflow by editing a field.
5. **Why validate official URLs with `urlparse().hostname`, not a string search?** `https://pmkisan.gov.in@evil.com` contains ".gov.in" but its real host is evil.com.
6. **How do you keep an API from leaking drafts?** Filter in `get_queryset()` by status, return 404 (not 403) so existence isn't revealed, and test it.
7. **Why are `age`/`income` API filters "narrowing" and not eligibility?** They only drop schemes a *verified mandatory* rule clearly rejects; real eligibility needs three outcomes and reasons (Phase 5).
8. **What does a data migration give you over a fixture?** It runs in order with schema changes on every database, including test databases.
