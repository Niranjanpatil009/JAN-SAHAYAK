# JAN SAHAYAK — Government Schemes, Reaching Every Citizen.
Python + Django portal to help citizens find government schemes they may be eligible for (English / हिन्दी).
Roadmap: Django site → profile → scheme database → **Python eligibility engine** → search/dashboard → **LLM assistant + RAG** → analytics. See `PROJECT_PROGRESS.md`.

## Run it (first time)
**Windows (PowerShell)**
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1          # if blocked: Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
pip install -r requirements/dev.txt
copy .env.example .env              # then edit DJANGO_SECRET_KEY
python manage.py migrate
python manage.py createsuperuser    # asks for e-mail, full name, password
python manage.py runserver
```
**macOS / Linux**
```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements/dev.txt
cp .env.example .env
python manage.py migrate && python manage.py createsuperuser && python manage.py runserver
```
Open http://127.0.0.1:8000/ (site) and http://127.0.0.1:8000/admin/ (admin).

## Load the initial schemes (Phase 4)
```
python manage.py seed_schemes --publish     # 9 researched schemes: 5 verified + published, 4 "Verification Pending"
python manage.py seed_schemes               # without --publish the 5 stop at "Verified" and you publish them yourself in /admin/
```
Safe to run again (existing schemes are skipped). Then open `/schemes/`, `/schemes/pm-kisan/`, `/api/schemes/`.

**Staff roles:** in `/admin/` → Users, tick *Staff* and add the user to the group **Scheme Editors** (writes content) or **Scheme Reviewers** (verifies + publishes). Superusers can do everything.
**Workflow:** in `/admin/schemes/governmentscheme/` select schemes → choose an action (Submit for verification → Mark as VERIFIED → PUBLISH). Optional stricter mode: set `SCHEME_MAKER_CHECKER=True` in `.env` so nobody can verify a scheme they wrote.

## Eligibility check (Phase 5)
Log in → **CHECK MY ELIGIBILITY** (or `/find-schemes/`) → results in three groups (Eligible / Possibly eligible / Not eligible) → open a scheme for the full explanation → update the profile → results recalculate automatically (or press *Recalculate*).
The engine is pure Python in `apps/eligibility/engine/` (no Django); `apps/eligibility/services.py` connects it to the database. Try it without the website:
```
python manage.py shell
>>> from apps.eligibility import engine
>>> facts, issues = engine.build_facts({"annual_family_income": 400000})
>>> rule = engine.Rule(1, "annual_family_income", "lte", 450000, mandatory=True, verified=True)
>>> engine.evaluate_scheme(engine.Scheme("demo", (rule,)), facts, issues).status
<Status.GREEN: 'green'>
```

## Public API (read-only, JSON)
`GET /api/schemes/` · `/api/schemes/<slug>/` · `/api/categories/`
Filters: `state`, `level` (central/state/ut), `category`, `q`, `age`, `income`, `occupation`, `education`, `gender`, `caste_category`, `lang=hi`, `include_closed=true`, `include_unverified=true`.
Default = confirmed (published) schemes only. Age/income/etc. only *narrow* the list using verified rules; they are **not** an eligibility decision (that is Phase 5).

## Test
```
python -m pytest -q                                   # 427 tests (+1 browser-script test if Node.js + jsdom are installed:  npm install --no-save jsdom)
python manage.py check
DJANGO_SETTINGS_MODULE=config.settings.prod DJANGO_SECRET_KEY=<long-random> python manage.py check --deploy
```

## Translations (English → Hindi)
```
python manage.py makemessages -l hi --ignore "legacy_node/*" --ignore ".venv/*" --ignore "static/*"   # needs GNU gettext
# edit locale/hi/LC_MESSAGES/django.po  (fill msgstr)
# !! gettext "guesses" translations for similar strings (marked "#| msgid"). They are often WRONG: translate them properly and delete the marker. A test enforces this.
python manage.py compilemessages          # or, without gettext:  python scripts/compile_messages.py
```
In templates use `{% trans "Text" %}`; in Python use `gettext_lazy as _`. A test fails if any Hindi string is missing or the `.mo` is stale.

## Main URLs
`/find-schemes/` · `/find-schemes/<slug>/` · `/schemes/` · `/schemes/<slug>/` · `/api/schemes/` · `/register/` · `/login/` · `/dashboard/` · `/profile/` (resumes where you stopped) · `/profile/step/1..7/` · `/profile/export/` (download my data) · `/account/delete/` · `/privacy/` · `/admin/`

## Layout
```
config/settings/{base,dev,prod}.py   settings split by environment (secrets come from .env)
apps/accounts/                       custom User (e-mail login, roles citizen/reviewer/admin)
apps/profiles/                       CitizenProfile model, spec.py (single source of truth), step forms, wizard views, dashboard, export
apps/eligibility/                    PURE-PYTHON ENGINE (engine/), results model, service, signals, result pages
apps/schemes/                        scheme models, workflow, admin, public pages, REST API, seed data
apps/core/                           pages, navigation, context processor, views
templates/  static/  locale/hi/      HTML (inheritance), CSS + vendored Bootstrap 5.3.9, Hindi catalog
tests/                               pytest-django tests
legacy_node/                         the archived Node.js prototype (kept for reference)
```
PostgreSQL: `pip install "psycopg[binary]"`, then set `DB_ENGINE=postgres` + `DB_NAME/DB_USER/DB_PASSWORD` in `.env` (configuration tested; a live PostgreSQL run is still pending).
