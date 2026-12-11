# 2. Load and validate

Reads the workbook sheets for one scenario, joins requests to their realised outcomes and checks the data
before anything is scheduled.

```text
FUNCTION LOAD_AND_VALIDATE(scenario):
    read the three sheets; join requests to outcomes ON RequestID
    FOR EACH request r:
        ASSERT r.ExpectedDuration > 0 AND 0 ≤ r.NoShowProb ≤ 1
        ASSERT r.EligibleRole IN {GP, Nurse}
        r.urgency ← "semi-urgent" IF r.BookingChannel = "Walk-in" ELSE "routine"   // stated assumption
    FOR EACH practitioner p:
        ASSERT p.Start < p.BreakStart < p.BreakEnd < p.Finish
        p.available ← (p.Finish − p.Start) − (p.BreakEnd − p.BreakStart)
    RETURN requests, outcomes, practitioners
```
