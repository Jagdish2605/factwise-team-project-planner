from planner.bootstrap import setup_django

setup_django()
from django.db import IntegrityError, transaction

from user_base import UserBase

from planner.models import User

from planner.exceptions import (
    ConflictError,
    BusinessRuleError,
)

from planner.validators import (
    parse_request,
    require_fields,
    validate_object,
    validate_string,
)

from planner.utils import (
    get_object,
    json_response,
)


class UserImpl(UserBase):
    """Concrete implementation of user management APIs."""

    # ----------------------------------------
    # API 1: Create user
    # ----------------------------------------

    def create_user(self, request: str) -> str:
        data = parse_request(request)

        require_fields(
            data,
            "name",
            "display_name",
        )

        name = validate_string(
            data["name"],
            "name",
            max_length=64,
        )

        display_name = validate_string(
            data["display_name"],
            "display_name",
            max_length=64,
        )

        if User.objects.filter(name=name).exists():
            raise ConflictError(
                f"User with name '{name}' already exists."
            )

        try:
            with transaction.atomic():
                user = User.objects.create(
                    name=name,
                    display_name=display_name,
                )

        except IntegrityError as exc:
            raise ConflictError(
                f"User with name '{name}' already exists."
            ) from exc

        return json_response({
            "id": user.id,
        })

    # ----------------------------------------
    # API 2: List users
    # ----------------------------------------

    def list_users(self) -> str:
        users = User.objects.all()

        result = [
            {
                "name": user.name,
                "display_name": user.display_name,
                "creation_time": user.creation_time,
            }
            for user in users
        ]

        return json_response(result)

    # ----------------------------------------
    # API 3: Describe user
    # ----------------------------------------

    def describe_user(self, request: str) -> str:
        data = parse_request(request)

        require_fields(data, "id")

        user = get_object(
            User,
            data["id"],
        )

        # The base class documents "description"
        # instead of "display_name".
        # Return display_name under that key.

        return json_response({
            "name": user.name,
            "description": user.display_name,
            "creation_time": user.creation_time,
        })

    # ----------------------------------------
    # API 4: Update user
    # ----------------------------------------

    def update_user(self, request: str) -> str:
        data = parse_request(request)

        require_fields(
            data,
            "id",
            "user",
        )

        user_data = validate_object(
            data["user"],
            "user",
        )

        require_fields(
            user_data,
            "name",
            "display_name",
        )

        name = validate_string(
            user_data["name"],
            "name",
            max_length=64,
        )

        display_name = validate_string(
            user_data["display_name"],
            "display_name",
            max_length=128,
        )

        with transaction.atomic():
            user = get_object(
                User,
                data["id"],
                queryset=User.objects.select_for_update(),
            )

            if user.name != name:
                raise BusinessRuleError(
                    "Username cannot be modified."
                )

            user.display_name = display_name

            user.save(
                update_fields=["display_name"]
            )

        return json_response({})

    # ----------------------------------------
    # API 5: Get user teams
    # ----------------------------------------

    def get_user_teams(self, request: str) -> str:
        data = parse_request(request)

        require_fields(data, "id")

        user = get_object(
            User,
            data["id"],
        )

        teams = user.teams.all()

        result = [
            {
                "name": team.name,
                "description": team.description,
                "creation_time": team.creation_time,
            }
            for team in teams
        ]

        return json_response(result)
