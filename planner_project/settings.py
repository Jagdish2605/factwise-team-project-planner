import os
from pathlib import Path

# Root directory of the project
BASE_DIR = Path(__file__).resolve().parent.parent
# Security configuration
# The default key is intended only for local development.
SECRET_KEY = os.environ.get(
"DJANGO_SECRET_KEY",
"django-insecure-factwise-local-development-only"
)

DEBUG = os.environ.get("DJANGO_DEBUG", "1") == "1"

ALLOWED_HOSTS = [
"localhost",
"127.0.0.1",
]
# Installed applications
INSTALLED_APPS = [
"django.contrib.contenttypes",
"planner.apps.PlannerConfig",
]
# Middleware configuration
MIDDLEWARE = [
"django.middleware.security.SecurityMiddleware",
"django.middleware.common.CommonMiddleware",
"django.middleware.csrf.CsrfViewMiddleware",
]
# URL configuration
ROOT_URLCONF = "planner_project.urls"
# No HTML templates are required for this API project.
TEMPLATES = []
# Application entry points
WSGI_APPLICATION = "planner_project.wsgi.application"

ASGI_APPLICATION = "planner_project.asgi.application"
# Local storage directories
DB_DIR = BASE_DIR / "db"
OUT_DIR = BASE_DIR / "out"

DB_DIR.mkdir(parents=True, exist_ok=True)
OUT_DIR.mkdir(parents=True, exist_ok=True)
# SQLite database configuration
DATABASES = {
"default": {
"ENGINE": "django.db.backends.sqlite3",
"NAME": DB_DIR / "db.sqlite3",
"OPTIONS": {
"timeout": 20,
},
}
}
# Internationalization
LANGUAGE_CODE = "en-us"

TIME_ZONE = "UTC"

USE_I18N = True

USE_TZ = True
# Default primary key configuration
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
