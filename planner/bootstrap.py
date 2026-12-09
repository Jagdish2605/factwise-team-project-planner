import os

import django
from django.apps import apps


def setup_django() -> None:
    """Initialize Django for standalone API usage."""

    os.environ.setdefault(
        "DJANGO_SETTINGS_MODULE",
        "planner_project.settings",
    )

    if not apps.ready and not apps.loading:
        django.setup()