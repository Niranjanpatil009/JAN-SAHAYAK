import pytest
from django.contrib.auth import get_user_model
from django.test import Client
from django.urls import reverse
from apps.profiles.models import CitizenProfile

User = get_user_model()
pytestmark = pytest.mark.django_db
GOOD = {"full_name": "Ramesh Jadhav", "email": "Ramesh@Example.com", "password1": "Tr1cky-Horse-42", "password2": "Tr1cky-Horse-42", "consent": "on"}


def register(client, **over):
    return client.post(reverse("register"), {**GOOD, **over})


def test_register_creates_user_profile_consent_and_logs_in(client):
    r = register(client)
    assert r.status_code == 302 and r.url == "/profile/step/1/"
    u = User.objects.get(email="ramesh@example.com")
    assert u.full_name == "Ramesh Jadhav" and u.role == "citizen" and u.consent_at and u.consent_version
    assert CitizenProfile.objects.filter(user=u).exists() and client.get("/dashboard/").status_code == 200
    assert u.password.startswith("pbkdf2_") and "Tr1cky" not in u.password


def test_registration_remembers_the_language_in_use(client):
    client.post(reverse("set_language"), {"language": "hi"})
    register(client)
    assert User.objects.get().preferred_language == "hi"


@pytest.mark.parametrize("over,field", [
    ({"consent": ""}, "consent"), ({"password1": "short1", "password2": "short1"}, "password2"), ({"password1": "password123", "password2": "password123"}, "password2"),
    ({"password1": "1234567890", "password2": "1234567890"}, "password2"), ({"password2": "different-Pass-9"}, "password2"),
    ({"email": "not-an-email"}, "email"), ({"full_name": ""}, "full_name")])
def test_registration_rejects_bad_input(client, over, field):
    r = register(client, **over)
    assert r.status_code == 200 and field in r.context["form"].errors and not User.objects.exists()


def test_duplicate_email_is_rejected_case_insensitively(client):
    register(client); client.logout()
    r = register(Client(), email="RAMESH@example.COM")
    assert r.status_code == 200 and "email" in r.context["form"].errors and User.objects.count() == 1


def test_register_requires_csrf_token():
    assert Client(enforce_csrf_checks=True).post(reverse("register"), GOOD).status_code == 403


def test_login_works_with_any_email_case_and_goes_to_dashboard(client):
    User.objects.create_user("asha@example.com", "S3cure-pass!", full_name="Asha")
    r = client.post(reverse("login"), {"username": "Asha@Example.COM", "password": "S3cure-pass!"})
    assert r.status_code == 302 and r.url == "/dashboard/"


def test_login_failure_shows_error_and_does_not_log_in(client):
    User.objects.create_user("asha@example.com", "S3cure-pass!", full_name="Asha")
    r = client.post(reverse("login"), {"username": "asha@example.com", "password": "wrong"})
    assert r.status_code == 200 and r.context["form"].non_field_errors() and client.get("/dashboard/").status_code == 302


def test_login_blocks_open_redirect(client):
    User.objects.create_user("asha@example.com", "S3cure-pass!", full_name="Asha")
    r = client.post(reverse("login") + "?next=https://evil.example/", {"username": "asha@example.com", "password": "S3cure-pass!"})
    assert r.status_code == 302 and "evil.example" not in r.url


def test_login_honours_safe_next(client):
    User.objects.create_user("asha@example.com", "S3cure-pass!", full_name="Asha")
    r = client.post(reverse("login") + "?next=/profile/step/3/", {"username": "asha@example.com", "password": "S3cure-pass!"})
    assert r.url == "/profile/step/3/"


def test_logout_needs_post_and_csrf(citizen, client):
    assert client.get(reverse("logout")).status_code == 405
    assert Client(enforce_csrf_checks=True).post(reverse("logout")).status_code == 403
    assert client.post(reverse("logout")).status_code == 302 and client.get("/dashboard/").status_code == 302


def test_logged_in_users_skip_login_and_register(citizen, client):
    assert client.get(reverse("login")).url == "/dashboard/" and client.get(reverse("register")).url == "/dashboard/"


def test_header_changes_when_logged_in(citizen, client):
    body = client.get("/").content.decode()
    assert "My Dashboard" in body and 'action="/logout/"' in body
    assert "Login / Register" in Client().get("/").content.decode()


def test_forms_render_in_both_languages(client):
    for url in ("/login/", "/register/", "/privacy/"):
        assert url and client.get(url).status_code == 200
    client.cookies["django_language"] = "hi"
    assert "लॉगिन" in client.get("/login/").content.decode() and "खाता बनाएँ" in client.get("/register/").content.decode()
