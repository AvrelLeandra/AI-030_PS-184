import unittest
from datetime import date, timedelta

from allocation import (
    get_priority_key,
    get_prioritized_workers,
    get_sorted_worksites,
    find_available_worksite,
    is_worker_already_allocated,
    has_reached_weekly_work_limit,
    select_workers_with_women_priority,
    get_eligible_workers_for_date,
    get_available_workers_for_date,
    allocate_workers_for_date
)

class TestAllocationPriority(unittest.TestCase):

    def setUp(self):

        self.state = {
            "households": {
                "H001": {
                    "category": "SC",
                    "women_headed": False,
                    "has_disability": False
                },
                "H002": {
                    "category": "OTHER",
                    "women_headed": True,
                    "has_disability": False
                },
                "H003": {
                    "category": "OTHER",
                    "women_headed": False,
                    "has_disability": True
                },
                "H004": {
                    "category": "OTHER",
                    "women_headed": False,
                    "has_disability": False
                }
            }
        }

    def create_demand(self, demand_id, household_id, demand_date):

        return {
            "demand_id": demand_id,
            "household_id": household_id,
            "demand_date": demand_date
        }

    def test_sc_household_gets_highest_category_priority(self):

        demand = self.create_demand("D001", "H001", "2026-05-01")

        priority = get_priority_key(demand, "M001", self.state)

        self.assertEqual(priority[0], 0)

    def test_st_household_gets_highest_category_priority(self):

        self.state["households"]["H004"]["category"] = "ST"

        demand = self.create_demand("D002", "H004", "2026-05-01")

        priority = get_priority_key(demand, "M002", self.state)

        self.assertEqual(priority[0], 0)

    def test_women_headed_household_priority(self):

        demand = self.create_demand("D003", "H002", "2026-05-01")

        priority = get_priority_key(demand, "M003", self.state)

        self.assertEqual(priority[1], 0)

    def test_disability_household_priority(self):

        demand = self.create_demand("D004", "H003", "2026-05-01")

        priority = get_priority_key(demand, "M004", self.state)

        self.assertEqual(priority[2], 0)

    def test_earlier_demand_date_gets_priority(self):

        first_demand = self.create_demand(
            "D005", "H004", "2026-05-01"
        )

        second_demand = self.create_demand(
            "D006", "H004", "2026-05-05"
        )

        first_priority = get_priority_key(
            first_demand, "M005", self.state
        )

        second_priority = get_priority_key(
            second_demand, "M006", self.state
        )

        self.assertLess(first_priority, second_priority)

    def test_demand_id_breaks_ties(self):

        first_demand = self.create_demand(
            "D001", "H004", "2026-05-01"
        )

        second_demand = self.create_demand(
            "D002", "H004", "2026-05-01"
        )

        first_priority = get_priority_key(
            first_demand, "M001", self.state
        )

        second_priority = get_priority_key(
            second_demand, "M002", self.state
        )

        self.assertLess(first_priority, second_priority)

    def test_member_id_breaks_remaining_ties(self):

        demand = self.create_demand(
            "D001", "H004", "2026-05-01"
        )

        first_priority = get_priority_key(
            demand, "M001", self.state
        )

        second_priority = get_priority_key(
            demand, "M002", self.state
        )

        self.assertLess(first_priority, second_priority)

    def test_missing_household_is_rejected(self):

        demand = self.create_demand(
            "D007", "H999", "2026-05-01"
        )

        with self.assertRaises(ValueError):
            get_priority_key(demand, "M007", self.state)

    def test_collects_workers_from_open_demands(self):

        self.state["work_demands"] = {
            "D001": {
                "demand_id": "D001",
                "household_id": "H001",
                "member_ids": ["M001", "M002"],
                "demand_date": "2026-05-01",
                "status": "OPEN"
            }
        }

        workers = get_prioritized_workers(self.state)

        self.assertEqual(len(workers), 2)

    def test_closed_demands_are_ignored(self):

        self.state["work_demands"] = {
            "D001": {
                "demand_id": "D001",
                "household_id": "H001",
                "member_ids": ["M001"],
                "demand_date": "2026-05-01",
                "status": "CLOSED"
            }
        }

        workers = get_prioritized_workers(self.state)

        self.assertEqual(len(workers), 0)

    def test_sc_worker_comes_before_other_household(self):

        self.state["work_demands"] = {
            "D001": {
                "demand_id": "D001",
                "household_id": "H004",
                "member_ids": ["M001"],
                "demand_date": "2026-05-01",
                "status": "OPEN"
            },
            "D002": {
                "demand_id": "D002",
                "household_id": "H001",
                "member_ids": ["M002"],
                "demand_date": "2026-05-05",
                "status": "OPEN"
            }
        }

        workers = get_prioritized_workers(self.state)

        self.assertEqual(workers[0]["member_id"], "M002")

    def test_workers_are_sorted_by_demand_date_when_priority_is_equal(self):

        self.state["work_demands"] = {
            "D001": {
                "demand_id": "D001",
                "household_id": "H004",
                "member_ids": ["M001"],
                "demand_date": "2026-05-05",
                "status": "OPEN"
            },
            "D002": {
                "demand_id": "D002",
                "household_id": "H004",
                "member_ids": ["M002"],
                "demand_date": "2026-05-01",
                "status": "OPEN"
            }
        }

        workers = get_prioritized_workers(self.state)

        self.assertEqual(workers[0]["member_id"], "M002")

    def test_worker_details_are_stored_correctly(self):

        self.state["work_demands"] = {
            "D001": {
                "demand_id": "D001",
                "household_id": "H001",
                "member_ids": ["M001"],
                "demand_date": "2026-05-01",
                "status": "OPEN"
            }
        }

        workers = get_prioritized_workers(self.state)

        self.assertEqual(workers[0]["demand_id"], "D001")
        self.assertEqual(workers[0]["household_id"], "H001")
        self.assertEqual(workers[0]["member_id"], "M001")
        self.assertEqual(
            workers[0]["demand_date"],
            date(2026, 5, 1)
        )
        
    def test_near_worksite_comes_before_far_worksite(self):

        self.state["works"] = {
            "W001": {
                "distance_band": "FAR",
                "distance_km": 8,
                "daily_capacity": 20,
                "status": "APPROVED"
            },
            "W002": {
                "distance_band": "NEAR",
                "distance_km": 3,
                "daily_capacity": 15,
                "status": "APPROVED"
            }
        }

        worksites = get_sorted_worksites(self.state)

        self.assertEqual(worksites[0]["work_id"], "W002")
        self.assertEqual(worksites[1]["work_id"], "W001")

    def test_near_worksites_sorted_by_distance(self):

        self.state["works"] = {
            "W001": {
                "distance_band": "NEAR",
                "distance_km": 5,
                "daily_capacity": 20,
                "status": "APPROVED"
            },
            "W002": {
                "distance_band": "NEAR",
                "distance_km": 2,
                "daily_capacity": 15,
                "status": "APPROVED"
            }
        }

        worksites = get_sorted_worksites(self.state)

        self.assertEqual(worksites[0]["work_id"], "W002")
        self.assertEqual(worksites[1]["work_id"], "W001")

    def test_far_worksites_sorted_by_distance(self):

        self.state["works"] = {
            "W001": {
                "distance_band": "FAR",
                "distance_km": 12,
                "daily_capacity": 20,
                "status": "APPROVED"
            },
            "W002": {
                "distance_band": "FAR",
                "distance_km": 7,
                "daily_capacity": 15,
                "status": "APPROVED"
            }
        }

        worksites = get_sorted_worksites(self.state)

        self.assertEqual(worksites[0]["work_id"], "W002")
        self.assertEqual(worksites[1]["work_id"], "W001")

    def test_unapproved_worksites_are_ignored(self):

        self.state["works"] = {
            "W001": {
                "distance_band": "NEAR",
                "distance_km": 2,
                "daily_capacity": 20,
                "status": "APPROVED"
            },
            "W002": {
                "distance_band": "NEAR",
                "distance_km": 3,
                "daily_capacity": 15,
                "status": "CANCELLED"
            }
        }

        worksites = get_sorted_worksites(self.state)

        self.assertEqual(len(worksites), 1)
        self.assertEqual(worksites[0]["work_id"], "W001")
        
