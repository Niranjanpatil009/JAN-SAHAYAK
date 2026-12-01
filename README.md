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

## Test
```
python -m pytest -q                                   # 61 tests
python manage.py check
DJANGO_SETTINGS_MODULE=config.settings.prod DJANGO_SECRET_KEY=<long-random> python manage.py check --deploy
```

## Translations (English → Hindi)
```
python manage.py makemessages -l hi --ignore "legacy_node/*" --ignore ".venv/*" --ignore "static/*"   # needs GNU gettext
# edit locale/hi/LC_MESSAGES/django.po  (fill msgstr)
python manage.py compilemessages          # or, without gettext:  python scripts/compile_messages.py
```
In templates use `{% trans "Text" %}`; in Python use `gettext_lazy as _`. A test fails if any Hindi string is missing or the `.mo` is stale.

## Layout
```
config/settings/{base,dev,prod}.py   settings split by environment (secrets come from .env)
apps/accounts/                       custom User (e-mail login, roles citizen/reviewer/admin)
apps/core/                           pages, navigation, context processor, views
templates/  static/  locale/hi/      HTML (inheritance), CSS + vendored Bootstrap 5.3.9, Hindi catalog
tests/                               pytest-django tests
legacy_node/                         the archived Node.js prototype (kept for reference)
```
PostgreSQL: `pip install "psycopg[binary]"`, then set `DB_ENGINE=postgres` + `DB_NAME/DB_USER/DB_PASSWORD` in `.env` (configuration tested; a live PostgreSQL run is still pending).
