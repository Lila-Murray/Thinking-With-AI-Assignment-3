# 4. Planning (assignment + sequencing)

Stage 1. Books each request, in booking order, to a practitioner and start time. FCFS and the proposed
method differ only in how the slot is chosen.

```text
FUNCTION PLAN(requests, practitioners, method):
    calendar[p] ← empty for every p;  load[p] ← 0
    schedule ← [];  unscheduled ← []
    FOR EACH r IN requests SORTED BY BookedAt:              // the clinic sees requests in this order
        eligible ← practitioners WHERE Role = r.EligibleRole
        IF method = "FCFS":
            first ← [r.Preferred] IF r.Preferred is a named, eligible ID ELSE eligible
            best ← earliest NEAREST_SLOT over first;  IF NONE: earliest over eligible
        ELSE:  // PROPOSED: compare every eligible practitioner
            best ← NONE
            FOR EACH p IN eligible:
                s ← NEAREST_SLOT(p, calendar[p], r.RequestedMin, r.ExpectedDuration)
                IF s = NONE: CONTINUE
                cost ← |s − r.RequestedMin|                          // access delay
                     + λ × load[p] / p.available                     // keep days balanced
                     + (μ IF r.Preferred is named AND p ≠ r.Preferred ELSE 0)
                IF best = NONE OR cost < best.cost: best ← (p, s, cost)
        IF best = NONE: APPEND r TO unscheduled; CONTINUE
        ADD [best.s, best.s + r.ExpectedDuration) TO calendar[best.p]
        load[best.p] ← load[best.p] + r.ExpectedDuration × (1 − r.NoShowProb)   // expected minutes
        APPEND (r, practitioner = best.p, scheduled = best.s) TO schedule
    RETURN schedule, unscheduled
```
