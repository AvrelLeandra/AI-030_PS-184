
import unittest
from datetime import date

from job_card import register_household, add_member


class TestHouseholdRegistration(unittest.TestCase):

    def setUp(self):

        self.state = {
            "households": {}
        }

    # ----------------------------------------------
    # TEST HOUSEHOLD REGISTRATION
    # ----------------------------------------------

    def test_register_household(self):

        command = {
            "household_id": "HH001",
            "village_id": "V001",
            "block_id": "B001",
            "gram_panchayat_id": "GP001",
            "category": "SC"
        }

        household = register_household(command, self.state)

        self.assertEqual(household["household_id"], "HH001")
        self.assertEqual(household["category"], "SC")
        self.assertIn("HH001", self.state["households"])

    def test_register_household_without_id(self):

        command = {}

        with self.assertRaises(ValueError):
            register_household(command, self.state)

    def test_duplicate_household_registration(self):

        command = {
            "household_id": "HH001"
        }

        register_household(command, self.state)

        with self.assertRaises(ValueError):
            register_household(command, self.state)

    # ----------------------------------------------
    # TEST MEMBER REGISTRATION
    # ----------------------------------------------

    def test_add_member(self):

        register_household(
            {"household_id": "HH001"},
            self.state
        )

        command = {
            "household_id": "HH001",
            "member_id": "M001",
            "name": "Person 1",
            "date_of_birth": "1995-04-12",
            "gender": "F",
            "is_household_head": True
        }

        member = add_member(command, self.state)

        self.assertEqual(member["member_id"], "M001")
        self.assertEqual(member["name"], "Person 1")
        self.assertEqual(member["gender"], "F")

    def test_add_member_to_nonexistent_household(self):

        command = {
            "household_id": "HH999",
            "member_id": "M001",
            "name": "Person 1",
            "date_of_birth": "1995-04-12",
            "gender": "F"
        }

        with self.assertRaises(ValueError):
            add_member(command, self.state)

    def test_add_member_without_id(self):

        register_household(
            {"household_id": "HH001"},
            self.state
        )

        command = {
            "household_id": "HH001",
            "name": "Person 1",
            "date_of_birth": "1995-04-12",
            "gender": "F"
        }

        with self.assertRaises(ValueError):
            add_member(command, self.state)

    def test_duplicate_member_registration(self):

        register_household(
            {"household_id": "HH001"},
            self.state
        )

        command = {
            "household_id": "HH001",
            "member_id": "M001",
            "name": "Person 1",
            "date_of_birth": "1995-04-12",
            "gender": "F"
        }

        add_member(command, self.state)

        with self.assertRaises(ValueError):
            add_member(command, self.state)

    def test_add_member_with_invalid_gender(self):

        register_household(
            {"household_id": "HH001"},
            self.state
        )

        command = {
            "household_id": "HH001",
            "member_id": "M001",
            "name": "Person 1",
            "date_of_birth": "1995-04-12",
            "gender": "INVALID"
        }

        with self.assertRaises(ValueError):
            add_member(command, self.state)

    def test_add_member_with_invalid_date(self):

        register_household(
            {"household_id": "HH001"},
            self.state
        )

        command = {
            "household_id": "HH001",
            "member_id": "M001",
            "name": "Person 1",
            "date_of_birth": "invalid-date",
            "gender": "F"
        }

        with self.assertRaises(ValueError):
            add_member(command, self.state)

    def test_add_member_with_future_birth_date(self):

        register_household(
            {"household_id": "HH001"},
            self.state
        )

        command = {
            "household_id": "HH001",
            "member_id": "M001",
            "name": "Person 1",
            "date_of_birth": "2090-01-01",
            "gender": "F"
        }

        with self.assertRaises(ValueError):
            add_member(command, self.state)


if __name__ == "__main__":
    unittest.main()
