import pytest

from clinic_sched.data import Outcome, Practitioner, Request, load_scenario
from clinic_sched.planner import Appointment, Plan, plan
from clinic_sched.simulator import simulate_day

DOC = Practitioner("D1", "Doc", "GP", 0, 120)


def req(rid, requested, dur=15, pref="D1", channel="Phone"):
    return Request(rid, 0, requested, dur, "GP", pref, 0.1,
                   urgency="semi-urgent" if channel == "Walk-in" else "routine", channel=channel)


def one_doc_plan(*appts):
    return Plan("FCFS", list(appts), [])


@pytest.mark.parametrize("method", ["FCFS", "PROPOSED"])
def test_overrun_becomes_next_patients_wait(method):
    a, b = req("A", 0), req("B", 15)
    p = Plan(method, [Appointment(a, "D1", 0), Appointment(b, "D1", 15)], [])
    out = {"A": Outcome(True, 0, 25), "B": Outcome(True, 0, 15)}     # A overruns by 10
    day = simulate_day(p, out, [DOC])
    waits = {v.rid: v.wait for v in day.visits}
    assert waits == {"A": 0, "B": 10}


def test_wait_counts_from_later_of_arrival_and_schedule():
    a = req("A", 30)
    day = simulate_day(one_doc_plan(Appointment(a, "D1", 30)), {"A": Outcome(True, -10, 15)}, [DOC])
    assert day.visits[0].start == 30 and day.visits[0].wait == 0    # early arrival is not waiting
    day = simulate_day(one_doc_plan(Appointment(a, "D1", 30)), {"A": Outcome(True, 12, 15)}, [DOC])
    assert day.visits[0].start == 42 and day.visits[0].wait == 0    # late arrival is not waiting either


def test_no_show_has_no_wait_and_leaves_idle_time():
    a, b = req("A", 0), req("B", 15)
    p = one_doc_plan(Appointment(a, "D1", 0), Appointment(b, "D1", 15))
    day = simulate_day(p, {"A": Outcome(False), "B": Outcome(True, 0, 15)}, [DOC])
    assert day.no_shows == ["A"]
    assert [v.rid for v in day.visits] == ["B"]
    assert day.busy["D1"] == 15


def test_proposed_fills_no_show_gap_with_early_arrival():
    a, b = req("A", 0, dur=15), req("B", 30, dur=15)
    p = Plan("PROPOSED", [Appointment(a, "D1", 0), Appointment(b, "D1", 30)], [])
    out = {"A": Outcome(False), "B": Outcome(True, -25, 15)}       # B arrives at 5, slot 0-15 is empty
    day = simulate_day(p, out, [DOC])
    assert day.visits[0].start < 30                                 # seen early, gap used
    fcfs = simulate_day(Plan("FCFS", p.appointments, []), out, [DOC])
    assert fcfs.visits[0].start == 30                               # FCFS waits for the booked time


def test_break_floats_but_keeps_full_length():
    doc = Practitioner("D1", "Doc", "GP", 0, 120, break_start=30, break_end=45)
    a, b = req("A", 15), req("B", 45)
    p = Plan("FCFS", [Appointment(a, "D1", 15), Appointment(b, "D1", 45)], [])
    out = {"A": Outcome(True, 0, 25), "B": Outcome(True, 0, 15)}    # A runs to 40, past break start
    day = simulate_day(p, out, [doc])
    b_visit = next(v for v in day.visits if v.rid == "B")
    assert b_visit.start == 40 + 15                                 # full 15-min break taken after A


@pytest.mark.parametrize("name", ["Core", "HighNoShow", "Absence", "MiniTest"])
@pytest.mark.parametrize("method", ["FCFS", "PROPOSED"])
def test_every_attender_is_seen_once(name, method):
    scn = load_scenario(name)
    p = plan(scn.requests, scn.practitioners, method)
    day = simulate_day(p, scn.outcomes, scn.practitioners)
    attenders = {a.request.rid for a in p.appointments if scn.outcomes[a.request.rid].attends}
    seen = [v.rid for v in day.visits]
    assert day.unseen == []
    assert sorted(seen) == sorted(attenders)
    assert all(v.wait >= 0 for v in day.visits)


@pytest.mark.parametrize("method", ["FCFS", "PROPOSED"])
def test_a_practitioner_never_sees_two_patients_at_once(method):
    scn = load_scenario("Core")
    day = simulate_day(plan(scn.requests, scn.practitioners, method), scn.outcomes, scn.practitioners)
    for p in scn.practitioners:
        vs = sorted((v for v in day.visits if v.seen_by == p.pid), key=lambda v: v.start)
        assert all(x.end <= y.start for x, y in zip(vs, vs[1:]))


def test_named_preference_patients_are_not_pooled():
    scn = load_scenario("Core")
    day = simulate_day(plan(scn.requests, scn.practitioners, "PROPOSED"), scn.outcomes, scn.practitioners)
    named = {r.rid for r in scn.requests if r.named_preference}
    assert all(v.seen_by == v.planned_practitioner for v in day.visits if v.rid in named)


def test_shift_guard_stops_pooling_after_shift_end():
    """Validation finding: without the guard an early-finishing GP keeps taking pooled patients."""
    early = Practitioner("E", "Early GP", "GP", 0, 60)      # finishes at 60
    late = Practitioner("L", "Late GP", "GP", 0, 200)
    a = Request("A", 0, 0, 60, "GP", "PR-L", 0.1)            # keeps L busy 0-60 (named, not poolable)
    b = Request("B", 1, 55, 30, "GP", "Any GP", 0.1)         # Any GP, booked with L at 60
    p = Plan("PROPOSED", [Appointment(a, "L", 0), Appointment(b, "L", 60)], [])
    out = {"A": Outcome(True, 0, 120), "B": Outcome(True, 0, 30)}   # A overruns, so L is busy until 120
    loose = simulate_day(p, out, [early, late])
    guarded = simulate_day(p, out, [early, late], shift_guard=True)
    seen_by = lambda d: next(v.seen_by for v in d.visits if v.rid == "B")
    assert seen_by(loose) == "E"            # pooled to the early GP, ending at 90 > 60 + GRACE
    assert seen_by(guarded) == "L"          # guard keeps it with the GP whose shift allows it
