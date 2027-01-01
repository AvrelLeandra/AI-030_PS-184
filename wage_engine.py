
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP


# --------------------------------------------------
# CONSTANTS
# --------------------------------------------------

# Official notified daily wage.
NOTIFIED_DAILY_WAGE = Decimal("370")

# Additional payment for worksites more than 5 km away.
FAR_DISTANCE_EXTRA_RATE = Decimal("0.10")

# Maximum base wage before distance allowance.
MAX_BASE_WAGE = Decimal("370")

# Maximum wage after the 10% distance allowance.
MAX_FAR_WAGE = Decimal("407")

# Number of decimal places used for worker-day wages.
PAISE = Decimal("0.01")



# --------------------------------------------------
# CONVERT MEASURED OUTPUT INTO DECIMAL
# --------------------------------------------------

def convert_to_decimal(value):
    """
    Convert a numeric value into Decimal.

    This helps us perform accurate calculations
    involving measured output and wages.
    """

    try:
        decimal_value = Decimal(str(value))

    except (InvalidOperation, ValueError, TypeError):
        raise ValueError("Invalid numeric value.")

    # Reject NaN and infinity.
    if not decimal_value.is_finite():
        raise ValueError("Value must be a finite number.")

    return decimal_value


# --------------------------------------------------
# RECORD GROUP MEASUREMENT
# --------------------------------------------------

def record_group_measurement(command, state):
    """
    Record the total measured output completed by a group
    of workers in a muster roll.

    The output is divided equally among all listed workers.

    Every listed worker must:
    1. Exist in the selected muster roll.
    2. Be marked PRESENT.
    3. Have worked on the same date.

    An allocation can only belong to one measurement.
    """

    # Get the measurement ID.

    measurement_id = command.get("measurement_id")

    if not measurement_id:
        raise ValueError("Measurement ID is required.")

    # Make sure the measurement ID is unique.

    measurements = state.get("measurements", {})

    if measurement_id in measurements:
        raise ValueError("Measurement ID already exists.")

    # Get the muster roll ID.

    muster_id = command.get("muster_id")

    if not muster_id:
        raise ValueError("Muster ID is required.")

    # Find the muster roll.

    muster_roll = state.get("muster_rolls", {}).get(muster_id)

    if muster_roll is None:
        raise ValueError("Muster roll does not exist.")

    # Measurements can only be recorded in an open muster.

    if muster_roll.get("status") != "OPEN":
        raise ValueError("Muster roll is not open.")

    # Get the allocation IDs of the workers
    # who participated in this measurement.

    allocation_ids = command.get("allocation_ids")

    if not isinstance(allocation_ids, list) or not allocation_ids:
        raise ValueError("At least one allocation ID is required.")

    # Check that every allocation ID is a non-empty string.

    for allocation_id in allocation_ids:

        if not isinstance(allocation_id, str) or not allocation_id.strip():

            raise ValueError(
                "Every allocation ID must be a non-empty string."
            )
            
    # Prevent the same worker allocation from
    # appearing more than once in this measurement.

    if len(allocation_ids) != len(set(allocation_ids)):
        raise ValueError("Duplicate allocation IDs are not allowed.")

    # Get the total measured output.

    total_output = command.get("total_output")

    if total_output is None:
        raise ValueError("Total measured output is required.")

    total_output = convert_to_decimal(total_output)

    if total_output <= 0:
        raise ValueError("Total measured output must be positive.")

    # Collect the attendance records of the workers.

    attendance_records = []

    for allocation_id in allocation_ids:

        attendance_record = muster_roll.get(
            "attendance", {}
        ).get(allocation_id)

        if attendance_record is None:
            raise ValueError(
                "Allocation is not registered in this muster."
            )

        # Only PRESENT workers can share the measurement.

        if attendance_record.get("attendance_status") != "PRESENT":
            raise ValueError(
                "All workers in a measurement must be PRESENT."
            )

        attendance_records.append(attendance_record)

    # All workers must have worked on the same date.

    work_dates = {
        record["work_date"]
        for record in attendance_records
    }

    if len(work_dates) != 1:
        raise ValueError(
            "All workers must have the same work date."
        )

    work_date = work_dates.pop()

    # Prevent an allocation from being included
    # in another measurement.

    for existing_measurement in measurements.values():

        if existing_measurement["muster_id"] != muster_id:
            continue

        for existing_allocation_id in existing_measurement["allocation_ids"]:

            if existing_allocation_id in allocation_ids:
                raise ValueError(
                    "An allocation already belongs to another measurement."
                )

    # Divide the group's total output equally
    # among the workers who participated.

    output_per_worker = (
        total_output / Decimal(len(allocation_ids))
    )

    # Create the measurement record.

    measurement = {
        "measurement_id": measurement_id,
        "muster_id": muster_id,
        "work_date": work_date,
        "allocation_ids": allocation_ids.copy(),
        "total_output": total_output,
        "output_per_worker": output_per_worker
    }

    # Store the measurement.

    if "measurements" not in state:
        state["measurements"] = {}

    state["measurements"][measurement_id] = measurement

    return measurement



