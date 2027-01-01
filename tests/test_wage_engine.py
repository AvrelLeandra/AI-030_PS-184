
import unittest
from decimal import Decimal

from wage_engine import (
    convert_to_decimal,
    calculate_base_wage,
    calculate_worker_wage,
    record_group_measurement,
    calculate_measurement_wages,
    calculate_muster_wages
)

# --------------------------------------------------
# TEST BASE WAGE CALCULATION
# --------------------------------------------------

class TestBaseWageCalculation(unittest.TestCase):

    def test_calculate_normal_base_wage(self):

        result = calculate_base_wage(
            Decimal("5"),
            Decimal("10")
        )

        self.assertEqual(result, Decimal("185.00"))

    def test_base_wage_cannot_exceed_370(self):

        result = calculate_base_wage(
            Decimal("20"),
            Decimal("10")
        )

        self.assertEqual(result, Decimal("370.00"))

    def test_negative_worker_output_is_rejected(self):

        with self.assertRaises(ValueError):

            calculate_base_wage(
                Decimal("-5"),
                Decimal("10")
            )

    def test_zero_sor_quantity_is_rejected(self):

        with self.assertRaises(ValueError):

            calculate_base_wage(
                Decimal("5"),
                Decimal("0")
            )


# --------------------------------------------------
# TEST FINAL WORKER-DAY WAGE
# --------------------------------------------------

class TestWorkerWageCalculation(unittest.TestCase):

    def test_near_worksite_wage(self):

        work = {
            "sor_task_quantity": Decimal("10"),
            "distance_band": "NEAR"
        }

        result = calculate_worker_wage(
            Decimal("5"),
            work
        )

        self.assertEqual(
            result["base_wage"],
            Decimal("185.00")
        )

        self.assertEqual(
            result["distance_allowance"],
            Decimal("0.00")
        )

        self.assertEqual(
            result["final_wage"],
            Decimal("185.00")
        )

    def test_far_worksite_gets_ten_percent_extra(self):

        work = {
            "sor_task_quantity": Decimal("10"),
            "distance_band": "FAR"
        }

        result = calculate_worker_wage(
            Decimal("5"),
            work
        )

        self.assertEqual(
            result["base_wage"],
            Decimal("185.00")
        )

        self.assertEqual(
            result["distance_allowance"],
            Decimal("18.50")
        )

        self.assertEqual(
            result["final_wage"],
            Decimal("203.50")
        )

    def test_far_worksite_wage_cannot_exceed_407(self):

        work = {
            "sor_task_quantity": Decimal("10"),
            "distance_band": "FAR"
        }

        result = calculate_worker_wage(
            Decimal("20"),
            work
        )

        self.assertEqual(
            result["final_wage"],
            Decimal("407.00")
        )

    def test_invalid_distance_band_is_rejected(self):

        work = {
            "sor_task_quantity": Decimal("10"),
            "distance_band": "MEDIUM"
        }

        with self.assertRaises(ValueError):

            calculate_worker_wage(
                Decimal("5"),
                work
            )
            

# --------------------------------------------------
# TEST GROUP MEASUREMENT RECORDING
# --------------------------------------------------