# --------------------------------------------------
# TEST FIND AVAILABLE WORKSITE
# --------------------------------------------------

class TestFindAvailableWorksite(unittest.TestCase):

    def setUp(self):

        self.worksites = [
            {
                "work_id": "W001",
                "distance_band": "NEAR",
                "distance_km": 2,
                "daily_capacity": 3
            },
            {
                "work_id": "W002",
                "distance_band": "NEAR",
                "distance_km": 4,
                "daily_capacity": 2
            },
            {
                "work_id": "W003",
                "distance_band": "FAR",
                "distance_km": 8,
                "daily_capacity": 5
            }
        ]

    def test_selects_nearest_worksite_with_capacity(self):

        allocated_counts = {}

        result = find_available_worksite(
            self.worksites,
            allocated_counts
        )

        self.assertEqual(result["work_id"], "W001")

    def test_skips_full_nearest_worksite(self):

        allocated_counts = {
            "W001": 3
        }

        result = find_available_worksite(
            self.worksites,
            allocated_counts
        )

        self.assertEqual(result["work_id"], "W002")

    def test_selects_far_worksite_when_near_sites_are_full(self):

        allocated_counts = {
            "W001": 3,
            "W002": 2
        }

        result = find_available_worksite(
            self.worksites,
            allocated_counts
        )

        self.assertEqual(result["work_id"], "W003")

    def test_returns_none_when_all_worksites_are_full(self):

        allocated_counts = {
            "W001": 3,
            "W002": 2,
            "W003": 5
        }

        result = find_available_worksite(
            self.worksites,
            allocated_counts
        )

        self.assertIsNone(result)

    def test_returns_none_when_no_worksites_exist(self):

        result = find_available_worksite([], {})

        self.assertIsNone(result)

    def test_missing_allocation_count_is_treated_as_zero(self):

        allocated_counts = {
            "W002": 2
        }

        result = find_available_worksite(
            self.worksites,
            allocated_counts
        )

        self.assertEqual(result["work_id"], "W001")
        

