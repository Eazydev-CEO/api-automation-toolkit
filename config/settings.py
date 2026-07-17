"""
Django settings for the API Automation Toolkit.

Configuration is environment-driven so the same code runs identically on a
laptop and inside Docker. Sensible, safe-for-demo defaults are provided for
every value so the project boots with zero configuration.
"""
from pathlib import Path
import os

# Load a local .env file when present (no-op inside Docker, which injects env
# vars directly). Keeps `python manage.py runserver` friction-free.
try:
    from dotenv import load_dotenv

    load_dotenv()
except Exception:  # pragma: no cover - dotenv is optional at runtime
    pass

BASE_DIR = Path(__file__).resolve().parent.parent


# ── Helpers ─────────────────────────────────────────────────────────────────
def env_bool(key: str, default: bool = False) -> bool:
    return os.environ.get(key, str(default)).strip().lower() in {"1", "true", "yes", "on"}


def env_list(key: str, default: str = "") -> list[str]:
    raw = os.environ.get(key, default)
    return [item.strip() for item in raw.split(",") if item.strip()]


# ── Core ────────────────────────────────────────────────────────────────────
SECRET_KEY = os.environ.get(
    "DJANGO_SECRET_KEY",
    "django-insecure-dev-only-key-change-me-in-production-000000000000",
)
DEBUG = env_bool("DJANGO_DEBUG", True)

# This is an internal developer tool; a permissive host list keeps it usable
# behind whatever random Docker port is chosen without extra configuration.
ALLOWED_HOSTS = env_list("DJANGO_ALLOWED_HOSTS", "*") or ["*"]
CSRF_TRUSTED_ORIGINS = env_list("DJANGO_CSRF_TRUSTED_ORIGINS", "")


# ── Applications ────────────────────────────────────────────────────────────
INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.humanize",
    # Third-party
    "rest_framework",
    "drf_spectacular",
    # Local apps
    "apps.core",
    "apps.dashboard",
    "apps.integrations",
    "apps.webhooks",
    "apps.dispatcher",
    "apps.jobs",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "apps.core.context_processors.toolkit_context",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"


# ── Database ────────────────────────────────────────────────────────────────
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": os.environ.get("DJANGO_DB_PATH", str(BASE_DIR / "data" / "db.sqlite3")),
    }
}
# Ensure the SQLite parent directory exists (Docker mounts a volume here).
Path(DATABASES["default"]["NAME"]).parent.mkdir(parents=True, exist_ok=True)


# ── Password validation ─────────────────────────────────────────────────────
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]


# ── Internationalization ────────────────────────────────────────────────────
LANGUAGE_CODE = "en-us"
TIME_ZONE = os.environ.get("DJANGO_TIME_ZONE", "UTC")
USE_I18N = True
USE_TZ = True


# ── Static files ────────────────────────────────────────────────────────────
STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    # Non-manifest compressed storage: compresses & serves static under gunicorn
    # without the strict "missing hashed file" failure mode of the manifest
    # backend — a safer default for a zero-config demo.
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedStaticFilesStorage",
    },
}
# WhiteNoise: serve /static/ efficiently under gunicorn regardless of DEBUG.
WHITENOISE_USE_FINDERS = True
WHITENOISE_AUTOREFRESH = env_bool("DJANGO_DEBUG", True)

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"


# ── Authentication redirects ────────────────────────────────────────────────
LOGIN_URL = "login"
LOGIN_REDIRECT_URL = "dashboard:home"
LOGOUT_REDIRECT_URL = "login"


# ── Django REST Framework ───────────────────────────────────────────────────
REST_FRAMEWORK = {
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework.authentication.SessionAuthentication",
        "rest_framework.authentication.BasicAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticatedOrReadOnly",
    ],
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.PageNumberPagination",
    "PAGE_SIZE": 25,
    "DEFAULT_FILTER_BACKENDS": [
        "rest_framework.filters.SearchFilter",
        "rest_framework.filters.OrderingFilter",
    ],
}

SPECTACULAR_SETTINGS = {
    "TITLE": "API Automation Toolkit",
    "DESCRIPTION": (
        "Reusable building blocks for backend integrations — typed HTTP clients "
        "with retry/backoff, request logging, webhook signature verification, an "
        "idempotent dispatch layer, and scheduled jobs."
    ),
    "VERSION": "1.0.0",
    "SERVE_INCLUDE_SCHEMA": False,
    "COMPONENT_SPLIT_REQUEST": True,
    "SWAGGER_UI_SETTINGS": {"persistAuthorization": True, "displayRequestDuration": True},
    "TAGS": [
        {"name": "API Clients", "description": "Reusable, typed HTTP client definitions."},
        {"name": "Request Logs", "description": "History of every outbound request."},
        {"name": "Webhook Providers", "description": "Inbound webhook source configuration."},
        {"name": "Webhook Events", "description": "Received & verified webhook payloads."},
        {"name": "Dispatch Events", "description": "Idempotent event processing records."},
        {"name": "Scheduled Jobs", "description": "Recurring outbound job definitions."},
    ],
}


# ── Toolkit-specific defaults ───────────────────────────────────────────────
# Upper bound applied to backoff sleeps so retries never hang the worker.
TOOLKIT_MAX_BACKOFF_SECONDS = float(os.environ.get("TOOLKIT_MAX_BACKOFF_SECONDS", "8"))

# Messages -> Bootstrap-ish tag mapping used by the toast system.
from django.contrib.messages import constants as message_constants  # noqa: E402

MESSAGE_TAGS = {
    message_constants.DEBUG: "secondary",
    message_constants.INFO: "info",
    message_constants.SUCCESS: "success",
    message_constants.WARNING: "warning",
    message_constants.ERROR: "danger",
}