class TestGroupMeasurement(unittest.TestCase):

    def setUp(self):

        # Create a sample state for every test.

        self.state = {

            "muster_rolls": {

                "M001": {

                    "muster_id": "M001",
                    "work_id": "W001",
                    "status": "OPEN",

                    "attendance": {

                        "AL0001": {
                            "allocation_id": "AL0001",
                            "member_id": "MEM001",
                            "work_date": "2027-01-02",
                            "attendance_status": "PRESENT",
                            "funding_status": "SCHEME_FUNDED"
                        },

                        "AL0002": {
                            "allocation_id": "AL0002",
                            "member_id": "MEM002",
                            "work_date": "2027-01-02",
                            "attendance_status": "PRESENT",
                            "funding_status": "SCHEME_FUNDED"
                        },

                        "AL0003": {
                            "allocation_id": "AL0003",
                            "member_id": "MEM003",
                            "work_date": "2027-01-02",
                            "attendance_status": "ABSENT",
                            "funding_status": "PENDING"
                        }
                    }
                }
            },

            "measurements": {}
        }

        # A valid sample measurement command.

        self.command = {

            "measurement_id": "MEAS001",
            "muster_id": "M001",
            "allocation_ids": ["AL0001", "AL0002"],
            "total_output": 100
        }

    def test_record_valid_group_measurement(self):

        result = record_group_measurement(
            self.command,
            self.state
        )

        self.assertEqual(
            result["total_output"],
            Decimal("100")
        )

        self.assertEqual(
            result["output_per_worker"],
            Decimal("50")
        )

        self.assertEqual(
            len(result["allocation_ids"]),
            2
        )

    def test_measurement_id_is_required(self):

        command = self.command.copy()
        command.pop("measurement_id")

        with self.assertRaises(ValueError):

            record_group_measurement(
                command,
                self.state
            )

    def test_muster_id_is_required(self):

        command = self.command.copy()
        command.pop("muster_id")

        with self.assertRaises(ValueError):

            record_group_measurement(
                command,
                self.state
            )

    def test_nonexistent_muster_is_rejected(self):

        command = self.command.copy()
        command["muster_id"] = "M999"

        with self.assertRaises(ValueError):

            record_group_measurement(
                command,
                self.state
            )

    def test_closed_muster_is_rejected(self):

        self.state["muster_rolls"]["M001"]["status"] = "CLOSED"

        with self.assertRaises(ValueError):

            record_group_measurement(
                self.command,
                self.state
            )

    def test_empty_allocation_list_is_rejected(self):

        command = self.command.copy()
        command["allocation_ids"] = []

        with self.assertRaises(ValueError):

            record_group_measurement(
                command,
                self.state
            )

    def test_invalid_allocation_id_is_rejected(self):

        command = self.command.copy()
        command["allocation_ids"] = ["AL0001", None]

        with self.assertRaises(ValueError):

            record_group_measurement(
                command,
                self.state
            )

    def test_duplicate_allocation_ids_are_rejected(self):

        command = self.command.copy()
        command["allocation_ids"] = ["AL0001", "AL0001"]

        with self.assertRaises(ValueError):

            record_group_measurement(
                command,
                self.state
            )

    def test_absent_worker_cannot_join_measurement(self):

        command = self.command.copy()
        command["allocation_ids"] = ["AL0001", "AL0003"]

        with self.assertRaises(ValueError):

            record_group_measurement(
                command,
                self.state
            )

    def test_allocation_not_in_muster_is_rejected(self):

        command = self.command.copy()
        command["allocation_ids"] = ["AL0001", "AL9999"]

        with self.assertRaises(ValueError):

            record_group_measurement(
                command,
                self.state
            )

    def test_zero_output_is_rejected(self):

        command = self.command.copy()
        command["total_output"] = 0

        with self.assertRaises(ValueError):

            record_group_measurement(
                command,
                self.state
            )

    def test_negative_output_is_rejected(self):

        command = self.command.copy()
        command["total_output"] = -10

        with self.assertRaises(ValueError):

            record_group_measurement(
                command,
                self.state
            )

    def test_duplicate_measurement_id_is_rejected(self):

        record_group_measurement(
            self.command,
            self.state
        )

        with self.assertRaises(ValueError):

            record_group_measurement(
                self.command,
                self.state
            )

    def test_allocation_cannot_be_measured_twice(self):

        record_group_measurement(
            self.command,
            self.state
        )

        second_command = {
            "measurement_id": "MEAS002",
            "muster_id": "M001",
            "allocation_ids": ["AL0001"],
            "total_output": 50
        }

        with self.assertRaises(ValueError):

            record_group_measurement(
                second_command,
                self.state
            )


# --------------------------------------------------
# TEST GROUP MEASUREMENT WAGE INTEGRATION
# --------------------------------------------------

