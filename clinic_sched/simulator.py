"""Module 5 - Simulate the day (discrete-event, with dispatch). Stage 2 of the system.

The planned schedule is played out with realised outcomes: who attends, when they arrive relative to
their scheduled time, and how long the consultation really takes.

Wait time (clinic rule 4) = time seen - max(arrival time, scheduled time). Non-attenders have no wait.

Dispatch when a practitioner becomes free:
  FCFS      see own patients strictly in scheduled order.
  PROPOSED  pick the highest-scoring ready patient, where candidates are
              * own patients who are ready,
              * "Any GP" patients ready but assigned to a busy GP, if they fit before this
                practitioner's next own booking (no stealing of own time),
              * failing those, own patients who have arrived early, again only if they fit the gap
                (fills no-show holes).

Breaks are protected in the plan. On the day they float: a practitioner first finishes any arrived
patient booked before the break, then takes the full break length. Both methods share this rule.
"""
from __future__ import annotations

from dataclasses import dataclass

from .data import Outcome, Practitioner
from .feasibility import GRACE
from .planner import Appointment, Plan

# Dispatch score weights (PROPOSED only)
W_URGENT = 30.0   # bonus for a semi-urgent patient
W_WAIT = 1.0      # per minute already waited (ageing, prevents starvation)
W_OWN = 5.0       # continuity: patient booked with this practitioner
W_SHORT = 10.0    # shortest-job-first: W_SHORT * 10 / expected duration

END = 10 ** 6


@dataclass
class _Patient:
    appt: Appointment
    arrival: int
    ready: int
    actual: int
    assigned: str


@dataclass(frozen=True)
class Visit:
    rid: str
    planned_practitioner: str
    seen_by: str
    scheduled: int
    arrival: int
    start: int
    end: int
    wait: int


@dataclass
class DayResult:
    method: str
    visits: list[Visit]
    busy: dict[str, int]          # consulting minutes per practitioner
    last_finish: dict[str, int]   # time each practitioner finished their last patient
    no_shows: list[str]
    unseen: list[str]             # attenders the simulation could not serve (should stay empty)


def score(c: _Patient, pid: str, now: int) -> float:
    r = c.appt.request
    return (W_URGENT * (r.urgency == "semi-urgent")
            + W_WAIT * max(0, now - c.ready)
            + W_OWN * (c.assigned == pid)
            + W_SHORT * 10.0 / r.duration)


def simulate_day(plan: Plan, outcomes: dict[str, Outcome], practitioners: list[Practitioner],
                 method: str | None = None, shift_guard: bool = False) -> DayResult:
    """shift_guard=True: a practitioner only takes a pooled patient if the visit is expected to end
    by their rostered finish + GRACE (clinic rule 3). Added after validation found that without it,
    a GP who finishes early (PR2, 16:00) keeps taking pooled patients after their shift."""
    method = (method or plan.method).upper()
    P = {p.pid: p for p in practitioners}

    patients, no_shows = [], []
    for a in plan.appointments:
        o = outcomes[a.request.rid]
        if not o.attends:
            no_shows.append(a.request.rid)
            continue
        arrival = a.start + o.arrival_offset
        patients.append(_Patient(a, arrival, max(arrival, a.start), o.actual_duration, a.practitioner))

    free = {pid: p.start for pid, p in P.items()}
    on_break = {pid: not p.has_break for pid, p in P.items()}   # no break -> treat as already taken
    busy = {pid: 0 for pid in P}
    last_finish = {pid: p.start for pid, p in P.items()}
    waiting = list(patients)
    visits: list[Visit] = []

    guard = 0
    while waiting and min(free.values()) < END:
        guard += 1
        if guard > 200_000:
            raise RuntimeError("simulation did not terminate")
        pid = min(P, key=lambda k: (free[k], k))
        p, now = P[pid], free[pid]
        own = sorted((c for c in waiting if c.assigned == pid), key=lambda c: c.appt.start)

        # Floating break: take it once nothing booked before the break is waiting to be seen.
        if not on_break[pid] and now >= p.break_start:
            if method == "FCFS":
                pre_break_waiting = bool(own) and own[0].appt.start < p.break_start and own[0].ready <= now
            else:
                pre_break_waiting = any(c.appt.start < p.break_start and c.ready <= now for c in own)
            if not pre_break_waiting:
                on_break[pid] = True
                free[pid] = now + p.break_length
                continue

        if method == "FCFS":
            if not own:
                free[pid] = END
                continue
            nxt = own[0]
            if nxt.ready > now:
                t = nxt.ready
                if not on_break[pid] and now < p.break_start < t:
                    t = p.break_start
                free[pid] = t
                continue
            chosen = nxt
        else:
            next_own = min((c.appt.start for c in own if c.appt.start >= now), default=END)

            def poolable(c: _Patient) -> bool:
                return (c.assigned != pid and c.appt.request.role == p.role
                        and not c.appt.request.named_preference and free[c.assigned] > now
                        and now + c.appt.request.duration <= next_own
                        and (not shift_guard or now + c.appt.request.duration <= p.finish + GRACE))

            cands = [c for c in waiting if c.ready <= now and (c.assigned == pid or poolable(c))]
            early = [c for c in own if c.arrival <= now < c.appt.start and now + c.appt.request.duration <= next_own]
            if not on_break[pid] and now >= p.break_start:
                cands = [c for c in cands if c.appt.start < p.break_start]
                early = []
            if not cands:
                cands = early
            if not cands:
                times = [c.ready for c in own] + [c.arrival for c in own]
                times += [c.ready for c in waiting if c.assigned != pid and c.appt.request.role == p.role
                          and not c.appt.request.named_preference]
                future = [t for t in times if t > now]
                t = min(future) if future else END
                if not on_break[pid] and now < p.break_start < t:
                    t = p.break_start
                free[pid] = t
                continue
            chosen = max(cands, key=lambda c: (score(c, pid, now), -c.appt.start))

        start = now
        end = start + chosen.actual
        visits.append(Visit(chosen.appt.request.rid, chosen.assigned, pid, chosen.appt.start,
                            chosen.arrival, start, end, max(0, start - chosen.ready)))
        waiting.remove(chosen)
        busy[pid] += chosen.actual
        last_finish[pid] = end
        free[pid] = end
        # A practitioner parked at END may now have poolable work again.
        for k in P:
            if free[k] == END and any(c.assigned == k for c in waiting):
                free[k] = max(now, P[k].start)

    unseen = [c.appt.request.rid for c in waiting]
    return DayResult(method, visits, busy, last_finish, no_shows, unseen)
