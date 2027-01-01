
import unittest
from datetime import date
from decimal import Decimal
from muster_roll import (
    convert_to_date,
    get_muster_end_date,
    create_muster_roll,
    add_allocation_to_muster,
    record_attendance,
    record_measured_output,
    close_muster_roll
)


class TestMusterRollDates(unittest.TestCase):

    # --------------------------------------------------
    # TEST DATE CONVERSION
    # --------------------------------------------------

    def test_convert_string_to_date(self):

        result = convert_to_date("2026-12-01")

        self.assertEqual(
            result,
            date(2026, 12, 1)
        )

    def test_convert_existing_date(self):

        input_date = date(2026, 12, 1)

        result = convert_to_date(input_date)

        self.assertEqual(result, input_date)

    # --------------------------------------------------
    # TEST MUSTER END DATE
    # --------------------------------------------------

    def test_muster_end_date_after_seven_days(self):

        result = get_muster_end_date(
            date(2026, 12, 1)
        )

        self.assertEqual(
            result,
            date(2026, 12, 7)
        )

    def test_muster_end_date_when_start_is_string(self):

        result = get_muster_end_date("2026-12-01")

        self.assertEqual(
            result,
            date(2026, 12, 7)
        )

    def test_muster_crosses_month(self):

        result = get_muster_end_date(
            date(2026, 12, 29)
        )

        self.assertEqual(
            result,
            date(2027, 1, 4)
        )

    def test_muster_crosses_year(self):

        result = get_muster_end_date(
            date(2026, 12, 28)
        )

        self.assertEqual(
            result,
            date(2027, 1, 3)
        )
        
    
# --------------------------------------------------
# TEST MUSTER ROLL CREATION
# --------------------------------------------------

class TestCreateMusterRoll(unittest.TestCase):

    def setUp(self):

        self.state = {
            "works": {
                "W1": {
                    "work_id": "W1",
                    "status": "APPROVED"
                }
            },
            "muster_rolls": {}
        }

        self.command = {
            "muster_id": "MUS001",
            "work_id": "W1",
            "start_date": "2026-12-01"
        }

    # --------------------------------------------------
    # SUCCESSFUL CREATION
    # --------------------------------------------------

    def test_create_valid_muster_roll(self):

        result = create_muster_roll(
            self.command,
            self.state
        )

        self.assertEqual(
            result["muster_id"],
            "MUS001"
        )

        self.assertEqual(
            result["work_id"],
            "W1"
        )

        self.assertEqual(
            result["start_date"],
            date(2026, 12, 1)
        )

        self.assertEqual(
            result["end_date"],
            date(2026, 12, 7)
        )

        self.assertEqual(result["status"], "OPEN")

    def test_muster_roll_is_saved_in_state(self):

        create_muster_roll(
            self.command,
            self.state
        )

        self.assertIn(
            "MUS001",
            self.state["muster_rolls"]
        )

    def test_muster_roll_has_empty_attendance(self):

        result = create_muster_roll(
            self.command,
            self.state
        )

        self.assertEqual(
            result["attendance"],
            {}
        )

    def test_create_muster_with_date_object(self):

        self.command["start_date"] = date(2026, 12, 1)

        result = create_muster_roll(
            self.command,
            self.state
        )

        self.assertEqual(
            result["start_date"],
            date(2026, 12, 1)
        )

    # --------------------------------------------------
    # VALIDATION TESTS
    # --------------------------------------------------

    def test_missing_muster_id(self):

        self.command.pop("muster_id")

        with self.assertRaises(ValueError):

            create_muster_roll(
                self.command,
                self.state
            )

    def test_duplicate_muster_id(self):

        self.state["muster_rolls"]["MUS001"] = {}

        with self.assertRaises(ValueError):

            create_muster_roll(
                self.command,
                self.state
            )

    def test_missing_work_id(self):

        self.command.pop("work_id")

        with self.assertRaises(ValueError):

            create_muster_roll(
                self.command,
                self.state
            )

    def test_nonexistent_worksite(self):

        self.command["work_id"] = "W999"

        with self.assertRaises(ValueError):

            create_muster_roll(
                self.command,
                self.state
            )

    def test_unapproved_worksite(self):

        self.state["works"]["W1"]["status"] = "PENDING"

        with self.assertRaises(ValueError):

            create_muster_roll(
                self.command,
                self.state
            )

    def test_missing_start_date(self):

        self.command.pop("start_date")

        with self.assertRaises(ValueError):

            create_muster_roll(
                self.command,
                self.state
            )

    def test_invalid_start_date(self):

        self.command["start_date"] = "invalid-date"

        with self.assertRaises(ValueError):

            create_muster_roll(
                self.command,
                self.state
            )


