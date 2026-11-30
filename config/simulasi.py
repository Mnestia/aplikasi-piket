"""Simulasi web dan CLI dengan SQLite dan sesi login tersendiri."""
from .settings import *  # noqa: F403

DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": BASE_DIR / "simulasi.sqlite3"}}
MODE_SIMULASI = True
SESSION_COOKIE_NAME = "piket_simulasi_session"
CSRF_COOKIE_NAME = "piket_simulasi_csrf"
