# 5. Simulate the day (discrete-event, with dispatch)

Stage 2. Plays the day out with the realised attendance, arrival offsets and actual durations. Whenever a
practitioner becomes free, the dispatcher decides who they see next.

Wait time follows clinic rule 4: time seen minus the later of arrival time and scheduled time.

```text
FUNCTION SIMULATE_DAY(schedule, outcomes, practitioners, method):
    attenders ← appointments WHERE outcome.Attends = 1    // no-shows never arrive
    FOR EACH a IN attenders:
        a.arrival ← a.scheduled + a.ArrivalOffset
        a.ready   ← max(a.arrival, a.scheduled)            // the wait clock starts here
    free[p] ← p.Start;  onBreak[p] ← FALSE;  busy[p] ← 0
    WHILE some attender is not yet seen:
        p   ← practitioner with the smallest free[p]       // next event
        now ← free[p]
        // floating break: finish patients booked before the break, then take the full break
        IF NOT onBreak[p] AND now ≥ p.BreakStart AND no arrived own patient has scheduled < p.BreakStart:
            onBreak[p] ← TRUE;  free[p] ← now + (p.BreakEnd − p.BreakStart);  CONTINUE
        candidates ← CHOOSE_CANDIDATES(p, now, method)
        IF candidates is empty:
            free[p] ← next time something changes for p (an own patient becomes ready,
                      a poolable patient becomes ready, or the break starts); CONTINUE
        next ← candidates[0] IF method = "FCFS" ELSE argmax SCORE(c, p, now)
        RECORD wait(next) ← now − next.ready,  seenBy ← p,  start ← now
        free[p] ← now + next.ActualDuration;  busy[p] ← busy[p] + next.ActualDuration
    RETURN results, busy

FUNCTION CHOOSE_CANDIDATES(p, now, method):
    IF method = "FCFS":
        RETURN p's next own appointment in scheduled order, only if it is ready (ready ≤ now)
    nextOwn ← earliest scheduled time among p's own unseen patients still to come
    ready   ← own patients with ready ≤ now
            + "Any GP" patients assigned to a busy GP, ready ≤ now,
              AND now + ExpectedDuration ≤ nextOwn                // no stealing own time
    IF ready is empty:
        ready ← own patients already arrived but scheduled later,
                WHERE now + ExpectedDuration ≤ nextOwn            // fill a no-show gap early
    RETURN ready

FUNCTION SCORE(c, p, now):
    RETURN w_urg  × (1 IF c.urgency = "semi-urgent" ELSE 0)
         + w_wait × max(0, now − c.ready)                        // ageing: long waits rise
         + w_own  × (1 IF c.practitioner = p ELSE 0)              // doctor type / continuity
         + w_short × 10 / c.ExpectedDuration                     // shortest job first
```
