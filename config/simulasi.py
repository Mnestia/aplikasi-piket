"""Konfigurasi CLI untuk simulasi fiktif pada SQLite tersendiri."""
from .settings import *  # noqa: F403

DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": BASE_DIR / "simulasi.sqlite3"}}