# --------------------------------------------------
# TEST WORKER ALREADY ALLOCATED
# --------------------------------------------------

class TestWorkerAlreadyAllocated(unittest.TestCase):

    def setUp(self):

        self.state = {
            "allocations": {
                "A001": {
                    "allocation_id": "A001",
                    "member_id": "M001",
                    "work_id": "W001",
                    "work_date": date(2027, 1, 5),
                    "status": "ALLOCATED"
                }
            }
        }

    def test_returns_true_when_worker_already_allocated(self):

        result = is_worker_already_allocated(
            "M001",
            date(2027, 1, 5),
            self.state
        )

        self.assertTrue(result)

    def test_returns_false_for_different_worker(self):

        result = is_worker_already_allocated(
            "M002",
            date(2027, 1, 5),
            self.state
        )

        self.assertFalse(result)

    def test_returns_false_for_different_date(self):

        result = is_worker_already_allocated(
            "M001",
            date(2027, 1, 6),
            self.state
        )

        self.assertFalse(result)

    def test_cancelled_allocation_is_ignored(self):

        self.state["allocations"]["A001"]["status"] = "CANCELLED"

        result = is_worker_already_allocated(
            "M001",
            date(2027, 1, 5),
            self.state
        )

        self.assertFalse(result)

    def test_string_date_is_supported(self):

        result = is_worker_already_allocated(
            "M001",
            "2027-01-05",
            self.state
        )

        self.assertTrue(result)

    def test_empty_allocations_returns_false(self):

        empty_state = {
            "allocations": {}
        }

        result = is_worker_already_allocated(
            "M001",
            date(2027, 1, 5),
            empty_state
        )

        self.assertFalse(result)
        

# --------------------------------------------------
# TEST MAXIMUM SIX WORKING DAYS PER WEEK
# --------------------------------------------------

