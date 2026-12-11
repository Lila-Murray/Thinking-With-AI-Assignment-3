"""Module 2 - Load and validate.

Reads one scenario from the case workbook and returns plain dataclasses.
All times are integer minutes after 08:00 (08:00 = 0), as in the workbook's *Min columns.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd

DEFAULT_WORKBOOK = Path(__file__).resolve().parent.parent / "data" / "SA3_Case1_ClinicAppointments.xlsx"

# Scenario name -> (requests sheet, realised sheet, practitioners sheet)
SCENARIOS = {
    "Core": ("Requests_Core", "Realised_Core", "Practitioners"),
    "HighNoShow": ("Requests_HighNoShow", "Realised_HighNoShow", "Practitioners"),
    "Absence": ("Requests_Core", "Realised_Core", "Practitioners_Absence"),
    "MiniTest": ("Mini_Test", "Mini_Test", None),  # practitioners PA, PB: 08:00-10:30, no break
}

# Stated assumption: the data has no urgency field, so same-day walk-ins are treated as semi-urgent.
SERVICE_TARGET_MIN = {"urgent": 30, "semi-urgent": 120, "routine": 480}


@dataclass(frozen=True)
class Practitioner:
    pid: str
    name: str
    role: str
    start: int
    finish: int
    break_start: int | None = None
    break_end: int | None = None

    @property
    def has_break(self) -> bool:
        return self.break_start is not None and self.break_end is not None and self.break_end > self.break_start

    @property
    def break_length(self) -> int:
        return (self.break_end - self.break_start) if self.has_break else 0

    @property
    def available(self) -> int:
        """Rostered minutes excluding the break (denominator for utilisation, clinic rule 5)."""
        return (self.finish - self.start) - self.break_length


@dataclass(frozen=True)
class Request:
    rid: str
    booking_rank: int            # order the clinic received the request (FCFS order)
    requested: int               # preferred start, minutes after 08:00
    duration: int                # expected duration (planned slot length)
    role: str                    # GP or Nurse
    preferred: str               # practitioner ID or "Any GP"
    no_show_prob: float
    urgency: str = "routine"
    channel: str = ""
    age_band: str = ""
    new_patient: str = ""
    appt_type: str = ""

    @property
    def named_preference(self) -> bool:
        return not self.preferred.startswith("Any")


@dataclass(frozen=True)
class Outcome:
    attends: bool
    arrival_offset: int = 0      # arrival relative to scheduled time (negative = early)
    actual_duration: int = 0


@dataclass
class Scenario:
    name: str
    requests: list[Request]
    outcomes: dict[str, Outcome]
    practitioners: list[Practitioner]
    duration_cv: dict[str, float] = field(default_factory=dict)


class DataValidationError(ValueError):
    pass


def _check(cond: bool, msg: str) -> None:
    if not cond:
        raise DataValidationError(msg)


def _practitioners_from_sheet(df: pd.DataFrame) -> list[Practitioner]:
    df = df.dropna(subset=["PractitionerID"])
    out = []
    for row in df.itertuples(index=False):
        out.append(Practitioner(
            pid=str(row.PractitionerID), name=str(row.Name), role=str(row.Role),
            start=int(row.StartMin), finish=int(row.FinishMin),
            break_start=int(row.BreakStartMin), break_end=int(row.BreakEndMin),
        ))
    return out


def _mini_practitioners() -> list[Practitioner]:
    return [Practitioner("PA", "Practitioner A", "GP", 0, 150), Practitioner("PB", "Practitioner B", "GP", 0, 150)]


def _outcome(row) -> Outcome:
    attends = int(row.Attends) == 1
    if not attends:
        return Outcome(False)
    return Outcome(True, int(row.ArrivalOffset_min), int(row.ActualDuration_min))


def validate(scn: Scenario) -> None:
    ids = [p.pid for p in scn.practitioners]
    _check(len(ids) == len(set(ids)), "duplicate practitioner IDs")
    for p in scn.practitioners:
        _check(p.role in {"GP", "Nurse"}, f"{p.pid}: unknown role {p.role}")
        _check(p.start < p.finish, f"{p.pid}: start must be before finish")
        if p.has_break:
            _check(p.start < p.break_start < p.break_end < p.finish, f"{p.pid}: break outside shift")
    rids = [r.rid for r in scn.requests]
    _check(len(rids) == len(set(rids)), "duplicate request IDs")
    for r in scn.requests:
        _check(r.duration > 0, f"{r.rid}: duration must be positive")
        _check(0.0 <= r.no_show_prob <= 1.0, f"{r.rid}: no-show probability out of range")
        _check(r.role in {"GP", "Nurse"}, f"{r.rid}: unknown role {r.role}")
        _check(r.rid in scn.outcomes, f"{r.rid}: no realised outcome")


def load_scenario(name: str, workbook: str | Path = DEFAULT_WORKBOOK) -> Scenario:
    _check(name in SCENARIOS, f"unknown scenario {name}")
    req_sheet, real_sheet, prac_sheet = SCENARIOS[name]
    book = pd.read_excel(workbook, sheet_name=None)

    types = book["Appointment Types"].dropna(subset=["AppointmentType"])
    cv = dict(zip(types.AppointmentType, types.ActualDurationCV))

    if name == "MiniTest":
        mini = book["Mini_Test"].dropna(subset=["RequestID"])
        requests, outcomes = [], {}
        for rank, row in enumerate(mini.itertuples(index=False)):
            requests.append(Request(
                rid=str(row.RequestID), booking_rank=rank, requested=int(row.RequestedMin),
                duration=int(row.ExpectedDuration_min), role=str(row.EligibleRole),
                preferred=str(row.PreferredPractitioner), no_show_prob=float(row.NoShowProb),
            ))
            outcomes[str(row.RequestID)] = _outcome(row)
        practitioners = _mini_practitioners()
    else:
        req = book[req_sheet].dropna(subset=["RequestID"]).sort_values("BookedAt", kind="stable")
        real = book[real_sheet].dropna(subset=["RequestID"])
        requests = []
        for rank, row in enumerate(req.itertuples(index=False)):
            channel = str(row.BookingChannel)
            requests.append(Request(
                rid=str(row.RequestID), booking_rank=rank, requested=int(row.RequestedMin),
                duration=int(row.ExpectedDuration_min), role=str(row.EligibleRole),
                preferred=str(row.PreferredPractitioner), no_show_prob=float(row.NoShowProb),
                urgency="semi-urgent" if channel == "Walk-in" else "routine",
                channel=channel, age_band=str(row.AgeBand), new_patient=str(row.NewPatient),
                appt_type=str(row.AppointmentType),
            ))
        outcomes = {str(r.RequestID): _outcome(r) for r in real.itertuples(index=False)}
        practitioners = _practitioners_from_sheet(book[prac_sheet])

    scn = Scenario(name, requests, outcomes, practitioners, cv)
    validate(scn)
    return scn
