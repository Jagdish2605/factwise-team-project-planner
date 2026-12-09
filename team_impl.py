from planner.bootstrap import setup_django

setup_django()
from django.db import IntegrityError, transaction

from team_base import TeamBase

from planner.models import Team, User

from planner.exceptions import (
    ConflictError,
    BusinessRuleError,
)

from planner.validators import (
    parse_request,
    require_fields,
    validate_object,
    validate_string,
    validate_uuid,
    validate_uuid_list,
)

from planner.utils import (
    get_object,
    get_objects,
    json_response,
)


class TeamImpl(TeamBase):
    """Concrete implementation of team management APIs."""

    MAX_TEAM_MEMBERS = 50

    # ----------------------------------------
    # Common team serialization helper
    # ----------------------------------------

    @staticmethod
    def _serialize_team(team):
        return {
            "name": team.name,
            "description": team.description,
            "creation_time": team.creation_time,
            "admin": team.admin_id,
        }

    # ----------------------------------------
    # Common team field validation
    # ----------------------------------------

    @staticmethod
    def _validate_team_data(data):
        require_fields(
            data,
            "name",
            "description",
            "admin",
        )

        name = validate_string(
            data["name"],
            "name",
            max_length=64,
        )

        description = validate_string(
            data["description"],
            "description",
            max_length=128,
            allow_empty=True,
        )

        admin_id = validate_uuid(
            data["admin"],
            "admin",
        )

        return name, description, admin_id

    # ----------------------------------------
    # API 1: Create team
    # ----------------------------------------

    def create_team(self, request: str) -> str:
        data = parse_request(request)

        name, description, admin_id = (
            self._validate_team_data(data)
        )

        admin = get_object(
            User,
            admin_id,
            field_name="admin",
        )

        if Team.objects.filter(name=name).exists():
            raise ConflictError(
                f"Team with name '{name}' already exists."
            )

        try:
            with transaction.atomic():
                team = Team.objects.create(
                    name=name,
                    description=description,
                    admin=admin,
                )

                # Administrator is automatically a member.
                team.members.add(admin)

        except IntegrityError as exc:
            raise ConflictError(
                f"Unable to create team '{name}' "
                "due to a database constraint."
            ) from exc

        return json_response({
            "id": team.id,
        })

    # ----------------------------------------
    # API 2: List teams
    # ----------------------------------------

    def list_teams(self) -> str:
        teams = Team.objects.all()

        result = [
            self._serialize_team(team)
            for team in teams
        ]

        return json_response(result)

    # ----------------------------------------
    # API 3: Describe team
    # ----------------------------------------

    def describe_team(self, request: str) -> str:
        data = parse_request(request)

        require_fields(data, "id")

        team = get_object(
            Team,
            data["id"],
        )

        return json_response(
            self._serialize_team(team)
        )

    # ----------------------------------------
    # API 4: Update team
    # ----------------------------------------

    def update_team(self, request: str) -> str:
        data = parse_request(request)

        require_fields(
            data,
            "id",
            "team",
        )

        team_data = validate_object(
            data["team"],
            "team",
        )

        name, description, admin_id = (
            self._validate_team_data(team_data)
        )

        try:
            with transaction.atomic():
                team = get_object(
                    Team,
                    data["id"],
                    queryset=(
                        Team.objects.select_for_update()
                    ),
                )

                admin = get_object(
                    User,
                    admin_id,
                    field_name="admin",
                )

                duplicate_name = (
                    Team.objects.filter(name=name)
                    .exclude(pk=team.id)
                    .exists()
                )

                if duplicate_name:
                    raise ConflictError(
                        f"Team with name '{name}' "
                        "already exists."
                    )

                admin_is_member = (
                    team.members.filter(
                        pk=admin.id
                    ).exists()
                )

                if not admin_is_member:
                    if (
                        team.members.count()
                        >= self.MAX_TEAM_MEMBERS
                    ):
                        raise BusinessRuleError(
                            "Cannot add the new administrator. "
                            "Team membership limit reached."
                        )

                    team.members.add(admin)

                team.name = name
                team.description = description
                team.admin = admin

                team.save(
                    update_fields=[
                        "name",
                        "description",
                        "admin",
                    ]
                )

        except IntegrityError as exc:
            raise ConflictError(
                "Unable to update team due to "
                "a database constraint."
            ) from exc

        return json_response({})

    # ----------------------------------------
    # API 5: Add users to team
    # ----------------------------------------

    def add_users_to_team(
        self,
        request: str,
    ) -> str:
        data = parse_request(request)

        require_fields(
            data,
            "id",
            "users",
        )

        user_ids = validate_uuid_list(
            data["users"],
            field_name="users",
            max_items=self.MAX_TEAM_MEMBERS,
        )

        with transaction.atomic():
            team = get_object(
                Team,
                data["id"],
                queryset=(
                    Team.objects.select_for_update()
                ),
            )

            # Validate every user before changing membership.
            users = get_objects(
                User,
                user_ids,
            )

            existing_ids = set(
                team.members.values_list(
                    "id",
                    flat=True,
                )
            )

            new_users = [
                user
                for user in users
                if user.id not in existing_ids
            ]

            final_count = (
                len(existing_ids) + len(new_users)
            )

            if final_count > self.MAX_TEAM_MEMBERS:
                raise BusinessRuleError(
                    f"A team cannot contain more than "
                    f"{self.MAX_TEAM_MEMBERS} members."
                )

            if new_users:
                team.members.add(*new_users)

        return json_response({})

    # ----------------------------------------
    # API 6: Remove users from team
    # ----------------------------------------

    def remove_users_from_team(
        self,
        request: str,
    ) -> str:
        data = parse_request(request)

        require_fields(
            data,
            "id",
            "users",
        )

        user_ids = validate_uuid_list(
            data["users"],
            field_name="users",
            max_items=self.MAX_TEAM_MEMBERS,
        )

        with transaction.atomic():
            team = get_object(
                Team,
                data["id"],
                queryset=(
                    Team.objects.select_for_update()
                ),
            )

            # Validate every user before removing anyone.
            users = get_objects(
                User,
                user_ids,
            )

            if team.admin_id in user_ids:
                raise BusinessRuleError(
                    "The team administrator cannot "
                    "be removed. Assign a new "
                    "administrator first."
                )

            team.members.remove(*users)

        return json_response({})

    # ----------------------------------------
    # API 7: List team users
    # ----------------------------------------

    def list_team_users(
        self,
        request: str,
    ) -> str:
        data = parse_request(request)

        require_fields(data, "id")

        team = get_object(
            Team,
            data["id"],
        )

        members = team.members.all()

        result = [
            {
                "id": user.id,
                "name": user.name,
                "display_name": user.display_name,
            }
            for user in members
        ]

        return json_response(result)
