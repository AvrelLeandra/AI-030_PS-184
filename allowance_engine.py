
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from entitlement import get_remaining_days
from work_demand import convert_to_date


# --------------------------------------------------
# CONSTANTS
# --------------------------------------------------

NOTIFIED_DAILY_WAGE = Decimal("370")

FIRST_ALLOWANCE_RATE = Decimal("0.25")
SECOND_ALLOWANCE_RATE = Decimal("0.50")

FIRST_ALLOWANCE_PERIOD_DAYS = 30

PAISE = Decimal("0.01")


# --------------------------------------------------
# CONVERT VALUE INTO DECIMAL
# --------------------------------------------------

def convert_to_decimal(value):
    """
    Convert a supplied value into Decimal.

    Decimal is used to avoid floating-point
    inaccuracies while calculating money.
    """

    try:
        converted_value = Decimal(str(value))

    except (InvalidOperation, ValueError, TypeError):
        raise ValueError("Invalid monetary value.")

    if not converted_value.is_finite():
        raise ValueError("Monetary value must be finite.")

    return converted_value


# --------------------------------------------------
# GET ALLOWANCE DAILY RATE
# --------------------------------------------------

def get_allowance_rate(allowance_day):
    """
    Determine the unemployment allowance rate.

    First 30 allowance days:
        25% of the notified daily wage.

    From the 31st allowance day:
        50% of the notified daily wage.
    """

    if allowance_day <= FIRST_ALLOWANCE_PERIOD_DAYS:

        return (
            NOTIFIED_DAILY_WAGE
            * FIRST_ALLOWANCE_RATE
        )

    return (
        NOTIFIED_DAILY_WAGE
        * SECOND_ALLOWANCE_RATE
    )


# --------------------------------------------------
# GET FIRST DATE ON WHICH ALLOWANCE CAN BE CLAIMED
# --------------------------------------------------

def get_allowance_start_date(work_demand):
    """
    Unemployment allowance begins on the day
    immediately after the 15-day work guarantee deadline.
    """

    work_deadline = convert_to_date(
        work_demand["work_deadline"]
    )

    return work_deadline + timedelta(days=1)


# --------------------------------------------------
# FIND FIRST DATE ON WHICH WORK WAS PROVIDED
# --------------------------------------------------

def get_first_work_provided_date(demand_id, member_id, state):
    """
    Find the earliest date on which work was allocated
    to a particular worker under a particular demand.

    Active allocations are considered.

    An allocation on or before the work guarantee deadline
    means that work was provided within the guarantee period.
    """

    allocation_dates = []

    allocations = state.get("allocations", {})

    for allocation in allocations.values():

        # Check whether the allocation belongs
        # to this demand and worker.

        if allocation.get("demand_id") != demand_id:
            continue

        if allocation.get("member_id") != member_id:
            continue

        # Ignore cancelled or inactive allocations.

        if allocation.get("status") not in ["OPEN", "ALLOCATED"]:
            continue

        allocation_date = convert_to_date(
            allocation["work_date"]
        )

        allocation_dates.append(allocation_date)

    if not allocation_dates:
        return None

    return min(allocation_dates)


# --------------------------------------------------
# GET EXISTING ALLOWANCE DAYS
# --------------------------------------------------

def get_existing_allowance_days(demand_id, member_id, state):
    """
    Find allowance records already created
    for this worker and demand.

    This prevents the same allowance date
    from being paid more than once.
    """

    existing_records = {}

    allowances = state.get("allowances", [])

    for allowance in allowances:

        if allowance.get("demand_id") != demand_id:
            continue

        if allowance.get("member_id") != member_id:
            continue

        allowance_date = convert_to_date(
            allowance["allowance_date"]
        )

        existing_records[allowance_date] = allowance

    return existing_records


# --------------------------------------------------
# CALCULATE ALLOWANCE FOR ONE WORKER
# --------------------------------------------------

