
import unittest
from datetime import date
from decimal import Decimal

from work_management import (
    convert_to_date,
    get_financial_year,
    normalize_distance,
    calculate_material_ratio,
    register_work,
    get_work_by_id
)


class TestWorkManagement(unittest.TestCase):

    # --------------------------------------------------
    # SETUP
    # --------------------------------------------------

    def setUp(self):

        self.state = {
            "works": {}
        }

        self.command = {
            "type": "WORK_REGISTER",
            "work_id": "W001",
            "gram_panchayat_id": "GP001",
            "site": "Road Construction",
            "approval_date": "2026-05-10",
             "daily_capacity": 20,
            "distance_km": 4,

            # Schedule of Rates details
            "sor_task_quantity": 10,
            "sor_unit": "cubic_metres",

            "estimated_labour_cost": 60000,
            "estimated_material_cost": 40000
        }

    # --------------------------------------------------
    # DATE CONVERSION TESTS
    # --------------------------------------------------

    def test_convert_string_to_date(self):

        result = convert_to_date("2026-05-10")

        self.assertEqual(result, date(2026, 5, 10))

    def test_convert_existing_date(self):

        input_date = date(2026, 5, 10)

        result = convert_to_date(input_date)

        self.assertEqual(result, input_date)

    # --------------------------------------------------
    # FINANCIAL YEAR TESTS
    # --------------------------------------------------

    def test_financial_year_april(self):

        result = get_financial_year("2026-04-01")

        self.assertEqual(result, "2026-2027")

    def test_financial_year_march(self):

        result = get_financial_year("2027-03-31")

        self.assertEqual(result, "2026-2027")

    def test_financial_year_january(self):

        result = get_financial_year("2027-01-15")

        self.assertEqual(result, "2026-2027")

    # --------------------------------------------------
    # DISTANCE TESTS
    # --------------------------------------------------

    def test_distance_within_five_km(self):

        result = normalize_distance(4)

        self.assertEqual(result, "NEAR")

    def test_distance_exactly_five_km(self):

        result = normalize_distance(5)

        self.assertEqual(result, "NEAR")

    def test_distance_above_five_km(self):

        result = normalize_distance(6)

        self.assertEqual(result, "FAR")

    def test_negative_distance(self):

        with self.assertRaises(ValueError):

            normalize_distance(-2)

    def test_invalid_distance(self):

        with self.assertRaises(ValueError):

            normalize_distance("invalid")

    # --------------------------------------------------
    # MATERIAL RATIO TESTS
    # --------------------------------------------------

    def test_material_ratio_calculation(self):

        result = calculate_material_ratio(60000, 40000)

        self.assertEqual(result, Decimal("0.4"))

    def test_material_ratio_with_zero_material_cost(self):

        result = calculate_material_ratio(60000, 0)

        self.assertEqual(result, Decimal("0"))

    def test_material_ratio_with_zero_total_cost(self):

        result = calculate_material_ratio(0, 0)

        self.assertEqual(result, Decimal("0"))

    # --------------------------------------------------
    # VALID WORK REGISTRATION
    # --------------------------------------------------

    def test_register_valid_work(self):

        result = register_work(self.command, self.state)

        self.assertEqual(result["work_id"], "W001")
        self.assertEqual(result["site"], "Road Construction")
        self.assertEqual(result["daily_capacity"], 20)
        self.assertEqual(result["distance_band"], "NEAR")
        self.assertEqual(result["financial_year"], "2026-2027")
        self.assertEqual(result["status"], "APPROVED")

        self.assertIn("W001", self.state["works"])

    # --------------------------------------------------
    # WORK ID VALIDATION
    # --------------------------------------------------

    def test_missing_work_id(self):

        self.command.pop("work_id")

        with self.assertRaises(ValueError):

            register_work(self.command, self.state)

    def test_duplicate_work_id(self):

        register_work(self.command, self.state)

        with self.assertRaises(ValueError):

            register_work(self.command, self.state)

    # --------------------------------------------------
    # GRAM PANCHAYAT VALIDATION
    # --------------------------------------------------

    def test_missing_gram_panchayat_id(self):

        self.command.pop("gram_panchayat_id")

        with self.assertRaises(ValueError):

            register_work(self.command, self.state)

    # --------------------------------------------------
    # SITE VALIDATION
    # --------------------------------------------------

    def test_missing_site(self):

        self.command.pop("site")

        with self.assertRaises(ValueError):

            register_work(self.command, self.state)

    def test_empty_site(self):

        self.command["site"] = "   "

        with self.assertRaises(ValueError):

            register_work(self.command, self.state)

    # --------------------------------------------------
    # APPROVAL DATE VALIDATION
    # --------------------------------------------------

    def test_missing_approval_date(self):

        self.command.pop("approval_date")

        with self.assertRaises(ValueError):

            register_work(self.command, self.state)

    def test_invalid_approval_date(self):

        self.command["approval_date"] = "invalid-date"

        with self.assertRaises(ValueError):

            register_work(self.command, self.state)

    # --------------------------------------------------
    # DAILY CAPACITY VALIDATION
    # --------------------------------------------------

    def test_zero_daily_capacity(self):

        self.command["daily_capacity"] = 0

        with self.assertRaises(ValueError):

            register_work(self.command, self.state)

    def test_negative_daily_capacity(self):

        self.command["daily_capacity"] = -5

        with self.assertRaises(ValueError):

            register_work(self.command, self.state)

    def test_decimal_daily_capacity(self):

        self.command["daily_capacity"] = 10.5

        with self.assertRaises(ValueError):

            register_work(self.command, self.state)

    # --------------------------------------------------
    # DISTANCE VALIDATION
    # --------------------------------------------------

    def test_missing_distance(self):

        self.command.pop("distance_km")

        with self.assertRaises(ValueError):

            register_work(self.command, self.state)

    # --------------------------------------------------
    # COST VALIDATION
    # --------------------------------------------------

    def test_missing_labour_cost(self):

        self.command.pop("estimated_labour_cost")

        with self.assertRaises(ValueError):

            register_work(self.command, self.state)

    def test_missing_material_cost(self):

        self.command.pop("estimated_material_cost")

        with self.assertRaises(ValueError):

            register_work(self.command, self.state)

    def test_negative_labour_cost(self):

        self.command["estimated_labour_cost"] = -100

        with self.assertRaises(ValueError):

            register_work(self.command, self.state)

    def test_negative_material_cost(self):

        self.command["estimated_material_cost"] = -100

        with self.assertRaises(ValueError):

            register_work(self.command, self.state)

    def test_zero_total_cost(self):

        self.command["estimated_labour_cost"] = 0
        self.command["estimated_material_cost"] = 0

        with self.assertRaises(ValueError):

            register_work(self.command, self.state)

    # --------------------------------------------------
    # MATERIAL RATIO ENFORCEMENT
    # --------------------------------------------------

    def test_material_ratio_exactly_40_percent_allowed(self):

        result = register_work(self.command, self.state)

        self.assertEqual(
            result["material_ratio"],
            Decimal("0.4")
        )

    def test_material_ratio_above_40_percent_rejected(self):

        self.command["estimated_labour_cost"] = 50000
        self.command["estimated_material_cost"] = 50000

        with self.assertRaises(ValueError):

            register_work(self.command, self.state)

    def test_cumulative_material_ratio_above_40_percent_rejected(self):

        first_work = self.command.copy()

        register_work(first_work, self.state)

        second_work = {
            "work_id": "W002",
            "gram_panchayat_id": "GP001",
            "site": "Pond Renovation",
            "approval_date": "2026-06-10",
            "daily_capacity": 15,
            "distance_km": 3,
            "estimated_labour_cost": 10000,
            "estimated_material_cost": 20000,
            "sor_task_quantity": 10,
            "sor_unit": "cubic_metres",
        }

        with self.assertRaises(ValueError):

            register_work(second_work, self.state)

    def test_different_gram_panchayat_ratio_calculated_separately(self):

        register_work(self.command, self.state)

        second_work = {
            "work_id": "W002",
            "gram_panchayat_id": "GP002",
            "site": "Pond Renovation",
            "approval_date": "2026-06-10",
            "daily_capacity": 15,
            "distance_km": 3,
            "estimated_labour_cost": 20000,
            "estimated_material_cost": 10000,
            "sor_task_quantity": 10,
            "sor_unit": "cubic_metres",
        }

        result = register_work(second_work, self.state)

        self.assertEqual(result["gram_panchayat_id"], "GP002")

    def test_different_financial_year_ratio_calculated_separately(self):

        register_work(self.command, self.state)

        second_work = {
            "work_id": "W002",
            "gram_panchayat_id": "GP001",
            "site": "Pond Renovation",
            "approval_date": "2027-04-10",
            "daily_capacity": 15,
            "distance_km": 3,
            "estimated_labour_cost": 20000,
            "estimated_material_cost": 10000,
            "sor_task_quantity": 10,
            "sor_unit": "cubic_metres",
        }

        result = register_work(second_work, self.state)

        self.assertEqual(result["financial_year"], "2027-2028")
        
    # --------------------------------------------------
    # SCHEDULE OF RATES VALIDATION
    # --------------------------------------------------

    def test_missing_sor_task_quantity(self):

        self.command.pop("sor_task_quantity")

        with self.assertRaises(ValueError):

            register_work(self.command, self.state)

    def test_zero_sor_task_quantity(self):

        self.command["sor_task_quantity"] = 0

        with self.assertRaises(ValueError):

            register_work(self.command, self.state)

    def test_negative_sor_task_quantity(self):

        self.command["sor_task_quantity"] = -5

        with self.assertRaises(ValueError):

            register_work(self.command, self.state)

    def test_invalid_sor_task_quantity(self):

        self.command["sor_task_quantity"] = "invalid"

        with self.assertRaises(ValueError):

            register_work(self.command, self.state)

    def test_missing_sor_unit(self):

        self.command.pop("sor_unit")

        with self.assertRaises(ValueError):

            register_work(self.command, self.state)

    def test_empty_sor_unit(self):

        self.command["sor_unit"] = "   "

        with self.assertRaises(ValueError):

            register_work(self.command, self.state)

    def test_sor_details_are_saved(self):

        result = register_work(self.command, self.state)

        self.assertEqual(
            result["sor_task_quantity"],
            Decimal("10")
        )

        self.assertEqual(
            result["sor_unit"],
            "cubic_metres"
        )

    # --------------------------------------------------
    # GET WORK BY ID
    # --------------------------------------------------

    def test_get_existing_work(self):

        register_work(self.command, self.state)

        result = get_work_by_id("W001", self.state)

        self.assertEqual(result["work_id"], "W001")

    def test_get_nonexistent_work(self):

        result = get_work_by_id("W999", self.state)

        self.assertIsNone(result)


if __name__ == "__main__":
    unittest.main()
