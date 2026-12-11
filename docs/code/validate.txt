"""Validation of the proposed scheduler against the FCFS baseline.

Design: paired simulation replications. On each simulated day both methods face exactly the same
requests and the same realised outcomes (common random numbers), so the per-day difference
PROPOSED - FCFS isolates the effect of the method. Days are independent draws, so the paired
differences support a bootstrap CI and a Wilcoxon signed-rank test.

Experiments
  E0  the workbook's realised days (Core, HighNoShow, Absence): one day each, descriptive only
  E1  Core demand, 1,000 fresh outcome draws (seed never used during development)
  E2  out-of-sample demand: 500 new demand days from the stated generation method, plus a 2x2
      ablation (planner x dispatcher) and a fairness breakdown
  E3  stress tests on out-of-sample demand: doubled no-shows, Dr Tran absent, 135 requests (overload)

Run:  python validate.py            (about 1-2 minutes)
Writes results/validation.json
"""
from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

import numpy as np
from scipy.stats import wilcoxon

from clinic_sched.data import load_scenario
from clinic_sched.feasibility import assert_feasible
from clinic_sched.generator import generate_scenario
from clinic_sched.metrics import compute_metrics
from clinic_sched.montecarlo import draw_outcomes
from clinic_sched.planner import plan
from clinic_sched.simulator import simulate_day

OUT = Path(__file__).resolve().parent / "results"
METRICS = ["mean_wait", "p90_wait", "max_wait", "mean_access_delay", "util_sd", "total_overtime", "unscheduled"]
# Development used seed 2027 (montecarlo.SEED). Validation seeds are separate and fixed in advance.
SEED_E1, SEED_E2, SEED_E3 = 31102, 31103, 31104
N_E1, N_E2, N_E3 = 1000, 500, 300
N_BOOT = 5000

ARMS = {  # name: (planner, dispatcher, shift_guard)
    "FCFS": ("FCFS", "FCFS", False),
    "PROPOSED": ("PROPOSED", "PROPOSED", False),           # the approach as specified
    "PROPOSED_fixed": ("PROPOSED", "PROPOSED", True),      # + shift-end check on pooled patients
    "planner_only": ("PROPOSED", "FCFS", False),
    "dispatch_only": ("FCFS", "PROPOSED", False),
}
MAIN_ARMS = ("FCFS", "PROPOSED", "PROPOSED_fixed")


def run_day(scn, outcomes, arms=MAIN_ARMS, plans=None, collect=None):
    out = {}
    for arm in arms:
        planner, dispatcher, guard = ARMS[arm]
        p = plans[planner] if plans else plan(scn.requests, scn.practitioners, planner)
        assert_feasible(p.appointments, scn.practitioners)
        day = simulate_day(p, outcomes, scn.practitioners, method=dispatcher, shift_guard=guard)
        assert not day.unseen
        out[arm] = compute_metrics(p, day, scn.practitioners)
        if collect is not None:
            req = {a.request.rid: a for a in p.appointments}
            for v in day.visits:  # noqa: B007
                r = req[v.rid].request
                collect[arm].append((r.age_band, r.new_patient, r.urgency, v.wait,
                                     abs(req[v.rid].start - r.requested)))
    return out


def paired_stats(rows, a="PROPOSED", b="FCFS", rng=None):
    rng = rng or np.random.default_rng(0)
    res = {}
    for k in METRICS:
        x = np.array([r[a][k] for r in rows], float)
        y = np.array([r[b][k] for r in rows], float)
        d = x - y
        boots = rng.choice(d, size=(N_BOOT, len(d)), replace=True).mean(axis=1)
        if np.allclose(d, 0):
            p = 1.0
        else:
            p = float(wilcoxon(x, y, zero_method="zsplit").pvalue)
        res[k] = {
            "vs": f"{a} - {b}",
            b: round(float(y.mean()), 3), a: round(float(x.mean()), 3),
            "diff": round(float(d.mean()), 3),
            "ci95": [round(float(np.percentile(boots, 2.5)), 3), round(float(np.percentile(boots, 97.5)), 3)],
            "rel_pct": round(100 * float(d.mean() / y.mean()), 1) if y.mean() else None,
            "sd_diff": round(float(d.std(ddof=1)), 3),
            "share_better": round(float((d < 0).mean()), 3),
            "share_worse": round(float((d > 0).mean()), 3),
            "wilcoxon_p": p,
        }
    return res


def fairness(collect):
    out = {}
    for arm, rows in collect.items():
        groups = defaultdict(list)
        for age, new, urg, wait, acc in rows:
            groups[f"age {age}"].append((wait, acc))
            groups[f"new patient {new}"].append((wait, acc))
            groups[urg].append((wait, acc))
        out[arm] = {g: {"n": len(v), "mean_wait": round(float(np.mean([w for w, _ in v])), 2),
                        "p90_wait": round(float(np.percentile([w for w, _ in v], 90)), 1),
                        "share_wait_over_15": round(float(np.mean([w > 15 for w, _ in v])), 3),
                        "mean_access_delay": round(float(np.mean([a for _, a in v])), 1)}
                    for g, v in sorted(groups.items())}
    return out


