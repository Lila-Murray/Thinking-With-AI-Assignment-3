# 6. Metrics

How each run is judged. Utilisation follows clinic rule 5: minutes consulting ÷ rostered minutes
excluding breaks.

```text
FUNCTION COMPUTE_METRICS(results, schedule, unscheduled, practitioners):
    waits ← [r.wait FOR r IN results]
    meanWait ← mean(waits);  p90Wait ← 90th percentile(waits);  maxWait ← max(waits)
    accessDelay ← mean(|a.scheduled − a.RequestedMin| FOR a IN schedule)
    FOR EACH p: util[p] ← busy[p] / p.available                      // clinic rule 5
    balance ← standard deviation(util)   (also max(util) − min(util))
    overtime[p] ← max(0, last finish of p − p.Finish)
    serviceLevel[u] ← share of urgency-u patients with wait ≤ target[u]
    fairness ← meanWait and accessDelay grouped BY AgeBand and BY NewPatient
    RETURN all of the above + count(unscheduled)
```
