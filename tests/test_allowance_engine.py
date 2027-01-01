
import unittest
from datetime import date
from decimal import Decimal

from allowance_engine import (
    get_allowance_rate,
    get_allowance_start_date,
    calculate_unemployment_allowance
)


# --------------------------------------------------
# TEST ALLOWANCE ENGINE
# --------------------------------------------------

class TestAllowanceEngine(unittest.TestCase):

    # --------------------------------------------------
    # SET UP TEST DATA
    # --------------------------------------------------

    def setUp(self):

        self.state = {
            "households": {
                "HH001": {
                    "household_id": "HH001",
                    "category": "OTHER",
                    "block_id": "BLOCK001",
                    "forest_rights_st": False
                }
            },

            "work_demands": {
                "WD001": {
                    "demand_id": "WD001",
                    "household_id": "HH001",
                    "member_ids": ["M001", "M002"],
                    "demand_date": date(2026, 4, 1),
                    "requested_start_date": date(2026, 4, 1),
                    "effective_start_date": date(2026, 4, 1),
                    "work_deadline": date(2026, 4, 16),
                    "days_requested": 50,
                    "status": "OPEN"
                }
            },

            "allocations": {},

            "muster_rolls": {},

            "drought_notifications": {},

            "allowances": []
        }

        self.command = {
            "demand_id": "WD001",
            "calculation_date": date(2026, 5, 17)
        }

    # --------------------------------------------------
    # TEST ALLOWANCE DAILY RATE
    # --------------------------------------------------

    def test_first_allowance_day_rate(self):

        rate = get_allowance_rate(1)

        self.assertEqual(
            rate,
            Decimal("92.50")
        )

    def test_thirtieth_allowance_day_rate(self):

        rate = get_allowance_rate(30)

        self.assertEqual(
            rate,
            Decimal("92.50")
        )

    def test_thirty_first_allowance_day_rate(self):

        rate = get_allowance_rate(31)

        self.assertEqual(
            rate,
            Decimal("185.00")
        )

    # --------------------------------------------------
    # TEST ALLOWANCE START DATE
    # --------------------------------------------------

    def test_allowance_starts_after_work_deadline(self):

        start_date = get_allowance_start_date(
            self.state["work_demands"]["WD001"]
        )

        self.assertEqual(
            start_date,
            date(2026, 4, 17)
        )

    # --------------------------------------------------
    # TEST NORMAL ALLOWANCE CALCULATION
    # --------------------------------------------------

    def test_calculate_two_allowance_days(self):

        self.command["calculation_date"] = date(2026, 4, 18)

        result = calculate_unemployment_allowance(
            self.command,
            self.state
        )

        worker_result = result["worker_results"][0]

        self.assertEqual(
            worker_result["allowance_days"],
            2
        )

        self.assertEqual(
            worker_result["total_allowance"],
            Decimal("185.00")
        )

    def test_calculate_first_thirty_days(self):

        self.command["calculation_date"] = date(2026, 5, 16)

        result = calculate_unemployment_allowance(
            self.command,
            self.state
        )

        worker_result = result["worker_results"][0]

        self.assertEqual(
            worker_result["allowance_days"],
            30
        )

        self.assertEqual(
            worker_result["total_allowance"],
            Decimal("2775.00")
        )

    def test_calculate_thirty_first_day(self):

        self.command["calculation_date"] = date(2026, 5, 17)

        result = calculate_unemployment_allowance(
            self.command,
            self.state
        )

        worker_result = result["worker_results"][0]

        self.assertEqual(
            worker_result["allowance_days"],
            31
        )

        self.assertEqual(
            worker_result["total_allowance"],
            Decimal("2960.00")
        )

    # --------------------------------------------------
    # TEST WORK ALLOCATION
    # --------------------------------------------------

    def test_work_provided_within_deadline(self):

        self.state["allocations"]["AL0001"] = {
            "allocation_id": "AL0001",
            "demand_id": "WD001",
            "household_id": "HH001",
            "member_id": "M001",
            "work_id": "WK001",
            "work_date": date(2026, 4, 15),
            "status": "ALLOCATED"
        }

        self.command["calculation_date"] = date(2026, 5, 17)

        result = calculate_unemployment_allowance(
            self.command,
            self.state
        )

        worker_result = result["worker_results"][0]

        self.assertEqual(
            worker_result["allowance_days"],
            0
        )

    def test_work_provided_after_deadline(self):

        self.state["allocations"]["AL0001"] = {
            "allocation_id": "AL0001",
            "demand_id": "WD001",
            "household_id": "HH001",
            "member_id": "M001",
            "work_id": "WK001",
            "work_date": date(2026, 4, 20),
            "status": "ALLOCATED"
        }

        self.command["calculation_date"] = date(2026, 5, 17)

        result = calculate_unemployment_allowance(
            self.command,
            self.state
        )

        worker_result = result["worker_results"][0]

        # Allowance is counted from 17 April to 19 April.

        self.assertEqual(
            worker_result["allowance_days"],
            3
        )

        self.assertEqual(
            worker_result["total_allowance"],
            Decimal("277.50")
        )

    def test_cancelled_allocation_does_not_stop_allowance(self):

        self.state["allocations"]["AL0001"] = {
            "allocation_id": "AL0001",
            "demand_id": "WD001",
            "household_id": "HH001",
            "member_id": "M001",
            "work_id": "WK001",
            "work_date": date(2026, 4, 20),
            "status": "CANCELLED"
        }

        self.command["calculation_date"] = date(2026, 4, 18)

        result = calculate_unemployment_allowance(
            self.command,
            self.state
        )

        worker_result = result["worker_results"][0]

        self.assertEqual(
            worker_result["allowance_days"],
            2
        )

    # --------------------------------------------------
    # TEST DEMAND END DATE
    # --------------------------------------------------

    def test_demand_end_date_limits_allowance(self):

        self.command["calculation_date"] = date(2026, 5, 17)

        self.command["demand_end_date"] = date(2026, 4, 19)

        result = calculate_unemployment_allowance(
            self.command,
            self.state
        )

        worker_result = result["worker_results"][0]

        self.assertEqual(
            worker_result["allowance_days"],
            3
        )

    # --------------------------------------------------
    # TEST CLOSED DEMANDS
    # --------------------------------------------------

    def test_closed_demand_requires_end_date(self):

        self.state["work_demands"]["WD001"]["status"] = "CLOSED"

        command = {
            "demand_id": "WD001",
            "calculation_date": date(2026, 5, 10)
        }

        with self.assertRaises(ValueError):

            calculate_unemployment_allowance(
                command,
                self.state
            )

    def test_closed_demand_stops_allowance_at_end_date(self):

        self.state["work_demands"]["WD001"]["status"] = "CLOSED"

        command = {
            "demand_id": "WD001",
            "calculation_date": date(2026, 5, 10),
            "demand_end_date": date(2026, 4, 20)
        }

        result = calculate_unemployment_allowance(
            command,
            self.state
        )

        for worker in result["worker_results"]:

            for record in worker["daily_records"]:

                self.assertLessEqual(
                    record["allowance_date"],
                    date(2026, 4, 20)
                )

    def test_open_demand_can_calculate_without_end_date(self):

        self.state["work_demands"]["WD001"]["status"] = "OPEN"

        command = {
            "demand_id": "WD001",
            "calculation_date": date(2026, 4, 20)
        }

        result = calculate_unemployment_allowance(
            command,
            self.state
        )

        self.assertEqual(
            result["calculation_date"],
            date(2026, 4, 20)
        )

        self.assertEqual(
            result["worker_results"][0]["allowance_days"],
            4
        )

    # --------------------------------------------------
    # TEST DUPLICATE CALCULATIONS
    # --------------------------------------------------

    def test_repeated_calculation_does_not_duplicate_records(self):

        self.command["calculation_date"] = date(2026, 4, 18)

        first_result = calculate_unemployment_allowance(
            self.command,
            self.state
        )

        second_result = calculate_unemployment_allowance(
            self.command,
            self.state
        )

        self.assertEqual(
            len(self.state["allowances"]),
            4
        )

        self.assertEqual(
            len(second_result["worker_results"][0]["daily_records"]),
            0
        )

        self.assertEqual(
            first_result["total_allowance"],
            second_result["total_allowance"]
        )

    # --------------------------------------------------
    # TEST RECALCULATING AN EARLIER DATE
    # --------------------------------------------------

    def test_recalculating_earlier_date_does_not_duplicate_or_renumber(self):

        # First calculate allowance through 19 April.

        self.command["calculation_date"] = date(2026, 4, 19)

        calculate_unemployment_allowance(
            self.command,
            self.state
        )

        # Save the existing allowance records.

        original_records = [
            record.copy()
            for record in self.state["allowances"]
        ]

        # Now calculate again using an earlier date.

        self.command["calculation_date"] = date(2026, 4, 18)

        result = calculate_unemployment_allowance(
            self.command,
            self.state
        )

        # No new records should be generated.

        self.assertEqual(
            len(result["worker_results"][0]["daily_records"]),
            0
        )

        # Existing records must remain unchanged.

        self.assertEqual(
            self.state["allowances"],
            original_records
        )

        # Existing allowance-day numbers must remain sequential.

        worker_records = [
            record
            for record in self.state["allowances"]
            if record["member_id"] == "M001"
        ]

        self.assertEqual(
            [
                record["allowance_day_number"]
                for record in worker_records
            ],
            [1, 2, 3]
        )

    # --------------------------------------------------
    # TEST SEPARATE WORKER ALLOWANCE PERIODS
    # --------------------------------------------------

    def test_each_worker_has_separate_thirty_day_threshold(self):

        self.command["calculation_date"] = date(2026, 5, 17)

        result = calculate_unemployment_allowance(
            self.command,
            self.state
        )

        worker_one = result["worker_results"][0]
        worker_two = result["worker_results"][1]

        self.assertEqual(
            worker_one["allowance_days"],
            31
        )

        self.assertEqual(
            worker_two["allowance_days"],
            31
        )

        self.assertEqual(
            worker_one["total_allowance"],
            Decimal("2960.00")
        )

        self.assertEqual(
            worker_two["total_allowance"],
            Decimal("2960.00")
        )

    # --------------------------------------------------
    # TEST ENTITLEMENT EXHAUSTION
    # --------------------------------------------------

    def test_allowance_stops_when_entitlement_is_exhausted(self):

        attendance = {}

        # Create 100 scheme-funded attendance records
        # in the same financial year.

        for number in range(100):

            allocation_id = f"AL{number:04d}"

            attendance[allocation_id] = {
                "allocation_id": allocation_id,
                "household_id": "HH001",
                "member_id": f"MEMBER{number}",
                "work_date": date(2026, 4, 1),
                "attendance_status": "PRESENT",
                "funding_status": "SCHEME_FUNDED"
            }

        self.state["muster_rolls"]["MR001"] = {
            "muster_id": "MR001",
            "attendance": attendance
        }

        self.command["calculation_date"] = date(2026, 4, 20)

        result = calculate_unemployment_allowance(
            self.command,
            self.state
        )

        worker_result = result["worker_results"][0]

        self.assertEqual(
            worker_result["allowance_days"],
            0
        )

        self.assertEqual(
            worker_result["total_allowance"],
            Decimal("0.00")
        )

    # --------------------------------------------------
    # TEST INVALID COMMANDS
    # --------------------------------------------------

    def test_missing_demand_id(self):

        command = {
            "calculation_date": date(2026, 5, 17)
        }

        with self.assertRaises(ValueError):

            calculate_unemployment_allowance(
                command,
                self.state
            )

    def test_nonexistent_demand(self):

        command = {
            "demand_id": "WD999",
            "calculation_date": date(2026, 5, 17)
        }

        with self.assertRaises(ValueError):

            calculate_unemployment_allowance(
                command,
                self.state
            )

    def test_missing_calculation_date(self):

        command = {
            "demand_id": "WD001"
        }

        with self.assertRaises(ValueError):

            calculate_unemployment_allowance(
                command,
                self.state
            )

    def test_invalid_calculation_date(self):

        command = {
            "demand_id": "WD001",
            "calculation_date": "not-a-date"
        }

        with self.assertRaises(ValueError):

            calculate_unemployment_allowance(
                command,
                self.state
            )


# --------------------------------------------------
# RUN TESTS
# --------------------------------------------------

if __name__ == "__main__":
    unittest.main()
