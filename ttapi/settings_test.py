"""Settings de pruebas: usa SQLite en memoria, nunca la BD remota."""
import os

for _var, _default in (
    ("DJANGO_SECRET_KEY", "test-secret-key"),
    ("DB_NAME", "test"),
    ("DB_USER", "test"),
    ("DB_PASSWORD", "test"),
    ("DB_HOST", "localhost"),
    ("DB_PORT", "3306"),
):
    os.environ.setdefault(_var, _default)

from .settings import *  # noqa: E402,F403

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": ":memory:",
    }
}
