"""Module 3 - Feasibility rules (shared by both planners).

Rules (clinic rules 1 and 3 in the workbook README):
  * skill match: GP-role work only to GPs, Nurse-role work only to the nurse
  * an appointment lies inside the rostered shift (may finish up to GRACE minutes late)
  * nothing is booked into the protected break
  * a practitioner's appointments never overlap
"""
from __future__ import annotations

from .data import Practitioner

GRACE = 10   # minutes an appointment may run past rostered finish
STEP = 5     # slot search grid (requested times sit on 5-minute marks)

Interval = tuple[int, int]


def fits(p: Practitioner, calendar: list[Interval], start: int, dur: int) -> bool:
    end = start + dur
    if start < p.start or end > p.finish + GRACE:
        return False
    if p.has_break and start < p.break_end and end > p.break_start:
        return False
    return all(end <= a or start >= b for a, b in calendar)


def nearest_slot(p: Practitioner, calendar: list[Interval], requested: int, dur: int) -> int | None:
    """Earliest feasible start at or after the requested time; failing that, the latest one before it."""
    t = max(requested, p.start)
    while t + dur <= p.finish + GRACE:
        if fits(p, calendar, t, dur):
            return t
        t += STEP
    t = requested - STEP
    while t >= p.start:
        if fits(p, calendar, t, dur):
            return t
        t -= STEP
    return None


class InfeasibleScheduleError(AssertionError):
    pass


def assert_feasible(schedule, practitioners: list[Practitioner]) -> None:
    """Re-check every rule on a finished schedule. Raises InfeasibleScheduleError on any breach."""
    by_id = {p.pid: p for p in practitioners}
    per_prac: dict[str, list[Interval]] = {pid: [] for pid in by_id}
    for a in schedule:
        p = by_id[a.practitioner]
        if a.request.role != p.role:
            raise InfeasibleScheduleError(f"{a.request.rid}: {a.request.role} work given to {p.role} {p.pid}")
        start, end = a.start, a.start + a.request.duration
        if start < p.start or end > p.finish + GRACE:
            raise InfeasibleScheduleError(f"{a.request.rid}: outside {p.pid}'s shift")
        if p.has_break and start < p.break_end and end > p.break_start:
            raise InfeasibleScheduleError(f"{a.request.rid}: booked into {p.pid}'s break")
        per_prac[p.pid].append((start, end))
    for pid, slots in per_prac.items():
        slots.sort()
        for (a1, b1), (a2, _) in zip(slots, slots[1:]):
            if b1 > a2:
                raise InfeasibleScheduleError(f"{pid}: overlapping appointments at {a1} and {a2}")