def calculate_worker_allowance(
    work_demand,
    member_id,
    calculation_date,
    demand_end_date,
    state
):
    """
    Calculate unemployment allowance for one worker.

    Allowance is calculated separately for each worker
    under each individual work demand.

    The calculation:

    1. Starts after the 15-day work guarantee.
    2. Stops when work is provided.
    3. Stops when the demand ends.
    4. Stops when household employment entitlement
       is exhausted.
    5. Uses 25% for the first 30 allowance days.
    6. Uses 50% from the 31st allowance day.
    7. Prevents duplicate allowance records.
    """

    demand_id = work_demand["demand_id"]
    household_id = work_demand["household_id"]

    # --------------------------------------------------
    # FIND THE ALLOWANCE DATE RANGE
    # --------------------------------------------------

    allowance_start_date = get_allowance_start_date(
        work_demand
    )

    # The calculation cannot extend beyond
    # the requested calculation date.

    final_date = calculation_date

    # If a demand end date was supplied,
    # use the earlier of the two dates.

    if demand_end_date is not None:

        final_date = min(
            final_date,
            demand_end_date
        )

    # --------------------------------------------------
    # CHECK WHEN WORK WAS FIRST PROVIDED
    # --------------------------------------------------

    first_work_date = get_first_work_provided_date(
        demand_id,
        member_id,
        state
    )

    work_deadline = convert_to_date(
        work_demand["work_deadline"]
    )

    # If work was provided within the 15-day guarantee,
    # this worker is not eligible for allowance.

    if (
        first_work_date is not None
        and first_work_date <= work_deadline
    ):

        return {
            "demand_id": demand_id,
            "household_id": household_id,
            "member_id": member_id,
            "allowance_days": 0,
            "total_allowance": Decimal("0.00"),
            "daily_records": []
        }

    # If work was provided after the deadline,
    # allowance stops before that allocation date.

    if first_work_date is not None:

        final_date = min(
            final_date,
            first_work_date - timedelta(days=1)
        )

    # There are no eligible dates if the final date
    # is earlier than the allowance start date.

    if final_date < allowance_start_date:

        return {
            "demand_id": demand_id,
            "household_id": household_id,
            "member_id": member_id,
            "allowance_days": 0,
            "total_allowance": Decimal("0.00"),
            "daily_records": []
        }

    # --------------------------------------------------
    # FIND PREVIOUSLY RECORDED ALLOWANCE DAYS
    # --------------------------------------------------

    existing_records = get_existing_allowance_days(
        demand_id,
        member_id,
        state
    )

    # Count allowance days already recorded.
    # This ensures the 30-day threshold is preserved
    # when calculations are performed more than once.

    allowance_day_number = len(existing_records)

    # Store records created during this calculation.

    new_records = []

    total_allowance = Decimal("0.00")

    # --------------------------------------------------
    # CALCULATE ALLOWANCE DAY BY DAY
    # --------------------------------------------------

    current_date = allowance_start_date

    while current_date <= final_date:

        # Check whether this date has already been recorded.

        if current_date in existing_records:

            current_date += timedelta(days=1)

            continue

        # Check whether household employment entitlement
        # is still available on this date.

        household = state["households"][household_id]

        remaining_entitlement = get_remaining_days(
            household,
            current_date,
            state
        )

        # Stop allowance if employment entitlement
        # has been exhausted.

        if remaining_entitlement <= 0:
            break

        # This is a new eligible allowance day.

        allowance_day_number += 1

        # Determine the applicable allowance rate.

        daily_rate = get_allowance_rate(
            allowance_day_number
        )

        # Calculate the allowance amount.

        allowance_amount = daily_rate.quantize(
            PAISE,
            rounding=ROUND_HALF_UP
        )

        # Create one allowance record for this date.

        allowance_record = {
            "demand_id": demand_id,
            "household_id": household_id,
            "member_id": member_id,
            "allowance_date": current_date,
            "allowance_day_number": allowance_day_number,
            "daily_rate": daily_rate,
            "allowance_amount": allowance_amount
        }

        new_records.append(allowance_record)

        total_allowance += allowance_amount

        # Move to the next calendar day.

        current_date += timedelta(days=1)

    # --------------------------------------------------
    # SAVE NEW ALLOWANCE RECORDS
    # --------------------------------------------------

    if "allowances" not in state:
        state["allowances"] = []

    state["allowances"].extend(new_records)

    # --------------------------------------------------
    # CALCULATE TOTAL RECORDED ALLOWANCE
    # --------------------------------------------------

    total_recorded_days = (
        len(existing_records) + len(new_records)
    )

    total_recorded_amount = sum(
        (
            convert_to_decimal(record["allowance_amount"])
            for record in existing_records.values()
        ),
        Decimal("0.00")
    )

    total_recorded_amount += total_allowance

    # Return the worker's allowance summary.

    return {
        "demand_id": demand_id,
        "household_id": household_id,
        "member_id": member_id,
        "allowance_days": total_recorded_days,
        "total_allowance": total_recorded_amount,
        "daily_records": new_records
    }


