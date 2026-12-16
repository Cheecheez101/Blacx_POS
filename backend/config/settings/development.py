import os
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured
from dotenv import load_dotenv


REPOSITORY_DIR = Path(__file__).resolve().parents[3]
load_dotenv(REPOSITORY_DIR / ".env", override=False)

_required_environment = (
    "DJANGO_SECRET_KEY",
    "POSTGRES_DB",
    "POSTGRES_USER",
    "POSTGRES_PASSWORD",
)
_missing_environment = [
    name
    for name in _required_environment
    if not os.getenv(name) or not os.getenv(name, "").strip()
]
if _missing_environment:
    raise ImproperlyConfigured(
        "Set required development environment variables: "
        + ", ".join(_missing_environment)
        + "."
    )

from .base import *

SECRET_KEY = os.getenv("DJANGO_SECRET_KEY", SECRET_KEY)

DEBUG = os.getenv("DJANGO_DEBUG", "true").strip().lower() in {
    "1",
    "true",
    "yes",
    "on",
}
ALLOWED_HOSTS = [
    host.strip()
    for host in os.getenv(
        "DJANGO_ALLOWED_HOSTS",
        "localhost,127.0.0.1,[::1]",
    ).split(",")
    if host.strip()
]
