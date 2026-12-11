# Thinking With AI — Skills Assignment 3

**Case 1: Clinic appointment scheduling** (ENAI11-100, Bond Business School)

A small clinic (Seabreeze Family Medical, fictional) wants to cut patient waiting time while keeping each
practitioner's day balanced. This repository holds the algorithm design, the Python prototype and the
validation against a naive first-come-first-served (FCFS) baseline.

## Repository layout

| Path | Contents |
| --- | --- |
| `design/` | Problem framing inputs, pseudocode (by module) and flowchart, produced before any code |
| `design/pseudocode/` | One file per module of the decomposition |
| `design/flowchart/` | System flowchart (PNG for reports, SVG source) |
| `clinic_sched/` | The prototype: one Python module per pseudocode module |
| `run_experiments.py` | Experiment harness (module 1): runs everything, writes `results/` |
| `tests/` | pytest suite (44 tests) |
| `results/` | Metrics per scenario, per-appointment schedules, lambda sweep, Monte Carlo summary |
| `docs/` | Interactive project page (`index.html`, live at https://lila-murray.github.io/Thinking-With-AI-Assignment-3/), validation report (`VALIDATION.md`) and exported git commit log |
| `validate.py` | Validation harness: paired experiments E0–E3 against FCFS |

| Pseudocode module | Python |
| --- | --- |
| 1 Experiment harness | `run_experiments.py` |
| 2 Load and validate | `clinic_sched/data.py` |
| 3 Feasibility rules | `clinic_sched/feasibility.py` |
| 4 Planning | `clinic_sched/planner.py` |
| 5 Simulate the day | `clinic_sched/simulator.py` |
| 6 Metrics | `clinic_sched/metrics.py` |
| 7 Monte Carlo | `clinic_sched/montecarlo.py` |

## Running it

```bash
pip install -r requirements.txt
python run_experiments.py          # all scenarios + 200-day Monte Carlo (about 2 s)
python -m pytest                   # 44 tests
```

## Results (single realised day from the workbook)

Waits and access delay are in minutes. Access delay = |scheduled − requested time|.
Utilisation SD = spread of practitioner utilisation (lower = more balanced).

| Scenario | Method | Unscheduled | Mean wait | P90 wait | Max wait | Mean access delay | Utilisation SD |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Core | FCFS | 1 | 1.88 | 6.6 | 13 | 61.8 | 0.060 |
| Core | Proposed | 1 | 1.12 | 4.3 | 9 | 40.8 | 0.040 |
| HighNoShow | FCFS | 1 | 2.24 | 8.0 | 20 | 61.8 | 0.049 |
| HighNoShow | Proposed | 1 | 2.23 | 7.0 | 43 | 38.5 | 0.052 |
| Absence | FCFS | 15 | 1.48 | 6.0 | 10 | 53.7 | 0.042 |
| Absence | Proposed | 15 | 1.18 | 5.0 | 9 | 41.8 | 0.078 |
| MiniTest | FCFS | 0 | 0.00 | 0.0 | 0 | 11.2 | 0.267 |
| MiniTest | Proposed | 0 | 0.70 | 0.7 | 7 | 2.5 | 0.033 |

Monte Carlo (Core requests, 200 re-drawn days, seed 2027), mean per day:

| Method | Mean wait | P90 wait | Max wait | Access delay | Utilisation SD | Total overtime |
| --- | --- | --- | --- | --- | --- | --- |
| FCFS | 3.27 | 10.69 | 24.3 | 61.8 | 0.073 | 60.8 |
| Proposed | 3.05 | 10.11 | 26.2 | 40.8 | 0.069 | 96.7 |

The proposed method's mean wait was no worse than FCFS on 56.5% of days.

What the numbers say:

- The biggest gain is access delay: patients are booked about 21 minutes closer to the time they asked for.
- Typical waits (mean, P90) are slightly lower; the worst-case wait is not. On the high no-show day a
  walk-in's urgency bonus pushed a booked nurse patient to a 43-minute wait (R100), a fairness trade-off.
- Overtime rises (about 97 vs 61 minutes a day across the five practitioners), because tighter packing
  near requested times leaves less slack late in the day.
- With Dr Tran absent, both methods leave 15 GP requests unscheduled and report them by ID.
- Every schedule passes the feasibility assertion (skill, shift, break, no overlap).

## Validation

The full validation against FCFS (method, results tables with 95% CIs, robustness, ablation, fairness by group, checks and verdict) is in [docs/VALIDATION.md](docs/VALIDATION.md). In short: on 500 unseen demand days, the proposed method with the shift-end fix books patients 19.6 min closer to their requested time (−35%), balances practitioner load (utilisation SD −28%) and cuts mean wait by 0.83 min (3.95 → 3.12). It does not reduce worst-case waits. The method as originally specified added about 23 min of overtime a day, because a GP finishing at 16:00 kept taking pooled patients after the shift ended. Run `python validate.py` to reproduce.

## Data

`SA3_Case1_ClinicAppointments.xlsx` (course-supplied synthetic data, NumPy seed 31101): one clinic day,
120 requests, 5 practitioners, plus high no-show and practitioner-absence variants.

## AI use

AI tools (Claude) were used in producing the design documents. Every use is recorded in the AI
collaboration log submitted with the report.
