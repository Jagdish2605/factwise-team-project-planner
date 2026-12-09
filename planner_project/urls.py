
from django.http import JsonResponse
from django.urls import include, path


def health_check(request):
    """Return the application health status."""

    return JsonResponse({
        "status": "ok",
        "application": "FactWise Team Project Planner",
    })


urlpatterns = [

    # Existing application health check.
    path(
        "",
        health_check,
        name="health_check",
    ),

    # All 18 planner API endpoints.
    path(
        "api/",
        include("planner.urls"),
    ),
]
