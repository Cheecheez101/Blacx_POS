import os
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured
from dotenv import dotenv_values

from .base import *


REPOSITORY_DIR = Path(__file__).resolve().parents[3]
_dotenv = dotenv_values(REPOSITORY_DIR / ".env")


def _migration_setting(name: str, default: str = "") -> str:
    return os.getenv(name) or _dotenv.get(name) or default


def _required_migration_setting(name: str) -> str:
    value = _migration_setting(name).strip()
    if not value:
        raise ImproperlyConfigured(f"{name} must be set for migration settings.")
    return value


SECRET_KEY = _required_migration_setting("DJANGO_SECRET_KEY")
DEBUG = False

if _migration_setting("POSTGRES_MIGRATION_USER").strip() == _migration_setting(
    "POSTGRES_USER"
).strip():
    raise ImproperlyConfigured(
        "POSTGRES_MIGRATION_USER must differ from the runtime POSTGRES_USER."
    )

DATABASES["default"].update(
    {
        "NAME": _required_migration_setting("POSTGRES_DB"),
        "USER": _required_migration_setting("POSTGRES_MIGRATION_USER"),
        "PASSWORD": _required_migration_setting("POSTGRES_MIGRATION_PASSWORD"),
        "HOST": _migration_setting("POSTGRES_HOST", "127.0.0.1"),
        "PORT": _migration_setting("POSTGRES_PORT", "5432"),
    }
)

del _dotenv, _migration_setting, _required_migration_setting
