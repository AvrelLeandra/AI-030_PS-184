
from datetime import date, timedelta


# --------------------------------------------------
# CONSTANTS
# --------------------------------------------------

JOB_CARD_APPLICATION_LIMIT = 15

# --------------------------------------------------
# REGISTER HOUSEHOLD
# --------------------------------------------------

def register_household(command, state):

    household_id = command.get("household_id")

    # Check whether household ID was provided
    if not household_id:
        raise ValueError("Household ID is required.")

    # Check whether household already exists
    if household_id in state["households"]:
        raise ValueError("Household already exists.")

    # Create household record
    household = {
        "household_id": household_id,
        "village_id": command.get("village_id"),
        "block_id": command.get("block_id"),
        "gram_panchayat_id": command.get("gram_panchayat_id"),

        "category": command.get("category", "OTHER"),
        "women_headed": command.get("women_headed", False),
        "has_disability": command.get("has_disability", False),
        "forest_rights_st": command.get("forest_rights_st", False),

        "members": {}
    }

    # Store household in the main state dictionary
    state["households"][household_id] = household

    return household

# --------------------------------------------------
# ADD MEMBER TO HOUSEHOLD
# --------------------------------------------------

def add_member(command, state):

    household_id = command.get("household_id")
    member_id = command.get("member_id")

    # Check whether household exists
    if household_id not in state["households"]:
        raise ValueError("Household does not exist.")

    # Check whether member ID was provided
    if not member_id:
        raise ValueError("Member ID is required.")

    household = state["households"][household_id]

    # Check for duplicate member ID
    if member_id in household["members"]:
        raise ValueError("Member already exists in this household.")

    name = command.get("name")
    date_of_birth = command.get("date_of_birth")
    gender = command.get("gender")

    # Validate required details
    if not name:
        raise ValueError("Member name is required.")

    if not date_of_birth:
        raise ValueError("Date of birth is required.")

    if gender not in ["M", "F", "OTHER"]:
        raise ValueError("Invalid gender.")

    # Convert date of birth into a date object
    try:
        date_of_birth = date.fromisoformat(date_of_birth)
    except (ValueError, TypeError):
        raise ValueError("Invalid date of birth.")

    # Prevent future dates of birth
    if date_of_birth > date.today():
        raise ValueError("Date of birth cannot be in the future.")

    # Create member record
    member = {
        "member_id": member_id,
        "household_id": household_id,
        "name": name,
        "date_of_birth": date_of_birth,
        "gender": gender,
        "is_household_head": command.get("is_household_head", False),
        "active": True
    }

    # Store member inside the household
    household["members"][member_id] = member

    return member

# --------------------------------------------------
# CHECK MEMBER AGE
# --------------------------------------------------

def get_member_age(member, check_date):

    if isinstance(check_date, str):
        check_date = date.fromisoformat(check_date)

    date_of_birth = member["date_of_birth"]

    if isinstance(date_of_birth, str):
        date_of_birth = date.fromisoformat(date_of_birth)

    age = check_date.year - date_of_birth.year

    # Adjust age if birthday has not occurred yet
    if (check_date.month, check_date.day) < (
        date_of_birth.month,
        date_of_birth.day
    ):
        age -= 1

    return age


def is_adult_member(member, check_date):

    age = get_member_age(member, check_date)

    return age >= 18


# --------------------------------------------------
# CONVERT STRING INTO DATE
# --------------------------------------------------

def convert_to_date(input_date):
    """
    Convert a date string into a Python date object.

    If the input is already a date object,
    return it without changing it.
    """

    if isinstance(input_date, str):
        return date.fromisoformat(input_date)

    return input_date


# --------------------------------------------------
# APPLY FOR JOB CARD
# --------------------------------------------------

def apply_for_job_card(command, state):
    """
    Register a new job-card application.

    A newly registered job card starts in APPLIED status.
    """

    job_card_id = command["job_card_id"]
    household_id = command["household_id"]

    application_date = convert_to_date(
        command["application_date"]
    )

    # Check whether the household exists.

    if household_id not in state["households"]:
        raise ValueError("Household does not exist")

    # Check whether this job-card ID already exists.

    if job_card_id in state["job_cards"]:
        raise ValueError("Job card already exists")

    # Create the job-card record.

    job_card = {
        "job_card_id": job_card_id,
        "household_id": household_id,
        "application_date": application_date,
        "issue_date": None,
        "activation_date": None,
        "suspension_date": None,
        "deletion_date": None,
        "status": "APPLIED"
    }

    state["job_cards"][job_card_id] = job_card

    return job_card


