import pytest
from django.contrib.auth import get_user_model


@pytest.fixture
def citizen(db, client):
    """A logged-in citizen with an empty profile."""
    from apps.profiles.models import CitizenProfile
    u = get_user_model().objects.create_user("asha@example.com", "S3cure-pass!", full_name="Asha P")
    CitizenProfile.objects.create(user=u)
    client.force_login(u)
    return u
