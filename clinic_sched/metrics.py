"""Module 6 - Metrics: how a run is judged."""
from __future__ import annotations

from collections import defaultdict

import numpy as np

from .data import SERVICE_TARGET_MIN, Practitioner, Request
from .planner import Plan
from .simulator import DayResult


def _pct(values, q):
    return float(np.percentile(values, q)) if len(values) else 0.0


def compute_metrics(plan: Plan, day: DayResult, practitioners: list[Practitioner]) -> dict:
    waits = [v.wait for v in day.visits]
    req_by_id: dict[str, Request] = {a.request.rid: a.request for a in plan.appointments}
    access = [abs(a.start - a.request.requested) for a in plan.appointments]
    util = {p.pid: day.busy[p.pid] / p.available for p in practitioners}
    overtime = {p.pid: max(0, day.last_finish[p.pid] - p.finish) for p in practitioners}

    within, total = defaultdict(int), defaultdict(int)
    for v in day.visits:
        u = req_by_id[v.rid].urgency
        total[u] += 1
        within[u] += v.wait <= SERVICE_TARGET_MIN[u]

    def by_group(attr: str) -> dict:
        groups = defaultdict(list)
        for v in day.visits:
            groups[getattr(req_by_id[v.rid], attr) or "n/a"].append(v.wait)
        return {g: round(float(np.mean(w)), 2) for g, w in sorted(groups.items())}

    reassigned = sum(v.seen_by != v.planned_practitioner for v in day.visits)
    pref_named = [a for a in plan.appointments if a.request.named_preference]
    pref_kept = sum(a.practitioner == a.request.preferred for a in pref_named)

    u = list(util.values())
    return {
        "scheduled": len(plan.appointments),
        "unscheduled": len(plan.unscheduled),
        "unscheduled_ids": [r.rid for r in plan.unscheduled],
        "seen": len(day.visits),
        "no_shows": len(day.no_shows),
        "unseen": len(day.unseen),
        "mean_wait": round(float(np.mean(waits)), 2) if waits else 0.0,
        "p90_wait": round(_pct(waits, 90), 1),
        "max_wait": max(waits, default=0),
        "mean_access_delay": round(float(np.mean(access)), 1) if access else 0.0,
        "p90_access_delay": round(_pct(access, 90), 1),
        "utilisation": {k: round(v, 3) for k, v in util.items()},
        "util_mean": round(float(np.mean(u)), 3),
        "util_sd": round(float(np.std(u)), 3),
        "util_range": round(max(u) - min(u), 3),
        "overtime_min": overtime,
        "total_overtime": sum(overtime.values()),
        "service_level": {k: round(within[k] / total[k], 3) for k in total},
        "preference_kept": round(pref_kept / len(pref_named), 3) if pref_named else 1.0,
        "reassigned_on_day": reassigned,
        "wait_by_age": by_group("age_band"),
        "wait_by_new_patient": by_group("new_patient"),
        "wait_by_urgency": by_group("urgency"),
    }