class TestMeasurementWageIntegration(unittest.TestCase):

    def setUp(self):

        self.state = {

            "works": {

                "W001": {
                    "work_id": "W001",
                    "sor_task_quantity": Decimal("10"),
                    "distance_band": "NEAR"
                }
            },

            "muster_rolls": {

                "M001": {

                    "muster_id": "M001",
                    "work_id": "W001",
                    "status": "OPEN",

                    "attendance": {

                        "AL0001": {
                            "allocation_id": "AL0001",
                            "member_id": "MEM001",
                            "work_date": "2027-01-02",
                            "attendance_status": "PRESENT",
                            "funding_status": "SCHEME_FUNDED"
                        },

                        "AL0002": {
                            "allocation_id": "AL0002",
                            "member_id": "MEM002",
                            "work_date": "2027-01-02",
                            "attendance_status": "PRESENT",
                            "funding_status": "STATE_FUNDED"
                        }
                    }
                }
            },

            "measurements": {}
        }

        command = {

            "measurement_id": "MEAS001",
            "muster_id": "M001",
            "allocation_ids": ["AL0001", "AL0002"],
            "total_output": 10
        }

        record_group_measurement(command, self.state)

    def test_scheme_funded_worker_receives_wage(self):

        results = calculate_measurement_wages(
            "MEAS001",
            self.state
        )

        self.assertEqual(len(results), 2)

        self.assertEqual(
            results[0]["scheme_wage"],
            Decimal("185.00")
        )

        self.assertEqual(
            results[0]["funding_status"],
            "SCHEME_FUNDED"
        )

    def test_state_funded_worker_gets_zero_scheme_wage(self):

        results = calculate_measurement_wages(
            "MEAS001",
            self.state
        )

        self.assertEqual(
            results[1]["scheme_wage"],
            Decimal("0.00")
        )

        self.assertEqual(
            results[1]["funding_status"],
            "STATE_FUNDED"
        )

    def test_pending_funding_status_is_rejected(self):

        self.state["muster_rolls"]["M001"]["attendance"][
            "AL0001"
        ]["funding_status"] = "PENDING"

        with self.assertRaises(ValueError):

            calculate_measurement_wages(
                "MEAS001",
                self.state
            )

    def test_nonexistent_measurement_is_rejected(self):

        with self.assertRaises(ValueError):

            calculate_measurement_wages(
                "MEAS999",
                self.state
            )

    def test_missing_worksite_is_rejected(self):

        self.state["works"].clear()

        with self.assertRaises(ValueError):

            calculate_measurement_wages(
                "MEAS001",
                self.state
            )

    def test_nonexistent_muster_is_rejected(self):

        self.state["muster_rolls"].clear()

        with self.assertRaises(ValueError):

            calculate_measurement_wages(
                "MEAS001",
                self.state
            )

    def test_far_worksite_wages_are_calculated(self):

        self.state["works"]["W001"]["distance_band"] = "FAR"

        results = calculate_measurement_wages(
            "MEAS001",
            self.state
        )

        self.assertEqual(
            results[0]["scheme_wage"],
            Decimal("203.50")
        )


# --------------------------------------------------
# TEST COMPLETE MUSTER WAGE
# --------------------------------------------------

