from datetime import date, timedelta
from math import ceil


# --------------------------------------------------
# CONSTANTS
# --------------------------------------------------

MAX_WORK_DAYS_PER_WEEK = 6
WOMEN_ALLOCATION_FRACTION = 1 / 3
NEAR_DISTANCE_PRIORITY = "NEAR"
FAR_DISTANCE_PRIORITY = "FAR"

# --------------------------------------------------
# CONVERT STRING DATE INTO DATE OBJECT
# --------------------------------------------------

def convert_to_date(input_date):

    if isinstance(input_date, str):
        return date.fromisoformat(input_date)

    return input_date

# --------------------------------------------------
# GET WORKER PRIORITY
# --------------------------------------------------

def get_priority_key(demand, member_id, state):

    household_id = demand["household_id"]

    # Get the household details.
    household = state["households"].get(household_id)

    if household is None:
        raise ValueError("Household does not exist.")

    # Get the demand date.
    demand_date = convert_to_date(demand["demand_date"])

    # Priority 1: SC and ST households.
    if household.get("category") in ["SC", "ST"]:
        category_priority = 0
    else:
        category_priority = 1

    # Priority 2: Women-headed households.
    if household.get("women_headed") is True:
        women_headed_priority = 0
    else:
        women_headed_priority = 1

    # Priority 3: Households with persons with disabilities.
    if household.get("has_disability") is True:
        disability_priority = 0
    else:
        disability_priority = 1

    # Return all priority conditions in order.
    return (
        category_priority,
        women_headed_priority,
        disability_priority,
        demand_date,
        demand["demand_id"],
        member_id
    )
    
    # --------------------------------------------------
# COLLECT AND SORT WORKERS BY PRIORITY
# --------------------------------------------------

def get_prioritized_workers(state):

    prioritized_workers = []

    # Get all work demands from the state.
    work_demands = state.get("work_demands", {})

    # Go through every work demand.
    for demand_id, demand in work_demands.items():

        # Only consider demands that are still open.
        if demand.get("status") != "OPEN":
            continue

        # Get the members who requested work.
        member_ids = demand.get("member_ids", [])

        # Process each member separately.
        for member_id in member_ids:

            # Calculate this worker's priority.
            priority_key = get_priority_key(
                demand,
                member_id,
                state
            )

            # Store the worker and their demand details.
            worker = {
                "demand_id": demand_id,
                "household_id": demand["household_id"],
                "member_id": member_id,
                "demand_date": convert_to_date(
                    demand["demand_date"]
                ),
                "priority_key": priority_key
            }

            prioritized_workers.append(worker)

    # Sort workers using the priority key.
    prioritized_workers.sort(
        key=lambda worker: worker["priority_key"]
    )

    return prioritized_workers

# --------------------------------------------------
# SORT WORKSITES BY DISTANCE
# --------------------------------------------------

def get_sorted_worksites(state):

    worksites = []

    # Get all registered works.
    registered_works = state.get("works", {})

    for work_id, work in registered_works.items():

        # Only approved works can receive workers.
        if work.get("status") != "APPROVED":
            continue

        # Store worksite details.
        worksite = {
            "work_id": work_id,
            "distance_band": work["distance_band"],
            "distance_km": work["distance_km"],
            "daily_capacity": work["daily_capacity"]
        }

        worksites.append(worksite)

    # Sort NEAR worksites before FAR worksites.
    # Within each group, sort by actual distance.
    worksites.sort(
        key=lambda work: (
            0 if work["distance_band"] == "NEAR" else 1,
            work["distance_km"]
        )
    )

    return worksites

# --------------------------------------------------
# FIND WORKSITE WITH AVAILABLE CAPACITY
# --------------------------------------------------

def find_available_worksite(worksites, allocated_counts):

    # Check worksites in their sorted order.
    for worksite in worksites:

        work_id = worksite["work_id"]

        # Get the number of workers already allocated.
        allocated_workers = allocated_counts.get(work_id, 0)

        # Get the maximum daily capacity.
        daily_capacity = worksite["daily_capacity"]

        # Check whether the worksite has space.
        if allocated_workers < daily_capacity:

            return worksite

    # No worksite has available capacity.
    return None


# --------------------------------------------------
# CHECK WHETHER WORKER IS ALREADY ALLOCATED
# --------------------------------------------------

def is_worker_already_allocated(member_id, work_date, state):

    # Convert the supplied date into a date object.
    work_date = convert_to_date(work_date)

    # Get all existing allocation records.
    allocations = state.get("allocations", {})

    # Check each existing allocation.
    for allocation in allocations.values():

        # Only active allocations should count.
        allocation_status = allocation.get("status")

        if allocation_status not in ["OPEN", "ALLOCATED"]:
            continue

        # Check whether this is the same worker.
        same_worker = allocation.get("member_id") == member_id

        # Convert the existing allocation date.
        allocation_date = convert_to_date(
            allocation.get("work_date")
        )

        # Check whether the worker is already allocated
        # on the requested date.
        same_date = allocation_date == work_date

        if same_worker and same_date:
            return True

    # No matching allocation was found.
    return False


