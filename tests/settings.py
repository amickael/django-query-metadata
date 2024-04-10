import os

SECRET_KEY = "test-key"

INSTALLED_APPS = [
    "tests",
    "django_query_metadata",
]

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": ":memory:",
    },
}

USE_TZ = False
