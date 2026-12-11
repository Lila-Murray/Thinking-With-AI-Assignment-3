"""Module 4 - Planning (assignment + sequencing). Stage 1 of the system.

Both methods take requests in booking order, because a real clinic must answer each booking
before later ones exist. They differ only in how each request's slot is chosen:

  FCFS      the preferred practitioner's nearest free slot (any eligible practitioner if none)
  PROPOSED  every eligible practitioner is costed:
            |start - requested|  +  LAMBDA * expected_load / available  +  MU if not the named preference
"""
from __future__ import annotations

from dataclasses import dataclass

from .data import Practitioner, Request
from .feasibility import nearest_slot

LAMBDA = 20.0   # weight on load balance (minutes of access delay one full day of load is worth)
MU = 15.0       # penalty, in minutes, for not giving a patient their named practitioner


@dataclass(frozen=True)
class Appointment:
    request: Request
    practitioner: str
    start: int

    @property
    def end(self) -> int:
        return self.start + self.request.duration


@dataclass
class Plan:
    method: str
    appointments: list[Appointment]
    unscheduled: list[Request]


def _eligible(r: Request, practitioners: list[Practitioner]) -> list[Practitioner]:
    return [p for p in practitioners if p.role == r.role]


def plan(requests: list[Request], practitioners: list[Practitioner], method: str,
         lam: float = LAMBDA, mu: float = MU) -> Plan:
    method = method.upper()
    if method not in {"FCFS", "PROPOSED"}:
        raise ValueError(f"unknown method {method}")
    calendar = {p.pid: [] for p in practitioners}
    load = {p.pid: 0.0 for p in practitioners}
    appts, unscheduled = [], []

    for r in sorted(requests, key=lambda q: q.booking_rank):
        eligible = _eligible(r, practitioners)
        best = None  # (cost, start, practitioner)

        if method == "FCFS":
            preferred = [p for p in eligible if p.pid == r.preferred]
            for group in (preferred or eligible, eligible):
                for p in group:
                    s = nearest_slot(p, calendar[p.pid], r.requested, r.duration)
                    if s is not None and (best is None or s < best[1]):
                        best = (s, s, p)
                if best:
                    break
        else:
            for p in eligible:
                s = nearest_slot(p, calendar[p.pid], r.requested, r.duration)
                if s is None:
                    continue
                cost = abs(s - r.requested) + lam * load[p.pid] / p.available
                if r.named_preference and p.pid != r.preferred:
                    cost += mu
                if best is None or cost < best[0]:
                    best = (cost, s, p)

        if best is None:
            unscheduled.append(r)
            continue
        _, s, p = best
        calendar[p.pid].append((s, s + r.duration))
        load[p.pid] += r.duration * (1.0 - r.no_show_prob)   # expected consulting minutes
        appts.append(Appointment(r, p.pid, s))

    return Plan(method, appts, unscheduled)
