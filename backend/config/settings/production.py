import os

from django.core.exceptions import ImproperlyConfigured

from .base import *


def require_environment_variable(name: str) -> str:
    value = os.getenv(name)
    if value is None or not value.strip():
        raise ImproperlyConfigured(f"{name} must be set in production.")
    return value


SECRET_KEY = require_environment_variable("DJANGO_SECRET_KEY")
ALLOWED_HOSTS = [
    host.strip()
    for host in require_environment_variable("DJANGO_ALLOWED_HOSTS").split(",")
    if host.strip()
]
if not ALLOWED_HOSTS:
    raise ImproperlyConfigured(
        "DJANGO_ALLOWED_HOSTS must contain at least one host in production."
    )

for setting_name in ("POSTGRES_DB", "POSTGRES_USER", "POSTGRES_PASSWORD", "POSTGRES_HOST"):
    require_environment_variable(setting_name)

DEBUG = False
DATABASES["default"].update(
    {
        "NAME": require_environment_variable("POSTGRES_DB"),
        "USER": require_environment_variable("POSTGRES_USER"),
        "PASSWORD": require_environment_variable("POSTGRES_PASSWORD"),
        "HOST": require_environment_variable("POSTGRES_HOST"),
    }
)

CSRF_TRUSTED_ORIGINS = [
    origin.strip()
    for origin in os.getenv("DJANGO_CSRF_TRUSTED_ORIGINS", "").split(",")
    if origin.strip()
]
SECURE_SSL_REDIRECT = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = "DENY"
