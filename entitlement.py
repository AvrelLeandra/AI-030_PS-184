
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