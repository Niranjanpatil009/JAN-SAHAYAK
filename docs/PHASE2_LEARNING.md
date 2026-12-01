# Phase 2 — what you learned (and how to explain it)

## Concepts
| Concept | Where in the code | One-line explanation |
|---|---|---|
| **Project vs app** | `config/` vs `apps/core`, `apps/accounts` | A project is the whole site (settings, root URLs). Apps are reusable feature modules. |
| **MVT** | `urls.py` → `views.py` → `templates/` | Django's MVC: URL routes to a View, which renders a Template with data (Model = DB layer). |
| **Settings per environment** | `config/settings/base,dev,prod.py` | Same code runs differently in dev and production; prod refuses to start without a secret key. |
| **Secrets in `.env`** | `base.py` + `.env.example` | Keys never live in code or Git. `python-dotenv` loads them into environment variables. |
| **Custom user model** | `apps/accounts/models.py` | Must be chosen before the first migration. We log in by e-mail and store a `role`. Passwords are hashed. |
| **Model manager** | `UserManager` | Controls how objects are created (`create_user`, `create_superuser`). |
| **Migrations** | `apps/accounts/migrations/0001_initial.py` | Version control for the database schema; a test fails if you forget one. |
| **Middleware** | `MIDDLEWARE` in settings | Code wrapping every request: security headers, sessions, **CSRF**, **language selection**. |
| **i18n / l10n** | `{% trans %}`, `gettext_lazy`, `locale/hi/*.po` | Strings are extracted to a catalog, translated, compiled to `.mo`, chosen per request by cookie. |
| **Template inheritance** | `base.html` → `{% block %}` | Write the layout once; pages fill the blocks. |
| **Context processor** | `apps/core/context_processors.py` | Injects data (navigation) into every template without repeating it in each view. |
| **Data-driven URLs** | `apps/core/pages.py` + `urls.py` | One list generates URLs, menus, footer and tests, so they can't drift apart. |
| **Autoescaping / XSS** | Django templates | `{{ value }}` is HTML-escaped by default; the slug converter also rejects `<script>`. |
| **Testing** | `tests/`, `pytest.ini` | Automated checks of behaviour: pages, languages, security, accounts, configuration. |

## How frontend and backend talk (this phase)
Browser → HTTP request → middleware → URL resolver → view → template → HTML response.
Language switch: a small `<form method="post">` with a CSRF token → Django's `set_language` view → sets a cookie → redirect → `LocaleMiddleware` reads the cookie on every later request.

## Commands to try
```
python manage.py shell            >>> from apps.accounts.models import User; User.objects.all()
python manage.py showmigrations   python manage.py sqlmigrate accounts 0001   # see the SQL Django generates
python -m pytest -q -k language    # run only the language tests
```

## Interview questions
1. **Why a custom user model from the start?** Swapping `AUTH_USER_MODEL` after tables exist needs painful migrations; starting custom costs nothing.
2. **How does Django stop CSRF?** A per-session secret token must accompany every POST; `CsrfViewMiddleware` rejects requests without it (we test the 403).
3. **Difference between `gettext` and `gettext_lazy`?** Lazy defers translation until render time, needed for module-level constants like our page titles.
4. **Why `makemigrations --check` in tests?** Catches model changes without a committed migration.
5. **Why split settings?** Different risk profiles: DEBUG, hosts, HTTPS cookies, HSTS differ between laptop and server.
6. **What does `check --deploy` do?** Audits production security settings (HTTPS redirect, secure cookies, HSTS, secret-key strength).
7. **How are passwords stored?** Salted PBKDF2 hashes via `set_password`; plain text is never saved.
