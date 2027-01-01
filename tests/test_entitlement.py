
import unittest
from datetime import date

from entitlement import (
    convert_to_date,
    get_financial_year,
    get_limit,
    get_used_days,
    get_remaining_days
)


class TestEntitlement(unittest.TestCase):

    # ----------------------------------------------
    # TEST DATE CONVERSION
    # ----------------------------------------------

    def test_convert_string_to_date(self):

        result = convert_to_date("2026-12-29")

        self.assertEqual(result, date(2026, 12, 29))

    def test_convert_existing_date(self):

        input_date = date(2026, 12, 29)

        result = convert_to_date(input_date)

        self.assertEqual(result, input_date)

    # ----------------------------------------------
    # TEST FINANCIAL YEAR
    # ----------------------------------------------

    def test_financial_year_april(self):

        result = get_financial_year("2026-04-01")

        self.assertEqual(result, "2026-2027")

    def test_financial_year_december(self):

        result = get_financial_year("2026-12-29")

        self.assertEqual(result, "2026-2027")

    def test_financial_year_march(self):

        result = get_financial_year("2027-03-31")

        self.assertEqual(result, "2026-2027")

    def test_financial_year_january(self):

        result = get_financial_year("2027-01-15")

        self.assertEqual(result, "2026-2027")

    # ----------------------------------------------
    # TEST NORMAL ENTITLEMENT
    # ----------------------------------------------

    def test_normal_household_gets_100_days(self):

        household = {
            "category": "OTHER",
            "forest_rights_st": False,
            "block_id": "B001"
        }

        state = {
            "drought_notifications": {}
        }

        result = get_limit(
            household,
            "2026-12-29",
            state
        )

        self.assertEqual(result, 100)

    # ----------------------------------------------
    # TEST FOREST-RIGHTS ST ENTITLEMENT
    # ----------------------------------------------

    def test_forest_rights_st_gets_150_days(self):

        household = {
            "category": "ST",
            "forest_rights_st": True,
            "block_id": "B001"
        }

        state = {
            "drought_notifications": {}
        }

        result = get_limit(
            household,
            "2026-12-29",
            state
        )

        self.assertEqual(result, 150)

    def test_other_category_does_not_get_forest_rights_limit(self):

        household = {
            "category": "OTHER",
            "forest_rights_st": True,
            "block_id": "B001"
        }

        state = {
            "drought_notifications": {}
        }

        result = get_limit(
            household,
            "2026-12-29",
            state
        )

        self.assertEqual(result, 100)

    # ----------------------------------------------
    # TEST DROUGHT NOTIFICATION
    # ----------------------------------------------

    def test_drought_before_notification_date(self):

        household = {
            "category": "OTHER",
            "forest_rights_st": False,
            "block_id": "B001"
        }

        state = {
            "drought_notifications": {
                "B001": "2026-12-20"
            }
        }

        result = get_limit(
            household,
            "2026-12-19",
            state
        )

        self.assertEqual(result, 100)

    def test_drought_on_notification_date(self):

        household = {
            "category": "OTHER",
            "forest_rights_st": False,
            "block_id": "B001"
        }

        state = {
            "drought_notifications": {
                "B001": "2026-12-20"
            }
        }

        result = get_limit(
            household,
            "2026-12-20",
            state
        )

        self.assertEqual(result, 150)

    def test_drought_after_notification_date(self):

        household = {
            "category": "OTHER",
            "forest_rights_st": False,
            "block_id": "B001"
        }

        state = {
            "drought_notifications": {
                "B001": "2026-12-20"
            }
        }

        result = get_limit(
            household,
            "2026-12-25",
            state
        )

        self.assertEqual(result, 150)

    def test_drought_notification_for_another_block(self):

        household = {
            "category": "OTHER",
            "forest_rights_st": False,
            "block_id": "B001"
        }

        state = {
            "drought_notifications": {
                "B002": "2026-12-20"
            }
        }

        result = get_limit(
            household,
            "2026-12-25",
            state
        )

        self.assertEqual(result, 100)
        
    
    # ----------------------------------------------
    # TEST HOUSEHOLD DAYS ALREADY USED
    # ----------------------------------------------

    def test_no_attendance_means_zero_days_used(self):

        state = {
            "muster_rolls": {}
        }

        result = get_used_days(
            "H001",
            "2026-12-29",
            state
        )

        self.assertEqual(result, 0)

    # ----------------------------------------------
    # TEST REMAINING ENTITLEMENT
    # ----------------------------------------------

    def test_no_attendance_means_100_days_remaining(self):

        household = {
            "household_id": "H001",
            "category": "OTHER",
            "forest_rights_st": False,
            "block_id": "B001"
        }

        state = {
            "drought_notifications": {},
            "muster_rolls": {}
        }

        result = get_remaining_days(
            household,
            "2026-12-29",
            state
        )

        self.assertEqual(result, 100)

    def test_present_attendance_reduces_remaining_days(self):

        household = {
            "household_id": "H001",
            "category": "OTHER",
            "forest_rights_st": False,
            "block_id": "B001"
        }

        state = {
            "drought_notifications": {},
            "muster_rolls": {
                "MUS001": {
                    "attendance": {
                        "AL001": {
                            "household_id": "H001",
                            "work_date": "2026-12-01",
                            "attendance_status": "PRESENT",
                            "funding_status": "SCHEME_FUNDED"
                        },
                        "AL002": {
                            "household_id": "H001",
                            "work_date": "2026-12-02",
                            "attendance_status": "PRESENT",
                            "funding_status": "SCHEME_FUNDED"
                        }
                    }
                }
            }
        }

        result = get_remaining_days(
            household,
            "2026-12-29",
            state
        )

        self.assertEqual(result, 98)

    # ----------------------------------------------
    # TEST SHARED HOUSEHOLD ENTITLEMENT
    # ----------------------------------------------

    def test_multiple_members_share_household_entitlement(self):

        household = {
            "household_id": "H001",
            "category": "OTHER",
            "forest_rights_st": False,
            "block_id": "B001"
        }

        state = {
            "drought_notifications": {},
            "muster_rolls": {
                "MUS001": {
                    "attendance": {
                        "AL001": {
                            "household_id": "H001",
                            "member_id": "M001",
                            "work_date": "2026-12-01",
                            "attendance_status": "PRESENT",
                            "funding_status": "SCHEME_FUNDED"
                        },
                        "AL002": {
                            "household_id": "H001",
                            "member_id": "M002",
                            "work_date": "2026-12-01",
                            "attendance_status": "PRESENT",
                            "funding_status": "SCHEME_FUNDED"
                        }
                    }
                }
            }
        }

        result = get_remaining_days(
            household,
            "2026-12-29",
            state
        )

        self.assertEqual(result, 98)

    # ----------------------------------------------
    # TEST ABSENT ATTENDANCE
    # ----------------------------------------------

    def test_absent_attendance_does_not_consume_entitlement(self):

        household = {
            "household_id": "H001",
            "category": "OTHER",
            "forest_rights_st": False,
            "block_id": "B001"
        }

        state = {
            "drought_notifications": {},
            "muster_rolls": {
                "MUS001": {
                    "attendance": {
                        "AL001": {
                            "household_id": "H001",
                            "work_date": "2026-12-01",
                            "attendance_status": "ABSENT",
                            "funding_status": "PENDING"
                        }
                    }
                }
            }
        }

        result = get_remaining_days(
            household,
            "2026-12-29",
            state
        )

        self.assertEqual(result, 100)

    # ----------------------------------------------
    # TEST STATE-FUNDED ATTENDANCE
    # ----------------------------------------------

    def test_state_funded_attendance_does_not_consume_entitlement(self):

        household = {
            "household_id": "H001",
            "category": "OTHER",
            "forest_rights_st": False,
            "block_id": "B001"
        }

        state = {
            "drought_notifications": {},
            "muster_rolls": {
                "MUS001": {
                    "attendance": {
                        "AL001": {
                            "household_id": "H001",
                            "work_date": "2026-12-01",
                            "attendance_status": "PRESENT",
                            "funding_status": "STATE_FUNDED"
                        }
                    }
                }
            }
        }

        result = get_remaining_days(
            household,
            "2026-12-29",
            state
        )

        self.assertEqual(result, 100)

    # ----------------------------------------------
    # TEST FINANCIAL YEAR SEPARATION
    # ----------------------------------------------

    def test_previous_financial_year_attendance_is_ignored(self):

        household = {
            "household_id": "H001",
            "category": "OTHER",
            "forest_rights_st": False,
            "block_id": "B001"
        }

        state = {
            "drought_notifications": {},
            "muster_rolls": {
                "MUS001": {
                    "attendance": {
                        "AL001": {
                            "household_id": "H001",
                            "work_date": "2026-03-31",
                            "attendance_status": "PRESENT",
                            "funding_status": "SCHEME_FUNDED"
                        }
                    }
                }
            }
        }

        result = get_remaining_days(
            household,
            "2026-04-01",
            state
        )

        self.assertEqual(result, 100)

    # ----------------------------------------------
    # TEST ENTITLEMENT CANNOT BECOME NEGATIVE
    # ----------------------------------------------

    def test_remaining_entitlement_never_becomes_negative(self):

        household = {
            "household_id": "H001",
            "category": "OTHER",
            "forest_rights_st": False,
            "block_id": "B001"
        }

        attendance = {}

        for day_number in range(1, 106):

            allocation_id = f"AL{day_number:03d}"

            attendance[allocation_id] = {
                "household_id": "H001",
                "work_date": "2026-12-01",
                "attendance_status": "PRESENT",
                "funding_status": "SCHEME_FUNDED"
            }

        state = {
            "drought_notifications": {},
            "muster_rolls": {
                "MUS001": {
                    "attendance": attendance
                }
            }
        }

        result = get_remaining_days(
            household,
            "2026-12-29",
            state
        )

        self.assertEqual(result, 0)



if __name__ == "__main__":
    unittest.main()