# --------------------------------------------------
# CALCULATE BASE WAGE
# --------------------------------------------------

def calculate_base_wage(worker_output, sor_task_quantity):
    """
    Calculate a worker's base wage using measured output
    and the approved work's SOR task quantity.

    Formula:

    (Worker output / SOR task quantity) * Notified daily wage

    The base wage cannot exceed the notified daily wage
    of Rs. 370.
    """

    # Convert both values into Decimal.

    worker_output = convert_to_decimal(worker_output)

    sor_task_quantity = convert_to_decimal(sor_task_quantity)

    # Worker output cannot be negative.

    if worker_output < 0:
        raise ValueError("Worker output cannot be negative.")

    # SOR task quantity must be greater than zero.

    if sor_task_quantity <= 0:
        raise ValueError("SOR task quantity must be positive.")

    # Calculate the wage based on completed output.

    calculated_wage = (
        worker_output / sor_task_quantity
    ) * NOTIFIED_DAILY_WAGE

    # The base wage cannot exceed Rs. 370.

    if calculated_wage > MAX_BASE_WAGE:
        calculated_wage = MAX_BASE_WAGE

    # Round the worker's wage to two decimal places.

    calculated_wage = calculated_wage.quantize(
        PAISE,
        rounding=ROUND_HALF_UP
    )

    return calculated_wage


def calculate_worker_wage(worker_output, work):
    """
    Calculate the final wage payable to a worker for one day.

    The function:
    1. Calculates the output-based base wage.
    2. Applies the maximum base wage limit of Rs. 370.
    3. Adds 10% for worksites located more than 5 km away.
    4. Rounds the final worker-day wage to two decimal places.
    """

    # Get the SOR task quantity from the approved worksite.

    sor_task_quantity = work.get("sor_task_quantity")

    if sor_task_quantity is None:
        raise ValueError("Worksite SOR task quantity is missing.")

    # Validate the worker output and SOR quantity.

    worker_output = convert_to_decimal(worker_output)
    sor_task_quantity = convert_to_decimal(sor_task_quantity)

    if worker_output < 0:
        raise ValueError("Worker output cannot be negative.")

    if sor_task_quantity <= 0:
        raise ValueError("SOR task quantity must be positive.")

    # Calculate the unrounded base wage.

    calculated_base_wage = (
        worker_output / sor_task_quantity
    ) * NOTIFIED_DAILY_WAGE

    # Apply the maximum base wage limit.

    if calculated_base_wage > MAX_BASE_WAGE:
        calculated_base_wage = MAX_BASE_WAGE

    # Round the base wage for reporting.

    base_wage = calculated_base_wage.quantize(
        PAISE,
        rounding=ROUND_HALF_UP
    )

    # Get and validate the worksite distance band.

    distance_band = work.get("distance_band")

    if distance_band not in ["NEAR", "FAR"]:
        raise ValueError("Invalid worksite distance band.")

    # Calculate the final wage using the unrounded base wage.

    final_wage = calculated_base_wage

    if distance_band == "FAR":

        final_wage = (
            calculated_base_wage
            + calculated_base_wage * FAR_DISTANCE_EXTRA_RATE
        )

    # Enforce the maximum far-worksite wage.

    if final_wage > MAX_FAR_WAGE:
        final_wage = MAX_FAR_WAGE

    # Round the final worker-day wage to paise.

    final_wage = final_wage.quantize(
        PAISE,
        rounding=ROUND_HALF_UP
    )

    # Calculate the allowance from the rounded amounts.
    # This keeps the reported values consistent.

    distance_allowance = final_wage - base_wage

    return {
        "base_wage": base_wage,
        "distance_allowance": distance_allowance,
        "final_wage": final_wage
    }

# --------------------------------------------------
# CALCULATE WAGES FOR A GROUP MEASUREMENT
# --------------------------------------------------

