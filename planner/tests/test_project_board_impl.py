
import json
import uuid

from django.test import TestCase
from django.utils import timezone

from project_board_base import ProjectBoardBase
from project_board_impl import ProjectBoardImpl
from user_impl import UserImpl
from team_impl import TeamImpl

from planner.models import (
    User,
    Team,
    ProjectBoard,
    Task,
    BoardStatus,
    TaskStatus,
)

from planner.exceptions import (
    ValidationError,
    NotFoundError,
    ConflictError,
    BusinessRuleError,
)


class ProjectBoardImplTests(TestCase):

    CREATION_TIME = "2026-12-09T10:00:00Z"

    def setUp(self):
        self.api = ProjectBoardImpl()

        self.admin = User.objects.create(
            name="admin",
            display_name="Team Admin",
        )

        self.member = User.objects.create(
            name="member",
            display_name="Team Member",
        )

        self.outsider = User.objects.create(
            name="outsider",
            display_name="Outside User",
        )

        self.team = Team.objects.create(
            name="Development Team",
            description="Software development",
            admin=self.admin,
        )

        self.team.members.add(
            self.admin,
            self.member,
        )

    def board_request(self, **overrides):
        data = {
            "name": "Website Project",
            "description": "Build a website",
            "team_id": str(self.team.id),
            "creation_time": self.CREATION_TIME,
        }

        data.update(overrides)

        return json.dumps(data)

    def create_test_board(self, **overrides):
        response = self.api.create_board(
            self.board_request(**overrides)
        )

        return json.loads(response)["id"]

    def task_request(self, board_id, **overrides):
        data = {
            "board_id": str(board_id),
            "title": "Design Login Page",
            "description": "Create login interface",
            "user_id": str(self.member.id),
            "creation_time": self.CREATION_TIME,
        }

        data.update(overrides)

        return json.dumps(data)

    def create_test_task(self, board_id, **overrides):
        response = self.api.add_task(
            self.task_request(board_id, **overrides)
        )

        return json.loads(response)["id"]

    def close_request(self, board_id):
        return json.dumps({
            "id": str(board_id),
        })

    def status_request(self, task_id, status):
        return json.dumps({
            "id": str(task_id),
            "status": status,
        })

    def complete_task(self, task_id):
        return self.api.update_task_status(
            self.status_request(
                task_id,
                TaskStatus.COMPLETE,
            )
        )

    # -------------------------------------------------
    # Inheritance
    # -------------------------------------------------

    def test_inheritance(self):
        self.assertIsInstance(
            self.api,
            ProjectBoardBase,
        )

    # -------------------------------------------------
    # Create board tests
    # -------------------------------------------------

    def test_create_board_success(self):
        board_id = self.create_test_board()

        board = ProjectBoard.objects.get(pk=board_id)

        self.assertEqual(
            board.name,
            "Website Project",
        )

        self.assertEqual(
            board.description,
            "Build a website",
        )

        self.assertEqual(board.team, self.team)

    def test_create_board_returns_uuid(self):
        board_id = self.create_test_board()

        self.assertEqual(
            str(uuid.UUID(board_id)),
            board_id,
        )

    def test_create_board_default_status(self):
        board_id = self.create_test_board()

        board = ProjectBoard.objects.get(pk=board_id)

        self.assertEqual(
            board.status,
            BoardStatus.OPEN,
        )

        self.assertIsNone(board.end_time)

    def test_create_board_duplicate_name(self):
        self.create_test_board()

        with self.assertRaises(ConflictError):
            self.create_test_board()

    def test_create_board_same_name_different_teams(self):
        self.create_test_board()

        second_team = Team.objects.create(
            name="Testing Team",
            description="Testing",
            admin=self.admin,
        )

        board_id = self.create_test_board(
            team_id=str(second_team.id)
        )

        self.assertTrue(
            ProjectBoard.objects.filter(
                pk=board_id,
                team=second_team,
            ).exists()
        )

    def test_create_board_name_length(self):
        with self.assertRaises(ValidationError):
            self.create_test_board(
                name="a" * 65
            )

    def test_create_board_description_length(self):
        with self.assertRaises(ValidationError):
            self.create_test_board(
                description="a" * 129
            )

    def test_create_board_exact_length_limits(self):
        board_id = self.create_test_board(
            name="a" * 64,
            description="b" * 128,
        )

        board = ProjectBoard.objects.get(pk=board_id)

        self.assertEqual(len(board.name), 64)
        self.assertEqual(len(board.description), 128)

    def test_create_board_empty_description(self):
        board_id = self.create_test_board(
            description=""
        )

        board = ProjectBoard.objects.get(pk=board_id)

        self.assertEqual(board.description, "")

    def test_create_board_empty_name(self):
        with self.assertRaises(ValidationError):
            self.create_test_board(name="")

    def test_create_board_team_not_found(self):
        with self.assertRaises(NotFoundError):
            self.create_test_board(
                team_id=str(uuid.uuid4())
            )

    def test_create_board_invalid_team_id(self):
        with self.assertRaises(ValidationError):
            self.create_test_board(
                team_id="invalid-id"
            )

    def test_create_board_invalid_datetime(self):
        with self.assertRaises(ValidationError):
            self.create_test_board(
                creation_time="invalid-date"
            )

    def test_create_board_missing_field(self):
        data = json.loads(self.board_request())

        del data["team_id"]

        with self.assertRaises(ValidationError):
            self.api.create_board(
                json.dumps(data)
            )

    def test_create_board_invalid_json(self):
        with self.assertRaises(ValidationError):
            self.api.create_board("{invalid-json")

    # -------------------------------------------------
    # Close board tests
    # -------------------------------------------------

    def test_close_board_all_tasks_complete(self):
        board_id = self.create_test_board()

        task_id = self.create_test_task(board_id)

        self.complete_task(task_id)

        response = self.api.close_board(
            self.close_request(board_id)
        )

        board = ProjectBoard.objects.get(pk=board_id)

        self.assertEqual(
            board.status,
            BoardStatus.CLOSED,
        )

        self.assertEqual(
            json.loads(response),
            {},
        )

    def test_close_board_records_end_time(self):
        board_id = self.create_test_board()

        before = timezone.now()

        self.api.close_board(
            self.close_request(board_id)
        )

        after = timezone.now()

        board = ProjectBoard.objects.get(pk=board_id)

        self.assertIsNotNone(board.end_time)

        self.assertGreaterEqual(
            board.end_time,
            before,
        )

        self.assertLessEqual(
            board.end_time,
            after,
        )

    def test_close_board_with_open_task(self):
        board_id = self.create_test_board()

        self.create_test_task(board_id)

        with self.assertRaises(BusinessRuleError):
            self.api.close_board(
                self.close_request(board_id)
            )

        board = ProjectBoard.objects.get(pk=board_id)

        self.assertEqual(
            board.status,
            BoardStatus.OPEN,
        )

        self.assertIsNone(board.end_time)

    def test_close_board_with_in_progress_task(self):
        board_id = self.create_test_board()

        task_id = self.create_test_task(board_id)

        self.api.update_task_status(
            self.status_request(
                task_id,
                TaskStatus.IN_PROGRESS,
            )
        )

        with self.assertRaises(BusinessRuleError):
            self.api.close_board(
                self.close_request(board_id)
            )

    def test_close_empty_board(self):
        board_id = self.create_test_board()

        self.api.close_board(
            self.close_request(board_id)
        )

        board = ProjectBoard.objects.get(pk=board_id)

        self.assertEqual(
            board.status,
            BoardStatus.CLOSED,
        )

    def test_close_already_closed_board(self):
        board_id = self.create_test_board()

        self.api.close_board(
            self.close_request(board_id)
        )

        original_end_time = ProjectBoard.objects.get(
            pk=board_id
        ).end_time

        with self.assertRaises(BusinessRuleError):
            self.api.close_board(
                self.close_request(board_id)
            )

        board = ProjectBoard.objects.get(pk=board_id)

        self.assertEqual(
            board.end_time,
            original_end_time,
        )

    def test_close_board_not_found(self):
        with self.assertRaises(NotFoundError):
            self.api.close_board(
                self.close_request(uuid.uuid4())
            )

    def test_close_board_invalid_id(self):
        with self.assertRaises(ValidationError):
            self.api.close_board(
                self.close_request("invalid-id")
            )

    # -------------------------------------------------
    # Add task tests
    # -------------------------------------------------

    def test_add_task_success(self):
        board_id = self.create_test_board()

        task_id = self.create_test_task(board_id)

        task = Task.objects.get(pk=task_id)

        self.assertEqual(
            task.title,
            "Design Login Page",
        )

        self.assertEqual(
            task.description,
            "Create login interface",
        )

        self.assertEqual(task.user, self.member)

        self.assertEqual(
            str(task.board_id),
            board_id,
        )

    def test_add_task_returns_uuid(self):
        board_id = self.create_test_board()

        task_id = self.create_test_task(board_id)

        self.assertEqual(
            str(uuid.UUID(task_id)),
            task_id,
        )

    def test_add_task_default_status(self):
        board_id = self.create_test_board()

        task_id = self.create_test_task(board_id)

        task = Task.objects.get(pk=task_id)

        self.assertEqual(
            task.status,
            TaskStatus.OPEN,
        )

    def test_add_task_duplicate_title(self):
        board_id = self.create_test_board()

        self.create_test_task(board_id)

        with self.assertRaises(ConflictError):
            self.create_test_task(board_id)

    def test_add_task_same_title_different_boards(self):
        first_board = self.create_test_board()

        second_board = self.create_test_board(
            name="Second Board"
        )

        first_task = self.create_test_task(first_board)

        second_task = self.create_test_task(second_board)

        self.assertNotEqual(
            first_task,
            second_task,
        )

    def test_add_task_title_length(self):
        board_id = self.create_test_board()

        with self.assertRaises(ValidationError):
            self.create_test_task(
                board_id,
                title="a" * 65,
            )

    def test_add_task_description_length(self):
        board_id = self.create_test_board()

        with self.assertRaises(ValidationError):
            self.create_test_task(
                board_id,
                description="a" * 129,
            )

    def test_add_task_exact_length_limits(self):
        board_id = self.create_test_board()

        task_id = self.create_test_task(
            board_id,
            title="a" * 64,
            description="b" * 128,
        )

        task = Task.objects.get(pk=task_id)

        self.assertEqual(len(task.title), 64)
        self.assertEqual(len(task.description), 128)

    def test_add_task_empty_description(self):
        board_id = self.create_test_board()

        task_id = self.create_test_task(
            board_id,
            description="",
        )

        task = Task.objects.get(pk=task_id)

        self.assertEqual(task.description, "")

    def test_add_task_board_not_found(self):
        with self.assertRaises(NotFoundError):
            self.create_test_task(uuid.uuid4())

    def test_add_task_user_not_found(self):
        board_id = self.create_test_board()

        with self.assertRaises(NotFoundError):
            self.create_test_task(
                board_id,
                user_id=str(uuid.uuid4()),
            )

    def test_add_task_user_not_team_member(self):
        board_id = self.create_test_board()

        with self.assertRaises(BusinessRuleError):
            self.create_test_task(
                board_id,
                user_id=str(self.outsider.id),
            )

        self.assertEqual(Task.objects.count(), 0)

    def test_add_task_closed_board(self):
        board_id = self.create_test_board()

        self.api.close_board(
            self.close_request(board_id)
        )

        with self.assertRaises(BusinessRuleError):
            self.create_test_task(board_id)

        self.assertEqual(Task.objects.count(), 0)

    def test_add_task_invalid_datetime(self):
        board_id = self.create_test_board()

        with self.assertRaises(ValidationError):
            self.create_test_task(
                board_id,
                creation_time="invalid-date",
            )

    def test_add_task_missing_board_id(self):
        board_id = self.create_test_board()

        data = json.loads(
            self.task_request(board_id)
        )

        del data["board_id"]

        with self.assertRaises(ValidationError):
            self.api.add_task(
                json.dumps(data)
            )

    # -------------------------------------------------
    # Update task status tests
    # -------------------------------------------------

    def test_update_task_to_in_progress(self):
        board_id = self.create_test_board()

        task_id = self.create_test_task(board_id)

        response = self.api.update_task_status(
            self.status_request(
                task_id,
                TaskStatus.IN_PROGRESS,
            )
        )

        task = Task.objects.get(pk=task_id)

        self.assertEqual(
            task.status,
            TaskStatus.IN_PROGRESS,
        )

        self.assertEqual(json.loads(response), {})

    def test_update_task_to_complete(self):
        board_id = self.create_test_board()

        task_id = self.create_test_task(board_id)

        self.complete_task(task_id)

        task = Task.objects.get(pk=task_id)

        self.assertEqual(
            task.status,
            TaskStatus.COMPLETE,
        )

    def test_update_task_back_to_open(self):
        board_id = self.create_test_board()

        task_id = self.create_test_task(board_id)

        self.complete_task(task_id)

        self.api.update_task_status(
            self.status_request(
                task_id,
                TaskStatus.OPEN,
            )
        )

        task = Task.objects.get(pk=task_id)

        self.assertEqual(
            task.status,
            TaskStatus.OPEN,
        )

    def test_update_task_invalid_status(self):
        board_id = self.create_test_board()

        task_id = self.create_test_task(board_id)

        with self.assertRaises(ValidationError):
            self.api.update_task_status(
                self.status_request(
                    task_id,
                    "DONE",
                )
            )

        task = Task.objects.get(pk=task_id)

        self.assertEqual(
            task.status,
            TaskStatus.OPEN,
        )

    def test_update_task_not_found(self):
        with self.assertRaises(NotFoundError):
            self.api.update_task_status(
                self.status_request(
                    uuid.uuid4(),
                    TaskStatus.COMPLETE,
                )
            )

    def test_update_task_on_closed_board(self):
        board_id = self.create_test_board()

        task_id = self.create_test_task(board_id)

        self.complete_task(task_id)

        self.api.close_board(
            self.close_request(board_id)
        )

        with self.assertRaises(BusinessRuleError):
            self.api.update_task_status(
                self.status_request(
                    task_id,
                    TaskStatus.OPEN,
                )
            )

        task = Task.objects.get(pk=task_id)

        self.assertEqual(
            task.status,
            TaskStatus.COMPLETE,
        )

    # -------------------------------------------------
    # List boards tests
    # -------------------------------------------------

    def test_list_boards_empty(self):
        response = self.api.list_boards(
            self.close_request(self.team.id)
        )

        self.assertEqual(
            json.loads(response),
            [],
        )

    def test_list_boards_success(self):
        first_board = self.create_test_board()

        second_board = self.create_test_board(
            name="Second Board"
        )

        response = self.api.list_boards(
            self.close_request(self.team.id)
        )

        result = json.loads(response)

        self.assertCountEqual(
            [board["id"] for board in result],
            [first_board, second_board],
        )

    def test_list_boards_excludes_closed(self):
        closed_board = self.create_test_board()

        open_board = self.create_test_board(
            name="Open Board"
        )

        self.api.close_board(
            self.close_request(closed_board)
        )

        result = json.loads(
            self.api.list_boards(
                self.close_request(self.team.id)
            )
        )

        self.assertEqual(
            [board["id"] for board in result],
            [open_board],
        )

    def test_list_boards_excludes_other_teams(self):
        own_board = self.create_test_board()

        other_team = Team.objects.create(
            name="Other Team",
            description="Another team",
            admin=self.admin,
        )

        self.create_test_board(
            team_id=str(other_team.id),
        )

        result = json.loads(
            self.api.list_boards(
                self.close_request(self.team.id)
            )
        )

        self.assertEqual(
            [board["id"] for board in result],
            [own_board],
        )

    def test_list_boards_response_fields(self):
        self.create_test_board()

        result = json.loads(
            self.api.list_boards(
                self.close_request(self.team.id)
            )
        )

        self.assertEqual(
            set(result[0].keys()),
            {"id", "name"},
        )

    # -------------------------------------------------
    # Integration test
    # -------------------------------------------------

    def test_complete_project_workflow(self):
        user_api = UserImpl()
        team_api = TeamImpl()

        user_id = json.loads(
            user_api.create_user(
                json.dumps({
                    "name": "developer",
                    "display_name": "Project Developer",
                })
            )
        )["id"]

        team_id = json.loads(
            team_api.create_team(
                json.dumps({
                    "name": "Integration Team",
                    "description": "Integration testing",
                    "admin": user_id,
                })
            )
        )["id"]

        board_id = self.create_test_board(
            team_id=team_id,
            name="Integration Board",
        )

        task_id = self.create_test_task(
            board_id,
            user_id=user_id,
            title="Integration Task",
        )

        self.api.update_task_status(
            self.status_request(
                task_id,
                TaskStatus.IN_PROGRESS,
            )
        )

        self.complete_task(task_id)

        self.api.close_board(
            self.close_request(board_id)
        )

        board = ProjectBoard.objects.get(pk=board_id)

        task = Task.objects.get(pk=task_id)

        self.assertEqual(
            board.status,
            BoardStatus.CLOSED,
        )

        self.assertEqual(
            task.status,
            TaskStatus.COMPLETE,
        )

        self.assertIsNotNone(board.end_time)

        result = json.loads(
            self.api.list_boards(
                self.close_request(team_id)
            )
        )

        self.assertEqual(result, [])