# --------------------------------------------------
# ISSUE JOB CARD
# --------------------------------------------------

def issue_job_card(command, state):
    """
    Issue a job card after an application.

    The job card must be issued within 15 days
    of the application date.
    """

    job_card_id = command["job_card_id"]

    issue_date = convert_to_date(
        command["issue_date"]
    )

    # Find the job card.

    job_card = state["job_cards"].get(job_card_id)

    if job_card is None:
        raise ValueError("Job card does not exist")

    # A job card can only be issued when APPLIED.

    if job_card["status"] != "APPLIED":
        raise ValueError("Job card is not in APPLIED status")

    application_date = job_card["application_date"]

    # Issuance cannot happen before application.

    if issue_date < application_date:
        raise ValueError("Issue date cannot be before application date")

    # Calculate the number of days taken to issue the card.

    days_taken = (issue_date - application_date).days

    # Check the 15-day issuance deadline.

    if days_taken > JOB_CARD_APPLICATION_LIMIT:
        raise ValueError("Job card issuance deadline exceeded")

    # Update the job-card record.

    job_card["issue_date"] = issue_date
    job_card["status"] = "ISSUED"

    return job_card


# --------------------------------------------------
# ACTIVATE JOB CARD
# --------------------------------------------------

def activate_job_card(command, state):
    """
    Activate an issued job card.

    Activation is a separate operation from issuance.
    """

    job_card_id = command["job_card_id"]

    activation_date = convert_to_date(
        command["activation_date"]
    )

    job_card = state["job_cards"].get(job_card_id)

    if job_card is None:
        raise ValueError("Job card does not exist")

    # Only an ISSUED card can become ACTIVE.

    if job_card["status"] != "ISSUED":
        raise ValueError("Only an ISSUED job card can be activated")

    # Activation cannot happen before issuance.

    if activation_date < job_card["issue_date"]:
        raise ValueError("Activation cannot be before issue date")

    job_card["activation_date"] = activation_date
    job_card["status"] = "ACTIVE"

    return job_card


# --------------------------------------------------
# SUSPEND JOB CARD
# --------------------------------------------------

def suspend_job_card(command, state):
    """
    Suspend an active job card.

    All open allocations belonging to the household
    are cancelled when the job card is suspended.
    """

    job_card_id = command["job_card_id"]

    suspension_date = convert_to_date(
        command["suspension_date"]
    )

    job_card = state["job_cards"].get(job_card_id)

    if job_card is None:
        raise ValueError("Job card does not exist")

    # Only an ACTIVE card can be suspended.

    if job_card["status"] != "ACTIVE":
        raise ValueError("Only an ACTIVE job card can be suspended")

    # Suspension cannot happen before activation.

    if suspension_date < job_card["activation_date"]:
        raise ValueError("Suspension cannot be before activation date")

    household_id = job_card["household_id"]

    # Find allocations belonging to this household.

    allocations = state.get("allocations", {})

    for allocation in allocations.values():

        if allocation.get("household_id") == household_id:

            # Cancel allocations that are still open.

            if allocation.get("status") in ("OPEN", "ALLOCATED"):
                allocation["status"] = "CANCELLED"

    # Update the job-card status.

    job_card["suspension_date"] = suspension_date
    job_card["status"] = "SUSPENDED"

    return job_card


# --------------------------------------------------
# DELETE JOB CARD
# --------------------------------------------------

def delete_job_card(command, state):
    """
    Delete a suspended job card.

    The record is retained so that its history
    remains available for reference.
    """

    job_card_id = command["job_card_id"]

    deletion_date = convert_to_date(
        command["deletion_date"]
    )

    job_card = state["job_cards"].get(job_card_id)

    if job_card is None:
        raise ValueError("Job card does not exist")

    # Only a SUSPENDED card can be deleted.

    if job_card["status"] != "SUSPENDED":
        raise ValueError("Only a SUSPENDED job card can be deleted")

    # Deletion cannot happen before suspension.

    if deletion_date < job_card["suspension_date"]:
        raise ValueError("Deletion cannot be before suspension date")

    job_card["deletion_date"] = deletion_date
    job_card["status"] = "DELETED"

    return job_card


# --------------------------------------------------
# CHECK WHETHER JOB CARD IS ACTIVE
# --------------------------------------------------

def is_job_card_active(job_card, state=None):
    """
    Check whether a job card is currently ACTIVE.

    This function returns True for an active card
    and False for all other statuses.
    """

    if job_card is None:
        return False

    return job_card.get("status") == "ACTIVE"