class TestMusterWageCalculation(unittest.TestCase):

    def setUp(self):

        self.state = {

            "works": {

                "W001": {
                    "work_id": "W001",
                    "sor_task_quantity": Decimal("10"),
                    "distance_band": "NEAR"
                }
            },

            "muster_rolls": {

                "M001": {

                    "muster_id": "M001",
                    "work_id": "W001",
                    "status": "OPEN",

                    "attendance": {

                        "AL0001": {
                            "allocation_id": "AL0001",
                            "member_id": "MEM001",
                            "work_date": "2027-01-02",
                            "attendance_status": "PRESENT",
                            "funding_status": "SCHEME_FUNDED"
                        },

                        "AL0002": {
                            "allocation_id": "AL0002",
                            "member_id": "MEM002",
                            "work_date": "2027-01-02",
                            "attendance_status": "PRESENT",
                            "funding_status": "STATE_FUNDED"
                        }
                    }
                }
            },

            "measurements": {}
        }

        command = {

            "measurement_id": "MEAS001",
            "muster_id": "M001",
            "allocation_ids": ["AL0001", "AL0002"],
            "total_output": 10
        }

        record_group_measurement(command, self.state)

    def test_calculate_complete_muster_wage(self):

        result = calculate_muster_wages(
            "M001",
            self.state
        )

        self.assertEqual(
            result["total_scheme_wage_before_rounding"],
            Decimal("185.00")
        )

        self.assertEqual(
            result["total_scheme_wage"],
            Decimal("185")
        )

        self.assertEqual(
            len(result["worker_wages"]),
            2
        )

    def test_muster_wage_excludes_state_funded_worker(self):

        result = calculate_muster_wages(
            "M001",
            self.state
        )

        self.assertEqual(
            result["total_scheme_wage"],
            Decimal("185")
        )

    def test_present_worker_without_measurement_is_rejected(self):

        # Add another PRESENT worker without recording
        # a group measurement for that worker.

        self.state["muster_rolls"]["M001"]["attendance"][
            "AL0003"
        ] = {
            "allocation_id": "AL0003",
            "member_id": "MEM003",
            "work_date": "2027-01-02",
            "attendance_status": "PRESENT",
            "funding_status": "SCHEME_FUNDED"
        }

        with self.assertRaises(ValueError):

            calculate_muster_wages(
                "M001",
                self.state
            )

    def test_nonexistent_muster_is_rejected(self):

        with self.assertRaises(ValueError):

            calculate_muster_wages(
                "M999",
                self.state
            )



# --------------------------------------------------
# TEST DECIMAL CONVERSION AND ROUNDING
# --------------------------------------------------

class TestWageRounding(unittest.TestCase):

    def test_valid_decimal_conversion(self):

        result = convert_to_decimal("125.50")

        self.assertEqual(
            result,
            Decimal("125.50")
        )

    def test_invalid_numeric_value_is_rejected(self):

        with self.assertRaises(ValueError):

            convert_to_decimal("hello")

    def test_infinite_value_is_rejected(self):

        with self.assertRaises(ValueError):

            convert_to_decimal("Infinity")

    def test_nan_value_is_rejected(self):

        with self.assertRaises(ValueError):

            convert_to_decimal("NaN")

    def test_worker_wage_rounds_half_up(self):

        work = {
            "sor_task_quantity": Decimal("74000"),
            "distance_band": "NEAR"
        }

        result = calculate_worker_wage(
            Decimal("37"),
            work
        )

        self.assertEqual(
            result["final_wage"],
            Decimal("0.19")
        )

    def test_muster_total_rounds_half_up(self):

        state = {

            "works": {
                "W001": {
                    "sor_task_quantity": Decimal("740"),
                    "distance_band": "NEAR"
                }
            },

            "muster_rolls": {
                "M001": {
                    "work_id": "W001",
                    "status": "OPEN",
                    "attendance": {
                        "AL0001": {
                            "allocation_id": "AL0001",
                            "member_id": "MEM001",
                            "work_date": "2027-01-02",
                            "attendance_status": "PRESENT",
                            "funding_status": "SCHEME_FUNDED"
                        }
                    }
                }
            },

            "measurements": {}
        }

        command = {
            "measurement_id": "MEAS001",
            "muster_id": "M001",
            "allocation_ids": ["AL0001"],
            "total_output": 1
        }

        record_group_measurement(command, state)

        result = calculate_muster_wages(
            "M001",
            state
        )

        self.assertEqual(
            result["total_scheme_wage_before_rounding"],
            Decimal("0.50")
        )

        self.assertEqual(
            result["total_scheme_wage"],
            Decimal("1")
        )




if __name__ == "__main__":
    unittest.main()
