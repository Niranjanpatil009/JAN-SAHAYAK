import os, subprocess, sys
import pytest
from pathlib import Path
from django.core.management import call_command

ROOT = Path(__file__).resolve().parent.parent


def run(code, **env):
    e = {"PATH": os.environ["PATH"], "DJANGO_SETTINGS_MODULE": env.pop("SETTINGS", "config.settings.base"), **env}
    return subprocess.run([sys.executable, "-c", code], cwd=ROOT, env=e, capture_output=True, text=True)


@pytest.mark.django_db
def test_no_missing_migrations():
    call_command("makemigrations", "--check", "--dry-run")           # raises SystemExit if a model change has no migration


def test_django_system_check_passes():
    call_command("check")


def test_production_refuses_to_start_without_secret_key():
    r = run("import config.settings.prod", SETTINGS="config.settings.prod", DJANGO_SECRET_KEY="")
    assert r.returncode != 0 and "DJANGO_SECRET_KEY" in r.stderr


def test_production_deploy_checklist_is_clean():
    r = subprocess.run([sys.executable, "manage.py", "check", "--deploy", "--fail-level", "WARNING"], cwd=ROOT, capture_output=True, text=True,
                       env={"PATH": os.environ["PATH"], "DJANGO_SETTINGS_MODULE": "config.settings.prod", "DJANGO_SECRET_KEY": "x" * 60 + "!#$%^&*()abcdefghij", "DJANGO_ALLOWED_HOSTS": "example.com", "DJANGO_HSTS_PRELOAD": "true"})
    assert r.returncode == 0, r.stdout + r.stderr


def test_postgres_settings_are_selectable_by_environment():
    r = run("from config.settings import base; print(base.DATABASES['default']['ENGINE'], base.DATABASES['default']['NAME'])", DB_ENGINE="postgres", DB_NAME="jan_sahayak")
    assert r.stdout.strip() == "django.db.backends.postgresql jan_sahayak", r.stderr


def test_secrets_are_not_committed():
    assert "SECRET_KEY = \"\"" in (ROOT / "config/settings/base.py").read_text() or "os.getenv(\"DJANGO_SECRET_KEY\"" in (ROOT / "config/settings/base.py").read_text()
    assert ".env" in (ROOT / ".gitignore").read_text().splitlines()
