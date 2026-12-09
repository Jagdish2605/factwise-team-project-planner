
import json
import tempfile
import uuid

from pathlib import Path
from unittest.mock import patch

from django.test import Client, TestCase, override_settings
from django.urls import reverse

from planner.exceptions import ExportError

from planner.models import (
    User,
    Team,
    ProjectBoard,
    Task,
)


class HTTPAPITests(TestCase):

    CREATION_TIME = "2026-12-09T10:00:00Z"

    def setUp(self):

        self.client = Client(
            enforce_csrf_checks=True
        )

        self.temp_directory = tempfile.TemporaryDirectory()

        self.addCleanup(
            self.temp_directory.cleanup
        )

        self.output_directory = Path(
            self.temp_directory.name
        ) / "out"

        self.settings_override = override_settings(
            OUT_DIR=self.output_directory
        )

        self.settings_override.enable()

        self.addCleanup(
            self.settings_override.disable
        )

    # ======================================================
    # HELPER METHODS
    # ======================================================

    def api_request(self, endpoint, method="POST", data=None):

        url = reverse(
            f"planner:{endpoint}"
        )

        if method == "GET":
            return self.client.get(url)

        return self.client.generic(
            method,
            url,
            data=json.dumps(
                data if data is not None else {}
            ),
            content_type="application/json",
        )

    def create_user(self, name="developer"):

        response = self.api_request(
            "create_user",
            data={
                "name": name,
                "display_name": name.title(),
            },
        )

        self.assertEqual(
            response.status_code,
            201,
            response.content,
        )

        return response.json()["id"]

    def create_team(
        self,
        admin_id=None,
        name="Development Team",
    ):

        if admin_id is None:
            admin_id = self.create_user()

        response = self.api_request(
            "create_team",
            data={
                "name": name,
                "description": "Software development",
                "admin": admin_id,
            },
        )

        self.assertEqual(
            response.status_code,
            201,
            response.content,
        )

        return response.json()["id"]

    def create_board(
        self,
        team_id=None,
        name="Website Project",
    ):

        if team_id is None:
            team_id = self.create_team()

        response = self.api_request(
            "create_board",
            data={
                "name": name,
                "description": "Build a website",
                "team_id": team_id,
                "creation_time": self.CREATION_TIME,
            },
        )

        self.assertEqual(
            response.status_code,
            201,
            response.content,
        )

        return response.json()["id"]

    def create_task(
        self,
        board_id=None,
        title="Design Login Page",
    ):

        if board_id is None:
            board_id = self.create_board()

        board = ProjectBoard.objects.get(
            pk=board_id
        )

        response = self.api_request(
            "add_task",
            data={
                "board_id": board_id,
                "title": title,
                "description": "Create login interface",
                "user_id": str(board.team.admin_id),
                "creation_time": self.CREATION_TIME,
            },
        )

        self.assertEqual(
            response.status_code,
            201,
            response.content,
        )

        return response.json()["id"]

    def assert_api_error(
        self,
        response,
        status,
        error_type,
    ):

        self.assertEqual(
            response.status_code,
            status,
        )

        data = response.json()

        self.assertIn("error", data)

        self.assertEqual(
            data["error"]["type"],
            error_type,
        )

        self.assertTrue(
            data["error"]["message"]
        )

    # ======================================================
    # USER MANAGEMENT TESTS
    # ======================================================

    # 1
    def test_create_user_endpoint(self):

        user_id = self.create_user()

        self.assertTrue(
            User.objects.filter(pk=user_id).exists()
        )

    # 2
    def test_list_users_endpoint(self):

        self.create_user("alice")
        self.create_user("bob")

        response = self.api_request(
            "list_users",
            method="GET",
        )

        self.assertEqual(response.status_code, 200)

        self.assertCountEqual(
            [user["name"] for user in response.json()],
            ["alice", "bob"],
        )

    # 3
    def test_describe_user_endpoint(self):

        user_id = self.create_user()

        response = self.api_request(
            "describe_user",
            data={"id": user_id},
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.json()["name"],
            "developer",
        )

    # 4
    def test_update_user_endpoint(self):

        user_id = self.create_user()

        response = self.api_request(
            "update_user",
            method="PUT",
            data={
                "id": user_id,
                "user": {
                    "name": "developer",
                    "display_name": "Updated Developer",
                },
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {})

        user = User.objects.get(pk=user_id)

        self.assertEqual(
            user.display_name,
            "Updated Developer",
        )

    # 5
    def test_get_user_teams_endpoint(self):

        user_id = self.create_user()

        self.create_team(admin_id=user_id)

        response = self.api_request(
            "get_user_teams",
            data={"id": user_id},
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.json()[0]["name"],
            "Development Team",
        )

    # ======================================================
    # TEAM MANAGEMENT TESTS
    # ======================================================

    # 6
    def test_create_team_endpoint(self):

        team_id = self.create_team()

        self.assertTrue(
            Team.objects.filter(pk=team_id).exists()
        )

    # 7
    def test_list_teams_endpoint(self):

        self.create_team()

        response = self.api_request(
            "list_teams",
            method="GET",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()), 1)

    # 8
    def test_describe_team_endpoint(self):

        team_id = self.create_team()

        response = self.api_request(
            "describe_team",
            data={"id": team_id},
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.json()["name"],
            "Development Team",
        )

    # 9
    def test_update_team_endpoint(self):

        admin_id = self.create_user()

        team_id = self.create_team(
            admin_id=admin_id
        )

        response = self.api_request(
            "update_team",
            method="PUT",
            data={
                "id": team_id,
                "team": {
                    "name": "Engineering Team",
                    "description": "Updated description",
                    "admin": admin_id,
                },
            },
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            Team.objects.get(pk=team_id).name,
            "Engineering Team",
        )

    # 10
    def test_add_users_to_team_endpoint(self):

        team_id = self.create_team()

        member_id = self.create_user("member")

        response = self.api_request(
            "add_users_to_team",
            data={
                "id": team_id,
                "users": [member_id],
            },
        )

        self.assertEqual(response.status_code, 200)

        self.assertTrue(
            Team.objects.get(
                pk=team_id
            ).members.filter(
                pk=member_id
            ).exists()
        )

    # 11
    def test_remove_users_from_team_endpoint(self):

        team_id = self.create_team()

        member_id = self.create_user("member")

        team = Team.objects.get(pk=team_id)

        team.members.add(member_id)

        response = self.api_request(
            "remove_users_from_team",
            data={
                "id": team_id,
                "users": [member_id],
            },
        )

        self.assertEqual(response.status_code, 200)

        self.assertFalse(
            team.members.filter(
                pk=member_id
            ).exists()
        )

    # 12
    def test_list_team_users_endpoint(self):

        admin_id = self.create_user()

        team_id = self.create_team(
            admin_id=admin_id
        )

        response = self.api_request(
            "list_team_users",
            data={"id": team_id},
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.json()[0]["id"],
            admin_id,
        )

    # ======================================================
    # BOARD AND TASK MANAGEMENT TESTS
    # ======================================================

    # 13
    def test_create_board_endpoint(self):

        board_id = self.create_board()

        self.assertTrue(
            ProjectBoard.objects.filter(
                pk=board_id
            ).exists()
        )

    # 14
    def test_close_board_endpoint(self):

        board_id = self.create_board()

        response = self.api_request(
            "close_board",
            data={"id": board_id},
        )

        self.assertEqual(response.status_code, 200)

        board = ProjectBoard.objects.get(
            pk=board_id
        )

        self.assertEqual(board.status, "CLOSED")
        self.assertIsNotNone(board.end_time)

    # 15
    def test_add_task_endpoint(self):

        task_id = self.create_task()

        self.assertTrue(
            Task.objects.filter(pk=task_id).exists()
        )

    # 16
    def test_update_task_status_endpoint(self):

        task_id = self.create_task()

        response = self.api_request(
            "update_task_status",
            method="PUT",
            data={
                "id": task_id,
                "status": "COMPLETE",
            },
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            Task.objects.get(pk=task_id).status,
            "COMPLETE",
        )

    # 17
    def test_list_boards_endpoint(self):

        team_id = self.create_team()

        board_id = self.create_board(
            team_id=team_id
        )

        response = self.api_request(
            "list_boards",
            data={"id": team_id},
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.json()[0]["id"],
            board_id,
        )

    # 18
    def test_export_board_endpoint(self):

        board_id = self.create_board()

        response = self.api_request(
            "export_board",
            data={"id": board_id},
        )

        self.assertEqual(response.status_code, 200)

        filename = response.json()["out_file"]

        report_path = (
            self.output_directory / filename
        )

        self.assertTrue(report_path.is_file())

        self.assertIn(
            "Website Project",
            report_path.read_text(encoding="utf-8"),
        )

    # ======================================================
    # HTTP VALIDATION AND ERROR TESTS
    # ======================================================

    # 19
    def test_health_check(self):

        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.json()["status"],
            "ok",
        )

    # 20
    def test_invalid_http_method(self):

        response = self.api_request(
            "create_user",
            method="GET",
        )

        self.assert_api_error(
            response,
            405,
            "MethodNotAllowed",
        )

    # 21
    def test_method_not_allowed_header(self):

        response = self.api_request(
            "update_user",
            method="POST",
        )

        self.assertEqual(response.status_code, 405)

        self.assertEqual(
            response["Allow"],
            "PUT",
        )

    # 22
    def test_list_endpoint_rejects_post(self):

        response = self.api_request(
            "list_users",
            method="POST",
        )

        self.assert_api_error(
            response,
            405,
            "MethodNotAllowed",
        )

    # 23
    def test_invalid_content_type(self):

        response = self.client.post(
            reverse("planner:create_user"),
            data="name=developer",
            content_type="text/plain",
        )

        self.assert_api_error(
            response,
            415,
            "UnsupportedMediaType",
        )

    # 24
    def test_empty_request_body(self):

        response = self.client.generic(
            "POST",
            reverse("planner:create_user"),
            data=b"",
            content_type="application/json",
        )

        self.assert_api_error(
            response,
            400,
            "ValidationError",
        )

    # 25
    def test_invalid_json(self):

        response = self.client.post(
            reverse("planner:create_user"),
            data="{invalid-json",
            content_type="application/json",
        )

        self.assert_api_error(
            response,
            400,
            "ValidationError",
        )

    # 26
    def test_json_array_rejected(self):

        response = self.api_request(
            "create_user",
            data=["developer"],
        )

        self.assert_api_error(
            response,
            400,
            "ValidationError",
        )

    # 27
    def test_missing_required_fields(self):

        response = self.api_request(
            "create_user",
            data={"name": "developer"},
        )

        self.assert_api_error(
            response,
            400,
            "ValidationError",
        )

    # 28
    def test_invalid_uuid(self):

        response = self.api_request(
            "describe_user",
            data={"id": "invalid-id"},
        )

        self.assert_api_error(
            response,
            400,
            "ValidationError",
        )

    # 29
    def test_not_found_error(self):

        response = self.api_request(
            "describe_user",
            data={"id": str(uuid.uuid4())},
        )

        self.assert_api_error(
            response,
            404,
            "NotFoundError",
        )

    # 30
    def test_duplicate_user_conflict(self):

        self.create_user()

        response = self.api_request(
            "create_user",
            data={
                "name": "developer",
                "display_name": "Another Developer",
            },
        )

        self.assert_api_error(
            response,
            409,
            "ConflictError",
        )

    # 31
    def test_business_rule_error(self):

        user_id = self.create_user()

        response = self.api_request(
            "update_user",
            method="PUT",
            data={
                "id": user_id,
                "user": {
                    "name": "changed_name",
                    "display_name": "Developer",
                },
            },
        )

        self.assert_api_error(
            response,
            409,
            "BusinessRuleError",
        )

    # 32
    def test_close_board_with_incomplete_tasks(self):

        board_id = self.create_board()

        self.create_task(board_id=board_id)

        response = self.api_request(
            "close_board",
            data={"id": board_id},
        )

        self.assert_api_error(
            response,
            409,
            "BusinessRuleError",
        )

    # 33
    def test_export_error_mapping(self):

        board_id = self.create_board()

        with patch(
            "project_board_impl.write_board_report",
            side_effect=ExportError("Disk failure"),
        ):

            with self.assertLogs(
                "planner.views",
                level="ERROR",
            ):

                response = self.api_request(
                    "export_board",
                    data={"id": board_id},
                )

        self.assert_api_error(
            response,
            500,
            "ExportError",
        )

        self.assertNotIn(
            "Disk failure",
            response.content.decode(),
        )

    # 34
    def test_unexpected_error_mapping(self):

        with patch(
            "planner.views.UserImpl.list_users",
            side_effect=RuntimeError(
                "Sensitive internal error"
            ),
        ):

            with self.assertLogs(
                "planner.views",
                level="ERROR",
            ):

                response = self.api_request(
                    "list_users",
                    method="GET",
                )

        self.assert_api_error(
            response,
            500,
            "InternalServerError",
        )

        self.assertNotIn(
            "Sensitive internal error",
            response.content.decode(),
        )

    # 35
    def test_invalid_utf8_request(self):

        response = self.client.generic(
            "POST",
            reverse("planner:create_user"),
            data=b"\xff\xfe",
            content_type="application/json",
        )

        self.assert_api_error(
            response,
            400,
            "ValidationError",
        )

    # 36
    def test_oversized_request(self):

        response = self.api_request(
            "create_user",
            data={
                "name": "developer",
                "display_name": "a" * 70000,
            },
        )

        self.assert_api_error(
            response,
            413,
            "RequestTooLarge",
        )

    # 37
    def test_unicode_response(self):

        response = self.api_request(
            "create_user",
            data={
                "name": "marathi_user",
                "display_name": "मराठी वापरकर्ता",
            },
        )

        self.assertEqual(response.status_code, 201)

        response = self.api_request(
            "list_users",
            method="GET",
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.json()[0]["display_name"],
            "मराठी वापरकर्ता",
        )

    # 38
    def test_empty_list_response(self):

        response = self.api_request(
            "list_users",
            method="GET",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), [])

    # 39
    def test_json_response_content_type(self):

        response = self.api_request(
            "list_users",
            method="GET",
        )

        self.assertTrue(
            response["Content-Type"].startswith(
                "application/json"
            )
        )

    # ======================================================
    # COMPLETE HTTP WORKFLOW
    # ======================================================

    # 40
    def test_complete_http_project_workflow(self):

        admin_id = self.create_user("admin")

        member_id = self.create_user("member")

        team_id = self.create_team(
            admin_id=admin_id
        )

        response = self.api_request(
            "add_users_to_team",
            data={
                "id": team_id,
                "users": [member_id],
            },
        )

        self.assertEqual(response.status_code, 200)

        board_id = self.create_board(
            team_id=team_id
        )

        response = self.api_request(
            "add_task",
            data={
                "board_id": board_id,
                "title": "Develop API",
                "description": "Implement endpoints",
                "user_id": member_id,
                "creation_time": self.CREATION_TIME,
            },
        )

        self.assertEqual(response.status_code, 201)

        task_id = response.json()["id"]

        for status in ["IN_PROGRESS", "COMPLETE"]:

            response = self.api_request(
                "update_task_status",
                method="PUT",
                data={
                    "id": task_id,
                    "status": status,
                },
            )

            self.assertEqual(
                response.status_code,
                200,
            )

        response = self.api_request(
            "close_board",
            data={"id": board_id},
        )

        self.assertEqual(response.status_code, 200)

        response = self.api_request(
            "list_boards",
            data={"id": team_id},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), [])

        response = self.api_request(
            "export_board",
            data={"id": board_id},
        )

        self.assertEqual(response.status_code, 200)

        report_path = (
            self.output_directory
            / response.json()["out_file"]
        )

        report = report_path.read_text(
            encoding="utf-8"
        )

        self.assertIn(
            "Status         : CLOSED",
            report,
        )

        self.assertIn("100.0%", report)
        self.assertIn("Develop API", report)
