
# PS-184 MGNREGA Engine — Decision Log

## Project Information

- Project: MGNREGA Job-Card, Work-Allocation and Wage Engine
- Problem Statement: PS-184
- Team ID: AI-030
- Language: Python 3.10+
- Team Members: Avrel Leandra Pinto and Bennett Roy

## Design Decisions

### D-01: Programming Language
Python 3.10+ was selected for implementation.

### D-02: Financial Year
The financial year runs from 1 April to 31 March.

### D-03: Job Card Lifecycle
The job card follows these states:
APPLIED → ISSUED → ACTIVE → SUSPENDED → DELETED.

### D-04: Entitlement
The normal household entitlement is 100 days per financial year, shared by eligible adult household members.

### D-05: Extended Entitlement
The entitlement limit is 150 days for qualifying forest-rights ST households and households in drought-notified blocks, subject to the notification rules.

### D-06: Unemployment Allowance
The first 30 eligible allowance person-days for each worker in an individual demand period use 25% of the notified wage. Later eligible days use 50%.

### D-07: Work Allocation
Allocation follows the specified household priority categories, FIFO ordering and women's one-third allocation requirement.

### D-08: Distance Allowance
Workers assigned to worksites more than 5 km away receive an additional 10% of their base wage.

### D-09: Muster Roll
A worker cannot be present on two musters on the same date and cannot work more than six days in a Monday–Sunday week.

### D-10: Wage Calculation
The notified daily wage is ₹370. Output-based wages are capped at ₹370 before applicable distance allowance.

### D-11: Payment Delay
Payments made after 15 calendar days from muster closure attract compensation of 0.05% per delayed day on unpaid wages.

### D-12: Material Ratio
Approved work must keep the cumulative material cost at or below 40% of total estimated cost for the Gram Panchayat financial year.

## Implementation Assumptions

1. Job-card issuance and activation are separate operations.
2. The 15-day work-start deadline is calculated from the later of the demand date and requested start date.
3. Work beginning on the deadline is considered timely.
4. The week is treated as Monday to Sunday.
5. Women's allocation shortfalls are recorded when insufficient eligible women are available.
6. Group measurements are divided equally among workers present for the measurement.
7. STATE_FUNDED attendance is recorded separately and excluded from scheme-funded wage totals.

## Notes

These decisions are implementation interpretations of the assignment requirements. They will be checked against the final implementation and tests.

### D-13: SOR Details Stored During Work Registration

**Decision:** Each WORK_REGISTER command must provide a positive SOR task quantity and a non-empty SOR unit.

**Reason:** The wage engine requires the approved work's SOR task quantity to calculate output-based wages. The official problem statement specifies the wage formula but does not provide a predefined SOR table or command schema.

**Implementation:** The SOR task quantity and unit are validated and stored in the work record.

**Note:** Actual SOR quantities and units will be confirmed or adjusted when sample data is provided.


## D-14: Group Measurement and Wage Calculation

**Decision:** Group measurements are recorded against a muster roll and shared equally among the participating workers.

**Reasoning and rules:**
- Every worker included in a group measurement must have PRESENT attendance on the same work date.
- Each allocation can belong to only one measurement.
- Every PRESENT worker in a muster must have a recorded group measurement before muster wages can be calculated.
- Worker output is calculated by dividing total group output equally among participating workers.
- Base wages are calculated using the approved work's SOR task quantity and the notified daily wage of ₹370.
- Base wages are capped at ₹370 per worker-day.
- Worksites more than 5 km away receive an additional 10%, subject to a maximum of ₹407 per worker-day.
- Worker-day wages are rounded to paise using ROUND_HALF_UP.
- Muster wage totals are rounded to the nearest rupee using ROUND_HALF_UP.
- STATE_FUNDED attendance is recorded but excluded from scheme-funded wage calculations.

**Implementation:** `wage_engine.py`

**Testing:** `tests/test_wage_engine.py`


## D-15: Unemployment Allowance Calculation

**Decision:**

1. Unemployment allowance begins on the day after the 15-day work guarantee deadline.
2. The first 30 allowance days are paid at 25% of the notified daily wage.
3. From the 31st allowance day, the rate increases to 50%.
4. The 30-day threshold is maintained separately for each worker under each individual demand.
5. Allowance stops when work is provided, the demand ends, or household employment entitlement is exhausted.
6. Work provided after the deadline stops allowance from the allocation date onward.
7. OPEN demands can be calculated up to the supplied calculation date.
8. CLOSED demands require an explicit demand end date.
9. Repeated calculations must not create duplicate allowance records.
10. Allowance records are maintained separately from employment attendance and do not consume employment entitlement.

**Implementation:** `allowance_engine.py`

**Tests:** `tests/test_allowance_engine.py`

### D-16 — Complete Wage Payment and Delayed-Payment Compensation

- A payment can be recorded only for a CLOSED muster roll with a recorded closure date.
- The payment deadline is 15 calendar days after muster closure. Payment on the deadline is considered timely.
- From the following day, delayed-payment compensation is calculated at 0.05% of the scheme wages due per late day.
- Compensation uses a simple, non-compounding calculation and is rounded to paise using `ROUND_HALF_UP`.
- Each muster roll can have one complete payment record. Partial payments are not supported because the project requirements do not specify them.
- The payment record stores worker-level wage results, scheme wages due, compensation, late days, payment deadline, payment date, and total paid.
- Implementation: `payment_engine.py`
- Tests: `tests/test_payment_engine.py`