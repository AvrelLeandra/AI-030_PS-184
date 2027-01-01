
from datetime import date
from decimal import Decimal, InvalidOperation


# --------------------------------------------------
# CONSTANTS
# --------------------------------------------------

MAX_MATERIAL_RATIO = Decimal("0.40")
NEAR_DISTANCE_LIMIT = Decimal("5")


# --------------------------------------------------
# CONVERT STRING TO DATE
# --------------------------------------------------

def convert_to_date(input_date):

    if isinstance(input_date, str):
        return date.fromisoformat(input_date)

    return input_date


# --------------------------------------------------
# GET FINANCIAL YEAR
# --------------------------------------------------

def get_financial_year(work_date):

    work_date = convert_to_date(work_date)

    if work_date.month >= 4:
        return f"{work_date.year}-{work_date.year + 1}"

    return f"{work_date.year - 1}-{work_date.year}"


# --------------------------------------------------
# NORMALIZE WORK DISTANCE
# --------------------------------------------------

def normalize_distance(distance_km):

    try:
        distance_km = Decimal(str(distance_km))

    except (InvalidOperation, ValueError, TypeError):
        raise ValueError("Invalid work distance.")

    if not distance_km.is_finite() or distance_km < 0:
        raise ValueError("Work distance cannot be negative or invalid.")

    if distance_km <= NEAR_DISTANCE_LIMIT:
        return "NEAR"

    return "FAR"


# --------------------------------------------------
# CALCULATE MATERIAL COST RATIO
# --------------------------------------------------

def calculate_material_ratio(total_labour_cost, total_material_cost):

    total_labour_cost = Decimal(str(total_labour_cost))
    total_material_cost = Decimal(str(total_material_cost))

    total_cost = total_labour_cost + total_material_cost

    if total_cost == 0:
        return Decimal("0")

    material_ratio = total_material_cost / total_cost

    return material_ratio


# --------------------------------------------------
# REGISTER APPROVED WORK
# --------------------------------------------------

def register_work(command, state):

    work_id = command.get("work_id")

    # Check whether work ID was provided
    if not work_id:
        raise ValueError("Work ID is required.")

    # Check whether work already exists
    if work_id in state["works"]:
        raise ValueError("Work ID already exists.")

    # Get Gram Panchayat ID
    gram_panchayat_id = command.get("gram_panchayat_id")

    if not gram_panchayat_id:
        raise ValueError("Gram Panchayat ID is required.")

    # Get site name
    site = command.get("site")

    if not isinstance(site, str) or not site.strip():
        raise ValueError("A valid work site is required.")

    # Get approval date
    approval_date = command.get("approval_date")

    if not approval_date:
        raise ValueError("Approval date is required.")

    try:
        approval_date = convert_to_date(approval_date)

    except (ValueError, TypeError):
        raise ValueError("Invalid approval date.")

    if not isinstance(approval_date, date):
        raise ValueError("Invalid approval date.")


    # --------------------------------------------------
    # GET SCHEDULE OF RATES (SOR) DETAILS
    # --------------------------------------------------

    sor_task_quantity = command.get("sor_task_quantity")

    if sor_task_quantity is None:
        raise ValueError("SOR task quantity is required.")


    try:
        sor_task_quantity = Decimal(str(sor_task_quantity))

    except (InvalidOperation, ValueError, TypeError):
        raise ValueError("Invalid SOR task quantity.")

    # SOR task quantity must be positive and finite
    if (
        not sor_task_quantity.is_finite()
        or sor_task_quantity <= 0
    ):
        raise ValueError("SOR task quantity must be positive.")

    # Get the measurement unit
    sor_unit = command.get("sor_unit")

    if not isinstance(sor_unit, str) or not sor_unit.strip():
        raise ValueError("SOR measurement unit is required.")

    sor_unit = sor_unit.strip()
    
    # Get daily capacity
    daily_capacity = command.get("daily_capacity")

    if (
        isinstance(daily_capacity, bool)
        or not isinstance(daily_capacity, int)
        or daily_capacity <= 0
    ):
        raise ValueError("Daily capacity must be a positive whole number.")

    # Get work distance
    distance_km = command.get("distance_km")

    if distance_km is None:
        raise ValueError("Work distance is required.")

    distance_band = normalize_distance(distance_km)

    distance_km = Decimal(str(distance_km))

    # Get estimated labour cost
    estimated_labour_cost = command.get("estimated_labour_cost")

    # Get estimated material cost
    estimated_material_cost = command.get("estimated_material_cost")

    if estimated_labour_cost is None:
        raise ValueError("Estimated labour cost is required.")

    if estimated_material_cost is None:
        raise ValueError("Estimated material cost is required.")

    try:
        estimated_labour_cost = Decimal(str(estimated_labour_cost))
        estimated_material_cost = Decimal(str(estimated_material_cost))

    except (InvalidOperation, ValueError, TypeError):
        raise ValueError("Invalid estimated work costs.")

    # Costs cannot be negative or non-finite
    if (
        not estimated_labour_cost.is_finite()
        or not estimated_material_cost.is_finite()
        or estimated_labour_cost < 0
        or estimated_material_cost < 0
    ):
        raise ValueError("Estimated costs cannot be negative or invalid.")

    # Total estimated cost must be greater than zero
    if estimated_labour_cost + estimated_material_cost <= 0:
        raise ValueError("Total estimated cost must be greater than zero.")

    # Determine financial year of approval
    financial_year = get_financial_year(approval_date)

    # --------------------------------------------------
    # CHECK CUMULATIVE MATERIAL RATIO
    # --------------------------------------------------

    total_labour_cost = estimated_labour_cost
    total_material_cost = estimated_material_cost

    # Include previously approved works from the same
    # Gram Panchayat and financial year
    for existing_work in state["works"].values():

        if (
            existing_work["gram_panchayat_id"] == gram_panchayat_id
            and existing_work["financial_year"] == financial_year
        ):

            total_labour_cost += existing_work["estimated_labour_cost"]

            total_material_cost += existing_work["estimated_material_cost"]

    # Calculate cumulative material ratio
    material_ratio = calculate_material_ratio(
        total_labour_cost,
        total_material_cost
    )

    # Reject work if material ratio exceeds 40%
    if material_ratio > MAX_MATERIAL_RATIO:
        raise ValueError(
            "Work rejected. Cumulative material cost exceeds 40%."
        )

    # --------------------------------------------------
    # CREATE WORK RECORD
    # --------------------------------------------------

    work = {
        "work_id": work_id,
        "gram_panchayat_id": gram_panchayat_id,
        "site": site.strip(),
        "approval_date": approval_date,
        "financial_year": financial_year,
        "daily_capacity": daily_capacity,
        "distance_km": distance_km,
        "distance_band": distance_band,
        "sor_task_quantity": sor_task_quantity,
        "sor_unit": sor_unit,
        "estimated_labour_cost": estimated_labour_cost,
        "estimated_material_cost": estimated_material_cost,
        "material_ratio": material_ratio,
        "status": "APPROVED"
    }

    # Store approved work
    state["works"][work_id] = work

    return work


# --------------------------------------------------
# GET WORK BY ID
# --------------------------------------------------

def get_work_by_id(work_id, state):

    return state["works"].get(work_id)
