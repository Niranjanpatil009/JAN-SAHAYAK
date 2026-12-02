# Phase 3 — what you learned (and how to explain it)

## What was built
Registration + login (Django auth, e-mail), a **7-step citizen profile wizard** (63 questions, 35 of them conditional), consent, edit-later, **download my data**, **delete my account**, all in English and Hindi.

## Concepts
| Concept | Where | Explanation |
|---|---|---|
| **Single source of truth** | `apps/profiles/spec.py` | Questions, options, required-ness and show/hide rules are declared once. Models, forms, validation and the browser all derive from it; tests fail if they drift. |
| **Declarative rules as data** | `spec.is_/in_/all_`, `rules.js` | Rules are JSON-like dicts, not Python lambdas, so *both* Python and JavaScript can evaluate them. A test runs ~490 cases through both and demands identical answers. |
| **ModelForm** | `forms.py` | A form generated from a model: gives fields, widgets, validation for free. We add conditional-required logic in `clean()`. |
| **`Form.clean()`** | `StepForm.clean` | The place for multi-field rules (required-only-if-visible, dependents < family members, CGPA ≤ 10). |
| **Dynamic class creation** | `step_form_class()` + `lru_cache` | One form class per step built with `type(...)` and cached. |
| **Server is the authority** | `clean()` vs `profile_form.js` | JavaScript only makes the form pleasant. A hacker (or a browser with JS off) still hits the same server rules. |
| **Progressive enhancement** | `profile_form.js` | The page works without JS (extra round-trip); JS adds instant show/hide. |
| **OneToOneField + CASCADE** | `CitizenProfile.user` | Deleting the user deletes the profile in the database itself — that *is* "delete my data". |
| **Views: function vs class** | `profiles/views.py` (functions) vs `accounts/views.py` (classes) | Functions are clearest for simple flows; class-based `FormView` removes boilerplate for standard forms. |
| **Authentication building blocks** | `LoginView`, `LogoutView`, `UserCreationForm`, validators | Reuse Django's tested security code; customise only what differs (e-mail login, consent checkbox, lower-casing). |
| **`@login_required` / `LoginRequiredMixin`** | views | Anonymous users are redirected to `/login/?next=…`; `next` is checked to prevent open redirects. |
| **Data minimisation & consent** | `privacy.html`, `User.consent_at/version` | Ask only what is needed, never Aadhaar/bank numbers; record *when* and *which notice version* the user agreed to. |
| **Escaping (XSS)** | Django templates | `{{ value }}` is escaped automatically; a test saves `<script>` and checks it renders harmlessly. |
| **i18n pitfalls** | `django.po` | gettext's *fuzzy matching* silently put wrong Hindi on 24 strings. Lesson: automation needs review, and tests can guard against it. |

## How frontend and backend talk
Each step is a normal HTML `<form method=post>`: browser → POST (with CSRF token) → view → `Form.is_valid()` → save → redirect (**Post/Redirect/Get**, so refresh never re-submits) → next step.
The wizard is *stateless*: every step saves to the database immediately, so the citizen can leave and resume (`/profile/` jumps to the first incomplete step).

## How the database works here
`CitizenProfile` = one row per citizen, ~60 columns (choices come from `spec.py`). `documents` is a JSON list. Hidden conditional answers are cleared on save so old answers never linger. `makemigrations` produced `0001_initial` for it and `0002` for consent fields on `User`.

## Commands to try
```
python manage.py shell
>>> from apps.profiles.models import CitizenProfile as P
>>> p = P.objects.first(); p.as_values(); p.step_status(); p.age
python manage.py sqlmigrate profiles 0001 | head
python -m pytest -q -k "conditional or hidden"
```

## Interview questions
1. **Why define the profile once in `spec.py` instead of in the model, the form and the JS?** Duplication drifts; one declaration + tests that compare derived artefacts removes a whole class of bugs.
2. **Why are show/hide rules data, not lambdas?** So they can be serialised to the browser and evaluated there; the same rules then also run on the server.
3. **Why re-validate on the server if JS already validates?** Client code is untrusted; JS can be disabled or bypassed.
4. **What does `on_delete=CASCADE` give you?** Referential integrity and one-step data deletion.
5. **What is Post/Redirect/Get?** Redirect after a successful POST to avoid duplicate submissions on refresh.
6. **How do you prevent open redirects after login?** Validate `next` with `url_has_allowed_host_and_scheme` (Django does this) — we test it.
7. **A translation tool filled wrong text. How do you stop it recurring?** Treat generated output as untrusted; add an automated check (no fuzzy markers, no duplicate translations).
8. **Why store consent version?** To prove what the user agreed to and to re-ask when the notice changes.
