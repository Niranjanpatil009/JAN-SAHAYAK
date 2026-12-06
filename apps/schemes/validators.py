"""Only official government web addresses may be stored as scheme sources or application links."""
from urllib.parse import urlparse
from django.conf import settings
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _


def is_official_url(url):
    try:
        parts = urlparse(url)
        host = (parts.hostname or "").lower()          # .hostname ignores "user@" tricks: https://x.gov.in@evil.com -> evil.com
    except ValueError:
        return False
    if parts.scheme not in ("http", "https") or not host:
        return False
    if any(host.endswith(s) for s in settings.SCHEME_OFFICIAL_SUFFIXES):
        return True
    return any(host == d or host.endswith("." + d) for d in settings.SCHEME_EXTRA_OFFICIAL_DOMAINS)


def validate_official_url(value):
    if value and not is_official_url(value):
        raise ValidationError(_("Only official government websites (.gov.in, .nic.in or an approved government domain) are allowed."), code="not_official")
