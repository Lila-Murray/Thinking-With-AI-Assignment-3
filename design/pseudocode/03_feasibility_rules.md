# 3. Feasibility rules (shared by both planners)

Skill match, appointment inside the shift, no booking in the break, no overlaps. These are checked when
each slot is chosen and asserted again on every finished schedule.

```text
FUNCTION FITS(p, calendar[p], start, dur):
    end ← start + dur
    IF start < p.Start OR end > p.Finish + GRACE:            RETURN FALSE   // inside shift
    IF start < p.BreakEnd AND end > p.BreakStart:           RETURN FALSE   // not in break
    FOR EACH (a, b) IN calendar[p]:
        IF NOT (end ≤ a OR start ≥ b):                      RETURN FALSE   // no overlap
    RETURN TRUE

FUNCTION NEAREST_SLOT(p, calendar[p], requested, dur):
    t ← max(requested, p.Start)
    WHILE t + dur ≤ p.Finish + GRACE:                       // search forward first
        IF FITS(p, calendar[p], t, dur): RETURN t
        t ← t + STEP
    t ← requested − STEP
    WHILE t ≥ p.Start:                                       // then look earlier
        IF FITS(p, calendar[p], t, dur): RETURN t
        t ← t − STEP
    RETURN NONE

FUNCTION ASSERT_FEASIBLE(schedule, practitioners):
    FOR EACH appointment a: ASSERT a.role = a.practitioner.Role
    FOR EACH practitioner p: sort p's appointments by start;
        ASSERT each ends before the next starts, none in break, all inside shift + GRACE
```
