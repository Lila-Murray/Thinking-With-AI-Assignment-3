import pytest

from clinic_sched.data import Practitioner, Request, load_scenario
from clinic_sched.feasibility import assert_feasible
from clinic_sched.planner import plan

SCENARIOS = ["Core", "HighNoShow", "Absence", "MiniTest"]


@pytest.mark.parametrize("name", SCENARIOS)
@pytest.mark.parametrize("method", ["FCFS", "PROPOSED"])
def test_every_schedule_is_feasible_and_complete(name, method):
    scn = load_scenario(name)
    p = plan(scn.requests, scn.practitioners, method)
    assert_feasible(p.appointments, scn.practitioners)
    # every request is either booked or reported - never silently dropped
    booked = {a.request.rid for a in p.appointments}
    missing = {r.rid for r in p.unscheduled}
    assert booked.isdisjoint(missing)
    assert booked | missing == {r.rid for r in scn.requests}


def test_mini_test_fcfs_matches_hand_trace():
    """First bookings traced by hand: PA/PB work 08:00-10:30, no break."""
    scn = load_scenario("MiniTest")
    got = {a.request.rid: (a.practitioner, a.start) for a in plan(scn.requests, scn.practitioners, "FCFS").appointments}
    assert got["M01"] == ("PA", 0)    # PA requested 08:00, free
    assert got["M02"] == ("PA", 15)   # PA busy 0-15 -> next 5-min mark that fits
    assert got["M03"] == ("PB", 15)   # PB requested 08:15, free
    assert got["M04"] == ("PA", 30)   # Any GP: PA free at 30, PB not until 45 -> earliest wins


def test_absence_reports_unscheduled_requests():
    scn = load_scenario("Absence")
    for m in ("FCFS", "PROPOSED"):
        p = plan(scn.requests, scn.practitioners, m)
        assert len(p.unscheduled) > 0
        assert all(r.role == "GP" for r in p.unscheduled)   # nurse capacity is unchanged


def test_nurse_work_only_goes_to_nurse():
    scn = load_scenario("Core")
    p = plan(scn.requests, scn.practitioners, "PROPOSED")
    for a in p.appointments:
        if a.request.role == "Nurse":
            assert a.practitioner == "PR5"


def test_proposed_cuts_access_delay_on_core():
    scn = load_scenario("Core")
    delay = {m: sum(abs(a.start - a.request.requested) for a in plan(scn.requests, scn.practitioners, m).appointments)
             for m in ("FCFS", "PROPOSED")}
    assert delay["PROPOSED"] < delay["FCFS"]


def test_no_eligible_practitioner_means_unscheduled():
    gp = Practitioner("G", "GP", "GP", 0, 60)
    r = Request("N1", 0, 0, 10, "Nurse", "Any GP", 0.1)
    p = plan([r], [gp], "PROPOSED")
    assert p.appointments == [] and p.unscheduled == [r]


def test_empty_request_list():
    gp = Practitioner("G", "GP", "GP", 0, 60)
    for m in ("FCFS", "PROPOSED"):
        p = plan([], [gp], m)
        assert p.appointments == [] and p.unscheduled == []


def test_unknown_method_rejected():
    with pytest.raises(ValueError):
        plan([], [], "RANDOM")