class TestWeeklyWorkLimit(unittest.TestCase):

    def setUp(self):

        self.state = {
            "allocations": {}
        }

    def add_allocation(self, allocation_id, member_id, work_date,
                       status="ALLOCATED"):

        self.state["allocations"][allocation_id] = {
            "allocation_id": allocation_id,
            "member_id": member_id,
            "work_date": work_date,
            "status": status
        }

    def test_returns_false_when_worker_has_five_days(self):

        # Monday to Friday.
        for day in range(5):
            self.add_allocation(
                f"A00{day}",
                "M001",
                date(2027, 1, 4) + timedelta(days=day)
            )

        result = has_reached_weekly_work_limit(
            "M001",
            date(2027, 1, 9),
            self.state
        )

        self.assertFalse(result)

    def test_returns_true_when_worker_has_six_days(self):

        # Monday to Saturday.
        for day in range(6):
            self.add_allocation(
                f"A00{day}",
                "M001",
                date(2027, 1, 4) + timedelta(days=day)
            )

        result = has_reached_weekly_work_limit(
            "M001",
            date(2027, 1, 10),
            self.state
        )

        self.assertTrue(result)

    def test_returns_false_when_worker_has_no_allocations(self):

        result = has_reached_weekly_work_limit(
            "M001",
            date(2027, 1, 4),
            self.state
        )

        self.assertFalse(result)

    def test_different_worker_allocations_are_ignored(self):

        for day in range(6):
            self.add_allocation(
                f"A00{day}",
                "M002",
                date(2027, 1, 4) + timedelta(days=day)
            )

        result = has_reached_weekly_work_limit(
            "M001",
            date(2027, 1, 10),
            self.state
        )

        self.assertFalse(result)

    def test_cancelled_allocations_are_ignored(self):

        for day in range(6):
            self.add_allocation(
                f"A00{day}",
                "M001",
                date(2027, 1, 4) + timedelta(days=day),
                status="CANCELLED"
            )

        result = has_reached_weekly_work_limit(
            "M001",
            date(2027, 1, 10),
            self.state
        )

        self.assertFalse(result)

    def test_next_week_is_counted_separately(self):

        # Six days in the previous week.
        for day in range(6):
            self.add_allocation(
                f"A00{day}",
                "M001",
                date(2027, 1, 4) + timedelta(days=day)
            )

        # January 11 is the following Monday.
        result = has_reached_weekly_work_limit(
            "M001",
            date(2027, 1, 11),
            self.state
        )

        self.assertFalse(result)

    def test_duplicate_dates_are_counted_only_once(self):

        self.add_allocation(
            "A001", "M001", date(2027, 1, 4)
        )
        self.add_allocation(
            "A002", "M001", date(2027, 1, 4)
        )

        result = has_reached_weekly_work_limit(
            "M001",
            date(2027, 1, 10),
            self.state
        )

        self.assertFalse(result)

    def test_string_dates_are_supported(self):

        for day in range(6):
            self.add_allocation(
                f"A00{day}",
                "M001",
                (date(2027, 1, 4) + timedelta(days=day)).isoformat()
            )

        result = has_reached_weekly_work_limit(
            "M001",
            "2027-01-10",
            self.state
        )

        self.assertTrue(result)


# --------------------------------------------------
# TEST WOMEN'S ONE-THIRD ALLOCATION RULE
# --------------------------------------------------

