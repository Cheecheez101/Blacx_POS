import os
import secrets
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured
from dotenv import dotenv_values

from .base import *


REPOSITORY_DIR = Path(__file__).resolve().parents[3]
_dotenv = dotenv_values(REPOSITORY_DIR / ".env")


def _test_setting(name: str, default: str = "") -> str:
    return os.getenv(name) or _dotenv.get(name) or default


POSTGRES_DB = _test_setting("POSTGRES_DB").strip()
POSTGRES_TEST_MAINTENANCE_DB = _test_setting(
    "POSTGRES_TEST_MAINTENANCE_DB", "postgres"
).strip()
POSTGRES_TEST_DB = _test_setting("POSTGRES_TEST_DB").strip()
POSTGRES_TEST_USER = _test_setting("POSTGRES_TEST_USER").strip()
POSTGRES_TEST_PASSWORD = _test_setting("POSTGRES_TEST_PASSWORD")
if not POSTGRES_TEST_DB:
    raise ImproperlyConfigured(
        "POSTGRES_TEST_DB must name a dedicated PostgreSQL test database."
    )
if not POSTGRES_DB:
    raise ImproperlyConfigured("POSTGRES_DB must identify the application database.")
if POSTGRES_TEST_DB in {POSTGRES_DB, POSTGRES_TEST_MAINTENANCE_DB}:
    raise ImproperlyConfigured(
        "POSTGRES_TEST_DB must differ from the application and maintenance databases."
    )
if not POSTGRES_TEST_USER or not POSTGRES_TEST_PASSWORD:
    raise ImproperlyConfigured(
        "POSTGRES_TEST_USER and POSTGRES_TEST_PASSWORD must be set for "
        "PostgreSQL tests."
    )
if POSTGRES_TEST_USER in {
    _test_setting("POSTGRES_USER").strip(),
    _test_setting("POSTGRES_MIGRATION_USER").strip(),
}:
    raise ImproperlyConfigured(
        "POSTGRES_TEST_USER must be distinct from the runtime and migration roles."
    )

SECRET_KEY = secrets.token_urlsafe(50)
DEBUG = False
ALLOWED_HOSTS = ["testserver", "localhost", "127.0.0.1"]
DATABASES["default"].update(
    {
        "NAME": POSTGRES_TEST_MAINTENANCE_DB,
        "USER": POSTGRES_TEST_USER,
        "PASSWORD": POSTGRES_TEST_PASSWORD,
        "HOST": _test_setting("POSTGRES_HOST", "127.0.0.1"),
        "PORT": _test_setting("POSTGRES_PORT", "5432"),
    }
)
DATABASES["default"]["TEST"] = {"NAME": POSTGRES_TEST_DB}

del _dotenv, _test_setting
