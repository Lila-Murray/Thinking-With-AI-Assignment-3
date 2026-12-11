# 1. Experiment harness (main)

Runs every scenario under both methods and collects the metrics for the comparison table.

```text
SCENARIOS ← {
  "Core":       (Requests_Core,       Realised_Core,       Practitioners),
  "HighNoShow": (Requests_HighNoShow, Realised_HighNoShow, Practitioners),
  "Absence":    (Requests_Core,       Realised_Core,       Practitioners_Absence),
  "MiniTest":   (Mini_Test,           Mini_Test,           PA/PB 08:00–10:30)
}
METHODS ← ["FCFS", "PROPOSED"]

FOR EACH scenario IN SCENARIOS:
    requests, outcomes, practitioners ← LOAD_AND_VALIDATE(scenario)
    FOR EACH method IN METHODS:
        schedule, unscheduled ← PLAN(requests, practitioners, method)
        ASSERT_FEASIBLE(schedule, practitioners)
        results ← SIMULATE_DAY(schedule, outcomes, practitioners, method)
        metrics ← COMPUTE_METRICS(results, schedule, unscheduled, practitioners)
        RECORD(scenario, method, metrics)
        PRINT unscheduled request IDs          // never dropped silently

MONTE_CARLO(Requests_Core, Practitioners, N_DAYS)   // robustness check
REPORT comparison table: method × scenario × metric
```
