
from datetime import datetime, timezone
from uuid import uuid4

from django.test import SimpleTestCase

from planner.exceptions import ValidationError
from planner.models import TaskStatus
from planner.validators import (
    parse_request,
    require_fields,
    validate_object,
    validate_string,
    validate_uuid,
    validate_datetime,
    validate_list,
    validate_uuid_list,
    validate_choice,
)


class ValidatorTests(SimpleTestCase):

    def test_valid_json(self):
        result = parse_request(
            '{"name": "john"}'
        )

        self.assertEqual(
            result,
            {"name": "john"},
        )

    def test_invalid_json(self):
        with self.assertRaises(ValidationError):
            parse_request('{"name":}')

    def test_non_string_request(self):
        with self.assertRaises(ValidationError):
            parse_request({"name": "john"})

    def test_json_array_rejected(self):
        with self.assertRaises(ValidationError):
            parse_request('["john"]')

    def test_nonstandard_json_constant(self):
        with self.assertRaises(ValidationError):
            parse_request('{"value": NaN}')

    def test_required_fields_present(self):
        data = {"name": "john"}

        self.assertEqual(
            require_fields(data, "name"),
            data,
        )

    def test_missing_required_fields(self):
        with self.assertRaises(ValidationError):
            require_fields(
                {"name": "john"},
                "name",
                "display_name",
            )

    def test_valid_nested_object(self):
        data = {"name": "john"}

        self.assertEqual(
            validate_object(data, "user"),
            data,
        )

    def test_invalid_nested_object(self):
        with self.assertRaises(ValidationError):
            validate_object([], "user")

    def test_valid_string(self):
        self.assertEqual(
            validate_string("john", "name", 64),
            "john",
        )

    def test_invalid_string_type(self):
        with self.assertRaises(ValidationError):
            validate_string(123, "name", 64)

    def test_empty_string(self):
        with self.assertRaises(ValidationError):
            validate_string("", "name", 64)

    def test_whitespace_only_string(self):
        with self.assertRaises(ValidationError):
            validate_string("   ", "name", 64)

    def test_empty_description_allowed(self):
        self.assertEqual(
            validate_string(
                "",
                "description",
                128,
                allow_empty=True,
            ),
            "",
        )

    def test_string_exact_maximum_length(self):
        value = "a" * 64

        self.assertEqual(
            validate_string(value, "name", 64),
            value,
        )

    def test_string_exceeds_maximum_length(self):
        with self.assertRaises(ValidationError):
            validate_string(
                "a" * 65,
                "name",
                64,
            )

    def test_valid_uuid(self):
        value = uuid4()

        self.assertEqual(
            validate_uuid(str(value)),
            value,
        )

    def test_invalid_uuid(self):
        with self.assertRaises(ValidationError):
            validate_uuid("invalid-id")

    def test_non_string_uuid(self):
        with self.assertRaises(ValidationError):
            validate_uuid(123)

    def test_valid_datetime(self):
        result = validate_datetime(
            "2026-12-09T10:30:00Z"
        )

        self.assertEqual(
            result,
            datetime(
                2026, 12, 9, 10, 30,
                tzinfo=timezone.utc,
            ),
        )

    def test_datetime_timezone_conversion(self):
        result = validate_datetime(
            "2026-12-09T16:00:00+05:30"
        )

        self.assertEqual(
            result,
            datetime(
                2026, 12, 9, 10, 30,
                tzinfo=timezone.utc,
            ),
        )

    def test_naive_datetime_assumed_utc(self):
        result = validate_datetime(
            "2026-12-09T10:30:00"
        )

        self.assertEqual(
            result.tzinfo,
            timezone.utc,
        )

    def test_invalid_datetime(self):
        with self.assertRaises(ValidationError):
            validate_datetime("invalid-date")

    def test_date_without_time(self):
        with self.assertRaises(ValidationError):
            validate_datetime("2026-12-09")

    def test_valid_list(self):
        self.assertEqual(
            validate_list([1, 2], "items"),
            [1, 2],
        )

    def test_invalid_list(self):
        with self.assertRaises(ValidationError):
            validate_list("invalid", "items")

    def test_empty_list(self):
        with self.assertRaises(ValidationError):
            validate_list([], "users")

    def test_list_size_limit(self):
        with self.assertRaises(ValidationError):
            validate_list(
                list(range(51)),
                "users",
                max_items=50,
            )

    def test_valid_uuid_list(self):
        first = uuid4()
        second = uuid4()

        result = validate_uuid_list(
            [str(first), str(second)]
        )

        self.assertEqual(
            result,
            [first, second],
        )

    def test_duplicate_uuid_list(self):
        value = str(uuid4())

        with self.assertRaises(ValidationError):
            validate_uuid_list(
                [value, value]
            )

    def test_invalid_uuid_in_list(self):
        with self.assertRaises(ValidationError):
            validate_uuid_list(
                [str(uuid4()), "invalid"]
            )

    def test_valid_status(self):
        result = validate_choice(
            "COMPLETE",
            "status",
            TaskStatus.values,
        )

        self.assertEqual(
            result,
            "COMPLETE",
        )

    def test_invalid_status(self):
        with self.assertRaises(ValidationError):
            validate_choice(
                "PENDING",
                "status",
                TaskStatus.values,
            )
