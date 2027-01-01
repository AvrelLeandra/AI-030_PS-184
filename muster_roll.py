
from datetime import date, timedelta
from entitlement import recalculate_household_funding


# --------------------------------------------------
# CONSTANTS
# --------------------------------------------------

MUSTER_PERIOD_DAYS = 7
MAX_WORK_DAYS_PER_WEEK = 6


# --------------------------------------------------
# CONVERT DATE INTO DATE OBJECT
# --------------------------------------------------

def convert_to_date(input_date):
    """
    Convert a date string into a Python date object.

    If the input is already a date object,
    return it without changing anything.
    """

    if isinstance(input_date, str):
        return date.fromisoformat(input_date)

    return input_date


# --------------------------------------------------
# GET MUSTER ROLL END DATE
# --------------------------------------------------

def get_muster_end_date(start_date):
    """
    Calculate the last date of a seven-calendar-day
    muster roll.

    The starting date is included.

    Example:
    Start date: 1 December
    End date:   7 December
    """

    start_date = convert_to_date(start_date)

    end_date = (
        start_date + timedelta(days=MUSTER_PERIOD_DAYS - 1)
    )

    return end_date


# --------------------------------------------------
# CREATE MUSTER ROLL
# --------------------------------------------------

def create_muster_roll(command, state):
    """
    Create a new seven-day muster roll for an approved worksite.

    Each muster roll stores the workers who will work
    at the selected site during the seven-day period.
    """

    # Get the muster roll ID.
    muster_id = command.get("muster_id")

    if not muster_id:
        raise ValueError("Muster ID is required.")

    # Make sure the muster roll ID is unique.
    if muster_id in state.get("muster_rolls", {}):
        raise ValueError("Muster roll already exists.")

    # Get the worksite ID.
    work_id = command.get("work_id")

    if not work_id:
        raise ValueError("Work ID is required.")

    # Check whether the worksite exists.
    work = state.get("works", {}).get(work_id)

    if work is None:
        raise ValueError("Worksite does not exist.")

    # Only approved worksites can have muster rolls.
    if work.get("status") != "APPROVED":
        raise ValueError("Worksite is not approved.")

    # Get and convert the starting date.
    start_date = command.get("start_date")

    if start_date is None:
        raise ValueError("Muster start date is required.")

    try:
        start_date = convert_to_date(start_date)

    except (ValueError, TypeError):
        raise ValueError("Invalid muster start date.")

    if not isinstance(start_date, date):
        raise ValueError("Invalid muster start date.")

    # Calculate the last date of the muster period.
    end_date = get_muster_end_date(start_date)

    # Make sure the muster dictionary exists.
    if "muster_rolls" not in state:
        state["muster_rolls"] = {}

    # Create the muster roll.
    muster_roll = {
        "muster_id": muster_id,
        "work_id": work_id,
        "start_date": start_date,
        "end_date": end_date,
        "attendance": {},
        "status": "OPEN"
    }

    # Store the muster roll.
    state["muster_rolls"][muster_id] = muster_roll

    return muster_roll


# --------------------------------------------------
# ADD ALLOCATION TO MUSTER ROLL
# --------------------------------------------------

def add_allocation_to_muster(muster_id, allocation_id, state):
    """
    Add an existing worker allocation to a muster roll.

    The allocation must:
    1. Exist in the project state.
    2. Be active.
    3. Belong to the same worksite as the muster.
    4. Have a work date within the muster period.

    Attendance is initially marked as NOT_RECORDED.
    """

    # Find the requested muster roll.
    muster_roll = state.get(
        "muster_rolls", {}
    ).get(muster_id)

    if muster_roll is None:
        raise ValueError("Muster roll does not exist.")

    # Only open muster rolls can receive allocations.
    if muster_roll.get("status") != "OPEN":
        raise ValueError("Muster roll is not open.")

    # Find the worker's allocation.
    allocation = state.get(
        "allocations", {}
    ).get(allocation_id)

    if allocation is None:
        raise ValueError("Allocation does not exist.")

    # Only active allocations can be registered.
    if allocation.get("status") != "ALLOCATED":
        raise ValueError("Allocation is not active.")

    # Check whether the allocation belongs to this worksite.
    if allocation.get("work_id") != muster_roll["work_id"]:
        raise ValueError("Allocation belongs to another worksite.")

    # Convert the allocation date.
    work_date = convert_to_date(
        allocation.get("work_date")
    )

    if not isinstance(work_date, date):
        raise ValueError("Invalid allocation work date.")

    # Check whether the allocation date falls within
    # the muster roll's seven-day period.
    if not (
        muster_roll["start_date"]
        <= work_date
        <= muster_roll["end_date"]
    ):
        raise ValueError("Allocation date is outside the muster period.")

    # Use the allocation ID to prevent duplicate registration.
    attendance = muster_roll["attendance"]

    if allocation_id in attendance:
        raise ValueError("Allocation is already registered.")

    # Register the allocation.
    attendance[allocation_id] = {
        "allocation_id": allocation_id,
        "demand_id": allocation["demand_id"],
        "household_id": allocation["household_id"],
        "member_id": allocation["member_id"],
        "work_date": work_date,
        "attendance_status": "NOT_RECORDED",
        "measured_output": 0,
        "funding_status": "PENDING"
    }

    return attendance[allocation_id]