# --------------------------------------------------
# TEST ADDING ALLOCATIONS TO MUSTER ROLL
# --------------------------------------------------

class TestAddAllocationToMuster(unittest.TestCase):

    def setUp(self):

        self.state = {
            "works": {
                "W1": {
                    "work_id": "W1",
                    "status": "APPROVED"
                }
            },

            "muster_rolls": {
                "MUS001": {
                    "muster_id": "MUS001",
                    "work_id": "W1",
                    "start_date": date(2026, 12, 1),
                    "end_date": date(2026, 12, 7),
                    "attendance": {},
                    "status": "OPEN"
                }
            },

            "allocations": {
                "AL0001": {
                    "allocation_id": "AL0001",
                    "demand_id": "D1",
                    "household_id": "H1",
                    "member_id": "M1",
                    "work_id": "W1",
                    "work_date": date(2026, 12, 2),
                    "status": "ALLOCATED"
                }
            }
        }

    # --------------------------------------------------
    # SUCCESSFUL REGISTRATION
    # --------------------------------------------------

    def test_add_valid_allocation(self):

        result = add_allocation_to_muster(
            "MUS001",
            "AL0001",
            self.state
        )

        self.assertEqual(
            result["allocation_id"],
            "AL0001"
        )

        self.assertEqual(
            result["member_id"],
            "M1"
        )

    def test_allocation_is_saved_in_attendance(self):

        add_allocation_to_muster(
            "MUS001",
            "AL0001",
            self.state
        )

        self.assertIn(
            "AL0001",
            self.state["muster_rolls"]["MUS001"]["attendance"]
        )

    def test_initial_attendance_status(self):

        result = add_allocation_to_muster(
            "MUS001",
            "AL0001",
            self.state
        )

        self.assertEqual(
            result["attendance_status"],
            "NOT_RECORDED"
        )

    def test_initial_measured_output_is_zero(self):

        result = add_allocation_to_muster(
            "MUS001",
            "AL0001",
            self.state
        )

        self.assertEqual(
            result["measured_output"],
            0
        )

    # --------------------------------------------------
    # VALIDATION TESTS
    # --------------------------------------------------

    def test_nonexistent_muster_roll(self):

        with self.assertRaises(ValueError):

            add_allocation_to_muster(
                "MUS999",
                "AL0001",
                self.state
            )

    def test_closed_muster_roll(self):

        self.state["muster_rolls"]["MUS001"]["status"] = "CLOSED"

        with self.assertRaises(ValueError):

            add_allocation_to_muster(
                "MUS001",
                "AL0001",
                self.state
            )

    def test_nonexistent_allocation(self):

        with self.assertRaises(ValueError):

            add_allocation_to_muster(
                "MUS001",
                "AL9999",
                self.state
            )

    def test_cancelled_allocation(self):

        self.state["allocations"]["AL0001"]["status"] = "CANCELLED"

        with self.assertRaises(ValueError):

            add_allocation_to_muster(
                "MUS001",
                "AL0001",
                self.state
            )

    def test_allocation_belongs_to_another_worksite(self):

        self.state["allocations"]["AL0001"]["work_id"] = "W2"

        with self.assertRaises(ValueError):

            add_allocation_to_muster(
                "MUS001",
                "AL0001",
                self.state
            )

    def test_allocation_date_before_muster_period(self):

        self.state["allocations"]["AL0001"]["work_date"] = (
            date(2026, 11, 30)
        )

        with self.assertRaises(ValueError):

            add_allocation_to_muster(
                "MUS001",
                "AL0001",
                self.state
            )

    def test_allocation_date_after_muster_period(self):

        self.state["allocations"]["AL0001"]["work_date"] = (
            date(2026, 12, 8)
        )

        with self.assertRaises(ValueError):

            add_allocation_to_muster(
                "MUS001",
                "AL0001",
                self.state
            )

    def test_duplicate_allocation_registration(self):

        add_allocation_to_muster(
            "MUS001",
            "AL0001",
            self.state
        )

        with self.assertRaises(ValueError):

            add_allocation_to_muster(
                "MUS001",
                "AL0001",
                self.state
            )