# --------------------------------------------------
# CHECK MAXIMUM SIX WORKING DAYS PER WEEK
# --------------------------------------------------

def has_reached_weekly_work_limit(member_id, work_date, state):

    # Convert the requested date into a date object.
    work_date = convert_to_date(work_date)

    # Find the Monday of the requested date's week.
    week_start = work_date - timedelta(
        days=work_date.weekday()
    )

    # Find the Sunday of the requested date's week.
    week_end = week_start + timedelta(days=6)

    # Store the worker's existing working dates.
    working_dates = set()

    # Get all existing allocation records.
    allocations = state.get("allocations", {})

    for allocation in allocations.values():

        # Ignore cancelled or inactive allocations.
        if allocation.get("status") not in ["OPEN", "ALLOCATED"]:
            continue

        # Only consider this particular worker.
        if allocation.get("member_id") != member_id:
            continue

        # Convert the existing allocation date.
        allocation_date = convert_to_date(
            allocation.get("work_date")
        )

        # Ignore records without a valid date.
        if allocation_date is None:
            continue

        # Check whether the date falls within this week.
        if week_start <= allocation_date <= week_end:

            # A set prevents the same date being counted twice.
            working_dates.add(allocation_date)

    # Six existing working days means no more days are allowed.
    return len(working_dates) >= MAX_WORK_DAYS_PER_WEEK


# --------------------------------------------------
# SELECT WORKERS WHILE FOLLOWING WOMEN'S ALLOCATION
# --------------------------------------------------


def select_workers_with_women_priority(
        prioritized_workers, daily_capacity, state,
        women_demanders_exist=None):

    # Find how many workers can actually be selected.
    total_workers_to_select = min(
        len(prioritized_workers),
        daily_capacity
    )

    # Separate women workers from other workers.
    women_workers = []
    other_workers = []

    for worker in prioritized_workers:

        household_id = worker["household_id"]
        member_id = worker["member_id"]

        household = state["households"][household_id]
        member = household["members"][member_id]

        if member["gender"] == "F":
            women_workers.append(worker)

        else:
            other_workers.append(worker)

    # If the caller has not supplied this information,
    # check the workers passed into this function.
    if women_demanders_exist is None:
        women_demanders_exist = len(women_workers) > 0

    # Calculate the one-third target.
    if women_demanders_exist:

        women_target = ceil(
            total_workers_to_select / 3
        )

    else:
        women_target = 0

    # Select available women first.
    selected_workers = women_workers[:women_target]

    # Calculate the women's allocation shortfall.
    women_shortfall = max(
        0,
        women_target - len(selected_workers)
    )

    # Calculate the remaining positions.
    remaining_positions = (
        total_workers_to_select - len(selected_workers)
    )

    # Combine remaining women and other workers.
    remaining_workers = (
        women_workers[len(selected_workers):] + other_workers
    )

    # Restore the normal priority order.
    remaining_workers.sort(
        key=lambda worker: worker["priority_key"]
    )

    # Fill the remaining positions.
    selected_workers.extend(
        remaining_workers[:remaining_positions]
    )

    return selected_workers, women_shortfall



# --------------------------------------------------
# GET ELIGIBLE WORKERS FOR A PARTICULAR DATE
# --------------------------------------------------

def get_eligible_workers_for_date(work_date, state):

    # Convert the requested work date.
    work_date = convert_to_date(work_date)

    # Start with workers arranged in priority order.
    prioritized_workers = get_prioritized_workers(state)

    # Store workers who pass all eligibility checks.
    eligible_workers = []

    # Check each prioritized worker.
    for worker in prioritized_workers:

        demand_id = worker["demand_id"]
        household_id = worker["household_id"]
        member_id = worker["member_id"]

        # Find the original demand.
        demand = state["work_demands"][demand_id]

        # Check whether the household still has an active job card.
        active_job_card_exists = False

        for job_card in state.get("job_cards", {}).values():

            if (
                job_card["household_id"] == household_id
                and job_card["status"] == "ACTIVE"
            ):
                active_job_card_exists = True
                break

        if not active_job_card_exists:
            continue

        # Get the earliest date on which work can be provided.
        effective_start_date = convert_to_date(
            demand["effective_start_date"]
        )

        # Work cannot be allocated before the effective start date.
        if work_date < effective_start_date:
            continue

        # Count this worker's existing allocations under this demand.
        allocated_days = 0

        for allocation in state.get("allocations", {}).values():

            if (
                allocation.get("demand_id") == demand_id
                and allocation.get("member_id") == member_id
                and allocation.get("status") in ["OPEN", "ALLOCATED"]
            ):
                allocated_days += 1

        # Each listed member can receive only the requested number
        # of days under this demand.
        if allocated_days >= demand["days_requested"]:
            continue

        # The worker has passed all checks.
        eligible_workers.append(worker)

    return eligible_workers



# --------------------------------------------------
# FILTER WORKERS AVAILABLE FOR ALLOCATION
# --------------------------------------------------

