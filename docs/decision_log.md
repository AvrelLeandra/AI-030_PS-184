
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
