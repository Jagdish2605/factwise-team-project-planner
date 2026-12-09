
import json
from uuid import UUID, uuid4

from django.test import TestCase

from team_base import TeamBase
from team_impl import TeamImpl
from user_impl import UserImpl

from planner.models import Team, User

from planner.exceptions import (
    ValidationError,
    NotFoundError,
    ConflictError,
    BusinessRuleError,
)


class TeamImplTests(TestCase):

    def setUp(self):
        self.api = TeamImpl()
        self.user_api = UserImpl()

        self.admin_id = self.create_user(
            "john",
            "John Smith",
        )

        self.alice_id = self.create_user(
            "alice",
            "Alice Smith",
        )

        self.bob_id = self.create_user(
            "bob",
            "Bob Smith",
        )

    # ----------------------------------------
    # Reusable test helpers
    # ----------------------------------------

    def create_user(self, name, display_name):
        response = self.user_api.create_user(
            json.dumps({
                "name": name,
                "display_name": display_name,
            })
        )

        return json.loads(response)["id"]

    def create_team(
        self,
        name="Development Team",
        description="Backend development",
        admin_id=None,
    ):
        if admin_id is None:
            admin_id = self.admin_id

        response = self.api.create_team(
            json.dumps({
                "name": name,
                "description": description,
                "admin": admin_id,
            })
        )

        return json.loads(response)["id"]

    def id_request(self, team_id):
        return json.dumps({
            "id": team_id,
        })

    def membership_request(
        self,
        team_id,
        user_ids,
    ):
        return json.dumps({
            "id": team_id,
            "users": user_ids,
        })

    def update_request(
        self,
        team_id,
        name="Engineering Team",
        description="Updated description",
        admin_id=None,
    ):
        if admin_id is None:
            admin_id = self.admin_id

        return json.dumps({
            "id": team_id,
            "team": {
                "name": name,
                "description": description,
                "admin": admin_id,
            },
        })

    def create_bulk_users(self, count):
        users = [
            User(
                name=f"bulk_user_{index}",
                display_name=f"Bulk User {index}",
            )
            for index in range(count)
        ]

        User.objects.bulk_create(users)

        return [
            str(user.id)
            for user in users
        ]

    # ----------------------------------------
    # Inheritance test
    # ----------------------------------------

    # Test 1
    def test_inheritance(self):
        self.assertIsInstance(
            self.api,
            TeamBase,
        )

    # ----------------------------------------
    # Create team tests
    # ----------------------------------------

    # Test 2
    def test_create_team_success(self):
        team_id = self.create_team()

        team = Team.objects.get(pk=team_id)

        self.assertEqual(
            team.name,
            "Development Team",
        )

        self.assertEqual(
            team.description,
            "Backend development",
        )

        self.assertEqual(
            str(team.admin_id),
            self.admin_id,
        )

        self.assertIsNotNone(
            team.creation_time
        )

    # Test 3
    def test_create_team_returns_uuid(self):
        team_id = self.create_team()

        self.assertEqual(
            str(UUID(team_id)),
            team_id,
        )

    # Test 4
    def test_create_team_admin_is_member(self):
        team_id = self.create_team()

        team = Team.objects.get(pk=team_id)

        self.assertTrue(
            team.members.filter(
                pk=self.admin_id
            ).exists()
        )

        self.assertEqual(
            team.members.count(),
            1,
        )

    # Test 5
    def test_create_team_duplicate_name(self):
        self.create_team()

        with self.assertRaises(ConflictError):
            self.create_team()

        self.assertEqual(
            Team.objects.count(),
            1,
        )

    # Test 6
    def test_create_team_missing_field(self):
        with self.assertRaises(ValidationError):
            self.api.create_team(
                json.dumps({
                    "name": "Development Team",
                    "admin": self.admin_id,
                })
            )

    # Test 7
    def test_create_team_name_length(self):
        with self.assertRaises(ValidationError):
            self.create_team(
                name="a" * 65
            )

    # Test 8
    def test_create_team_description_length(self):
        with self.assertRaises(ValidationError):
            self.create_team(
                description="a" * 129
            )

    # Test 9
    def test_create_team_exact_length_limits(self):
        team_id = self.create_team(
            name="a" * 64,
            description="b" * 128,
        )

        team = Team.objects.get(pk=team_id)

        self.assertEqual(len(team.name), 64)
        self.assertEqual(
            len(team.description),
            128,
        )

    # Test 10
    def test_create_team_empty_description(self):
        team_id = self.create_team(
            description=""
        )

        team = Team.objects.get(pk=team_id)

        self.assertEqual(
            team.description,
            "",
        )

    # Test 11
    def test_create_team_admin_not_found(self):
        with self.assertRaises(NotFoundError):
            self.create_team(
                admin_id=str(uuid4())
            )

        self.assertEqual(
            Team.objects.count(),
            0,
        )

    # Test 12
    def test_create_team_invalid_admin_id(self):
        with self.assertRaises(ValidationError):
            self.create_team(
                admin_id="invalid-id"
            )

    # Test 13
    def test_create_team_invalid_json(self):
        with self.assertRaises(ValidationError):
            self.api.create_team(
                '{"name":}'
            )

    # ----------------------------------------
    # List teams tests
    # ----------------------------------------

    # Test 14
    def test_list_teams_empty(self):
        result = json.loads(
            self.api.list_teams()
        )

        self.assertEqual(result, [])

    # Test 15
    def test_list_teams_multiple(self):
        self.create_team()

        self.create_team(
            name="Testing Team",
            admin_id=self.alice_id,
        )

        result = json.loads(
            self.api.list_teams()
        )

        self.assertEqual(len(result), 2)

        self.assertEqual(
            result[0]["name"],
            "Development Team",
        )

        self.assertEqual(
            result[1]["name"],
            "Testing Team",
        )

    # Test 16
    def test_list_teams_response_fields(self):
        self.create_team()

        result = json.loads(
            self.api.list_teams()
        )

        self.assertEqual(
            set(result[0].keys()),
            {
                "name",
                "description",
                "creation_time",
                "admin",
            },
        )

        self.assertEqual(
            result[0]["admin"],
            self.admin_id,
        )

    # ----------------------------------------
    # Describe team tests
    # ----------------------------------------

    # Test 17
    def test_describe_team_success(self):
        team_id = self.create_team()

        result = json.loads(
            self.api.describe_team(
                self.id_request(team_id)
            )
        )

        self.assertEqual(
            result["name"],
            "Development Team",
        )

        self.assertEqual(
            result["description"],
            "Backend development",
        )

        self.assertEqual(
            result["admin"],
            self.admin_id,
        )

        self.assertEqual(
            set(result.keys()),
            {
                "name",
                "description",
                "creation_time",
                "admin",
            },
        )

    # Test 18
    def test_describe_team_not_found(self):
        with self.assertRaises(NotFoundError):
            self.api.describe_team(
                self.id_request(str(uuid4()))
            )

    # Test 19
    def test_describe_team_invalid_id(self):
        with self.assertRaises(ValidationError):
            self.api.describe_team(
                self.id_request("invalid-id")
            )

    # ----------------------------------------
    # Update team tests
    # ----------------------------------------

    # Test 20
    def test_update_team_success(self):
        team_id = self.create_team()

        response = self.api.update_team(
            self.update_request(team_id)
        )

        team = Team.objects.get(pk=team_id)

        self.assertEqual(
            team.name,
            "Engineering Team",
        )

        self.assertEqual(
            team.description,
            "Updated description",
        )

        self.assertEqual(
            json.loads(response),
            {},
        )

    # Test 21
    def test_update_team_same_name_allowed(self):
        team_id = self.create_team()

        self.api.update_team(
            self.update_request(
                team_id,
                name="Development Team",
            )
        )

        team = Team.objects.get(pk=team_id)

        self.assertEqual(
            team.name,
            "Development Team",
        )

    # Test 22
    def test_update_team_duplicate_name(self):
        team_id = self.create_team()

        self.create_team(
            name="Testing Team"
        )

        with self.assertRaises(ConflictError):
            self.api.update_team(
                self.update_request(
                    team_id,
                    name="Testing Team",
                )
            )

        team = Team.objects.get(pk=team_id)

        self.assertEqual(
            team.name,
            "Development Team",
        )

    # Test 23
    def test_update_team_admin_replacement(self):
        team_id = self.create_team()

        self.api.update_team(
            self.update_request(
                team_id,
                admin_id=self.alice_id,
            )
        )

        team = Team.objects.get(pk=team_id)

        self.assertEqual(
            str(team.admin_id),
            self.alice_id,
        )

        self.assertTrue(
            team.members.filter(
                pk=self.alice_id
            ).exists()
        )

        self.assertTrue(
            team.members.filter(
                pk=self.admin_id
            ).exists()
        )

        self.assertEqual(
            team.members.count(),
            2,
        )

    # Test 24
    def test_update_team_admin_not_found(self):
        team_id = self.create_team()

        with self.assertRaises(NotFoundError):
            self.api.update_team(
                self.update_request(
                    team_id,
                    admin_id=str(uuid4()),
                )
            )

    # Test 25
    def test_update_team_not_found(self):
        with self.assertRaises(NotFoundError):
            self.api.update_team(
                self.update_request(
                    str(uuid4())
                )
            )

    # Test 26
    def test_update_team_invalid_nested_object(self):
        team_id = self.create_team()

        with self.assertRaises(ValidationError):
            self.api.update_team(
                json.dumps({
                    "id": team_id,
                    "team": [],
                })
            )

    # Test 27
    def test_update_team_preserves_creation_time(self):
        team_id = self.create_team()

        team = Team.objects.get(pk=team_id)

        original_time = team.creation_time

        self.api.update_team(
            self.update_request(team_id)
        )

        team.refresh_from_db()

        self.assertEqual(
            team.creation_time,
            original_time,
        )

    # Test 28
    def test_update_team_admin_at_full_capacity(self):
        team_id = self.create_team()

        user_ids = self.create_bulk_users(49)

        self.api.add_users_to_team(
            self.membership_request(
                team_id,
                user_ids,
            )
        )

        with self.assertRaises(BusinessRuleError):
            self.api.update_team(
                self.update_request(
                    team_id,
                    admin_id=self.alice_id,
                )
            )

        team = Team.objects.get(pk=team_id)

        self.assertEqual(
            str(team.admin_id),
            self.admin_id,
        )

        self.assertEqual(
            team.members.count(),
            50,
        )

    # ----------------------------------------
    # Add users to team tests
    # ----------------------------------------

    # Test 29
    def test_add_users_success(self):
        team_id = self.create_team()

        response = self.api.add_users_to_team(
            self.membership_request(
                team_id,
                [
                    self.alice_id,
                    self.bob_id,
                ],
            )
        )

        team = Team.objects.get(pk=team_id)

        self.assertEqual(
            team.members.count(),
            3,
        )

        self.assertEqual(
            json.loads(response),
            {},
        )

    # Test 30
    def test_add_existing_member_is_idempotent(self):
        team_id = self.create_team()

        request = self.membership_request(
            team_id,
            [self.alice_id],
        )

        self.api.add_users_to_team(request)
        self.api.add_users_to_team(request)

        team = Team.objects.get(pk=team_id)

        self.assertEqual(
            team.members.count(),
            2,
        )

    # Test 31
    def test_add_users_missing_user_is_atomic(self):
        team_id = self.create_team()

        with self.assertRaises(NotFoundError):
            self.api.add_users_to_team(
                self.membership_request(
                    team_id,
                    [
                        self.alice_id,
                        str(uuid4()),
                    ],
                )
            )

        team = Team.objects.get(pk=team_id)

        self.assertEqual(
            team.members.count(),
            1,
        )

    # Test 32
    def test_add_users_duplicate_ids(self):
        team_id = self.create_team()

        with self.assertRaises(ValidationError):
            self.api.add_users_to_team(
                self.membership_request(
                    team_id,
                    [
                        self.alice_id,
                        self.alice_id,
                    ],
                )
            )

    # Test 33
    def test_add_users_batch_limit(self):
        team_id = self.create_team()

        user_ids = [
            str(uuid4())
            for _ in range(51)
        ]

        with self.assertRaises(ValidationError):
            self.api.add_users_to_team(
                self.membership_request(
                    team_id,
                    user_ids,
                )
            )

    # Test 34
    def test_add_users_exact_team_capacity(self):
        team_id = self.create_team()

        user_ids = self.create_bulk_users(49)

        self.api.add_users_to_team(
            self.membership_request(
                team_id,
                user_ids,
            )
        )

        team = Team.objects.get(pk=team_id)

        self.assertEqual(
            team.members.count(),
            50,
        )

    # Test 35
    def test_add_users_exceeds_team_capacity(self):
        team_id = self.create_team()

        user_ids = self.create_bulk_users(50)

        with self.assertRaises(BusinessRuleError):
            self.api.add_users_to_team(
                self.membership_request(
                    team_id,
                    user_ids,
                )
            )

        team = Team.objects.get(pk=team_id)

        self.assertEqual(
            team.members.count(),
            1,
        )

    # Test 36
    def test_add_users_invalid_list(self):
        team_id = self.create_team()

        with self.assertRaises(ValidationError):
            self.api.add_users_to_team(
                self.membership_request(
                    team_id,
                    "invalid-list",
                )
            )

    # ----------------------------------------
    # Remove users from team tests
    # ----------------------------------------

    # Test 37
    def test_remove_users_success(self):
        team_id = self.create_team()

        self.api.add_users_to_team(
            self.membership_request(
                team_id,
                [self.alice_id],
            )
        )

        response = (
            self.api.remove_users_from_team(
                self.membership_request(
                    team_id,
                    [self.alice_id],
                )
            )
        )

        team = Team.objects.get(pk=team_id)

        self.assertEqual(
            team.members.count(),
            1,
        )

        self.assertTrue(
            User.objects.filter(
                pk=self.alice_id
            ).exists()
        )

        self.assertEqual(
            json.loads(response),
            {},
        )

    # Test 38
    def test_remove_admin_is_rejected(self):
        team_id = self.create_team()

        with self.assertRaises(BusinessRuleError):
            self.api.remove_users_from_team(
                self.membership_request(
                    team_id,
                    [self.admin_id],
                )
            )

        team = Team.objects.get(pk=team_id)

        self.assertEqual(
            team.members.count(),
            1,
        )

    # Test 39
    def test_remove_admin_batch_is_atomic(self):
        team_id = self.create_team()

        self.api.add_users_to_team(
            self.membership_request(
                team_id,
                [self.alice_id],
            )
        )

        with self.assertRaises(BusinessRuleError):
            self.api.remove_users_from_team(
                self.membership_request(
                    team_id,
                    [
                        self.alice_id,
                        self.admin_id,
                    ],
                )
            )

        team = Team.objects.get(pk=team_id)

        self.assertEqual(
            team.members.count(),
            2,
        )

    # Test 40
    def test_remove_non_member_is_idempotent(self):
        team_id = self.create_team()

        self.api.remove_users_from_team(
            self.membership_request(
                team_id,
                [self.alice_id],
            )
        )

        team = Team.objects.get(pk=team_id)

        self.assertEqual(
            team.members.count(),
            1,
        )

    # Test 41
    def test_remove_missing_user_is_atomic(self):
        team_id = self.create_team()

        self.api.add_users_to_team(
            self.membership_request(
                team_id,
                [self.alice_id],
            )
        )

        with self.assertRaises(NotFoundError):
            self.api.remove_users_from_team(
                self.membership_request(
                    team_id,
                    [
                        self.alice_id,
                        str(uuid4()),
                    ],
                )
            )

        team = Team.objects.get(pk=team_id)

        self.assertEqual(
            team.members.count(),
            2,
        )

    # ----------------------------------------
    # List team users tests
    # ----------------------------------------

    # Test 42
    def test_list_team_users_success(self):
        team_id = self.create_team()

        self.api.add_users_to_team(
            self.membership_request(
                team_id,
                [self.alice_id],
            )
        )

        result = json.loads(
            self.api.list_team_users(
                self.id_request(team_id)
            )
        )

        self.assertEqual(len(result), 2)

        returned_ids = {
            user["id"]
            for user in result
        }

        self.assertEqual(
            returned_ids,
            {
                self.admin_id,
                self.alice_id,
            },
        )

        self.assertEqual(
            set(result[0].keys()),
            {
                "id",
                "name",
                "display_name",
            },
        )

    # Test 43
    def test_list_team_users_excludes_non_members(self):
        team_id = self.create_team()

        result = json.loads(
            self.api.list_team_users(
                self.id_request(team_id)
            )
        )

        self.assertEqual(len(result), 1)

        self.assertEqual(
            result[0]["id"],
            self.admin_id,
        )

    # Test 44
    def test_list_team_users_not_found(self):
        with self.assertRaises(NotFoundError):
            self.api.list_team_users(
                self.id_request(str(uuid4()))
            )

    # ----------------------------------------
    # UserImpl integration test
    # ----------------------------------------

    # Test 45
    def test_user_team_membership_integration(self):
        team_id = self.create_team()

        self.api.add_users_to_team(
            self.membership_request(
                team_id,
                [self.alice_id],
            )
        )

        result = json.loads(
            self.user_api.get_user_teams(
                json.dumps({
                    "id": self.alice_id,
                })
            )
        )

        self.assertEqual(len(result), 1)

        self.assertEqual(
            result[0]["name"],
            "Development Team",
        )

        self.api.remove_users_from_team(
            self.membership_request(
                team_id,
                [self.alice_id],
            )
        )

        result = json.loads(
            self.user_api.get_user_teams(
                json.dumps({
                    "id": self.alice_id,
                })
            )
        )

        self.assertEqual(result, [])
