
import unittest
from datetime import date

from work_demand import (
    convert_to_date,
    get_effective_start_date,
    get_work_deadline,
    create_work_demand,
    get_demand_by_id
)


class TestWorkDemand(unittest.TestCase):

    # --------------------------------------------------
    # SETUP
    # --------------------------------------------------
    

    def setUp(self):
        self.state = {
            "households": {
                "HH001": {
                    "household_id": "HH001",
                    "members": {
                        "M001": {
                            "member_id": "M001",
                            "date_of_birth": date(1995, 5, 10),
                            "active": True
                        },
                        "M002": {
                            "member_id": "M002",
                            "date_of_birth": date(2000, 8, 15),
                            "active": True
                        },
                        "M003": {
                            "member_id": "M003",
                            "date_of_birth": date(2012, 4, 20),
                            "active": True
                        },
                        "M004": {
                            "member_id": "M004",
                            "date_of_birth": date(1998, 3, 12),
                            "active": False
                        }
                    }
                }
            },

            "job_cards": {
                "JC001": {
                    "job_card_id": "JC001",
                    "household_id": "HH001",
                    "status": "ACTIVE"
                }
            },

            "work_demands": {}
        }

        self.command = {
            "type": "WORK_DEMAND",
            "demand_id": "D001",
            "household_id": "HH001",
            "member_ids": ["M001", "M002"],
            "demand_date": "2026-01-01",
            "requested_start_date": "2026-01-05",
            "days_requested": 10
        }

    # --------------------------------------------------
    # DATE CONVERSION TESTS
    # --------------------------------------------------

    def test_convert_string_to_date(self):
        result = convert_to_date("2026-01-01")

        self.assertEqual(result, date(2026, 1, 1))

    def test_convert_existing_date(self):
        input_date = date(2026, 1, 1)

        result = convert_to_date(input_date)

        self.assertEqual(result, input_date)

    # --------------------------------------------------
    # EFFECTIVE START DATE TESTS
    # --------------------------------------------------

    def test_effective_start_date_uses_requested_date(self):
        result = get_effective_start_date(
            "2026-01-01",
            "2026-01-05"
        )

        self.assertEqual(result, date(2026, 1, 5))

    def test_effective_start_date_uses_demand_date(self):
        result = get_effective_start_date(
            "2026-01-10",
            "2026-01-05"
        )

        self.assertEqual(result, date(2026, 1, 10))

    # --------------------------------------------------
    # WORK DEADLINE TESTS
    # --------------------------------------------------

    def test_work_deadline_is_15_days_after_effective_date(self):
        result = get_work_deadline(
            "2026-01-01",
            "2026-01-05"
        )

        self.assertEqual(result, date(2026, 1, 20))

    def test_work_deadline_crosses_financial_year(self):
        result = get_work_deadline(
            "2027-03-20",
            "2027-03-25"
        )

        self.assertEqual(result, date(2027, 4, 9))

    # --------------------------------------------------
    # VALID WORK DEMAND TEST
    # --------------------------------------------------

    def test_create_valid_work_demand(self):
        result = create_work_demand(
            self.command,
            self.state
        )

        self.assertEqual(result["demand_id"], "D001")
        self.assertEqual(result["household_id"], "HH001")
        self.assertEqual(result["member_ids"], ["M001", "M002"])
        self.assertEqual(result["days_requested"], 10)
        self.assertEqual(result["status"], "OPEN")

        self.assertIn("D001", self.state["work_demands"])

    # --------------------------------------------------
    # DEMAND ID VALIDATION
    # --------------------------------------------------

    def test_missing_demand_id(self):
        self.command.pop("demand_id")

        with self.assertRaises(ValueError):
            create_work_demand(self.command, self.state)

    def test_duplicate_demand_id(self):
        create_work_demand(self.command, self.state)

        with self.assertRaises(ValueError):
            create_work_demand(self.command, self.state)

    # --------------------------------------------------
    # HOUSEHOLD AND JOB CARD VALIDATION
    # --------------------------------------------------

    def test_nonexistent_household(self):
        self.command["household_id"] = "HH999"

        with self.assertRaises(ValueError):
            create_work_demand(self.command, self.state)

    def test_household_without_active_job_card(self):
        self.state["job_cards"]["JC001"]["status"] = "SUSPENDED"

        with self.assertRaises(ValueError):
            create_work_demand(self.command, self.state)

    # --------------------------------------------------
    # MEMBER VALIDATION
    # --------------------------------------------------

    def test_nonexistent_member(self):
        self.command["member_ids"] = ["M999"]

        with self.assertRaises(ValueError):
            create_work_demand(self.command, self.state)

    def test_duplicate_member_ids(self):
        self.command["member_ids"] = ["M001", "M001"]

        with self.assertRaises(ValueError):
            create_work_demand(self.command, self.state)

    def test_inactive_member(self):
        self.command["member_ids"] = ["M004"]

        with self.assertRaises(ValueError):
            create_work_demand(self.command, self.state)

    def test_member_below_18(self):
        self.command["member_ids"] = ["M003"]

        with self.assertRaises(ValueError):
            create_work_demand(self.command, self.state)

    # --------------------------------------------------
    # DATE AND DAYS VALIDATION
    # --------------------------------------------------

    def test_missing_demand_date(self):
        self.command.pop("demand_date")

        with self.assertRaises(ValueError):
            create_work_demand(self.command, self.state)

    def test_future_demand_date(self):
        self.command["demand_date"] = "2099-01-01"

        with self.assertRaises(ValueError):
            create_work_demand(self.command, self.state)

    def test_zero_days_requested(self):
        self.command["days_requested"] = 0

        with self.assertRaises(ValueError):
            create_work_demand(self.command, self.state)

    def test_negative_days_requested(self):
        self.command["days_requested"] = -5

        with self.assertRaises(ValueError):
            create_work_demand(self.command, self.state)

    def test_get_existing_work_demand(self):
        create_work_demand(self.command, self.state)

        result = get_demand_by_id("D001", self.state)

        self.assertEqual(result["demand_id"], "D001")

    def test_get_nonexistent_work_demand(self):
        result = get_demand_by_id("D999", self.state)

        self.assertIsNone(result)


if __name__ == "__main__":
    unittest.main()