def calculate_measurement_wages(measurement_id, state):
    """
    Calculate the scheme-funded wage for every worker
    included in a group measurement.

    The function:
    1. Finds the group measurement.
    2. Finds its muster roll and approved worksite.
    3. Calculates each worker's share of the output.
    4. Checks the worker's entitlement funding status.
    5. Calculates wages only for SCHEME_FUNDED attendance.

    STATE_FUNDED attendance is recorded as excluded
    from the scheme-funded wage calculation.
    """

    # Find the measurement.

    measurement = state.get(
        "measurements", {}
    ).get(measurement_id)

    if measurement is None:
        raise ValueError("Measurement does not exist.")

    # Find the muster roll.

    muster_id = measurement["muster_id"]

    muster_roll = state.get(
        "muster_rolls", {}
    ).get(muster_id)

    if muster_roll is None:
        raise ValueError("Muster roll does not exist.")

    # Find the approved worksite.

    work_id = muster_roll["work_id"]

    work = state.get(
        "works", {}
    ).get(work_id)

    if work is None:
        raise ValueError("Worksite does not exist.")

    # Get the output assigned to each worker.

    worker_output = measurement["output_per_worker"]

    # Store the wage results for each worker.

    wage_results = []

    # Process each worker included in the measurement.

    for allocation_id in measurement["allocation_ids"]:

        # Find the worker's attendance record.

        attendance_record = muster_roll["attendance"].get(
            allocation_id
        )

        if attendance_record is None:
            raise ValueError(
                "Measurement contains an invalid allocation."
            )

        # Check the worker's entitlement funding status.

        funding_status = attendance_record.get("funding_status")

        # STATE_FUNDED attendance must not be included
        # in scheme-funded wages.

        if funding_status == "STATE_FUNDED":

            wage_results.append({
                "allocation_id": allocation_id,
                "member_id": attendance_record["member_id"],
                "funding_status": "STATE_FUNDED",
                "scheme_wage": Decimal("0.00")
            })

            continue

        # Reject attendance that has not been assigned
        # a valid funding status.

        if funding_status != "SCHEME_FUNDED":
            raise ValueError(
                "Worker entitlement funding status is not finalized."
            )

        # Calculate the worker's wage.

        wage = calculate_worker_wage(
            worker_output,
            work
        )

        # Store the worker's wage result.

        wage_results.append({
            "allocation_id": allocation_id,
            "member_id": attendance_record["member_id"],
            "funding_status": "SCHEME_FUNDED",
            "base_wage": wage["base_wage"],
            "distance_allowance": wage["distance_allowance"],
            "scheme_wage": wage["final_wage"]
        })

    return wage_results


# --------------------------------------------------
# CALCULATE TOTAL MUSTER WAGE
# --------------------------------------------------

def calculate_muster_wages(muster_id, state):
    """
    Calculate the total scheme-funded wage for a muster roll.

    The function:
    1. Finds all measurements belonging to the muster.
    2. Calculates the wages for each measurement.
    3. Adds the individual worker-day wages.
    4. Rounds the final muster total to the nearest rupee
       using ROUND_HALF_UP.
    """

    # Find the muster roll.

    muster_roll = state.get(
        "muster_rolls", {}
    ).get(muster_id)

    if muster_roll is None:
        raise ValueError("Muster roll does not exist.")

    # Start the total wage at zero.

    total_scheme_wage = Decimal("0.00")

    # Store all individual wage results.

    all_wage_results = []
    
        # Collect all allocations that have been measured.

    measured_allocation_ids = set()

    for measurement in state.get("measurements", {}).values():

        if measurement.get("muster_id") == muster_id:

            measured_allocation_ids.update(
                measurement.get("allocation_ids", [])
            )

    # Check that every PRESENT worker has a measurement.

    for allocation_id, attendance_record in muster_roll.get(
        "attendance", {}
    ).items():

        if attendance_record.get("attendance_status") == "PRESENT":

            if allocation_id not in measured_allocation_ids:
                raise ValueError(
                    "A PRESENT worker is missing a group measurement."
                )

    # Find every measurement belonging to this muster.

    for measurement_id, measurement in state.get(
        "measurements", {}
    ).items():

        if measurement.get("muster_id") != muster_id:
            continue

        # Calculate the wages for this measurement.

        wage_results = calculate_measurement_wages(
            measurement_id,
            state
        )

        # Add the individual results.

        for wage_result in wage_results:

            all_wage_results.append(wage_result)

            total_scheme_wage += wage_result.get(
                "scheme_wage",
                Decimal("0.00")
            )

    # Round the complete muster wage to the nearest rupee.

    rounded_muster_wage = total_scheme_wage.quantize(
        Decimal("1"),
        rounding=ROUND_HALF_UP
    )

    # Return the complete muster wage summary.

    return {
        "muster_id": muster_id,
        "worker_wages": all_wage_results,
        "total_scheme_wage_before_rounding": total_scheme_wage,
        "total_scheme_wage": rounded_muster_wage
    }
