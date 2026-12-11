# Algorithm design

The system runs in two stages. First a **greedy, cost-based scheduler** books each request in booking order.
Then a **discrete-event simulation** plays out the day, re-dispatching patients by score whenever a
practitioner becomes free. Both stages are run twice: once with the naive first-come-first-served (FCFS)
rules and once with the proposed rules. The same data and metrics are used each time, so the comparison is
like for like.

- **Pattern:** greedy optimisation (Stage 1 planning) combined with discrete-event simulation (Stage 2 execution).
- **Why greedy in booking order:** a real clinic must answer each booking as it arrives, before later
  requests exist. Sorting by requested time would use information the clinic does not have yet.
- **Why a simulation:** no-shows, late arrivals and overruns only show up on the day. Wait time and
  utilisation can only be measured by playing the day out.
- **What makes it better than FCFS:** FCFS takes the preferred practitioner's first free slot. The proposed
  planner compares every eligible practitioner on access delay, load and preference. On the day, the
  proposed dispatcher fills no-show gaps and moves flexible "Any GP" patients to an idle GP.

## Sections

| # | Section | File |
| --- | --- | --- |
| 1 | Experiment harness (main) | [pseudocode/01_experiment_harness.md](pseudocode/01_experiment_harness.md) |
| 2 | Load and validate | [pseudocode/02_load_and_validate.md](pseudocode/02_load_and_validate.md) |
| 3 | Feasibility rules | [pseudocode/03_feasibility_rules.md](pseudocode/03_feasibility_rules.md) |
| 4 | Planning (assignment + sequencing) | [pseudocode/04_planning.md](pseudocode/04_planning.md) |
| 5 | Simulate the day (dispatch) | [pseudocode/05_simulate_day.md](pseudocode/05_simulate_day.md) |
| 6 | Metrics | [pseudocode/06_metrics.md](pseudocode/06_metrics.md) |
| 7 | Monte Carlo robustness | [pseudocode/07_monte_carlo.md](pseudocode/07_monte_carlo.md) |
| — | Flowchart | [flowchart/README.md](flowchart/README.md) |
| — | Assumptions to restate | [assumptions.md](assumptions.md) |

## Inputs and constants

Everything comes from `SA3_Case1_ClinicAppointments.xlsx`. All times are in minutes after 08:00.

| Sheet | Fields used | Role in the system |
| --- | --- | --- |
| Practitioners (or Practitioners_Absence) | PractitionerID, Role, StartMin, FinishMin, BreakStartMin, BreakEndMin | Supply: shift window + skill (GP or Nurse) |
| Requests_Core (or Requests_HighNoShow) | RequestID, BookedAt, BookingChannel, RequestedMin, ExpectedDuration_min, EligibleRole, PreferredPractitioner, NoShowProb, AppointmentType | Demand: one row per appointment request |
| Realised_Core (or Realised_HighNoShow) | Attends, ArrivalOffset_min, ActualDuration_min | What actually happens on the day |
| Appointment Types | ActualDurationCV | Lognormal spread for re-drawing durations in multi-day runs |
| Mini_Test | All of the above in one sheet (PA, PB work 08:00–10:30) | 12-request hand trace |

| Constant | Value | Source |
| --- | --- | --- |
| GRACE | 10 min | Clinic rule 3: may finish 10 min after rostered finish |
| STEP | 5 min | Slot search grid; requested times are on 5-min marks |
| λ (load weight) | 20 (sweep 0, 20, 60) | Design choice; trades access delay against balance |
| μ (preference penalty) | 15 min | Design choice; how strongly a named preference is honoured |
| Dispatch weights w_urg, w_wait, w_own, w_short | 30, 1.0, 5, 10 | Design choice; tuned in the experiment harness |
| N_DAYS | 200 | Monte Carlo re-drawn days |
