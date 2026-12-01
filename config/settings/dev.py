"""Local development: DEBUG on, a throw-away secret key if none is set."""
from .base import *  # noqa
DEBUG = True
SECRET_KEY = SECRET_KEY or "dev-only-insecure-key-do-not-use-in-production"
