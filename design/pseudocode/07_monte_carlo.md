# 7. Monte Carlo robustness

The Realised sheets are a single day, so the comparison is repeated over many days re-drawn from the
workbook's stated generation method. Both methods face the same draw on each day.

```text
FUNCTION MONTE_CARLO(requests, practitioners, N_DAYS):
    seed ← fixed value (state it in the report)
    FOR method IN METHODS: schedule[method] ← PLAN(requests, practitioners, method)
    REPEAT N_DAYS times:
        FOR EACH request r:                                  // same draw used for both methods
            attends  ~ Bernoulli(1 − r.NoShowProb)
            offset   ~ round(Normal(−4, 6)) clipped to [−20, 25]
            duration ~ Lognormal(mean = r.ExpectedDuration, CV = ActualDurationCV[type])
        FOR method IN METHODS: COMPUTE_METRICS(SIMULATE_DAY(schedule[method], draws, …))
    REPORT mean and spread of every metric per method
```
