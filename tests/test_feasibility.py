import pytest

from clinic_sched.data import Practitioner, Request
from clinic_sched.feasibility import GRACE, InfeasibleScheduleError, assert_feasible, fits, nearest_slot
from clinic_sched.planner import Appointment

DOC = Practitioner("D1", "Doc", "GP", start=0, finish=120, break_start=60, break_end=75)


def req(rid="X", dur=15, role="GP", requested=0):
    return Request(rid, 0, requested, dur, role, "Any GP", 0.1)


def test_fits_inside_shift():
    assert fits(DOC, [], 0, 15)
    assert not fits(DOC, [], -5, 15)


def test_grace_allows_short_overrun_only():
    assert fits(DOC, [], 120 - 15 + GRACE, 15)        # ends exactly at finish + GRACE
    assert not fits(DOC, [], 120 - 15 + GRACE + 5, 15)


def test_break_is_protected():
    assert not fits(DOC, [], 50, 15)    # would run into the break
    assert not fits(DOC, [], 65, 5)     # inside the break
    assert fits(DOC, [], 45, 15)        # ends exactly as the break starts
    assert fits(DOC, [], 75, 15)        # starts exactly as the break ends


def test_no_overlap():
    cal = [(10, 25)]
    assert not fits(DOC, cal, 20, 10)
    assert fits(DOC, cal, 25, 10)


def test_nearest_slot_searches_forward_then_back():
    cal = [(30, 60), (75, 135)]   # day full after 30 apart from 0-30
    assert nearest_slot(DOC, cal, 40, 15) == 15    # nothing forward, latest earlier slot
    assert nearest_slot(DOC, [], 50, 15) == 75     # jumps over the break
    assert nearest_slot(DOC, [(0, 120)], 0, 15) is None


def test_assert_feasible_catches_each_rule():
    nurse = Practitioner("N1", "Nurse", "Nurse", 0, 120)
    with pytest.raises(InfeasibleScheduleError):
        assert_feasible([Appointment(req(role="GP"), "N1", 0)], [nurse])          # skill
    with pytest.raises(InfeasibleScheduleError):
        assert_feasible([Appointment(req(), "D1", 55)], [DOC])                   # break
    with pytest.raises(InfeasibleScheduleError):
        assert_feasible([Appointment(req("A"), "D1", 0), Appointment(req("B"), "D1", 10)], [DOC])  # overlap
    with pytest.raises(InfeasibleScheduleError):
        assert_feasible([Appointment(req(dur=30), "D1", 110)], [DOC])            # past finish + grace
