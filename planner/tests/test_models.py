
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.utils import timezone

from planner.models import (
    User,
    Team,
    ProjectBoard,
    Task,
    BoardStatus,
    TaskStatus,
)


class ModelTests(TestCase):

    def setUp(self):
        self.user = User.objects.create(
            name="test_user",
            display_name="Test User",
        )

        self.team = Team.objects.create(
            name="Test Team",
            description="Testing team",
            admin=self.user,
        )

        self.team.members.add(self.user)

        self.board = ProjectBoard.objects.create(
            name="Development",
            description="Development board",
            team=self.team,
            creation_time=timezone.now(),
        )

        self.task = Task.objects.create(
            title="Create API",
            description="Implement an API",
            board=self.board,
            user=self.user,
            creation_time=timezone.now(),
        )

    # Test 1: User creation
    def test_user_creation(self):
        self.assertIsNotNone(self.user.id)
        self.assertIsNotNone(self.user.creation_time)
        self.assertEqual(self.user.name, "test_user")

    # Test 2: Duplicate username
    def test_duplicate_username(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                User.objects.create(
                    name="test_user",
                    display_name="Duplicate User",
                )

    # Test 3: Duplicate team name
    def test_duplicate_team_name(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Team.objects.create(
                    name="Test Team",
                    description="Duplicate team",
                    admin=self.user,
                )

    # Test 4: Team membership
    def test_team_membership(self):
        self.assertTrue(
            self.team.members.filter(
                id=self.user.id
            ).exists()
        )

    # Test 5: Default board status
    def test_default_board_status(self):
        self.assertEqual(
            self.board.status,
            BoardStatus.OPEN,
        )
        self.assertIsNone(self.board.end_time)

    # Test 6: Default task status
    def test_default_task_status(self):
        self.assertEqual(
            self.task.status,
            TaskStatus.OPEN,
        )

    # Test 7: Duplicate board name
    def test_duplicate_board_name(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                ProjectBoard.objects.create(
                    name="Development",
                    description="Duplicate board",
                    team=self.team,
                    creation_time=timezone.now(),
                )

    # Test 8: Same board name in different teams
    def test_same_board_name_different_teams(self):
        another_team = Team.objects.create(
            name="Another Team",
            description="Second team",
            admin=self.user,
        )

        another_board = ProjectBoard.objects.create(
            name="Development",
            description="Another board",
            team=another_team,
            creation_time=timezone.now(),
        )

        self.assertIsNotNone(another_board.id)

    # Test 9: Duplicate task title
    def test_duplicate_task_title(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Task.objects.create(
                    title="Create API",
                    description="Duplicate task",
                    board=self.board,
                    user=self.user,
                    creation_time=timezone.now(),
                )

    # Test 10: Invalid task status
    def test_invalid_task_status(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Task.objects.filter(
                    id=self.task.id
                ).update(status="INVALID")

    # Test 11: Closed board requires end time
    def test_closed_board_requires_end_time(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                ProjectBoard.objects.filter(
                    id=self.board.id
                ).update(
                    status=BoardStatus.CLOSED,
                    end_time=None,
                )

    # Test 12: Database relationships
    def test_model_relationships(self):
        self.assertEqual(
            self.team.boards.count(), 1
        )

        self.assertEqual(
            self.board.tasks.count(), 1
        )

        self.assertEqual(
            self.user.assigned_tasks.count(), 1
        )

        self.assertEqual(
            self.user.teams.count(), 1
        )
