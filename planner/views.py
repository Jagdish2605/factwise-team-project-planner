
import json
import logging

from functools import wraps

from django.core.exceptions import RequestDataTooBig
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt

from user_impl import UserImpl
from team_impl import TeamImpl
from project_board_impl import ProjectBoardImpl

from planner.exceptions import (
    PlannerError,
    ValidationError,
    NotFoundError,
    ConflictError,
    BusinessRuleError,
    ExportError,
)


logger = logging.getLogger(__name__)

MAX_REQUEST_SIZE = 64 * 1024


def error_response(error_type, message, status):
    """Return a standardized JSON error response."""

    return JsonResponse(
        {
            "error": {
                "type": error_type,
                "message": message,
            }
        },
        status=status,
        json_dumps_params={
            "ensure_ascii": False,
        },
    )


def api_endpoint(
    allowed_method,
    success_status=200,
    requires_body=True,
):
    """Centralized HTTP request and exception handling."""

    def decorator(function):

        @csrf_exempt
        @wraps(function)
        def wrapper(request, *args, **kwargs):

            # Validate the HTTP request method.
            if request.method != allowed_method:

                response = error_response(
                    "MethodNotAllowed",
                    f"Only {allowed_method} requests are allowed.",
                    405,
                )

                response["Allow"] = allowed_method

                return response

            try:

                if requires_body:

                    # Read the request body.
                    body = request.body

                    # Reject empty requests before content-type validation.
                    if not body:
                        return error_response(
                            "ValidationError",
                            "Request body cannot be empty.",
                            400,
                        )

                    # Require JSON request content.
                    if request.content_type != "application/json":
                        return error_response(
                            "UnsupportedMediaType",
                            "Content-Type must be application/json.",
                            415,
                        )

                    # Limit the size of accepted JSON requests.
                    if len(body) > MAX_REQUEST_SIZE:
                        return error_response(
                            "RequestTooLarge",
                            "Request body exceeds 64 KB.",
                            413,
                        )

                    try:
                        payload = body.decode("utf-8")

                    except UnicodeDecodeError:
                        return error_response(
                            "ValidationError",
                            "Request body must use UTF-8 encoding.",
                            400,
                        )

                    # Reject whitespace-only request bodies.
                    if not payload.strip():
                        return error_response(
                            "ValidationError",
                            "Request body cannot be empty.",
                            400,
                        )

                    # Existing API methods validate the JSON.
                    result = function(
                        payload,
                        *args,
                        **kwargs,
                    )

                else:
                    result = function(
                        *args,
                        **kwargs,
                    )

                # Existing methods return JSON strings.
                response_data = json.loads(result)

                return JsonResponse(
                    response_data,
                    status=success_status,
                    safe=isinstance(response_data, dict),
                    json_dumps_params={
                        "ensure_ascii": False,
                        "allow_nan": False,
                    },
                )

            except RequestDataTooBig:
                return error_response(
                    "RequestTooLarge",
                    "Request body exceeds the allowed size.",
                    413,
                )

            except ValidationError as exc:
                return error_response(
                    "ValidationError",
                    str(exc),
                    400,
                )

            except NotFoundError as exc:
                return error_response(
                    "NotFoundError",
                    str(exc),
                    404,
                )

            except ConflictError as exc:
                return error_response(
                    "ConflictError",
                    str(exc),
                    409,
                )

            except BusinessRuleError as exc:
                return error_response(
                    "BusinessRuleError",
                    str(exc),
                    409,
                )

            except ExportError:
                logger.exception("Board export failed.")

                return error_response(
                    "ExportError",
                    "Unable to generate the board report.",
                    500,
                )

            except PlannerError:
                logger.exception("Unhandled planner error.")

                return error_response(
                    "PlannerError",
                    "An internal planner error occurred.",
                    500,
                )

            except Exception:
                logger.exception("Unexpected API error.")

                return error_response(
                    "InternalServerError",
                    "An unexpected server error occurred.",
                    500,
                )

        return wrapper

    return decorator


# ==========================================================
# USER MANAGEMENT ENDPOINTS
# ==========================================================


@api_endpoint("POST", success_status=201)
def create_user(payload):
    return UserImpl().create_user(payload)


@api_endpoint("GET", requires_body=False)
def list_users():
    return UserImpl().list_users()


@api_endpoint("POST")
def describe_user(payload):
    return UserImpl().describe_user(payload)


@api_endpoint("PUT")
def update_user(payload):
    return UserImpl().update_user(payload)


@api_endpoint("POST")
def get_user_teams(payload):
    return UserImpl().get_user_teams(payload)


# ==========================================================
# TEAM MANAGEMENT ENDPOINTS
# ==========================================================


@api_endpoint("POST", success_status=201)
def create_team(payload):
    return TeamImpl().create_team(payload)


@api_endpoint("GET", requires_body=False)
def list_teams():
    return TeamImpl().list_teams()


@api_endpoint("POST")
def describe_team(payload):
    return TeamImpl().describe_team(payload)


@api_endpoint("PUT")
def update_team(payload):
    return TeamImpl().update_team(payload)


@api_endpoint("POST")
def add_users_to_team(payload):
    return TeamImpl().add_users_to_team(payload)


@api_endpoint("POST")
def remove_users_from_team(payload):
    return TeamImpl().remove_users_from_team(payload)


@api_endpoint("POST")
def list_team_users(payload):
    return TeamImpl().list_team_users(payload)


# ==========================================================
# BOARD AND TASK MANAGEMENT ENDPOINTS
# ==========================================================


@api_endpoint("POST", success_status=201)
def create_board(payload):
    return ProjectBoardImpl().create_board(payload)


@api_endpoint("POST")
def close_board(payload):
    return ProjectBoardImpl().close_board(payload)


@api_endpoint("POST", success_status=201)
def add_task(payload):
    return ProjectBoardImpl().add_task(payload)


@api_endpoint("PUT")
def update_task_status(payload):
    return ProjectBoardImpl().update_task_status(payload)


@api_endpoint("POST")
def list_boards(payload):
    return ProjectBoardImpl().list_boards(payload)


@api_endpoint("POST")
def export_board(payload):
    return ProjectBoardImpl().export_board(payload)
