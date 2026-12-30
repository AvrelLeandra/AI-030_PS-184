
import unittest
from datetime import date

from entitlement import (
    convert_to_date,
    get_financial_year,
    get_limit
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


if __name__ == "__main__":
    unittest.main()
