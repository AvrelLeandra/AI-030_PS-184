
import unittest
from datetime import date
from decimal import Decimal

from payment_engine import (
    convert_to_date,
    convert_to_decimal,
    get_payment_deadline,
    calculate_delayed_compensation,
    record_payment
)


# --------------------------------------------------
# TEST PAYMENT ENGINE
# --------------------------------------------------

class TestPaymentEngine(unittest.TestCase):

    def setUp(self):

        # Create a sample project state.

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
                    "status": "CLOSED",

                    "start_date": date(2027, 1, 2),
                    "end_date": date(2027, 1, 8),
                    "closed_date": date(2027, 1, 10),

                    "attendance": {

                        "AL0001": {

                            "allocation_id": "AL0001",
                            "member_id": "MEM001",
                            "work_date": date(2027, 1, 2),
                            "attendance_status": "PRESENT",
                            "funding_status": "SCHEME_FUNDED"
                        },

                        "AL0002": {

                            "allocation_id": "AL0002",
                            "member_id": "MEM002",
                            "work_date": date(2027, 1, 2),
                            "attendance_status": "PRESENT",
                            "funding_status": "STATE_FUNDED"
                        }
                    }
                }
            },

            "measurements": {

                "MEAS001": {

                    "measurement_id": "MEAS001",
                    "muster_id": "M001",
                    "work_date": date(2027, 1, 2),

                    "allocation_ids": [
                        "AL0001",
                        "AL0002"
                    ],

                    "total_output": Decimal("10"),
                    "output_per_worker": Decimal("5")
                }
            },

            "payments": {}
        }

        # Create a valid payment command.

        self.command = {

            "payment_id": "PAY001",
            "muster_id": "M001",
            "payment_date": date(2027, 1, 25)
        }


    # --------------------------------------------------
    # TEST DATE CONVERSION
    # --------------------------------------------------

    def test_valid_date_string_conversion(self):

        result = convert_to_date("2027-01-10")

        self.assertEqual(
            result,
            date(2027, 1, 10)
        )

    def test_existing_date_object_is_accepted(self):

        original_date = date(2027, 1, 10)

        result = convert_to_date(original_date)

        self.assertEqual(result, original_date)

    def test_invalid_date_string_is_rejected(self):

        with self.assertRaises(ValueError):

            convert_to_date("invalid-date")

    def test_invalid_date_value_is_rejected(self):

        with self.assertRaises(ValueError):

            convert_to_date(12345)


    # --------------------------------------------------
    # TEST PAYMENT DEADLINE
    # --------------------------------------------------

    def test_payment_deadline_is_15_days_after_closure(self):

        result = get_payment_deadline(
            date(2027, 1, 10)
        )

        self.assertEqual(
            result,
            date(2027, 1, 25)
        )

    def test_payment_deadline_crosses_month_correctly(self):

        result = get_payment_deadline(
            date(2027, 1, 25)
        )

        self.assertEqual(
            result,
            date(2027, 2, 9)
        )



    # --------------------------------------------------
    # TEST DELAYED-PAYMENT COMPENSATION
    # --------------------------------------------------

    def test_payment_on_deadline_has_no_compensation(self):

        result = calculate_delayed_compensation(
            Decimal("10000"),
            date(2027, 1, 25),
            date(2027, 1, 25)
        )

        self.assertEqual(result["late_days"], 0)

        self.assertEqual(
            result["compensation"],
            Decimal("0.00")
        )

    def test_payment_before_deadline_has_no_compensation(self):

        result = calculate_delayed_compensation(
            Decimal("10000"),
            date(2027, 1, 20),
            date(2027, 1, 25)
        )

        self.assertEqual(result["late_days"], 0)

        self.assertEqual(
            result["compensation"],
            Decimal("0.00")
        )

    def test_one_day_late_compensation(self):

        result = calculate_delayed_compensation(
            Decimal("10000"),
            date(2027, 1, 26),
            date(2027, 1, 25)
        )

        self.assertEqual(result["late_days"], 1)

        self.assertEqual(
            result["compensation"],
            Decimal("5.00")
        )

    def test_three_days_late_compensation(self):

        result = calculate_delayed_compensation(
            Decimal("10000"),
            date(2027, 1, 28),
            date(2027, 1, 25)
        )

        self.assertEqual(result["late_days"], 3)

        self.assertEqual(
            result["compensation"],
            Decimal("15.00")
        )

    def test_zero_wages_have_no_compensation(self):

        result = calculate_delayed_compensation(
            Decimal("0"),
            date(2027, 1, 28),
            date(2027, 1, 25)
        )

        self.assertEqual(
            result["compensation"],
            Decimal("0.00")
        )

    def test_negative_wages_are_rejected(self):

        with self.assertRaises(ValueError):

            calculate_delayed_compensation(
                Decimal("-100"),
                date(2027, 1, 28),
                date(2027, 1, 25)
            )

    def test_invalid_wage_amount_is_rejected(self):

        with self.assertRaises(ValueError):

            calculate_delayed_compensation(
                "invalid",
                date(2027, 1, 28),
                date(2027, 1, 25)
            )


    # --------------------------------------------------
    # TEST COMPLETE PAYMENT RECORDING
    # --------------------------------------------------

    def test_record_complete_payment(self):

        result = record_payment(
            self.command,
            self.state
        )

        self.assertEqual(
            result["payment_id"],
            "PAY001"
        )

        self.assertEqual(
            result["muster_id"],
            "M001"
        )

        self.assertEqual(
            result["wages_due"],
            Decimal("185")
        )

        self.assertEqual(
            result["compensation"],
            Decimal("0.00")
        )

        self.assertEqual(
            result["total_paid"],
            Decimal("185.00")
        )

        self.assertEqual(
            result["status"],
            "PAID"
        )

    def test_late_payment_includes_compensation(self):

        command = self.command.copy()

        command["payment_date"] = date(2027, 1, 28)

        result = record_payment(
            command,
            self.state
        )

        self.assertEqual(
            result["late_days"],
            3
        )

        self.assertEqual(
            result["compensation"],
            Decimal("0.28")
        )

        self.assertEqual(
            result["total_paid"],
            Decimal("185.28")
        )

    def test_payment_record_is_saved_in_state(self):

        record_payment(
            self.command,
            self.state
        )

        self.assertIn(
            "PAY001",
            self.state["payments"]
        )

    def test_worker_wages_are_saved_in_payment_record(self):

        result = record_payment(
            self.command,
            self.state
        )

        self.assertEqual(
            len(result["worker_wages"]),
            2
        )

    def test_payment_id_is_required(self):

        command = self.command.copy()

        command.pop("payment_id")

        with self.assertRaises(ValueError):

            record_payment(
                command,
                self.state
            )

    def test_muster_id_is_required(self):

        command = self.command.copy()

        command.pop("muster_id")

        with self.assertRaises(ValueError):

            record_payment(
                command,
                self.state
            )

    def test_payment_date_is_required(self):

        command = self.command.copy()

        command.pop("payment_date")

        with self.assertRaises(ValueError):

            record_payment(
                command,
                self.state
            )

    def test_nonexistent_muster_is_rejected(self):

        command = self.command.copy()

        command["muster_id"] = "M999"

        with self.assertRaises(ValueError):

            record_payment(
                command,
                self.state
            )

    def test_open_muster_cannot_be_paid(self):

        self.state["muster_rolls"]["M001"]["status"] = "OPEN"

        with self.assertRaises(ValueError):

            record_payment(
                self.command,
                self.state
            )

    def test_missing_closure_date_is_rejected(self):

        self.state["muster_rolls"]["M001"].pop("closed_date")

        with self.assertRaises(ValueError):

            record_payment(
                self.command,
                self.state
            )

    def test_payment_before_closure_is_rejected(self):

        command = self.command.copy()

        command["payment_date"] = date(2027, 1, 9)

        with self.assertRaises(ValueError):

            record_payment(
                command,
                self.state
            )

    def test_duplicate_payment_id_is_rejected(self):

        record_payment(
            self.command,
            self.state
        )

        with self.assertRaises(ValueError):

            record_payment(
                self.command,
                self.state
            )

    def test_same_muster_cannot_be_paid_twice(self):

        record_payment(
            self.command,
            self.state
        )

        second_command = {

            "payment_id": "PAY002",
            "muster_id": "M001",
            "payment_date": date(2027, 1, 28)
        }

        with self.assertRaises(ValueError):

            record_payment(
                second_command,
                self.state
            )

