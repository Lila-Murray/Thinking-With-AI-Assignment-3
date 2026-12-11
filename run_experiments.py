"""Module 1 - Experiment harness.

Runs every scenario under FCFS and PROPOSED, asserts feasibility on every schedule, simulates the day,
computes metrics, then runs the Monte Carlo robustness check and a lambda sensitivity sweep.

Usage:
    python run_experiments.py                 # all scenarios, 200 Monte Carlo days
    python run_experiments.py --days 50       # quicker
Outputs go to results/.
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

from clinic_sched.data import SCENARIOS, load_scenario
from clinic_sched.feasibility import assert_feasible
from clinic_sched.metrics import compute_metrics
from clinic_sched.montecarlo import SEED, monte_carlo
from clinic_sched.planner import plan
from clinic_sched.simulator import simulate_day

METHODS = ("FCFS", "PROPOSED")
OUT = Path(__file__).resolve().parent / "results"
TABLE_KEYS = ["scheduled", "unscheduled", "seen", "no_shows", "mean_wait", "p90_wait", "max_wait",
              "mean_access_delay", "util_mean", "util_sd", "util_range", "total_overtime",
              "preference_kept", "reassigned_on_day"]


def run_scenario(name: str, schedules_dir: Path) -> dict[str, dict]:
    scn = load_scenario(name)
    results = {}
    for m in METHODS:
        p = plan(scn.requests, scn.practitioners, m)
        assert_feasible(p.appointments, scn.practitioners)          # asserted on every schedule
        day = simulate_day(p, scn.outcomes, scn.practitioners)
        if day.unseen:
            raise RuntimeError(f"{name}/{m}: attenders never seen: {day.unseen}")
        results[m] = compute_metrics(p, day, scn.practitioners)
        visits = {v.rid: v for v in day.visits}
        with open(schedules_dir / f"schedule_{name}_{m}.csv", "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["RequestID", "Practitioner", "ScheduledMin", "RequestedMin", "ExpectedDuration",
                        "Attended", "SeenBy", "StartMin", "EndMin", "Wait"])
            for a in sorted(p.appointments, key=lambda a: (a.practitioner, a.start)):
                v = visits.get(a.request.rid)
                w.writerow([a.request.rid, a.practitioner, a.start, a.request.requested, a.request.duration,
                            int(v is not None), v.seen_by if v else "", v.start if v else "",
                            v.end if v else "", v.wait if v else ""])
            for r in p.unscheduled:
                w.writerow([r.rid, "UNSCHEDULED", "", r.requested, r.duration, "", "", "", "", ""])
    return results


def lambda_sweep(values=(0, 20, 60)) -> list[dict]:
    scn = load_scenario("Core")
    rows = []
    for lam in values:
        p = plan(scn.requests, scn.practitioners, "PROPOSED", lam=lam)
        met = compute_metrics(p, simulate_day(p, scn.outcomes, scn.practitioners), scn.practitioners)
        rows.append({"lambda": lam, **{k: met[k] for k in ("mean_wait", "p90_wait", "mean_access_delay", "util_sd")}})
    return rows


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=200, help="Monte Carlo days")
    ap.add_argument("--seed", type=int, default=SEED)
    args = ap.parse_args()

    OUT.mkdir(exist_ok=True)
    (OUT / "schedules").mkdir(exist_ok=True)

    all_results = {name: run_scenario(name, OUT / "schedules") for name in SCENARIOS}
    (OUT / "scenario_metrics.json").write_text(json.dumps(all_results, indent=2))

    with open(OUT / "summary.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["scenario", "method", *TABLE_KEYS])
        for name, res in all_results.items():
            for m in METHODS:
                w.writerow([name, m, *[res[m][k] for k in TABLE_KEYS]])

    print(f"{'scenario':<11}{'method':<10}" + "".join(f"{k:>14}" for k in
          ("unsched", "mean_wait", "p90_wait", "max_wait", "access", "util_sd")))
    for name, res in all_results.items():
        for m in METHODS:
            r = res[m]
            print(f"{name:<11}{m:<10}{r['unscheduled']:>14}{r['mean_wait']:>14}{r['p90_wait']:>14}"
                  f"{r['max_wait']:>14}{r['mean_access_delay']:>14}{r['util_sd']:>14}")
        if res["FCFS"]["unscheduled_ids"] or res["PROPOSED"]["unscheduled_ids"]:
            print(f"  unscheduled ({name}): FCFS {res['FCFS']['unscheduled_ids']}  "
                  f"PROPOSED {res['PROPOSED']['unscheduled_ids']}")

    sweep = lambda_sweep()
    (OUT / "lambda_sweep.json").write_text(json.dumps(sweep, indent=2))
    print("\nLambda sweep (Core, PROPOSED):")
    for row in sweep:
        print("  ", row)

    mc = monte_carlo(load_scenario("Core"), n_days=args.days, seed=args.seed)
    (OUT / "monte_carlo.json").write_text(json.dumps(mc, indent=2))
    print(f"\nMonte Carlo, Core requests, {mc['n_days']} days, seed {mc['seed']}:")
    for m in METHODS:
        print(f"  {m:<9}" + "  ".join(f"{k}={v['mean']}" for k, v in mc[m].items()))
    print(f"  share of days PROPOSED mean wait <= FCFS: {mc['share_days_proposed_wait_not_worse']}")


if __name__ == "__main__":
    main()
