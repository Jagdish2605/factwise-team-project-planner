from planner.bootstrap import setup_django

setup_django()
from django.db import IntegrityError, transaction
from django.utils import timezone
from planner.exporter import write_board_report

from project_board_base import ProjectBoardBase

from planner.models import (
    User,
    Team,
    ProjectBoard,
    Task,
    BoardStatus,
    TaskStatus,
)

from planner.exceptions import (
    ConflictError,
    BusinessRuleError,
)

from planner.validators import (
    parse_request,
    require_fields,
    validate_string,
    validate_datetime,
    validate_choice,
)

from planner.utils import (
    get_object,
    json_response,
)


class ProjectBoardImpl(ProjectBoardBase):
    """Concrete implementation of project board and task APIs."""

    def create_board(self, request: str) -> str:
        data = parse_request(request)

        require_fields(
            data,
            "name",
            "description",
            "team_id",
            "creation_time",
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

        creation_time = validate_datetime(
            data["creation_time"]
        )

        team = get_object(
            Team,
            data["team_id"],
            field_name="team_id",
        )

        if ProjectBoard.objects.filter(
            team=team,
            name=name,
        ).exists():
            raise ConflictError(
                f"Board '{name}' already exists in this team."
            )

        try:
            with transaction.atomic():
                board = ProjectBoard.objects.create(
                    name=name,
                    description=description,
                    team=team,
                    status=BoardStatus.OPEN,
                    creation_time=creation_time,
                )

        except IntegrityError as exc:
            raise ConflictError(
                f"Board '{name}' already exists in this team."
            ) from exc

        return json_response({
            "id": board.id,
        })

    def close_board(self, request: str) -> str:
        data = parse_request(request)

        require_fields(data, "id")

        with transaction.atomic():
            board = get_object(
                ProjectBoard,
                data["id"],
                queryset=ProjectBoard.objects.select_for_update(),
            )

            if board.status == BoardStatus.CLOSED:
                raise BusinessRuleError(
                    "Board is already closed."
                )

            incomplete_tasks = board.tasks.exclude(
                status=TaskStatus.COMPLETE
            ).exists()

            if incomplete_tasks:
                raise BusinessRuleError(
                    "Cannot close board until all tasks are complete."
                )

            board.status = BoardStatus.CLOSED
            board.end_time = timezone.now()

            board.save(
                update_fields=["status", "end_time"]
            )

        return json_response({})

    def add_task(self, request: str) -> str:
        data = parse_request(request)

        require_fields(
            data,
            "board_id",
            "title",
            "description",
            "user_id",
            "creation_time",
        )

        title = validate_string(
            data["title"],
            "title",
            max_length=64,
        )

        description = validate_string(
            data["description"],
            "description",
            max_length=128,
            allow_empty=True,
        )

        creation_time = validate_datetime(
            data["creation_time"]
        )

        try:
            with transaction.atomic():
                board = get_object(
                    ProjectBoard,
                    data["board_id"],
                    field_name="board_id",
                    queryset=ProjectBoard.objects.select_for_update(),
                )

                if board.status != BoardStatus.OPEN:
                    raise BusinessRuleError(
                        "Tasks can only be added to an open board."
                    )

                user = get_object(
                    User,
                    data["user_id"],
                    field_name="user_id",
                )

                if not board.team.members.filter(
                    id=user.id
                ).exists():
                    raise BusinessRuleError(
                        "Assigned user must be a member of the board's team."
                    )

                if Task.objects.filter(
                    board=board,
                    title=title,
                ).exists():
                    raise ConflictError(
                        f"Task '{title}' already exists in this board."
                    )

                task = Task.objects.create(
                    title=title,
                    description=description,
                    board=board,
                    user=user,
                    status=TaskStatus.OPEN,
                    creation_time=creation_time,
                )

        except IntegrityError as exc:
            raise ConflictError(
                f"Task '{title}' could not be created due to a database constraint."
            ) from exc

        return json_response({
            "id": task.id,
        })

    def update_task_status(self, request: str) -> str:
        data = parse_request(request)

        require_fields(data, "id", "status")

        status = validate_choice(
            data["status"],
            "status",
            TaskStatus.values,
        )

        with transaction.atomic():
            task = get_object(
                Task,
                data["id"],
            )

            board = get_object(
                ProjectBoard,
                task.board_id,
                queryset=ProjectBoard.objects.select_for_update(),
            )

            if board.status != BoardStatus.OPEN:
                raise BusinessRuleError(
                    "Cannot update tasks belonging to a closed board."
                )

            task.status = status

            task.save(
                update_fields=["status"]
            )

        return json_response({})

    def list_boards(self, request: str) -> str:
        data = parse_request(request)

        require_fields(data, "id")

        team = get_object(
            Team,
            data["id"],
        )

        boards = ProjectBoard.objects.filter(
            team=team,
            status=BoardStatus.OPEN,
        )

        result = [
            {
                "id": board.id,
                "name": board.name,
            }
            for board in boards
        ]

        return json_response(result)


    def export_board(self, request: str) -> str:
        """Export a project board as a formatted text report."""

        data = parse_request(request)

        require_fields(data, "id")

        board = get_object(
            ProjectBoard,
            data["id"],
            queryset=ProjectBoard.objects.select_related(
                "team",
                "team__admin",
            ),
        )

        filename = write_board_report(board)

        return json_response({
            "out_file": filename,
        })