class TestWomensAllocation(unittest.TestCase):

    def setUp(self):

        self.state = {
            "households": {
                "H001": {
                    "members": {
                        "M001": {"gender": "M"},
                        "M002": {"gender": "M"},
                        "M003": {"gender": "F"},
                        "M004": {"gender": "M"},
                        "M005": {"gender": "F"},
                        "M006": {"gender": "M"},
                        "M007": {"gender": "M"}
                    }
                }
            }
        }

        self.workers = []

        for number in range(1, 8):

            member_id = f"M{number:03d}"

            self.workers.append({
                "household_id": "H001",
                "member_id": member_id,
                "priority_key": (number,)
            })

    def test_selects_at_least_one_third_women(self):

        selected, shortfall = select_workers_with_women_priority(
            self.workers,
            6,
            self.state
        )

        women_selected = sum(
            1 for worker in selected
            if worker["member_id"] in ["M003", "M005"]
        )

        self.assertEqual(len(selected), 6)
        self.assertEqual(women_selected, 2)
        self.assertEqual(shortfall, 0)

    def test_women_are_selected_first(self):

        selected, shortfall = select_workers_with_women_priority(
            self.workers,
            6,
            self.state
        )

        self.assertEqual(
            selected[0]["member_id"],
            "M003"
        )

        self.assertEqual(
            selected[1]["member_id"],
            "M005"
        )

    def test_remaining_workers_follow_normal_priority(self):

        selected, shortfall = select_workers_with_women_priority(
            self.workers,
            6,
            self.state
        )

        remaining_ids = [
            worker["member_id"]
            for worker in selected[2:]
        ]

        self.assertEqual(
            remaining_ids,
            ["M001", "M002", "M004", "M006"]
        )

    def test_records_shortfall_when_not_enough_women(self):

        workers = self.workers[:]

        # Keep only one woman available.
        workers = [
            worker for worker in workers
            if worker["member_id"] != "M005"
        ]

        selected, shortfall = select_workers_with_women_priority(
            workers,
            6,
            self.state
        )

        self.assertEqual(len(selected), 6)
        self.assertEqual(shortfall, 1)

    def test_no_shortfall_when_no_women_demanders_exist(self):

        workers = [
            worker for worker in self.workers
            if worker["member_id"] not in ["M003", "M005"]
        ]

        selected, shortfall = select_workers_with_women_priority(
            workers,
            6,
            self.state
        )

        self.assertEqual(len(selected), 5)
        self.assertEqual(shortfall, 0)

    
    def test_selects_only_available_workers_when_capacity_is_larger(self):

        selected, shortfall = select_workers_with_women_priority(
            self.workers,
            10,
            self.state
        )

        self.assertEqual(len(selected), 7)
        self.assertEqual(shortfall, 1)
 

    def test_women_target_is_rounded_up(self):

        # Three available positions require one woman.
        selected, shortfall = select_workers_with_women_priority(
            self.workers,
            3,
            self.state
        )

        women_selected = sum(
            1 for worker in selected
            if worker["member_id"] in ["M003", "M005"]
        )

        self.assertEqual(len(selected), 3)
        self.assertEqual(women_selected, 1)
        self.assertEqual(shortfall, 0)
        

# --------------------------------------------------
# TEST ELIGIBLE WORKERS FOR A PARTICULAR DATE
# --------------------------------------------------