# --------------------------------------------------
# CALCULATE UNEMPLOYMENT ALLOWANCE
# --------------------------------------------------


def calculate_unemployment_allowance(command, state):
    """
    Calculate unemployment allowance for every worker
    listed in a particular work demand.

    Required command fields:
        demand_id
        calculation_date

    Optional command field:
        demand_end_date

    OPEN demands:
        Allowance can be calculated up to calculation_date.

    CLOSED demands:
        A demand_end_date must be supplied.
        Allowance cannot be calculated beyond that date.
    """

    demand_id = command.get("demand_id")

    if not demand_id:
        raise ValueError("Demand ID is required.")

    # Check whether the demand exists.

    work_demand = state.get(
        "work_demands", {}
    ).get(demand_id)

    if work_demand is None:
        raise ValueError("Work demand does not exist.")

    # Check the demand status.

    demand_status = work_demand.get("status")

    if demand_status not in ["OPEN", "CLOSED"]:
        raise ValueError("Invalid work demand status.")

    # Get the calculation date.

    calculation_date = command.get("calculation_date")

    if not calculation_date:
        raise ValueError("Calculation date is required.")

    try:
        calculation_date = convert_to_date(calculation_date)

    except (ValueError, TypeError):
        raise ValueError("Invalid calculation date.")

    if not isinstance(calculation_date, date):
        raise ValueError("Invalid calculation date.")

    # Get the optional demand end date.

    demand_end_date = command.get("demand_end_date")

    if demand_end_date is not None:

        try:
            demand_end_date = convert_to_date(demand_end_date)

        except (ValueError, TypeError):
            raise ValueError("Invalid demand end date.")

        if not isinstance(demand_end_date, date):
            raise ValueError("Invalid demand end date.")

    # A closed demand must have an explicit end date.

    if demand_status == "CLOSED" and demand_end_date is None:
        raise ValueError(
            "A closed demand must have a demand end date."
        )

    # Check that the household exists.

    household_id = work_demand["household_id"]

    if household_id not in state.get("households", {}):
        raise ValueError("Household does not exist.")

    # Calculate allowance separately for every member.

    worker_results = []

    for member_id in work_demand["member_ids"]:

        worker_result = calculate_worker_allowance(
            work_demand,
            member_id,
            calculation_date,
            demand_end_date,
            state
        )

        worker_results.append(worker_result)

    # Calculate the total allowance for the demand.

    total_demand_allowance = sum(
        (
            result["total_allowance"]
            for result in worker_results
        ),
        Decimal("0.00")
    )

    return {
        "demand_id": demand_id,
        "calculation_date": calculation_date,
        "worker_results": worker_results,
        "total_allowance": total_demand_allowance
    }

