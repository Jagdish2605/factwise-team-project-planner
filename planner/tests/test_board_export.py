
import json
import tempfile
import uuid

from pathlib import Path
from unittest.mock import patch

from django.test import TestCase, override_settings

from user_impl import UserImpl
from team_impl import TeamImpl
from project_board_impl import ProjectBoardImpl

from planner.models import ProjectBoard, Task

from planner.exceptions import (
    ValidationError,
    NotFoundError,
    ExportError,
)

from planner.exporter import (
    calculate_statistics,
    create_progress_bar,
)


class BoardExportTests(TestCase):

    CREATION_TIME = "2026-12-09T10:00:00Z"

    def setUp(self):
        self.user_api = UserImpl()
        self.team_api = TeamImpl()
        self.board_api = ProjectBoardImpl()

        # Isolate all generated test files.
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

        self.user_id = json.loads(
            self.user_api.create_user(
                json.dumps({
                    "name": "developer",
                    "display_name": "Project Developer",
                })
            )
        )["id"]

        self.team_id = json.loads(
            self.team_api.create_team(
                json.dumps({
                    "name": "Development Team",
                    "description": "Software development",
                    "admin": self.user_id,
                })
            )
        )["id"]

        self.board_id = self.create_board()

    def create_board(self, **overrides):
        data = {
            "name": "Website Project",
            "description": "Build a website",
            "team_id": self.team_id,
            "creation_time": self.CREATION_TIME,
        }

        data.update(overrides)

        return json.loads(
            self.board_api.create_board(
                json.dumps(data)
            )
        )["id"]

    def create_task(
        self,
        title="Design Login Page",
        board_id=None,
        **overrides,
    ):
        data = {
            "board_id": board_id or self.board_id,
            "title": title,
            "description": "Create login interface",
            "user_id": self.user_id,
            "creation_time": self.CREATION_TIME,
        }

        data.update(overrides)

        return json.loads(
            self.board_api.add_task(
                json.dumps(data)
            )
        )["id"]

    def update_status(self, task_id, status):
        return self.board_api.update_task_status(
            json.dumps({
                "id": task_id,
                "status": status,
            })
        )

    def export_board(self, board_id=None):
        response = self.board_api.export_board(
            json.dumps({
                "id": board_id or self.board_id,
            })
        )

        return json.loads(response)

    def read_report(self, board_id=None):
        result = self.export_board(board_id)

        path = (
            self.output_directory
            / result["out_file"]
        )

        return path.read_text(encoding="utf-8")

    # 1
    def test_export_board_success(self):
        result = self.export_board()

        self.assertIn("out_file", result)

        self.assertTrue(
            (
                self.output_directory
                / result["out_file"]
            ).is_file()
        )

    # 2
    def test_export_response_fields(self):
        result = self.export_board()

        self.assertEqual(
            set(result.keys()),
            {"out_file"},
        )

        self.assertIsInstance(
            result["out_file"],
            str,
        )

    # 3
    def test_export_filename_extension(self):
        result = self.export_board()

        self.assertTrue(
            result["out_file"].endswith(".txt")
        )

    # 4
    def test_export_creates_output_directory(self):
        self.assertFalse(
            self.output_directory.exists()
        )

        self.export_board()

        self.assertTrue(
            self.output_directory.is_dir()
        )

    # 5
    def test_export_contains_board_information(self):
        report = self.read_report()

        self.assertIn("Website Project", report)
        self.assertIn("Build a website", report)
        self.assertIn(self.board_id, report)
        self.assertIn("OPEN", report)

    # 6
    def test_export_contains_team_information(self):
        report = self.read_report()

        self.assertIn("Development Team", report)
        self.assertIn("Project Developer", report)
        self.assertIn(self.team_id, report)

    # 7
    def test_export_contains_task_information(self):
        task_id = self.create_task()

        report = self.read_report()

        self.assertIn(task_id, report)
        self.assertIn("Design Login Page", report)
        self.assertIn("Create login interface", report)
        self.assertIn("Assigned To", report)
        self.assertIn("Project Developer", report)

    # 8
    def test_export_empty_board(self):
        report = self.read_report()

        self.assertIn(
            "No tasks have been added to this board.",
            report,
        )

        self.assertIn("0.0%", report)
        self.assertIn("Total Tasks    : 0", report)

    # 9
    def test_export_task_statistics(self):
        self.create_task(title="Open Task")

        progress_task = self.create_task(
            title="In Progress Task"
        )

        completed_task = self.create_task(
            title="Completed Task"
        )

        self.update_status(
            progress_task,
            "IN_PROGRESS",
        )

        self.update_status(
            completed_task,
            "COMPLETE",
        )

        report = self.read_report()

        self.assertIn("Total Tasks    : 3", report)
        self.assertIn("Open           : 1", report)
        self.assertIn("In Progress    : 1", report)
        self.assertIn("Completed      : 1", report)
        self.assertIn("33.3%", report)

    # 10
    def test_export_closed_board(self):
        task_id = self.create_task()

        self.update_status(
            task_id,
            "COMPLETE",
        )

        self.board_api.close_board(
            json.dumps({
                "id": self.board_id,
            })
        )

        report = self.read_report()

        self.assertIn("Status         : CLOSED", report)
        self.assertIn("100.0%", report)

        self.assertNotIn(
            "Closed At      : Not available",
            report,
        )

    # 11
    def test_export_unique_filenames(self):
        first = self.export_board()
        second = self.export_board()

        self.assertNotEqual(
            first["out_file"],
            second["out_file"],
        )

        self.assertTrue(
            (
                self.output_directory
                / first["out_file"]
            ).exists()
        )

        self.assertTrue(
            (
                self.output_directory
                / second["out_file"]
            ).exists()
        )

    # 12
    def test_export_safe_filename(self):
        board_id = self.create_board(
            name="../Unsafe:Board*Name"
        )

        result = self.export_board(board_id)

        filename = result["out_file"]

        self.assertRegex(
            filename,
            r"^board_[0-9a-f]{32}_[0-9a-f]{32}\.txt$",
        )

        path = (
            self.output_directory / filename
        ).resolve()

        self.assertEqual(
            path.parent,
            self.output_directory.resolve(),
        )

    # 13
    def test_export_unicode_content(self):
        board_id = self.create_board(
            name="प्रोजेक्ट विकास",
            description="मराठी Project Report",
        )

        report = self.read_report(board_id)

        self.assertIn("प्रोजेक्ट विकास", report)
        self.assertIn("मराठी Project Report", report)

    # 14
    def test_export_board_not_found(self):
        with self.assertRaises(NotFoundError):
            self.export_board(
                str(uuid.uuid4())
            )

        self.assertFalse(
            self.output_directory.exists()
        )

    # 15
    def test_export_invalid_board_id(self):
        with self.assertRaises(ValidationError):
            self.export_board("invalid-id")

    # 16
    def test_export_missing_board_id(self):
        with self.assertRaises(ValidationError):
            self.board_api.export_board(
                json.dumps({})
            )

    # 17
    def test_export_invalid_json(self):
        with self.assertRaises(ValidationError):
            self.board_api.export_board(
                "{invalid-json"
            )

    # 18
    def test_export_file_write_failure(self):
        with patch(
            "planner.exporter.Path.open",
            side_effect=OSError("Permission denied"),
        ):
            with self.assertRaises(ExportError):
                self.export_board()

        self.assertEqual(
            list(self.output_directory.glob("*.txt")),
            [],
        )

    # 19
    def test_export_does_not_modify_database(self):
        task_id = self.create_task()

        board_before = ProjectBoard.objects.get(
            pk=self.board_id
        )

        task_before = Task.objects.get(
            pk=task_id
        )

        board_count = ProjectBoard.objects.count()
        task_count = Task.objects.count()

        self.export_board()

        board_after = ProjectBoard.objects.get(
            pk=self.board_id
        )

        task_after = Task.objects.get(
            pk=task_id
        )

        self.assertEqual(
            board_before.status,
            board_after.status,
        )

        self.assertEqual(
            board_before.end_time,
            board_after.end_time,
        )

        self.assertEqual(
            task_before.status,
            task_after.status,
        )

        self.assertEqual(
            ProjectBoard.objects.count(),
            board_count,
        )

        self.assertEqual(
            Task.objects.count(),
            task_count,
        )

    # 20
    def test_statistics_and_progress_bar(self):
        statistics = calculate_statistics([])

        self.assertEqual(statistics["total"], 0)
        self.assertEqual(statistics["completed"], 0)

        self.assertEqual(
            statistics["completion_percentage"],
            0.0,
        )

        self.assertEqual(
            create_progress_bar(0, width=10),
            "[----------] 0.0%",
        )

        self.assertEqual(
            create_progress_bar(50, width=10),
            "[#####-----] 50.0%",
        )

        self.assertEqual(
            create_progress_bar(100, width=10),
            "[##########] 100.0%",
        )