class TestEligibleWorkersForDate(unittest.TestCase):

    def setUp(self):

        self.state = {
            "households": {
                "H001": {
                    "category": "OTHER",
                    "women_headed": False,
                    "has_disability": False,
                    "members": {
                        "M001": {"gender": "M"},
                        "M002": {"gender": "F"}
                    }
                }
            },

            "job_cards": {
                "JC001": {
                    "job_card_id": "JC001",
                    "household_id": "H001",
                    "status": "ACTIVE"
                }
            },

            "work_demands": {
                "D001": {
                    "demand_id": "D001",
                    "household_id": "H001",
                    "member_ids": ["M001", "M002"],
                    "demand_date": date(2027, 1, 1),
                    "effective_start_date": date(2027, 1, 5),
                    "days_requested": 5,
                    "status": "OPEN"
                }
            },

            "allocations": {}
        }

    def test_returns_workers_with_valid_open_demands(self):

        result = get_eligible_workers_for_date(
            date(2027, 1, 5),
            self.state
        )

        member_ids = [
            worker["member_id"] for worker in result
        ]

        self.assertEqual(len(result), 2)
        self.assertIn("M001", member_ids)
        self.assertIn("M002", member_ids)

    def test_excludes_workers_before_effective_start_date(self):

        result = get_eligible_workers_for_date(
            date(2027, 1, 4),
            self.state
        )

        self.assertEqual(result, [])

    def test_excludes_workers_with_suspended_job_cards(self):

        self.state["job_cards"]["JC001"]["status"] = "SUSPENDED"

        result = get_eligible_workers_for_date(
            date(2027, 1, 5),
            self.state
        )

        self.assertEqual(result, [])

    def test_excludes_workers_when_job_card_does_not_exist(self):

        self.state["job_cards"] = {}

        result = get_eligible_workers_for_date(
            date(2027, 1, 5),
            self.state
        )

        self.assertEqual(result, [])

    def test_ignores_closed_demands(self):

        self.state["work_demands"]["D001"]["status"] = "CLOSED"

        result = get_eligible_workers_for_date(
            date(2027, 1, 5),
            self.state
        )

        self.assertEqual(result, [])

    def test_excludes_worker_who_has_completed_requested_days(self):

        for day in range(5):

            allocation_id = f"A00{day}"

            self.state["allocations"][allocation_id] = {
                "allocation_id": allocation_id,
                "demand_id": "D001",
                "member_id": "M001",
                "work_date": date(2027, 1, 5) + timedelta(days=day),
                "status": "ALLOCATED"
            }

        result = get_eligible_workers_for_date(
            date(2027, 1, 10),
            self.state
        )

        member_ids = [
            worker["member_id"] for worker in result
        ]

        self.assertNotIn("M001", member_ids)
        self.assertIn("M002", member_ids)

    def test_cancelled_allocations_do_not_count_towards_requested_days(self):

        for day in range(5):

            allocation_id = f"A00{day}"

            self.state["allocations"][allocation_id] = {
                "allocation_id": allocation_id,
                "demand_id": "D001",
                "member_id": "M001",
                "work_date": date(2027, 1, 5) + timedelta(days=day),
                "status": "CANCELLED"
            }

        result = get_eligible_workers_for_date(
            date(2027, 1, 10),
            self.state
        )

        member_ids = [
            worker["member_id"] for worker in result
        ]

        self.assertIn("M001", member_ids)

    def test_string_work_date_is_supported(self):

        result = get_eligible_workers_for_date(
            "2027-01-05",
            self.state
        )

        self.assertEqual(len(result), 2)
        
def test_available_workers_excludes_worker_already_allocated_today(self):
    state = {
        "households": {
            "H1": {
                "members": {
                    "M1": {
                        "gender": "F"
                    }
                }
            }
        },
        "job_cards": {
            "JC1": {
                "household_id": "H1",
                "status": "ACTIVE"
            }
        },
        "work_demands": {
            "D1": {
                "demand_id": "D1",
                "household_id": "H1",
                "member_ids": ["M1"],
                "demand_date": date(2026, 12, 1),
                "effective_start_date": date(2026, 12, 1),
                "days_requested": 7,
                "status": "OPEN"
            }
        },
        "allocations": {
            "A1": {
                "member_id": "M1",
                "work_date": date(2026, 12, 7),
                "status": "ALLOCATED"
            }
        }
    }

    available = get_available_workers_for_date(
        date(2026, 12, 7), state
    )

    self.assertEqual(len(available), 0)


def test_available_workers_excludes_worker_who_reached_weekly_limit(self):
    state = {
        "households": {
            "H1": {
                "members": {
                    "M1": {
                        "gender": "F"
                    }
                }
            }
        },
        "job_cards": {
            "JC1": {
                "household_id": "H1",
                "status": "ACTIVE"
            }
        },
        "work_demands": {
            "D1": {
                "demand_id": "D1",
                "household_id": "H1",
                "member_ids": ["M1"],
                "demand_date": date(2026, 12, 1),
                "effective_start_date": date(2026, 12, 1),
                "days_requested": 7,
                "status": "OPEN"
            }
        },
        "allocations": {
            "A1": {
                "member_id": "M1",
                "work_date": date(2026, 12, 7),
                "status": "ALLOCATED"
            },
            "A2": {
                "member_id": "M1",
                "work_date": date(2026, 12, 8),
                "status": "ALLOCATED"
            },
            "A3": {
                "member_id": "M1",
                "work_date": date(2026, 12, 9),
                "status": "ALLOCATED"
            },
            "A4": {
                "member_id": "M1",
                "work_date": date(2026, 12, 10),
                "status": "ALLOCATED"
            },
            "A5": {
                "member_id": "M1",
                "work_date": date(2026, 12, 11),
                "status": "ALLOCATED"
            },
            "A6": {
                "member_id": "M1",
                "work_date": date(2026, 12, 12),
                "status": "ALLOCATED"
            }
        }
    }

    available = get_available_workers_for_date(
        date(2026, 12, 13), state
    )

    self.assertEqual(len(available), 0)


