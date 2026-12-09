
import json
from datetime import datetime, timezone
from uuid import uuid4

from django.test import TestCase

from planner.exceptions import (
    NotFoundError,
    ValidationError,
)

from planner.models import User

from planner.utils import (
    get_object,
    get_objects,
    format_datetime,
    json_response,
)


class UtilityTests(TestCase):

    def setUp(self):
        self.user = User.objects.create(
            name="john",
            display_name="John Smith",
        )

        self.second_user = User.objects.create(
            name="alice",
            display_name="Alice Smith",
        )

    def test_get_existing_object(self):
        result = get_object(
            User,
            str(self.user.id),
        )

        self.assertEqual(
            result,
            self.user,
        )

    def test_get_object_with_uuid_instance(self):
        result = get_object(
            User,
            self.user.id,
        )

        self.assertEqual(
            result,
            self.user,
        )

    def test_get_missing_object(self):
        with self.assertRaises(NotFoundError):
            get_object(
                User,
                str(uuid4()),
            )

    def test_get_object_invalid_uuid(self):
        with self.assertRaises(ValidationError):
            get_object(
                User,
                "invalid-id",
            )

    def test_get_object_with_filtered_queryset(self):
        queryset = User.objects.filter(
            name="alice"
        )

        with self.assertRaises(NotFoundError):
            get_object(
                User,
                self.user.id,
                queryset=queryset,
            )

    def test_get_multiple_objects(self):
        result = get_objects(
            User,
            [
                self.user.id,
                self.second_user.id,
            ],
        )

        self.assertEqual(
            result,
            [self.user, self.second_user],
        )

    def test_get_multiple_objects_preserves_order(self):
        result = get_objects(
            User,
            [
                self.second_user.id,
                self.user.id,
            ],
        )

        self.assertEqual(
            result,
            [self.second_user, self.user],
        )

    def test_get_multiple_objects_single_query(self):
        with self.assertNumQueries(1):
            result = get_objects(
                User,
                [
                    self.user.id,
                    self.second_user.id,
                ],
            )

        self.assertEqual(len(result), 2)

    def test_get_multiple_objects_missing_id(self):
        with self.assertRaises(NotFoundError):
            get_objects(
                User,
                [
                    self.user.id,
                    uuid4(),
                ],
            )

    def test_format_datetime(self):
        value = datetime(
            2026, 12, 9, 10, 30,
            tzinfo=timezone.utc,
        )

        self.assertEqual(
            format_datetime(value),
            "2026-12-09T10:30:00Z",
        )

    def test_format_datetime_none(self):
        self.assertIsNone(
            format_datetime(None)
        )

    def test_json_response_dictionary(self):
        response = json_response(
            {"name": "john"}
        )

        self.assertIsInstance(
            response,
            str,
        )

        self.assertEqual(
            json.loads(response),
            {"name": "john"},
        )

    def test_json_response_uuid(self):
        response = json_response(
            {"id": self.user.id}
        )

        self.assertEqual(
            json.loads(response),
            {"id": str(self.user.id)},
        )

    def test_json_response_datetime(self):
        value = datetime(
            2026, 12, 9, 10, 30,
            tzinfo=timezone.utc,
        )

        response = json_response(
            {"creation_time": value}
        )

        self.assertEqual(
            json.loads(response),
            {
                "creation_time":
                "2026-12-09T10:30:00Z"
            },
        )

    def test_json_response_list(self):
        data = [
            {"name": "john"},
            {"name": "alice"},
        ]

        self.assertEqual(
            json.loads(json_response(data)),
            data,
        )

    def test_json_response_unicode(self):
        data = {"name": "नमस्ते"}

        self.assertEqual(
            json.loads(json_response(data)),
            data,
        )

    def test_json_response_unsupported_type(self):
        with self.assertRaises(TypeError):
            json_response(
                {"value": object()}
            )
