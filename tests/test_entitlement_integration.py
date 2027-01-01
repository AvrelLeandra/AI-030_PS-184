
import unittest
from datetime import date, timedelta

from entitlement import (
    recalculate_household_funding,
    get_used_days,
    get_remaining_days
)


# --------------------------------------------------
# TEST SETUP
# --------------------------------------------------

class TestEntitlementIntegration(unittest.TestCase):

    def setUp(self):

        # Create a household with normal entitlement.

        self.state = {
            "households": {
                "H1": {
                    "household_id": "H1",
                    "block_id": "B1",
                    "category": "OTHER",
                    "forest_rights_st": False
                }
            },

            "drought_notifications": {},

            "muster_rolls": {
                "M1": {
                    "muster_id": "M1",
                    "attendance": {}
                }
            }
        }

    # --------------------------------------------------
    # HELPER TO ADD ATTENDANCE RECORDS
    # --------------------------------------------------

    def add_attendance(
        self,
        allocation_id,
        work_date,
        attendance_status="PRESENT"
    ):

        attendance = {
            "allocation_id": allocation_id,
            "household_id": "H1",
            "member_id": "MEM1",
            "work_date": work_date,
            "attendance_status": attendance_status
        }

        self.state["muster_rolls"]["M1"]["attendance"][
            allocation_id
        ] = attendance

        return attendance

    # --------------------------------------------------
    # TEST 1: FIRST 100 DAYS ARE SCHEME FUNDED
    # --------------------------------------------------

    def test_first_100_days_are_scheme_funded(self):

        start_date = date(2026, 4, 1)

        for day_number in range(100):

            work_date = start_date + timedelta(
                days=day_number
            )

            self.add_attendance(
                f"AL{day_number + 1}",
                work_date
            )

        result = recalculate_household_funding(
            "H1",
            self.state
        )

        self.assertEqual(result["2026-2027"], 100)

        attendance = self.state[
            "muster_rolls"
        ]["M1"]["attendance"]

        for record in attendance.values():

            self.assertEqual(
                record["funding_status"],
                "SCHEME_FUNDED"
            )

    # --------------------------------------------------
    # TEST 2: 101ST DAY IS STATE FUNDED
    # --------------------------------------------------

    def test_101st_day_is_state_funded(self):

        start_date = date(2026, 4, 1)

        for day_number in range(101):

            work_date = start_date + timedelta(
                days=day_number
            )

            self.add_attendance(
                f"AL{day_number + 1}",
                work_date
            )

        result = recalculate_household_funding(
            "H1",
            self.state
        )

        attendance = self.state[
            "muster_rolls"
        ]["M1"]["attendance"]

        self.assertEqual(result["2026-2027"], 100)

        self.assertEqual(
            attendance["AL101"]["funding_status"],
            "STATE_FUNDED"
        )

    # --------------------------------------------------
    # TEST 3: ABSENT ATTENDANCE DOES NOT CONSUME ENTITLEMENT
    # --------------------------------------------------

    def test_absent_attendance_does_not_consume_entitlement(self):

        self.add_attendance(
            "AL1",
            date(2026, 4, 1),
            "PRESENT"
        )

        self.add_attendance(
            "AL2",
            date(2026, 4, 2),
            "ABSENT"
        )

        result = recalculate_household_funding(
            "H1",
            self.state
        )

        attendance = self.state[
            "muster_rolls"
        ]["M1"]["attendance"]

        self.assertEqual(result["2026-2027"], 1)

        self.assertEqual(
            attendance["AL1"]["funding_status"],
            "SCHEME_FUNDED"
        )

        self.assertNotIn(
            "funding_status",
            attendance["AL2"]
        )

    # --------------------------------------------------
    # TEST 4: DROUGHT NOTIFICATION EXTENDS LIMIT TO 150
    # --------------------------------------------------

    def test_drought_notification_extends_entitlement(self):

        start_date = date(2026, 4, 1)

        # Add 100 days before drought notification.

        for day_number in range(100):

            work_date = start_date + timedelta(
                days=day_number
            )

            self.add_attendance(
                f"AL{day_number + 1}",
                work_date
            )

        # The drought notification becomes effective
        # after the first 100 attendance days.

        notification_date = start_date + timedelta(days=100)

        self.state["drought_notifications"]["B1"] = (
            notification_date
        )

        # Add another 51 days after notification.

        for day_number in range(100, 151):

            work_date = start_date + timedelta(
                days=day_number
            )

            self.add_attendance(
                f"AL{day_number + 1}",
                work_date
            )

        result = recalculate_household_funding(
            "H1",
            self.state
        )

        attendance = self.state[
            "muster_rolls"
        ]["M1"]["attendance"]

        self.assertEqual(result["2026-2027"], 150)

        # The 150th attendance day is scheme funded.

        self.assertEqual(
            attendance["AL150"]["funding_status"],
            "SCHEME_FUNDED"
        )

        # The 151st attendance day is state funded.

        self.assertEqual(
            attendance["AL151"]["funding_status"],
            "STATE_FUNDED"
        )

    # --------------------------------------------------
    # TEST 5: ATTENDANCE IS PROCESSED CHRONOLOGICALLY
    # --------------------------------------------------

    def test_attendance_is_recalculated_chronologically(self):

        # Add the later attendance first.

        later_record = self.add_attendance(
            "AL2",
            date(2026, 4, 2)
        )

        # Add the earlier attendance second.

        earlier_record = self.add_attendance(
            "AL1",
            date(2026, 4, 1)
        )

        recalculate_household_funding(
            "H1",
            self.state
        )

        # Both days should be scheme funded.
        # The earlier date must be processed first.

        self.assertEqual(
            earlier_record["funding_status"],
            "SCHEME_FUNDED"
        )

        self.assertEqual(
            later_record["funding_status"],
            "SCHEME_FUNDED"
        )

    # --------------------------------------------------
    # TEST 6: NEW FINANCIAL YEAR RESETS ENTITLEMENT
    # --------------------------------------------------

    def test_new_financial_year_resets_entitlement(self):

        # Add 100 days in financial year 2026-2027.

        start_date = date(2026, 4, 1)

        for day_number in range(100):

            work_date = start_date + timedelta(
                days=day_number
            )

            self.add_attendance(
                f"AL{day_number + 1}",
                work_date
            )

        # Add one attendance day in the next financial year.

        next_year_record = self.add_attendance(
            "AL101",
            date(2027, 4, 1)
        )

        result = recalculate_household_funding(
            "H1",
            self.state
        )

        self.assertEqual(result["2026-2027"], 100)

        self.assertEqual(result["2027-2028"], 1)

        self.assertEqual(
            next_year_record["funding_status"],
            "SCHEME_FUNDED"
        )

    # --------------------------------------------------
    # TEST 7: GET USED DAYS COUNTS ONLY SCHEME FUNDED DAYS
    # --------------------------------------------------

    def test_get_used_days_counts_only_scheme_funded(self):

        scheme_record = self.add_attendance(
            "AL1",
            date(2026, 4, 1)
        )

        state_record = self.add_attendance(
            "AL2",
            date(2026, 4, 2)
        )

        scheme_record["funding_status"] = "SCHEME_FUNDED"
        state_record["funding_status"] = "STATE_FUNDED"

        used_days = get_used_days(
            "H1",
            date(2026, 4, 2),
            self.state
        )

        self.assertEqual(used_days, 1)

    # --------------------------------------------------
    # TEST 8: REMAINING ENTITLEMENT IS CORRECT
    # --------------------------------------------------

    def test_remaining_entitlement_is_correct(self):

        for day_number in range(25):

            work_date = date(2026, 4, 1) + timedelta(
                days=day_number
            )

            self.add_attendance(
                f"AL{day_number + 1}",
                work_date
            )

        recalculate_household_funding(
            "H1",
            self.state
        )

        remaining_days = get_remaining_days(
            self.state["households"]["H1"],
            date(2026, 4, 25),
            self.state
        )

        self.assertEqual(remaining_days, 75)


# --------------------------------------------------
# RUN TESTS
# --------------------------------------------------

if __name__ == "__main__":
    unittest.main()
