
import json
from uuid import UUID, uuid4

from django.test import TestCase

from user_base import UserBase
from user_impl import UserImpl

from planner.models import User, Team

from planner.exceptions import (
    ValidationError,
    NotFoundError,
    ConflictError,
    BusinessRuleError,
)


class UserImplTests(TestCase):

    def setUp(self):
        self.api = UserImpl()

    def create_test_user(
        self,
        name="john",
        display_name="John Smith",
    ):
        response = self.api.create_user(
            json.dumps({
                "name": name,
                "display_name": display_name,
            })
        )

        return json.loads(response)["id"]

    def update_request(
        self,
        user_id,
        name="john",
        display_name="Updated John",
    ):
        return json.dumps({
            "id": user_id,
            "user": {
                "name": name,
                "display_name": display_name,
            },
        })

    # ----------------------------------------
    # Inheritance test
    # ----------------------------------------

    # Test 1
    def test_inheritance(self):
        self.assertIsInstance(
            self.api,
            UserBase,
        )

    # ----------------------------------------
    # Create user tests
    # ----------------------------------------

    # Test 2
    def test_create_user_success(self):
        user_id = self.create_test_user()

        user = User.objects.get(pk=user_id)

        self.assertEqual(user.name, "john")
        self.assertEqual(
            user.display_name,
            "John Smith",
        )

        self.assertIsNotNone(
            user.creation_time
        )

    # Test 3
    def test_create_user_returns_uuid(self):
        user_id = self.create_test_user()

        self.assertEqual(
            str(UUID(user_id)),
            user_id,
        )

    # Test 4
    def test_create_user_duplicate_name(self):
        self.create_test_user()

        with self.assertRaises(ConflictError):
            self.create_test_user()

        self.assertEqual(
            User.objects.count(),
            1,
        )

    # Test 5
    def test_create_user_missing_name(self):
        with self.assertRaises(ValidationError):
            self.api.create_user(
                '{"display_name": "John Smith"}'
            )

    # Test 6
    def test_create_user_missing_display_name(self):
        with self.assertRaises(ValidationError):
            self.api.create_user(
                '{"name": "john"}'
            )

    # Test 7
    def test_create_user_invalid_json(self):
        with self.assertRaises(ValidationError):
            self.api.create_user(
                '{"name":}'
            )

    # Test 8
    def test_create_user_empty_name(self):
        with self.assertRaises(ValidationError):
            self.create_test_user(name="")

    # Test 9
    def test_create_user_invalid_name_type(self):
        with self.assertRaises(ValidationError):
            self.create_test_user(name=123)

    # Test 10
    def test_create_user_name_length_limit(self):
        with self.assertRaises(ValidationError):
            self.create_test_user(
                name="a" * 65,
            )

    # Test 11
    def test_create_user_display_name_length_limit(self):
        with self.assertRaises(ValidationError):
            self.create_test_user(
                display_name="a" * 65,
            )

    # Test 12
    def test_create_user_exact_length_limit(self):
        user_id = self.create_test_user(
            name="a" * 64,
            display_name="b" * 64,
        )

        self.assertTrue(
            User.objects.filter(
                pk=user_id
            ).exists()
        )

    # ----------------------------------------
    # List users tests
    # ----------------------------------------

    # Test 13
    def test_list_users_empty(self):
        result = json.loads(
            self.api.list_users()
        )

        self.assertEqual(result, [])

    # Test 14
    def test_list_users_multiple(self):
        self.create_test_user()

        self.create_test_user(
            name="alice",
            display_name="Alice Smith",
        )

        result = json.loads(
            self.api.list_users()
        )

        self.assertEqual(len(result), 2)

        self.assertEqual(
            result[0]["name"],
            "john",
        )

        self.assertEqual(
            result[1]["name"],
            "alice",
        )

    # Test 15
    def test_list_users_response_fields(self):
        self.create_test_user()

        result = json.loads(
            self.api.list_users()
        )

        self.assertEqual(
            set(result[0].keys()),
            {
                "name",
                "display_name",
                "creation_time",
            },
        )

    # ----------------------------------------
    # Describe user tests
    # ----------------------------------------

    # Test 16
    def test_describe_user_success(self):
        user_id = self.create_test_user()

        result = json.loads(
            self.api.describe_user(
                json.dumps({"id": user_id})
            )
        )

        self.assertEqual(
            result["name"],
            "john",
        )

        self.assertEqual(
            result["description"],
            "John Smith",
        )

        self.assertIn(
            "creation_time",
            result,
        )

        self.assertEqual(
            set(result.keys()),
            {
                "name",
                "description",
                "creation_time",
            },
        )

    # Test 17
    def test_describe_user_not_found(self):
        with self.assertRaises(NotFoundError):
            self.api.describe_user(
                json.dumps({
                    "id": str(uuid4()),
                })
            )

    # Test 18
    def test_describe_user_invalid_id(self):
        with self.assertRaises(ValidationError):
            self.api.describe_user(
                '{"id": "invalid-id"}'
            )

    # ----------------------------------------
    # Update user tests
    # ----------------------------------------

    # Test 19
    def test_update_user_success(self):
        user_id = self.create_test_user()

        response = self.api.update_user(
            self.update_request(user_id)
        )

        user = User.objects.get(pk=user_id)

        self.assertEqual(
            user.display_name,
            "Updated John",
        )

        self.assertEqual(
            json.loads(response),
            {},
        )

    # Test 20
    def test_update_user_name_immutable(self):
        user_id = self.create_test_user()

        with self.assertRaises(BusinessRuleError):
            self.api.update_user(
                self.update_request(
                    user_id,
                    name="new_username",
                )
            )

        user = User.objects.get(pk=user_id)

        self.assertEqual(
            user.name,
            "john",
        )

        self.assertEqual(
            user.display_name,
            "John Smith",
        )

    # Test 21
    def test_update_user_display_name_128(self):
        user_id = self.create_test_user()

        self.api.update_user(
            self.update_request(
                user_id,
                display_name="a" * 128,
            )
        )

        user = User.objects.get(pk=user_id)

        self.assertEqual(
            len(user.display_name),
            128,
        )

    # Test 22
    def test_update_user_display_name_129(self):
        user_id = self.create_test_user()

        with self.assertRaises(ValidationError):
            self.api.update_user(
                self.update_request(
                    user_id,
                    display_name="a" * 129,
                )
            )

    # Test 23
    def test_update_user_not_found(self):
        with self.assertRaises(NotFoundError):
            self.api.update_user(
                self.update_request(
                    str(uuid4())
                )
            )

    # Test 24
    def test_update_user_invalid_nested_object(self):
        user_id = self.create_test_user()

        with self.assertRaises(ValidationError):
            self.api.update_user(
                json.dumps({
                    "id": user_id,
                    "user": [],
                })
            )

    # Test 25
    def test_update_user_missing_field(self):
        user_id = self.create_test_user()

        with self.assertRaises(ValidationError):
            self.api.update_user(
                json.dumps({
                    "id": user_id,
                    "user": {
                        "name": "john",
                    },
                })
            )

    # Test 26
    def test_update_user_preserves_creation_time(self):
        user_id = self.create_test_user()

        user = User.objects.get(pk=user_id)

        original_time = user.creation_time

        self.api.update_user(
            self.update_request(user_id)
        )

        user.refresh_from_db()

        self.assertEqual(
            user.creation_time,
            original_time,
        )

    # ----------------------------------------
    # Get user teams tests
    # ----------------------------------------

    # Test 27
    def test_get_user_teams_empty(self):
        user_id = self.create_test_user()

        result = json.loads(
            self.api.get_user_teams(
                json.dumps({"id": user_id})
            )
        )

        self.assertEqual(result, [])

    # Test 28
    def test_get_user_teams_success(self):
        user_id = self.create_test_user()

        user = User.objects.get(pk=user_id)

        team = Team.objects.create(
            name="Development Team",
            description="Backend development",
            admin=user,
        )

        team.members.add(user)

        result = json.loads(
            self.api.get_user_teams(
                json.dumps({"id": user_id})
            )
        )

        self.assertEqual(len(result), 1)

        self.assertEqual(
            result[0]["name"],
            "Development Team",
        )

        self.assertEqual(
            result[0]["description"],
            "Backend development",
        )

        self.assertEqual(
            set(result[0].keys()),
            {
                "name",
                "description",
                "creation_time",
            },
        )

    # Test 29
    def test_get_user_teams_excludes_unrelated(self):
        user_id = self.create_test_user()

        other_id = self.create_test_user(
            name="alice",
            display_name="Alice Smith",
        )

        other_user = User.objects.get(
            pk=other_id
        )

        team = Team.objects.create(
            name="Other Team",
            description="Unrelated team",
            admin=other_user,
        )

        team.members.add(other_user)

        result = json.loads(
            self.api.get_user_teams(
                json.dumps({"id": user_id})
            )
        )

        self.assertEqual(result, [])

    # Test 30
    def test_get_user_teams_not_found(self):
        with self.assertRaises(NotFoundError):
            self.api.get_user_teams(
                json.dumps({
                    "id": str(uuid4()),
                })
            )
