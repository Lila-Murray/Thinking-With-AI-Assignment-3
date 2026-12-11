"""Module 7 - Monte Carlo robustness.

The Realised sheets are one possible day. Here outcomes are re-drawn many times from the workbook's
stated generation method, and both methods face the same draw each day:
  attends  ~ Bernoulli(1 - NoShowProb)
  offset   ~ round(Normal(-4, 6)) clipped to [-20, 25]
  duration ~ Lognormal with mean = expected duration and CV from 'Appointment Types'
"""
from __future__ import annotations

import numpy as np

from .data import Outcome, Scenario
from .metrics import compute_metrics
from .planner import plan
from .simulator import simulate_day

SEED = 2027
SUMMARY_KEYS = ["mean_wait", "p90_wait", "max_wait", "mean_access_delay", "util_mean", "util_sd",
                "total_overtime"]


def draw_outcomes(scn: Scenario, rng: np.random.Generator) -> dict[str, Outcome]:
    out = {}
    for r in scn.requests:
        if rng.random() < r.no_show_prob:
            out[r.rid] = Outcome(False)
            continue
        offset = int(np.clip(round(rng.normal(-4, 6)), -20, 25))
        cv = scn.duration_cv.get(r.appt_type, 0.25)
        sigma2 = np.log(1 + cv * cv)
        dur = rng.lognormal(np.log(r.duration) - sigma2 / 2, np.sqrt(sigma2))
        out[r.rid] = Outcome(True, offset, max(1, int(round(dur))))
    return out


def monte_carlo(scn: Scenario, n_days: int = 200, seed: int = SEED,
                methods=("FCFS", "PROPOSED")) -> dict[str, dict[str, dict[str, float]]]:
    rng = np.random.default_rng(seed)
    plans = {m: plan(scn.requests, scn.practitioners, m) for m in methods}
    samples = {m: {k: [] for k in SUMMARY_KEYS} for m in methods}
    wins = 0
    for _ in range(n_days):
        outcomes = draw_outcomes(scn, rng)
        day_mean = {}
        for m in methods:
            met = compute_metrics(plans[m], simulate_day(plans[m], outcomes, scn.practitioners), scn.practitioners)
            for k in SUMMARY_KEYS:
                samples[m][k].append(met[k])
            day_mean[m] = met["mean_wait"]
        wins += day_mean["PROPOSED"] <= day_mean["FCFS"]
    summary = {
        m: {k: {"mean": round(float(np.mean(v)), 3), "sd": round(float(np.std(v)), 3),
                "p5": round(float(np.percentile(v, 5)), 3), "p95": round(float(np.percentile(v, 95)), 3)}
            for k, v in samples[m].items()}
        for m in methods
    }
    summary["share_days_proposed_wait_not_worse"] = round(wins / n_days, 3)
    summary["n_days"] = n_days
    summary["seed"] = seed
    return summary
