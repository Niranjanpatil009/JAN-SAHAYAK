import pytest
from django.contrib.auth import get_user_model
from django.db import IntegrityError

User = get_user_model()
pytestmark = pytest.mark.django_db


def test_project_uses_the_custom_user_model():
    assert User._meta.label == "accounts.User" and User.USERNAME_FIELD == "email"


def test_create_user_defaults_and_hashing():
    u = User.objects.create_user("Asha@Example.COM", "S3cure-pass!", full_name="Asha Patil")
    assert u.email == "asha@example.com" and u.role == "citizen" and u.preferred_language == "en"
    assert not u.is_staff and not u.is_superuser
    assert u.password != "S3cure-pass!" and u.check_password("S3cure-pass!")      # stored hashed, never plain


def test_email_must_be_unique_case_insensitively():
    User.objects.create_user("a@example.com", "x", full_name="A")
    with pytest.raises(IntegrityError):
        User.objects.create_user("A@EXAMPLE.com", "x", full_name="B")


def test_email_is_required():
    with pytest.raises(ValueError):
        User.objects.create_user("", "x", full_name="A")


def test_superuser_gets_admin_role_and_flags():
    u = User.objects.create_superuser("root@example.com", "x", full_name="Root")
    assert u.is_staff and u.is_superuser and u.role == "admin"


def test_login_with_email_and_wrong_password(client):
    User.objects.create_user("c@example.com", "S3cure-pass!", full_name="C")
    assert client.login(username="c@example.com", password="S3cure-pass!")
    assert not client.login(username="c@example.com", password="wrong")


def test_admin_site_access_control(client):
    User.objects.create_user("citizen@example.com", "S3cure-pass!", full_name="Citizen")
    User.objects.create_superuser("root@example.com", "S3cure-pass!", full_name="Root")
    assert client.get("/admin/").status_code == 302                                   # anonymous -> login page
    client.login(username="citizen@example.com", password="S3cure-pass!")
    assert client.get("/admin/").status_code == 302                                   # citizen is NOT staff
    client.login(username="root@example.com", password="S3cure-pass!")
    assert client.get("/admin/").status_code == 200 and client.get("/admin/accounts/user/").status_code == 200
