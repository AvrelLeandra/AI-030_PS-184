
import unittest
from datetime import date

from job_card import (
    apply_for_job_card,
    issue_job_card,
    activate_job_card,
    suspend_job_card,
    delete_job_card,
    is_job_card_active
)


class TestJobCard(unittest.TestCase):

    # ----------------------------------------------
    # SETUP TEST DATA
    # ----------------------------------------------

    def setUp(self):
        """
        This function runs before every test.

        It creates a fresh household and an empty
        job-card and allocation collection.
        """

        self.state = {
            "households": {
                "HH001": {
                    "household_id": "HH001"
                }
            },
            "job_cards": {},
            "allocations": {}
        }

        self.application_command = {
            "job_card_id": "JC001",
            "household_id": "HH001",
            "application_date": "2026-12-01"
        }

    # ----------------------------------------------
    # HELPER FUNCTION
    # ----------------------------------------------

    def create_applied_job_card(self):
        apply_for_job_card(
            self.application_command,
            self.state
        )

    def create_issued_job_card(self):
        self.create_applied_job_card()

        command = {
            "job_card_id": "JC001",
            "issue_date": "2026-12-10"
        }

        issue_job_card(command, self.state)

    def create_active_job_card(self):
        self.create_issued_job_card()

        command = {
            "job_card_id": "JC001",
            "activation_date": "2026-12-11"
        }

        activate_job_card(command, self.state)

    # ----------------------------------------------
    # TEST APPLICATION
    # ----------------------------------------------

    def test_apply_for_job_card(self):

        result = apply_for_job_card(
            self.application_command,
            self.state
        )

        self.assertEqual(result["status"], "APPLIED")
        self.assertEqual(result["household_id"], "HH001")

    def test_application_for_nonexistent_household(self):

        command = {
            "job_card_id": "JC002",
            "household_id": "HH999",
            "application_date": "2026-12-01"
        }

        with self.assertRaises(ValueError):
            apply_for_job_card(command, self.state)

    def test_duplicate_job_card_application(self):

        self.create_applied_job_card()

        with self.assertRaises(ValueError):
            apply_for_job_card(
                self.application_command,
                self.state
            )

    # ----------------------------------------------
    # TEST ISSUANCE
    # ----------------------------------------------

    def test_issue_job_card_within_15_days(self):

        self.create_applied_job_card()

        command = {
            "job_card_id": "JC001",
            "issue_date": "2026-12-16"
        }

        result = issue_job_card(command, self.state)

        self.assertEqual(result["status"], "ISSUED")

    def test_issue_job_card_on_15_day_boundary(self):

        self.create_applied_job_card()

        command = {
            "job_card_id": "JC001",
            "issue_date": "2026-12-16"
        }

        result = issue_job_card(command, self.state)

        self.assertEqual(result["issue_date"], date(2026, 12, 16))

    def test_issue_job_card_after_15_days(self):

        self.create_applied_job_card()

        command = {
            "job_card_id": "JC001",
            "issue_date": "2026-12-17"
        }

        with self.assertRaises(ValueError):
            issue_job_card(command, self.state)

    def test_issue_before_application_date(self):

        self.create_applied_job_card()

        command = {
            "job_card_id": "JC001",
            "issue_date": "2026-11-30"
        }

        with self.assertRaises(ValueError):
            issue_job_card(command, self.state)

    def test_issue_nonexistent_job_card(self):

        command = {
            "job_card_id": "JC999",
            "issue_date": "2026-12-10"
        }

        with self.assertRaises(ValueError):
            issue_job_card(command, self.state)

    # ----------------------------------------------
    # TEST ACTIVATION
    # ----------------------------------------------

    def test_activate_issued_job_card(self):

        self.create_issued_job_card()

        command = {
            "job_card_id": "JC001",
            "activation_date": "2026-12-11"
        }

        result = activate_job_card(command, self.state)

        self.assertEqual(result["status"], "ACTIVE")

    def test_activate_before_issue_date(self):

        self.create_issued_job_card()

        command = {
            "job_card_id": "JC001",
            "activation_date": "2026-12-09"
        }

        with self.assertRaises(ValueError):
            activate_job_card(command, self.state)

    def test_cannot_activate_applied_job_card(self):

        self.create_applied_job_card()

        command = {
            "job_card_id": "JC001",
            "activation_date": "2026-12-10"
        }

        with self.assertRaises(ValueError):
            activate_job_card(command, self.state)

    # ----------------------------------------------
    # TEST SUSPENSION
    # ----------------------------------------------

    def test_suspend_active_job_card(self):

        self.create_active_job_card()

        command = {
            "job_card_id": "JC001",
            "suspension_date": "2026-12-15"
        }

        result = suspend_job_card(command, self.state)

        self.assertEqual(result["status"], "SUSPENDED")

    def test_suspend_cancels_open_allocations(self):

        self.create_active_job_card()

        self.state["allocations"] = {
            "AL001": {
                "household_id": "HH001",
                "status": "OPEN"
            },
            "AL002": {
                "household_id": "HH001",
                "status": "ALLOCATED"
            },
            "AL003": {
                "household_id": "HH001",
                "status": "COMPLETED"
            },
            "AL004": {
                "household_id": "HH002",
                "status": "OPEN"
            }
        }

        command = {
            "job_card_id": "JC001",
            "suspension_date": "2026-12-15"
        }

        suspend_job_card(command, self.state)

        self.assertEqual(
            self.state["allocations"]["AL001"]["status"],
            "CANCELLED"
        )

        self.assertEqual(
            self.state["allocations"]["AL002"]["status"],
            "CANCELLED"
        )

        self.assertEqual(
            self.state["allocations"]["AL003"]["status"],
            "COMPLETED"
        )

        self.assertEqual(
            self.state["allocations"]["AL004"]["status"],
            "OPEN"
        )

    def test_cannot_suspend_non_active_job_card(self):

        self.create_issued_job_card()

        command = {
            "job_card_id": "JC001",
            "suspension_date": "2026-12-15"
        }

        with self.assertRaises(ValueError):
            suspend_job_card(command, self.state)

    # ----------------------------------------------
    # TEST DELETION
    # ----------------------------------------------

    def test_delete_suspended_job_card(self):

        self.create_active_job_card()

        suspend_job_card(
            {
                "job_card_id": "JC001",
                "suspension_date": "2026-12-15"
            },
            self.state
        )

        result = delete_job_card(
            {
                "job_card_id": "JC001",
                "deletion_date": "2026-12-16"
            },
            self.state
        )

        self.assertEqual(result["status"], "DELETED")

    def test_cannot_delete_active_job_card(self):

        self.create_active_job_card()

        command = {
            "job_card_id": "JC001",
            "deletion_date": "2026-12-16"
        }

        with self.assertRaises(ValueError):
            delete_job_card(command, self.state)

    # ----------------------------------------------
    # TEST ACTIVE STATUS CHECK
    # ----------------------------------------------

    def test_active_job_card_returns_true(self):

        self.create_active_job_card()

        job_card = self.state["job_cards"]["JC001"]

        result = is_job_card_active(job_card)

        self.assertTrue(result)

    def test_applied_job_card_returns_false(self):

        self.create_applied_job_card()

        job_card = self.state["job_cards"]["JC001"]

        result = is_job_card_active(job_card)

        self.assertFalse(result)

    def test_missing_job_card_returns_false(self):

        result = is_job_card_active(None)

        self.assertFalse(result)


if __name__ == "__main__":
    unittest.main()
