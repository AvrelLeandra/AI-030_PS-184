
from datetime import date

# --------------------------------------------------
# CONSTANTS
# --------------------------------------------------

NORMAL_ENTITLEMENT = 100
EXTENDED_ENTITLEMENT = 150

# --------------------------------------------------
# CONVERT DATE INTO DATE OBJECT
# --------------------------------------------------

def convert_to_date(input_date):
    """
    Convert a date string into a Python date object.

    If the date is already a date object,
    return it without changing anything.
    """

    if isinstance(input_date, str):
        return date.fromisoformat(input_date)

    return input_date

# --------------------------------------------------
# GET FINANCIAL YEAR
# --------------------------------------------------

def get_financial_year(work_date):
    """
    Determine the financial year for a given date.

    MGNREGA financial year:
    1 April to 31 March.

    Example:
    15 May 2026  -> 2026-2027
    15 February 2027 -> 2026-2027
    """

    work_date = convert_to_date(work_date)

    if work_date.month >= 4:
        financial_year = (
            f"{work_date.year}-{work_date.year + 1}"
        )
    else:
        financial_year = (
            f"{work_date.year - 1}-{work_date.year}"
        )

    return financial_year

# --------------------------------------------------
# GET HOUSEHOLD ENTITLEMENT LIMIT
# --------------------------------------------------

def get_limit(household, work_date, state):
    """
    Determine the household's annual employment entitlement.

    Normal households receive 100 days.

    Qualifying forest-rights ST households receive 150 days.

    Households in drought-notified blocks receive 150 days
    from the effective notification date onward.

    Days already used before a drought notification
    still count towards the extended 150-day limit.
    """

    work_date = convert_to_date(work_date)

    # Rule 1:
    # Check whether the household qualifies for
    # the forest-rights ST extended entitlement.

    if (
        household.get("category") == "ST"
        and household.get("forest_rights_st") is True
    ):
        return EXTENDED_ENTITLEMENT

    # Rule 2:
    # Find the block in which the household is registered.

    block_id = household.get("block_id")

    # Rule 3:
    # Check whether the household's block has
    # a drought notification.

    drought_notifications = state.get(
        "drought_notifications", {}
    )

    notification_date = drought_notifications.get(block_id)

    # Rule 4:
    # Apply the extended limit only from the
    # effective notification date.

    if notification_date is not None:

        notification_date = convert_to_date(
            notification_date
        )

        if work_date >= notification_date:
            return EXTENDED_ENTITLEMENT

    # Rule 5:
    # If neither extended-entitlement condition applies,
    # return the normal entitlement.

    return NORMAL_ENTITLEMENT


# --------------------------------------------------
# GET HOUSEHOLD EMPLOYMENT DAYS ALREADY USED
# --------------------------------------------------


def get_used_days(household_id, work_date, state):
    """
    Count the number of scheme-funded workdays
    used by a household in a financial year.

    Only PRESENT attendance marked SCHEME_FUNDED
    consumes the household's entitlement.
    """

    work_date = convert_to_date(work_date)
    financial_year = get_financial_year(work_date)

    used_days = 0

    muster_rolls = state.get("muster_rolls", {})

    for muster in muster_rolls.values():

        attendance_records = muster.get("attendance", {})

        for attendance in attendance_records.values():

            if attendance.get("household_id") != household_id:
                continue

            if attendance.get("attendance_status") != "PRESENT":
                continue

            if attendance.get("funding_status") != "SCHEME_FUNDED":
                continue

            attendance_date = convert_to_date(
                attendance["work_date"]
            )

            attendance_financial_year = get_financial_year(
                attendance_date
            )

            if attendance_financial_year == financial_year:
                used_days += 1

    return used_days



# --------------------------------------------------
# GET HOUSEHOLD REMAINING ENTITLEMENT
# --------------------------------------------------

def get_remaining_days(household, work_date, state):
    """
    Calculate how many employment days remain for
    a household in the given financial year.

    Remaining days cannot be negative.
    """

    # Get the household's applicable annual limit.
    entitlement_limit = get_limit(
        household,
        work_date,
        state
    )

    # Calculate how many days have already been used.
    used_days = get_used_days(
        household["household_id"],
        work_date,
        state
    )

    # Calculate the remaining entitlement.
    remaining_days = entitlement_limit - used_days

    # Do not return a negative number.
    if remaining_days < 0:
        remaining_days = 0

    return remaining_days


def recalculate_household_funding(household_id, state):
    """
    Recalculate funding status for all PRESENT attendance
    records belonging to a household.

    Attendance is processed chronologically so that
    entitlement is assigned according to the actual
    dates on which workers attended.

    Each financial year is calculated separately.
    """

    households = state.get("households", {})

    # Check whether the household exists.

    household = households.get(household_id)

    if household is None:
        raise ValueError("Household does not exist.")

    attendance_entries = []

    muster_rolls = state.get("muster_rolls", {})

    # Collect all PRESENT attendance for this household.

    for muster_id, muster in muster_rolls.items():

        attendance_records = muster.get("attendance", {})

        for allocation_id, attendance in attendance_records.items():

            if attendance.get("household_id") != household_id:
                continue

            if attendance.get("attendance_status") != "PRESENT":
                continue

            work_date = convert_to_date(
                attendance["work_date"]
            )

            attendance_entries.append(
                (
                    work_date,
                    muster_id,
                    allocation_id,
                    attendance
                )
            )

    # Sort attendance from oldest date to newest date.
    # Muster ID and allocation ID break ties consistently.

    attendance_entries.sort(
        key=lambda entry: (
            entry[0],
            entry[1],
            entry[2]
        )
    )

    # Track scheme-funded days separately for each
    # financial year.

    used_days_by_year = {}

    # Assign funding status to each attendance record.

    for work_date, muster_id, allocation_id, attendance in attendance_entries:

        financial_year = get_financial_year(work_date)

        if financial_year not in used_days_by_year:
            used_days_by_year[financial_year] = 0

        # Find the entitlement limit applicable
        # on this particular attendance date.

        entitlement_limit = get_limit(
            household,
            work_date,
            state
        )

        # Check whether entitlement is still available.

        if used_days_by_year[financial_year] < entitlement_limit:

            attendance["funding_status"] = "SCHEME_FUNDED"

            used_days_by_year[financial_year] += 1

        else:

            attendance["funding_status"] = "STATE_FUNDED"

    return used_days_by_year