def record_attendance(muster_id, allocation_id, attendance_status, state):
    """
    Record whether a worker was present or absent
    for an allocation in a muster roll.

    The function also checks:
    1. Attendance can only be recorded in an open muster.
    2. Attendance can only be recorded once.
    3. A worker cannot attend two musters on the same day.
    4. A worker cannot work more than six days in a week.
    5. Household entitlement is recalculated for PRESENT attendance.
    """

    # Find the muster roll.

    muster_roll = state.get("muster_rolls", {}).get(muster_id)

    if muster_roll is None:
        raise ValueError("Muster roll does not exist.")

    # Attendance can only be recorded in an open muster.

    if muster_roll.get("status") != "OPEN":
        raise ValueError("Muster roll is not open.")

    # Find the allocation inside this muster.

    attendance = muster_roll.get("attendance", {})

    attendance_record = attendance.get(allocation_id)

    if attendance_record is None:
        raise ValueError("Allocation is not registered in this muster.")

    # Only PRESENT and ABSENT are accepted.

    if attendance_status not in ["PRESENT", "ABSENT"]:
        raise ValueError("Invalid attendance status.")

    # Prevent attendance from being recorded twice.

    if attendance_record.get("attendance_status") != "NOT_RECORDED":
        raise ValueError("Attendance has already been recorded.")

    # Perform workday checks only when the worker is PRESENT.

    if attendance_status == "PRESENT":

        member_id = attendance_record["member_id"]

        work_date = convert_to_date(
            attendance_record["work_date"]
        )

        # Find the Monday and Sunday of this week.

        week_start = work_date - timedelta(
            days=work_date.weekday()
        )

        week_end = week_start + timedelta(days=6)

        present_dates = set()

        # Check attendance across all muster rolls.

        for existing_muster in state.get("muster_rolls", {}).values():

            for existing_record in existing_muster.get("attendance", {}).values():

                if existing_record.get("member_id") != member_id:
                    continue

                if existing_record.get("attendance_status") != "PRESENT":
                    continue

                existing_date = convert_to_date(
                    existing_record.get("work_date")
                )

                # A worker cannot attend two musters on the same day.

                if existing_date == work_date:
                    raise ValueError(
                        "Worker is already present in another muster on this date."
                    )

                # Count unique days on which the worker was present.

                if week_start <= existing_date <= week_end:
                    present_dates.add(existing_date)

        # A worker can work a maximum of six days per week.

        if len(present_dates) >= MAX_WORK_DAYS_PER_WEEK:
            raise ValueError(
                "Worker has already reached the six-day weekly work limit."
            )

    # Save the attendance status.
    # This applies to both PRESENT and ABSENT attendance.

    attendance_record["attendance_status"] = attendance_status

    # Recalculate household entitlement only for PRESENT attendance.

    if attendance_status == "PRESENT":

        recalculate_household_funding(
            attendance_record["household_id"],
            state
        )

    # Return the updated attendance record for both statuses.

    return attendance_record




def record_measured_output(muster_id, allocation_id, measured_output, state):
    """
    Record the measured work output of a worker.

    Output can only be recorded when:
    1. The muster roll exists and is open.
    2. The allocation is registered in the muster.
    3. The worker is marked PRESENT.
    4. The measured output is a valid non-negative number.
    """

    from decimal import Decimal, InvalidOperation

    # Find the muster roll.

    muster_roll = state.get("muster_rolls", {}).get(muster_id)

    if muster_roll is None:
        raise ValueError("Muster roll does not exist.")

    # Measurements can only be recorded in an open muster.

    if muster_roll.get("status") != "OPEN":
        raise ValueError("Muster roll is not open.")

    # Find the attendance record.

    attendance = muster_roll.get("attendance", {})

    attendance_record = attendance.get(allocation_id)

    if attendance_record is None:
        raise ValueError("Allocation is not registered in this muster.")

    # Output can only be recorded for a PRESENT worker.

    if attendance_record.get("attendance_status") != "PRESENT":
        raise ValueError("Cannot record output for an absent worker.")

    # Convert the measured output into a Decimal.

    try:
        output = Decimal(str(measured_output))

    except (InvalidOperation, ValueError, TypeError):
        raise ValueError("Invalid measured output.")

    # Reject negative, infinite and NaN values.

    if not output.is_finite() or output < 0:
        raise ValueError("Measured output must be a non-negative finite number.")

    # Save the measured output.

    attendance_record["measured_output"] = output

    return attendance_record


def close_muster_roll(muster_id, state, closure_date=None):
    """
    Close a muster roll after all attendance
    records have been completed.

    The actual closure date is stored so that
    the payment deadline can be calculated later.
    """

    # Find the muster roll.

    muster_roll = state.get("muster_rolls", {}).get(muster_id)

    if muster_roll is None:
        raise ValueError("Muster roll does not exist.")

    # Prevent closing an already closed muster.

    if muster_roll.get("status") == "CLOSED":
        raise ValueError("Muster roll is already closed.")

    # Only an open muster can be closed.

    if muster_roll.get("status") != "OPEN":
        raise ValueError("Invalid muster roll status.")

    # Check that all attendance has been recorded.

    for attendance_record in muster_roll.get("attendance", {}).values():

        if attendance_record.get("attendance_status") == "NOT_RECORDED":
            raise ValueError("Attendance is still pending.")

    # Validate the closure date if one was supplied.

    if closure_date is not None:

        try:
            closure_date = convert_to_date(closure_date)

        except (ValueError, TypeError):
            raise ValueError("Invalid muster closure date.")

        if not isinstance(closure_date, date):
            raise ValueError("Invalid muster closure date.")

        # The muster cannot close before its scheduled end date.

        if closure_date < muster_roll["end_date"]:
            raise ValueError(
                "Muster cannot be closed before its scheduled end date."
            )

    # Store the actual closure date.

    muster_roll["closed_date"] = closure_date

    # Update the muster roll status.

    muster_roll["status"] = "CLOSED"

    return muster_roll

