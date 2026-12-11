"""Out-of-sample demand generator for validation.

The planner and dispatch weights were chosen while looking at the Core day, so testing only on Core
demand would flatter the method. This module draws NEW demand days from the generation method the
workbook README states (seed 31101 there; any seed here), so the method is scored on days it never saw.

Stated method (workbook README), reproduced:
  requested time   mixture: 40% N(09:15, 50 min), 30% N(15:45, 40 min), 30% uniform background,
                   rounded to 5 min
  appointment type drawn from ShareOfRequests
  lead time        geometric(p = 0.18), capped at 28 days; walk-ins 0
  no-show prob     type baseline + 0.006 x lead + 0.04 (age 18-34) + 0.05 (new) - 0.03 (walk-in)
                   + N(0, 0.015), clipped to 0.01-0.45

Filled in from the Core sheet's empirical shares (the README does not state them; assumption):
  walk-in share 9.2%, age bands, new-patient share 13.3%, GP preferred-practitioner shares,
  uniform background range 08:00-16:30, walk-ins booked on the day (processed last, in time order).
"""
from __future__ import annotations

import numpy as np

from .data import Practitioner, Request, Scenario

TYPES = {  # type: (expected minutes, role, share, baseline no-show, CV)
    "Brief consult": (10, "GP", 0.18, 0.06, 0.30),
    "Standard consult": (15, "GP", 0.46, 0.08, 0.30),
    "Long consult": (30, "GP", 0.09, 0.07, 0.25),
    "Chronic care review": (40, "GP", 0.05, 0.05, 0.20),
    "Immunisation": (10, "Nurse", 0.12, 0.10, 0.25),
    "Wound care": (20, "Nurse", 0.06, 0.05, 0.25),
    "Health assessment": (30, "Nurse", 0.04, 0.09, 0.20),
}
WALK_IN_SHARE = 0.092
AGE_BANDS = {"55-74": 0.300, "35-54": 0.225, "75+": 0.175, "18-34": 0.158, "0-17": 0.142}
NEW_PATIENT_SHARE = 0.133
GP_PREFERENCE = {"Any GP": 0.327, "PR1": 0.265, "PR4": 0.173, "PR2": 0.122, "PR3": 0.112}
LATEST_REQUEST = 510   # 16:30


def _norm(d: dict) -> np.ndarray:
    p = np.array(list(d.values()), float)
    return p / p.sum()


def _requested_time(rng: np.random.Generator) -> int:
    u = rng.random()
    if u < 0.40:
        t = rng.normal(75, 50)
    elif u < 0.70:
        t = rng.normal(465, 40)
    else:
        t = rng.uniform(0, LATEST_REQUEST)
    return int(np.clip(5 * round(t / 5), 0, LATEST_REQUEST))


def generate_requests(rng: np.random.Generator, n: int = 120, no_show_multiplier: float = 1.0) -> list[Request]:
    names = list(TYPES)
    shares = np.array([TYPES[t][2] for t in names])
    rows = []
    for i in range(n):
        appt = names[rng.choice(len(names), p=shares / shares.sum())]
        dur, role, _, base_ns, _ = TYPES[appt]
        walk_in = rng.random() < WALK_IN_SHARE
        lead = 0 if walk_in else int(min(rng.geometric(0.18), 28))
        age = rng.choice(list(AGE_BANDS), p=_norm(AGE_BANDS))
        new = rng.random() < NEW_PATIENT_SHARE
        if role == "Nurse":
            pref = "PR5"
        else:
            pref = rng.choice(list(GP_PREFERENCE), p=_norm(GP_PREFERENCE))
        p_ns = (base_ns + 0.006 * lead + 0.04 * (age == "18-34") + 0.05 * new - 0.03 * walk_in
                + rng.normal(0, 0.015))
        p_ns = float(np.clip(np.clip(p_ns, 0.01, 0.45) * no_show_multiplier, 0.0, 0.95))
        rows.append(dict(rid=f"G{i + 1:03d}", requested=_requested_time(rng), duration=dur, role=role,
                         preferred=str(pref), no_show_prob=round(p_ns, 3), walk_in=walk_in, lead=lead,
                         age=str(age), new="Y" if new else "N", appt=appt, tie=rng.random()))
    # Booking order: longest lead first (booked earliest); walk-ins book on the day, in time order.
    rows.sort(key=lambda r: (r["walk_in"], -r["lead"] if not r["walk_in"] else r["requested"], r["tie"]))
    return [Request(rid=r["rid"], booking_rank=k, requested=r["requested"], duration=r["duration"],
                    role=r["role"], preferred=r["preferred"], no_show_prob=r["no_show_prob"],
                    urgency="semi-urgent" if r["walk_in"] else "routine",
                    channel="Walk-in" if r["walk_in"] else "Booked", age_band=r["age"],
                    new_patient=r["new"], appt_type=r["appt"])
            for k, r in enumerate(rows)]


def generate_scenario(rng: np.random.Generator, practitioners: list[Practitioner], n: int = 120,
                      no_show_multiplier: float = 1.0, name: str = "Generated") -> Scenario:
    """Requests only; outcomes are drawn separately with montecarlo.draw_outcomes."""
    cv = {t: v[4] for t, v in TYPES.items()}
    return Scenario(name, generate_requests(rng, n, no_show_multiplier), {}, practitioners, cv)
