
import uuid

from django.db import models


# Board status choices
class BoardStatus(models.TextChoices):
    OPEN = "OPEN", "Open"
    CLOSED = "CLOSED", "Closed"


# Task status choices
class TaskStatus(models.TextChoices):
    OPEN = "OPEN", "Open"
    IN_PROGRESS = "IN_PROGRESS", "In Progress"
    COMPLETE = "COMPLETE", "Complete"


# User model
class User(models.Model):
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )

    name = models.CharField(
        max_length=64,
        unique=True,
    )

    display_name = models.CharField(max_length=128)

    creation_time = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "users"
        ordering = ["creation_time", "id"]

    def __str__(self):
        return self.name


# Team model
class Team(models.Model):
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )

    name = models.CharField(
        max_length=64,
        unique=True,
    )

    description = models.CharField(
        max_length=128,
        blank=True,
    )

    admin = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name="administered_teams",
    )

    members = models.ManyToManyField(
        User,
        related_name="teams",
        blank=True,
        db_table="team_members",
    )

    creation_time = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "teams"
        ordering = ["creation_time", "id"]

    def __str__(self):
        return self.name


# Project Board model
class ProjectBoard(models.Model):
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )

    name = models.CharField(max_length=64)

    description = models.CharField(
        max_length=128,
        blank=True,
    )

    team = models.ForeignKey(
        Team,
        on_delete=models.CASCADE,
        related_name="boards",
    )

    status = models.CharField(
        max_length=6,
        choices=BoardStatus.choices,
        default=BoardStatus.OPEN,
    )

    creation_time = models.DateTimeField()

    end_time = models.DateTimeField(
        null=True,
        blank=True,
    )

    class Meta:
        db_table = "boards"
        ordering = ["creation_time", "id"]

        constraints = [
            models.UniqueConstraint(
                fields=["team", "name"],
                name="unique_board_name_per_team",
            ),
            models.CheckConstraint(
                condition=models.Q(
                    status__in=BoardStatus.values
                ),
                name="valid_board_status",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(
                        status=BoardStatus.OPEN,
                        end_time__isnull=True,
                    )
                    |
                    models.Q(
                        status=BoardStatus.CLOSED,
                        end_time__isnull=False,
                    )
                ),
                name="valid_board_end_time",
            ),
        ]

        indexes = [
            models.Index(
                fields=["team", "status"],
                name="board_team_status_idx",
            ),
        ]

    def __str__(self):
        return self.name


# Task model
class Task(models.Model):
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )

    title = models.CharField(max_length=64)

    description = models.CharField(
        max_length=128,
        blank=True,
    )

    board = models.ForeignKey(
        ProjectBoard,
        on_delete=models.CASCADE,
        related_name="tasks",
    )

    user = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name="assigned_tasks",
    )

    status = models.CharField(
        max_length=11,
        choices=TaskStatus.choices,
        default=TaskStatus.OPEN,
    )

    creation_time = models.DateTimeField()

    class Meta:
        db_table = "tasks"
        ordering = ["creation_time", "id"]

        constraints = [
            models.UniqueConstraint(
                fields=["board", "title"],
                name="unique_task_title_per_board",
            ),
            models.CheckConstraint(
                condition=models.Q(
                    status__in=TaskStatus.values
                ),
                name="valid_task_status",
            ),
        ]

        indexes = [
            models.Index(
                fields=["board", "status"],
                name="task_board_status_idx",
            ),
        ]

    def __str__(self):
        return self.title