def get_available_workers_for_date(work_date, state):

    # Get workers who have passed the basic eligibility checks.
    eligible_workers = get_eligible_workers_for_date(
        work_date,
        state
    )

    # Store workers who can still receive an allocation.
    available_workers = []

    # Check each eligible worker.
    for worker in eligible_workers:

        member_id = worker["member_id"]

        # Check whether the worker already has an allocation
        # on this date.
        already_allocated = is_worker_already_allocated(
            member_id,
            work_date,
            state
        )

        if already_allocated:
            continue

        # Check whether the worker has reached the weekly limit.
        weekly_limit_reached = has_reached_weekly_work_limit(
            member_id,
            work_date,
            state
        )

        if weekly_limit_reached:
            continue

        # The worker is available for allocation.
        available_workers.append(worker)

    return available_workers


def allocate_workers_for_date(work_date, state):
    """
    Allocate eligible workers to approved worksites for one date.

    The function considers:
    1. Worker eligibility and availability.
    2. Worker priority.
    3. Women's allocation requirement.
    4. Near-first worksite allocation.
    5. Daily worksite capacity.
    """

    # Convert the work date into a date object.
    work_date = convert_to_date(work_date)

    # Make sure the allocations dictionary exists.
    if "allocations" not in state:
        state["allocations"] = {}
        
    # Get workers who meet the demand and job-card conditions.
    eligible_workers = get_eligible_workers_for_date(
        work_date,
        state
    )

    # Check whether any eligible women have demanded work.
    women_demanders_exist = False

    for worker in eligible_workers:

        household_id = worker["household_id"]
        member_id = worker["member_id"]

        member = state["households"][household_id]["members"][member_id]

        if member["gender"] == "F":
            women_demanders_exist = True
            break

    # Now filter out workers who are unavailable on this date.
    available_workers = get_available_workers_for_date(
        work_date,
        state
    )
    
    # Get all approved worksites, sorted by distance.
    worksites = get_sorted_worksites(state)

    # If there are no workers or no worksites,
    # there is nothing to allocate.
    if not available_workers or not worksites:
        return []

    # Count workers already allocated to each worksite
    # on this particular date.
    allocated_counts = {}

    for allocation in state["allocations"].values():

        allocation_date = convert_to_date(
            allocation["work_date"]
        )

        if (
            allocation_date == work_date
            and allocation["status"] in ["OPEN", "ALLOCATED"]
        ):
            work_id = allocation["work_id"]

            allocated_counts[work_id] = (
                allocated_counts.get(work_id, 0) + 1
            )

    # Calculate the remaining capacity across all worksites.
    total_available_capacity = 0

    for worksite in worksites:

        work_id = worksite["work_id"]

        already_allocated = allocated_counts.get(
            work_id, 0
        )

        remaining_capacity = (
            worksite["daily_capacity"] - already_allocated
        )

        if remaining_capacity > 0:
            total_available_capacity += remaining_capacity

    # If all worksites are full, stop.
    if total_available_capacity == 0:
        return []

    # Select workers while considering the one-third
    # women's allocation requirement.
    selected_workers, women_shortfall = (
        select_workers_with_women_priority(
            available_workers,
            total_available_capacity,
            state,
            women_demanders_exist
        )
    )
    

    # Store the allocations created during this function call.
    created_allocations = []

    # Keep track of workers already selected in this run.
    # This prevents the same worker from being allocated twice.
    allocated_member_ids = set()

    # Allocate each selected worker to an available worksite.
    for worker in selected_workers:

        member_id = worker["member_id"]

        # Do not allocate the same worker twice on one date.
        if member_id in allocated_member_ids:
            continue

        # Find the first worksite that still has capacity.
        worksite = find_available_worksite(
            worksites,
            allocated_counts
        )

        # Stop if no worksite has any remaining capacity.
        if worksite is None:
            break

        work_id = worksite["work_id"]

        # Generate a unique allocation ID.
        allocation_number = len(state["allocations"]) + 1

        allocation_id = (
            f"AL{allocation_number:04d}"
        )

        # Make sure the generated ID is not already being used.
        while allocation_id in state["allocations"]:

            allocation_number += 1

            allocation_id = (
                f"AL{allocation_number:04d}"
            )

        # Create the allocation record.
        allocation = {
            "allocation_id": allocation_id,
            "demand_id": worker["demand_id"],
            "household_id": worker["household_id"],
            "member_id": member_id,
            "work_id": work_id,
            "work_date": work_date,
            "status": "ALLOCATED"
        }

        # Save the allocation in the main project state.
        state["allocations"][allocation_id] = allocation

        # Add it to the list of allocations created today.
        created_allocations.append(allocation)

        # Mark this worker as allocated during this run.
        allocated_member_ids.add(member_id)

        # Increase the allocated count for this worksite.
        allocated_counts[work_id] = (
            allocated_counts.get(work_id, 0) + 1
        )

    # Record the women's allocation shortfall, if one exists.
    if women_shortfall > 0:

        if "allocation_women_shortfalls" not in state:
            state["allocation_women_shortfalls"] = []

        state["allocation_women_shortfalls"].append({
            "work_date": work_date,
            "shortfall": women_shortfall
        })

    # Return all allocations created for this date.
    return created_allocations