class TestDailyAllocation(unittest.TestCase):

    def create_allocation_state(self):

        return {
            "households": {
                "H1": {
                    "women_headed": False,
                    "has_disability": False,
                    "category": "OTHER",
                    "members": {
                        "M1": {
                            "gender": "F",
                            "active": True
                        },
                        "M2": {
                            "gender": "M",
                            "active": True
                        }
                    }
                }
            },

            "job_cards": {
                "JC1": {
                    "household_id": "H1",
                    "status": "ACTIVE"
                }
            },

            "work_demands": {
                "D1": {
                    "demand_id": "D1",
                    "household_id": "H1",
                    "member_ids": ["M1", "M2"],
                    "demand_date": date(2026, 12, 1),
                    "effective_start_date": date(2026, 12, 1),
                    "days_requested": 7,
                    "status": "OPEN"
                }
            },

            "works": {
                "W1": {
                    "work_id": "W1",
                    "distance_band": "NEAR",
                    "distance_km": 2,
                    "daily_capacity": 1,
                    "status": "APPROVED"
                },
                "W2": {
                    "work_id": "W2",
                    "distance_band": "FAR",
                    "distance_km": 8,
                    "daily_capacity": 1,
                    "status": "APPROVED"
                }
            },

            "allocations": {}
        }

    def test_workers_are_allocated_to_available_worksites(self):

        state = self.create_allocation_state()

        allocations = allocate_workers_for_date(
            date(2026, 12, 7),
            state
        )

        self.assertEqual(len(allocations), 2)

        self.assertEqual(
            len(state["allocations"]),
            2
        )

    def test_near_worksite_is_filled_before_far_worksite(self):

        state = self.create_allocation_state()

        allocations = allocate_workers_for_date(
            date(2026, 12, 7),
            state
        )

        self.assertEqual(
            allocations[0]["work_id"],
            "W1"
        )

        self.assertEqual(
            allocations[1]["work_id"],
            "W2"
        )

    def test_worksite_capacity_is_not_exceeded(self):

        state = self.create_allocation_state()

        allocate_workers_for_date(
            date(2026, 12, 7),
            state
        )

        worksite_counts = {}

        for allocation in state["allocations"].values():

            work_id = allocation["work_id"]

            worksite_counts[work_id] = (
                worksite_counts.get(work_id, 0) + 1
            )

        self.assertLessEqual(worksite_counts["W1"], 1)
        self.assertLessEqual(worksite_counts["W2"], 1)

    def test_no_allocation_when_there_are_no_worksites(self):

        state = self.create_allocation_state()

        state["works"] = {}

        allocations = allocate_workers_for_date(
            date(2026, 12, 7),
            state
        )

        self.assertEqual(allocations, [])

    def test_no_allocation_when_there_are_no_workers(self):

        state = self.create_allocation_state()

        state["work_demands"] = {}

        allocations = allocate_workers_for_date(
            date(2026, 12, 7),
            state
        )

        self.assertEqual(allocations, [])

    def test_allocation_records_have_required_information(self):

        state = self.create_allocation_state()

        allocations = allocate_workers_for_date(
            date(2026, 12, 7),
            state
        )

        for allocation in allocations:

            self.assertIn("allocation_id", allocation)
            self.assertIn("demand_id", allocation)
            self.assertIn("household_id", allocation)
            self.assertIn("member_id", allocation)
            self.assertIn("work_id", allocation)
            self.assertIn("work_date", allocation)
            self.assertEqual(
                allocation["status"],
                "ALLOCATED"
            )
            
    
    def test_women_demanders_are_recognised_even_if_unavailable(self):

        state = self.create_allocation_state()

        # Make the woman unavailable by giving her six
        # existing workdays in the same Monday-Sunday week.
        state["allocations"] = {
            "A1": {
                "member_id": "M1",
                "work_date": date(2026, 12, 7),
                "work_id": "W1",
                "status": "ALLOCATED"
            },
            "A2": {
                "member_id": "M1",
                "work_date": date(2026, 12, 8),
                "work_id": "W1",
                "status": "ALLOCATED"
            },
            "A3": {
                "member_id": "M1",
                "work_date": date(2026, 12, 9),
                "work_id": "W1",
                "status": "ALLOCATED"
            },
            "A4": {
                "member_id": "M1",
                "work_date": date(2026, 12, 10),
                "work_id": "W1",
                "status": "ALLOCATED"
            },
            "A5": {
                "member_id": "M1",
                "work_date": date(2026, 12, 11),
                "work_id": "W1",
                "status": "ALLOCATED"
            },
            "A6": {
                "member_id": "M1",
                "work_date": date(2026, 12, 12),
                "work_id": "W1",
                "status": "ALLOCATED"
            }
        }

        # Request allocation on the seventh day.
        allocations = allocate_workers_for_date(
            date(2026, 12, 13),
            state
        )

        # The male worker should still receive available work.
        self.assertEqual(len(allocations), 1)
        self.assertEqual(allocations[0]["member_id"], "M2")

        # The women's allocation requirement should be recorded.
        self.assertEqual(
            len(state["allocation_women_shortfalls"]),
            1
        )

        self.assertEqual(
            state["allocation_women_shortfalls"][0]["shortfall"],
            1
        )


    def test_women_shortfall_is_not_recorded_when_no_women_demanders_exist(self):

        state = self.create_allocation_state()

        # Remove the woman from the demand.
        state["work_demands"]["D1"]["member_ids"] = ["M2"]

        allocations = allocate_workers_for_date(
            date(2026, 12, 7),
            state
        )

        self.assertEqual(len(allocations), 1)

        # No women's demand means no shortfall record.
        self.assertEqual(
            state.get("allocation_women_shortfalls", []),
            []
        )
    
    
    def test_worker_is_not_allocated_beyond_requested_days(self):

        state = self.create_allocation_state()

        state["work_demands"]["D1"]["days_requested"] = 1

        # Only M1 is included in this test.
        state["work_demands"]["D1"]["member_ids"] = ["M1"]

        # Allocate the worker on the first day.
        first_day_allocations = allocate_workers_for_date(
            date(2026, 12, 7),
            state
        )

        self.assertEqual(len(first_day_allocations), 1)

        # Try allocating again on the following day.
        second_day_allocations = allocate_workers_for_date(
            date(2026, 12, 8),
            state
        )

        # The worker must not receive another allocation.
        self.assertEqual(len(second_day_allocations), 0)
        
    def test_existing_allocations_reduce_available_worksite_capacity(self):

        state = self.create_allocation_state()

        # Increase the capacity of the near worksite to two.
        state["works"]["W1"]["daily_capacity"] = 2

        # Add an allocation that already exists at W1.
        state["allocations"]["A0001"] = {
            "allocation_id": "A0001",
            "demand_id": "D999",
            "household_id": "H999",
            "member_id": "M999",
            "work_id": "W1",
            "work_date": date(2026, 12, 7),
            "status": "ALLOCATED"
        }

        # Allocate the remaining available workers.
        new_allocations = allocate_workers_for_date(
            date(2026, 12, 7),
            state
        )

        # Two new workers should receive allocations.
        self.assertEqual(len(new_allocations), 2)

        # Count all allocations at each worksite for that date.
        worksite_counts = {}

        for allocation in state["allocations"].values():

            if allocation["work_date"] == date(2026, 12, 7):

                work_id = allocation["work_id"]

                worksite_counts[work_id] = (
                    worksite_counts.get(work_id, 0) + 1
                )

        # W1 should have two workers, including the existing allocation.
        self.assertEqual(worksite_counts["W1"], 2)

        # W2 should have one worker.
        self.assertEqual(worksite_counts["W2"], 1)





if __name__ == "__main__":
    unittest.main()