def generator_check(practitioners, n_days=300, seed=999):
    core = load_scenario("Core")

    def stats(reqs):
        return {"expected_minutes": sum(r.duration for r in reqs),
                "gp_minutes": sum(r.duration for r in reqs if r.role == "GP"),
                "mean_no_show": float(np.mean([r.no_show_prob for r in reqs])),
                "walk_ins": sum(r.urgency == "semi-urgent" for r in reqs),
                "median_requested": float(np.median([r.requested for r in reqs])),
                "share_before_noon": float(np.mean([r.requested < 240 for r in reqs]))}
    rng = np.random.default_rng(seed)
    gen = [stats(generate_scenario(rng, practitioners).requests) for _ in range(n_days)]
    return {"core": {k: round(v, 3) for k, v in stats(core.requests).items()},
            "generated_mean": {k: round(float(np.mean([g[k] for g in gen])), 3) for k in gen[0]},
            "generated_p5_p95": {k: [round(float(np.percentile([g[k] for g in gen], q)), 3) for q in (5, 95)]
                                 for k in gen[0]}}


def main():
    OUT.mkdir(exist_ok=True)
    report = {}
    core = load_scenario("Core")
    pracs = core.practitioners
    pracs_absent = load_scenario("Absence").practitioners

    # E0: realised days
    report["E0_realised"] = {}
    for name in ("Core", "HighNoShow", "Absence"):
        scn = load_scenario(name)
        report["E0_realised"][name] = {arm: {k: m[k] for k in METRICS}
                                       for arm, m in run_day(scn, scn.outcomes).items()}

    # E1: Core demand, fresh outcomes
    rng = np.random.default_rng(SEED_E1)
    plans = {m: plan(core.requests, pracs, m) for m in ("FCFS", "PROPOSED")}
    rows = [run_day(core, draw_outcomes(core, rng), plans=plans) for _ in range(N_E1)]
    report["E1_core_demand"] = paired_stats(rows)
    report["E1_core_demand_fixed"] = paired_stats(rows, a="PROPOSED_fixed")

    # E2: out-of-sample demand + ablation + fairness
    rng = np.random.default_rng(SEED_E2)
    collect = defaultdict(list)
    rows = []
    for _ in range(N_E2):
        scn = generate_scenario(rng, pracs)
        rows.append(run_day(scn, draw_outcomes(scn, rng), arms=tuple(ARMS), collect=collect))
    report["E2_new_demand"] = paired_stats(rows)
    report["E2_new_demand_fixed"] = paired_stats(rows, a="PROPOSED_fixed")
    report["E2_ablation"] = {arm: paired_stats(rows, a=arm) for arm in ("planner_only", "dispatch_only")}
    report["E2_fairness"] = fairness({k: collect[k] for k in MAIN_ARMS})

    # E3: stress tests on new demand
    report["E3_stress"] = {}
    for label, kwargs, roster in (("double_no_show", {"no_show_multiplier": 2.0}, pracs),
                                  ("PR3_absent", {}, pracs_absent),
                                  ("overload_135", {"n": 135}, pracs)):
        rng = np.random.default_rng(SEED_E3)
        rows = []
        for _ in range(N_E3):
            scn = generate_scenario(rng, roster, **kwargs)
            rows.append(run_day(scn, draw_outcomes(scn, rng)))
        report["E3_stress"][label] = {"as_specified": paired_stats(rows),
                                      "fixed": paired_stats(rows, a="PROPOSED_fixed")}

    report["generator_check"] = generator_check(pracs)
    report["design"] = {"seeds": {"E1": SEED_E1, "E2": SEED_E2, "E3": SEED_E3, "development": 2027},
                        "days": {"E1": N_E1, "E2": N_E2, "E3": N_E3}, "bootstrap_resamples": N_BOOT}
    (OUT / "validation.json").write_text(json.dumps(report, indent=2))

    def show(title, st, arm="PROPOSED"):
        print(f"\n{title}  [{arm} vs FCFS]")
        print(f"  {'metric':<19}{'FCFS':>9}{'PROP':>9}{'diff':>9}{'95% CI':>20}{'better':>8}{'worse':>8}{'p':>10}")
        for k, s in st.items():
            print(f"  {k:<19}{s['FCFS']:>9}{s[arm]:>9}{s['diff']:>9}{str(s['ci95']):>20}"
                  f"{s['share_better']:>8}{s['share_worse']:>8}{s['wilcoxon_p']:>10.2g}")

    show(f"E1 Core demand, {N_E1} fresh outcome days", report["E1_core_demand"])
    show(f"E1 Core demand, {N_E1} fresh outcome days", report["E1_core_demand_fixed"], "PROPOSED_fixed")
    show(f"E2 New demand, {N_E2} days", report["E2_new_demand"])
    show(f"E2 New demand, {N_E2} days", report["E2_new_demand_fixed"], "PROPOSED_fixed")
    for arm, st in report["E2_ablation"].items():  # each vs FCFS
        print(f"\nE2 ablation {arm}: " + ", ".join(f"{k} diff {s['diff']} {s['ci95']}" for k, s in st.items()))
    for label, st in report["E3_stress"].items():
        show(f"E3 {label}, {N_E3} days", st["as_specified"])
        show(f"E3 {label}, {N_E3} days", st["fixed"], "PROPOSED_fixed")
    print("\nFairness (E2, pooled visits):")
    for arm, g in report["E2_fairness"].items():
        print(f"  {arm}: " + "; ".join(f"{k}: {v['mean_wait']}/{v['p90_wait']}/{v['share_wait_over_15']}" for k, v in g.items()))
    print("\nGenerator check:", json.dumps(report["generator_check"], indent=1))


if __name__ == "__main__":
    main()