class TestRecordAttendance(unittest.TestCase):

    def setUp(self):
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
            "works": {
                "W1": {
                    "work_id": "W1",
                    "status": "APPROVED"
                }
            },
            "allocations": {
                "AL0001": {
                    "allocation_id": "AL0001",
                    "demand_id": "D1",
                    "household_id": "H1",
                    "member_id": "M1",
                    "work_id": "W1",
                    "work_date": date(2026, 12, 2),
                    "status": "ALLOCATED"
                }
            },
            "muster_rolls": {
                "MUS001": {
                    "muster_id": "MUS001",
                    "work_id": "W1",
                    "start_date": date(2026, 12, 1),
                    "end_date": date(2026, 12, 7),
                    "attendance": {
                        "AL0001": {
                            "allocation_id": "AL0001",
                            "demand_id": "D1",
                            "household_id": "H1",
                            "member_id": "M1",
                            "work_date": date(2026, 12, 2),
                            "attendance_status": "NOT_RECORDED",
                            "measured_output": 0,
                            "funding_status": "PENDING"
                        }
                    },
                    "status": "OPEN"
                }
            }
        }

    def test_record_present_attendance(self):
        result = record_attendance(
            "MUS001", "AL0001", "PRESENT", self.state
        )

        self.assertEqual(result["attendance_status"], "PRESENT")

    def test_record_absent_attendance(self):
        result = record_attendance(
            "MUS001", "AL0001", "ABSENT", self.state
        )

        self.assertEqual(result["attendance_status"], "ABSENT")

    def test_attendance_saved_in_muster(self):
        record_attendance(
            "MUS001", "AL0001", "PRESENT", self.state
        )

        self.assertEqual(
            self.state["muster_rolls"]["MUS001"]
            ["attendance"]["AL0001"]["attendance_status"],
            "PRESENT"
        )

    def test_nonexistent_muster(self):
        with self.assertRaises(ValueError):
            record_attendance(
                "MUS999", "AL0001", "PRESENT", self.state
            )

    def test_closed_muster(self):
        self.state["muster_rolls"]["MUS001"]["status"] = "CLOSED"

        with self.assertRaises(ValueError):
            record_attendance(
                "MUS001", "AL0001", "PRESENT", self.state
            )

    def test_unregistered_allocation(self):
        with self.assertRaises(ValueError):
            record_attendance(
                "MUS001", "AL9999", "PRESENT", self.state
            )

    def test_invalid_attendance_status(self):
        with self.assertRaises(ValueError):
            record_attendance(
                "MUS001", "AL0001", "MAYBE", self.state
            )

    def test_attendance_cannot_be_recorded_twice(self):
        record_attendance(
            "MUS001", "AL0001", "PRESENT", self.state
        )

        with self.assertRaises(ValueError):
            record_attendance(
                "MUS001", "AL0001", "ABSENT", self.state
            )

    def test_same_worker_cannot_attend_two_musters_on_same_day(self):
        self.state["muster_rolls"]["MUS002"] = {
            "muster_id": "MUS002",
            "work_id": "W2",
            "start_date": date(2026, 12, 1),
            "end_date": date(2026, 12, 7),
            "attendance": {
                "AL0002": {
                    "allocation_id": "AL0002",
                    "member_id": "M1",
                    "work_date": date(2026, 12, 2),
                    "attendance_status": "PRESENT"
                }
            },
            "status": "OPEN"
        }

        with self.assertRaises(ValueError):
            record_attendance(
                "MUS001", "AL0001", "PRESENT", self.state
            )

    def test_worker_cannot_exceed_six_present_days_per_week(self):

        # The worker has already attended six days:
        # December 7, 8, 9, 10, 11 and 12.
        for day in range(7, 13):

            self.state["muster_rolls"][f"MUS{day}"] = {
                "muster_id": f"MUS{day}",
                "work_id": "W1",
                "attendance": {
                    f"AL{day}": {
                        "member_id": "M1",
                        "work_date": date(2026, 12, day),
                        "attendance_status": "PRESENT"
                    }
                },
                "status": "OPEN"
            }

        # December 13 is the seventh day of the same week.
        self.state["muster_rolls"]["MUS001"]["attendance"]["AL0001"]["work_date"] = date(2026, 12, 13)

        with self.assertRaises(ValueError):
            record_attendance(
                "MUS001", "AL0001", "PRESENT", self.state
            )


