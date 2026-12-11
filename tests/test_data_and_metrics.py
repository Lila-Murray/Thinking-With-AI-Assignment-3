import dataclasses

import numpy as np
import pytest

from clinic_sched.data import DataValidationError, load_scenario, validate
from clinic_sched.metrics import compute_metrics
from clinic_sched.montecarlo import draw_outcomes, monte_carlo
from clinic_sched.planner import plan
from clinic_sched.simulator import simulate_day


def test_core_loads_expected_shape():
    scn = load_scenario("Core")
    assert len(scn.requests) == 120 and len(scn.practitioners) == 5
    assert [r.booking_rank for r in scn.requests] == list(range(120))
    assert sum(r.urgency == "semi-urgent" for r in scn.requests) == 11      # the walk-ins


def test_absence_roster_drops_pr3():
    assert "PR3" not in {p.pid for p in load_scenario("Absence").practitioners}


def test_validation_rejects_bad_rows():
    scn = load_scenario("MiniTest")
    scn.requests[0] = dataclasses.replace(scn.requests[0], duration=0)
    with pytest.raises(DataValidationError):
        validate(scn)


def test_utilisation_matches_rule_5():
    scn = load_scenario("Core")
    p = plan(scn.requests, scn.practitioners, "FCFS")
    day = simulate_day(p, scn.outcomes, scn.practitioners)
    m = compute_metrics(p, day, scn.practitioners)
    for pr in scn.practitioners:
        assert m["utilisation"][pr.pid] == pytest.approx(day.busy[pr.pid] / pr.available, abs=1e-3)
    assert m["scheduled"] + m["unscheduled"] == 120


def test_monte_carlo_is_reproducible():
    scn = load_scenario("Core")
    assert monte_carlo(scn, n_days=5, seed=1) == monte_carlo(scn, n_days=5, seed=1)


def test_redrawn_outcomes_follow_stated_distributions():
    scn = load_scenario("Core")
    rng = np.random.default_rng(0)
    draws = [draw_outcomes(scn, rng) for _ in range(300)]
    attend_rate = np.mean([o.attends for d in draws for o in d.values()])
    expected = 1 - np.mean([r.no_show_prob for r in scn.requests])
    assert attend_rate == pytest.approx(expected, abs=0.01)
    offsets = [o.arrival_offset for d in draws for o in d.values() if o.attends]
    assert min(offsets) >= -20 and max(offsets) <= 25
    assert np.mean(offsets) == pytest.approx(-4, abs=0.3)
