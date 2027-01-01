
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from wage_engine import calculate_muster_wages


# --------------------------------------------------
# CONSTANTS
# --------------------------------------------------

# Payment must be completed within 15 days
# after the muster roll is closed.

PAYMENT_DEADLINE_DAYS = 15

# Compensation for delayed payment:
# 0.05% of unpaid wages for every late day.

DELAYED_PAYMENT_RATE = Decimal("0.0005")

# Monetary values are rounded to two decimal places.

PAISE = Decimal("0.01")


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

        try:
            return date.fromisoformat(input_date)

        except ValueError:
            raise ValueError("Invalid date format.")

    if not isinstance(input_date, date):
        raise ValueError("Invalid date value.")

    return input_date


# --------------------------------------------------
# GET PAYMENT DEADLINE
# --------------------------------------------------

def get_payment_deadline(closed_date):
    """
    Calculate the last date on which wages can
    be paid without delayed-payment compensation.

    Payment must be completed within 15 days
    after the muster roll is closed.
    """

    # Convert the closure date into a date object.

    closed_date = convert_to_date(closed_date)

    # Add the permitted 15-day payment period.

    payment_deadline = (
        closed_date + timedelta(days=PAYMENT_DEADLINE_DAYS)
    )

    return payment_deadline


# --------------------------------------------------
# CONVERT VALUE INTO DECIMAL
# --------------------------------------------------

def convert_to_decimal(value):
    """
    Convert a value into Decimal for accurate
    financial calculations.

    Reject invalid, infinite and NaN values.
    """

    try:
        decimal_value = Decimal(str(value))

    except (InvalidOperation, ValueError, TypeError):
        raise ValueError("Invalid monetary value.")

    if not decimal_value.is_finite():
        raise ValueError("Monetary value must be finite.")

    return decimal_value


# --------------------------------------------------
# CALCULATE DELAYED-PAYMENT COMPENSATION
# --------------------------------------------------

def calculate_delayed_compensation(wages_due, payment_date, payment_deadline):
    """
    Calculate compensation for delayed wage payment.

    Compensation is 0.05% of unpaid wages
    for every day after the payment deadline.

    Payment on the deadline itself is not delayed.
    """

    # Convert the wage amount into Decimal.

    wages_due = convert_to_decimal(wages_due)

    # Wages cannot be negative.

    if wages_due < 0:
        raise ValueError("Wages due cannot be negative.")

    # Convert both dates into date objects.

    payment_date = convert_to_date(payment_date)
    payment_deadline = convert_to_date(payment_deadline)

    # Calculate the number of days payment is late.

    late_days = (
        payment_date - payment_deadline
    ).days

    # Payment made on time has no compensation.

    if late_days <= 0:

        late_days = 0
        compensation = Decimal("0.00")

    else:

        # Calculate compensation for every late day.

        compensation = (
            wages_due
            * DELAYED_PAYMENT_RATE
            * late_days
        )

        # Round compensation to the nearest paise.

        compensation = compensation.quantize(
            PAISE,
            rounding=ROUND_HALF_UP
        )

    return {
        "late_days": late_days,
        "compensation": compensation
    }


# --------------------------------------------------
# RECORD COMPLETE WAGE PAYMENT
# --------------------------------------------------

def record_payment(command, state):
    """
    Record a complete wage payment for a closed muster roll.

    The function:
    1. Validates the payment details.
    2. Checks that the muster roll is closed.
    3. Checks that the muster has not already been paid.
    4. Calculates the total wages using wage_engine.py.
    5. Calculates the payment deadline.
    6. Calculates delayed-payment compensation if applicable.
    7. Stores the complete payment record.
    """

    # --------------------------------------------------
    # STEP 1: GET PAYMENT DETAILS
    # --------------------------------------------------

    payment_id = command.get("payment_id")

    if not isinstance(payment_id, str) or not payment_id.strip():
        raise ValueError("Payment ID is required.")

    muster_id = command.get("muster_id")

    if not isinstance(muster_id, str) or not muster_id.strip():
        raise ValueError("Muster ID is required.")

    payment_date = command.get("payment_date")

    if payment_date is None:
        raise ValueError("Payment date is required.")

    try:
        payment_date = convert_to_date(payment_date)

    except (ValueError, TypeError):
        raise ValueError("Invalid payment date.")

    # --------------------------------------------------
    # STEP 2: CHECK PAYMENT ID
    # --------------------------------------------------

    payments = state.get("payments", {})

    if payment_id in payments:
        raise ValueError("Payment ID already exists.")

    # --------------------------------------------------
    # STEP 3: FIND THE MUSTER ROLL
    # --------------------------------------------------

    muster_roll = state.get(
        "muster_rolls", {}
    ).get(muster_id)

    if muster_roll is None:
        raise ValueError("Muster roll does not exist.")

    # Only closed muster rolls can be paid.

    if muster_roll.get("status") != "CLOSED":
        raise ValueError("Muster roll must be closed before payment.")

    # --------------------------------------------------
    # STEP 4: CHECK THE CLOSURE DATE
    # --------------------------------------------------

    closed_date = muster_roll.get("closed_date")

    if closed_date is None:
        raise ValueError("Muster closure date is missing.")

    try:
        closed_date = convert_to_date(closed_date)

    except (ValueError, TypeError):
        raise ValueError("Invalid muster closure date.")

    # Payment cannot happen before the muster is closed.

    if payment_date < closed_date:
        raise ValueError("Payment date cannot be before muster closure.")

    # --------------------------------------------------
    # STEP 5: PREVENT DUPLICATE MUSTER PAYMENTS
    # --------------------------------------------------

    for existing_payment in payments.values():

        if existing_payment.get("muster_id") == muster_id:
            raise ValueError(
                "This muster roll has already been paid."
            )

    # --------------------------------------------------
    # STEP 6: CALCULATE MUSTER WAGES
    # --------------------------------------------------

    wage_result = calculate_muster_wages(
        muster_id,
        state
    )

    wages_due = convert_to_decimal(
        wage_result["total_scheme_wage"]
    )

    # --------------------------------------------------
    # STEP 7: CALCULATE PAYMENT DEADLINE
    # --------------------------------------------------

    payment_deadline = get_payment_deadline(
        closed_date
    )

    # --------------------------------------------------
    # STEP 8: CALCULATE DELAYED COMPENSATION
    # --------------------------------------------------

    delay_result = calculate_delayed_compensation(
        wages_due,
        payment_date,
        payment_deadline
    )

    compensation = delay_result["compensation"]

    late_days = delay_result["late_days"]

    # --------------------------------------------------
    # STEP 9: CALCULATE COMPLETE PAYMENT AMOUNT
    # --------------------------------------------------

    total_paid = wages_due + compensation

    total_paid = total_paid.quantize(
        PAISE,
        rounding=ROUND_HALF_UP
    )

    # --------------------------------------------------
    # STEP 10: CREATE PAYMENT RECORD
    # --------------------------------------------------

    payment_record = {
        "payment_id": payment_id,
        "muster_id": muster_id,
        "payment_date": payment_date,
        "closed_date": closed_date,
        "payment_deadline": payment_deadline,
        "wages_due": wages_due,
        "late_days": late_days,
        "compensation": compensation,
        "total_paid": total_paid,
        "worker_wages": wage_result["worker_wages"],
        "status": "PAID"
    }

    # --------------------------------------------------
    # STEP 11: STORE PAYMENT RECORD
    # --------------------------------------------------

    if "payments" not in state:
        state["payments"] = {}

    state["payments"][payment_id] = payment_record

    return payment_record