class TestRecordMeasuredOutput(unittest.TestCase):

    def setUp(self):
        self.state = {
            "muster_rolls": {
                "MUS001": {
                    "muster_id": "MUS001",
                    "work_id": "W1",
                    "start_date": date(2026, 12, 1),
                    "end_date": date(2026, 12, 7),
                    "attendance": {
                        "AL0001": {
                            "allocation_id": "AL0001",
                            "member_id": "M1",
                            "work_date": date(2026, 12, 2),
                            "attendance_status": "PRESENT",
                            "measured_output": 0,
                            "funding_status": "PENDING"
                        }
                    },
                    "status": "OPEN"
                }
            }
        }

    def test_record_valid_measured_output(self):
        result = record_measured_output(
            "MUS001", "AL0001", 8, self.state
        )

        self.assertEqual(result["measured_output"], Decimal("8"))

    def test_measured_output_is_saved_in_state(self):
        record_measured_output(
            "MUS001", "AL0001", 12, self.state
        )

        self.assertEqual(
            self.state["muster_rolls"]["MUS001"]
            ["attendance"]["AL0001"]["measured_output"],
            Decimal("12")
        )

    def test_decimal_measured_output(self):
        result = record_measured_output(
            "MUS001", "AL0001", "12.5", self.state
        )

        self.assertEqual(result["measured_output"], Decimal("12.5"))

    def test_zero_measured_output(self):
        result = record_measured_output(
            "MUS001", "AL0001", 0, self.state
        )

        self.assertEqual(result["measured_output"], Decimal("0"))

    def test_negative_measured_output(self):
        with self.assertRaises(ValueError):
            record_measured_output(
                "MUS001", "AL0001", -5, self.state
            )

    def test_invalid_measured_output(self):
        with self.assertRaises(ValueError):
            record_measured_output(
                "MUS001", "AL0001", "invalid", self.state
            )

    def test_infinite_measured_output(self):
        with self.assertRaises(ValueError):
            record_measured_output(
                "MUS001", "AL0001", "Infinity", self.state
            )

    def test_measurement_for_absent_worker(self):
        self.state["muster_rolls"]["MUS001"]["attendance"]["AL0001"]["attendance_status"] = "ABSENT"

        with self.assertRaises(ValueError):
            record_measured_output(
                "MUS001", "AL0001", 8, self.state
            )

    def test_nonexistent_muster(self):
        with self.assertRaises(ValueError):
            record_measured_output(
                "MUS999", "AL0001", 8, self.state
            )

    def test_unregistered_allocation(self):
        with self.assertRaises(ValueError):
            record_measured_output(
                "MUS001", "AL9999", 8, self.state
            )

    def test_closed_muster(self):
        self.state["muster_rolls"]["MUS001"]["status"] = "CLOSED"

        with self.assertRaises(ValueError):
            record_measured_output(
                "MUS001", "AL0001", 8, self.state
            )


class TestCloseMusterRoll(unittest.TestCase):

    def setUp(self):
        self.state = {
            "muster_rolls": {
                "MUS001": {
                    "muster_id": "MUS001",
                    "work_id": "W1",
                    "start_date": date(2026, 12, 1),
                    "end_date": date(2026, 12, 7),
                    "attendance": {},
                    "status": "OPEN"
                }
            }
        }

    def test_close_valid_muster_roll(self):
        result = close_muster_roll("MUS001", self.state)

        self.assertEqual(result["status"], "CLOSED")

    def test_closed_status_is_saved_in_state(self):
        close_muster_roll("MUS001", self.state)

        self.assertEqual(
            self.state["muster_rolls"]["MUS001"]["status"],
            "CLOSED"
        )

    def test_nonexistent_muster_roll(self):
        with self.assertRaises(ValueError):
            close_muster_roll("MUS999", self.state)

    def test_already_closed_muster_roll(self):
        self.state["muster_rolls"]["MUS001"]["status"] = "CLOSED"

        with self.assertRaises(ValueError):
            close_muster_roll("MUS001", self.state)

    def test_invalid_muster_status(self):
        self.state["muster_rolls"]["MUS001"]["status"] = "PENDING"

        with self.assertRaises(ValueError):
            close_muster_roll("MUS001", self.state)

    def test_closed_muster_cannot_record_attendance(self):
        close_muster_roll("MUS001", self.state)

        with self.assertRaises(ValueError):
            record_attendance(
                "MUS001", "AL0001", "PRESENT", self.state
            )

    def test_closed_muster_cannot_record_measurement(self):
        close_muster_roll("MUS001", self.state)

        with self.assertRaises(ValueError):
            record_measured_output(
                "MUS001", "AL0001", 10, self.state
            )
    
    def test_close_muster_with_pending_attendance_rejected(self):
        state = {
            "muster_rolls": {
                "MUS001": {
                    "status": "OPEN",
                    "attendance": {
                        "AL0001": {
                            "attendance_status": "NOT_RECORDED"
                        }
                    }
                }
            } 
        }

        with self.assertRaisesRegex(
            ValueError,
            "Attendance is still pending"
        ):
            close_muster_roll("MUS001", state)
        
    def test_close_muster_with_recorded_attendance(self):
        state = {
            "muster_rolls": {
                "MUS001": {
                    "status": "OPEN",
                    "attendance": {
                        "AL0001": {
                            "attendance_status": "PRESENT"
                        },
                        "AL0002": {
                            "attendance_status": "ABSENT"
                        }
                    }
                }
            }
        }

        result = close_muster_roll("MUS001", state)

        self.assertEqual(result["status"], "CLOSED")


if __name__ == "__main__":
    unittest.main()
