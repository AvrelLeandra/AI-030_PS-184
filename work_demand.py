
from datetime import date, timedelta

from job_card import is_job_card_active


# --------------------------------------------------
# CONSTANTS
# --------------------------------------------------

WORK_GUARANTEE_DAYS = 15


# --------------------------------------------------
# CONVERT STRING TO DATE
# --------------------------------------------------

def convert_to_date(input_date):

    if isinstance(input_date, str):
        return date.fromisoformat(input_date)

    return input_date


# --------------------------------------------------
# GET EFFECTIVE START DATE
# --------------------------------------------------

def get_effective_start_date(demand_date, requested_start_date):

    demand_date = convert_to_date(demand_date)
    requested_start_date = convert_to_date(requested_start_date)

    # The effective date is whichever date is later
    if demand_date > requested_start_date:
        return demand_date

    return requested_start_date


# --------------------------------------------------
# GET WORK GUARANTEE DEADLINE
# --------------------------------------------------

def get_work_deadline(demand_date, requested_start_date):

    effective_start_date = get_effective_start_date(
        demand_date,
        requested_start_date
    )

    deadline = effective_start_date + timedelta(
        days=WORK_GUARANTEE_DAYS
    )

    return deadline


# --------------------------------------------------
# CREATE WORK DEMAND
# --------------------------------------------------

def create_work_demand(command, state):

    demand_id = command.get("demand_id")
    household_id = command.get("household_id")

    # Check whether demand ID was provided
    if not demand_id:
        raise ValueError("Demand ID is required.")

    # Check whether demand already exists
    if demand_id in state["work_demands"]:
        raise ValueError("Work demand already exists.")

    # Check whether household ID was provided
    if not household_id:
        raise ValueError("Household ID is required.")

    # Check whether household exists
    if household_id not in state["households"]:
        raise ValueError("Household does not exist.")

    household = state["households"][household_id]

    # Check whether the household has an ACTIVE job card
    active_job_card_found = False

    for job_card in state["job_cards"].values():

        if job_card["household_id"] == household_id:

            if is_job_card_active(job_card):
                active_job_card_found = True
                break

    if not active_job_card_found:
        raise ValueError(
            "Work demand rejected. Household does not have an ACTIVE job card."
        )

    # Get requested member IDs
    member_ids = command.get("member_ids")

    if not isinstance(member_ids, list) or not member_ids:
        raise ValueError("At least one member must request work.")

    # Prevent the same member from being listed twice
    if len(member_ids) != len(set(member_ids)):
        raise ValueError("Duplicate member IDs are not allowed.")

    # Get demand date
    demand_date = command.get("demand_date")

    if not demand_date:
        raise ValueError("Demand date is required.")

    # Get preferred start date
    requested_start_date = command.get("requested_start_date")

    if not requested_start_date:
        raise ValueError("Requested start date is required.")

    try:
        demand_date = convert_to_date(demand_date)
        requested_start_date = convert_to_date(requested_start_date)

    except (ValueError, TypeError):
        raise ValueError("Invalid demand date or requested start date.")

    if not isinstance(demand_date, date):
        raise ValueError("Invalid demand date.")

    if not isinstance(requested_start_date, date):
        raise ValueError("Invalid requested start date.")

    if demand_date > date.today():
        raise ValueError("Demand date cannot be in the future.")

    if requested_start_date < demand_date:
        raise ValueError(
            "Requested start date cannot be before the demand date."
        )

    # Get number of days requested
    days_requested = command.get("days_requested")

    if (
        isinstance(days_requested, bool)
        or not isinstance(days_requested, int)
        or days_requested <= 0
    ):
        raise ValueError("Requested days must be a positive whole number.")

    # Validate every requested member
    for member_id in member_ids:

        if member_id not in household["members"]:
            raise ValueError(
                f"Member {member_id} does not belong to this household."
            )

        member = household["members"][member_id]

        if member.get("active") is False:
            raise ValueError(
                f"Member {member_id} is not active."
            )

        # Check that member is at least 18 on the demand date
        date_of_birth = convert_to_date(member["date_of_birth"])

        age = demand_date.year - date_of_birth.year

        if (demand_date.month, demand_date.day) < (
            date_of_birth.month,
            date_of_birth.day
        ):
            age -= 1

        if age < 18:
            raise ValueError(
                f"Member {member_id} is not an adult on the demand date."
            )

    # Calculate effective start date and deadline
    effective_start_date = get_effective_start_date(
        demand_date,
        requested_start_date
    )

    work_deadline = get_work_deadline(
        demand_date,
        requested_start_date
    )

    # Create work demand record
    work_demand = {
        "demand_id": demand_id,
        "household_id": household_id,
        "member_ids": member_ids.copy(),
        "demand_date": demand_date,
        "requested_start_date": requested_start_date,
        "days_requested": days_requested,
        "effective_start_date": effective_start_date,
        "work_deadline": work_deadline,
        "status": "OPEN"
    }

    # Store demand in the main state dictionary
    state["work_demands"][demand_id] = work_demand

    return work_demand


# --------------------------------------------------
# GET WORK DEMAND BY ID
# --------------------------------------------------

def get_demand_by_id(demand_id, state):

    return state["work_demands"].get(demand_id)
