# Validation: proposed scheduler vs FCFS

**The evidence supports the approach for access delay and workload balance, and for a modest cut in typical waits, but only after a flaw in the dispatcher is fixed.** As specified, the approach paid for part of its wait reduction with about 23 extra minutes of overtime a day, mostly Dr Menon working past 16:00. On 500 demand days it had never seen, the fixed version booked patients 19.6 minutes closer to their requested time. It also cut mean wait from 3.9 to 3.1 minutes. It did not reduce worst-case waits.

## Verdict

The verdict below is for the proposed method with the shift-end fix, compared with FCFS on 500 new demand days.

| Claim | Evidence | Strength |
| --- | --- | --- |
| Books patients closer to the time they asked for | Access delay −19.6 min per patient (−35%), 95% CI −20.3 to −18.9; better on 100% of days and in every stress test | Strong |
| Balances practitioners' days | Utilisation SD −0.032 (−28%), CI −0.035 to −0.028; better on 78% of days | Strong |
| Cuts typical waits | Mean wait −0.83 min (3.95 → 3.12), CI −0.93 to −0.72; P90 wait −2.5 min; better on 78% of days | Moderate: consistent, but under a minute |
| Cuts worst-case waits | Max wait +0.3 min, CI −0.6 to +1.3 | Not supported |
| Costs nothing extra | Unscheduled +0.36 requests a day (one more unbooked patient about every 3 days); overtime +2.5 min a day | Small costs, not zero |

**When it holds:** the gains persist with doubled no-shows, with Dr Tran absent and with 12% more demand. Under absence and overload, overtime is actually lower than under FCFS.

**When it fails:**

- **The approach as specified:** without the shift-end fix, overtime rises by 23–33 minutes a day. That cost is large enough to reject the as-specified version.
- **On the Core day's own demand:** with the fix, the mean-wait gain shrinks to −0.05 min (CI −0.11 to +0.01), which is no detectable gain. On any single day the wait benefit can disappear. The access and balance benefits do not.
- **Worst-case waits for routine patients:** the urgency bonus lets walk-ins jump the queue, so the longest waits do not improve. On the high no-show day one booked patient (R100) waited 43 minutes, against a 20-minute maximum under FCFS.

**Recommendation:** adopt the planner and the dispatcher together, with the shift-end guard switched on by default. Report the wait gain as modest, and the main benefit as access and balance.

## Method

**Design: paired simulation replications.** A train/test split does not fit this task, because nothing is being predicted. The question is how the method performs on days it was not designed on. So on every simulated day, both methods get the same requests and the same realised outcomes: who attends, when they arrive and how long each consult takes. The per-day difference (proposed − FCFS) then isolates the effect of the method from the luck of the day.

**Comparator: FCFS**, as named in the brief. It is the clinic's default practice. It books each request in booking order into the preferred practitioner's first free slot, then sees patients in scheduled order. Both methods share the same feasibility rules, floating-break rule and simulator, so only the decision rules differ.

**Arms tested:** FCFS; the proposed method as specified; the proposed method plus a shift-end guard (added after validation found the flaw); and two ablations, planner only and dispatcher only.

| Experiment | What varies | Days | Seed |
| --- | --- | --- | --- |
| E0 Realised days | Workbook's Core, HighNoShow and Absence days | 1 each | n/a |
| E1 Core demand | Fresh outcomes on the Core requests | 1,000 | 31102 |
| E2 New demand | New requests and outcomes from the workbook's stated generation method | 500 | 31103 |
| E3 Stress | E2 with doubled no-shows; Dr Tran absent; 135 requests | 300 each | 31104 |

| Metric | Why it fits |
| --- | --- |
| Mean wait (min) | The brief's target; clinic rule 4 definition |
| P90 wait (min) | A bad but common experience; the mean hides it |
| Max wait (min) | Worst case; where unfairness shows |
| Access delay (min) | Distance from the requested time; the planner's main lever |
| Utilisation SD | The brief's "balanced day"; spread across the five practitioners |
| Overtime (min/day) | Cost to staff; total minutes past rostered finish |
| Unscheduled (requests/day) | Patients not served at all |

**Statistics:** each comparison reports the mean paired difference with a 95% bootstrap confidence interval (5,000 resamples of days). It also gives the Wilcoxon signed-rank test and the share of days on which the proposed method was better or worse. With hundreds of simulated days, small effects reach significance easily, so the conclusions rest on effect sizes and CIs, not p-values.

## Results

### Main comparison: 500 new demand days (E2)

Difference = proposed − FCFS, with 95% CI. Negative is better for every metric.

| Metric | FCFS | Proposed as specified | Difference | Proposed + fix | Difference | Days better (fix) |
| --- | --- | --- | --- | --- | --- | --- |
| Mean wait (min) | 3.95 | 3.01 | −0.94 \[−1.05, −0.83\] | 3.12 | −0.83 \[−0.93, −0.72\] | 78% |
| P90 wait (min) | 12.76 | 9.98 | −2.79 \[−3.16, −2.41\] | 10.28 | −2.48 \[−2.86, −2.11\] | 72% |
| Max wait (min) | 26.21 | 26.28 | +0.06 \[−0.89, +1.04\] | 26.53 | +0.32 \[−0.63, +1.28\] | 45% |
| Access delay (min) | 55.57 | 35.93 | −19.64 \[−20.32, −18.95\] | 35.93 | −19.64 \[−20.32, −18.95\] | 100% |
| Utilisation SD | 0.114 | 0.084 | −0.029 \[−0.033, −0.026\] | 0.082 | −0.032 \[−0.035, −0.028\] | 78% |
| Overtime (min/day) | 49.7 | 73.2 | +23.5 \[+21.1, +25.8\] | 52.2 | +2.5 \[+0.9, +4.1\] | 44% |
| Unscheduled (per day) | 1.54 | 1.91 | +0.36 \[+0.28, +0.45\] | 1.91 | +0.36 \[+0.28, +0.45\] | 2% (worse on 23%) |

Wilcoxon p < 0.01 for every row except max wait (p = 0.25 as specified, 0.63 with the fix).

### Robustness: proposed + fix vs FCFS across conditions

| Condition | Days | Mean wait | P90 wait | Access delay | Utilisation SD | Overtime | Unscheduled |
| --- | --- | --- | --- | --- | --- | --- | --- |
| E1 Core demand | 1,000 | −0.05 \[−0.11, +0.01\] | −0.33 \[−0.56, −0.10\] | −21.0 | −0.001 \[−0.003, 0.000\] | +5.2 \[+4.3, +6.2\] | 0 |
| E2 New demand | 500 | −0.83 \[−0.93, −0.72\] | −2.48 \[−2.86, −2.11\] | −19.6 | −0.032 \[−0.035, −0.028\] | +2.5 \[+0.9, +4.1\] | +0.36 |
| E3 Doubled no-shows | 300 | −0.66 \[−0.77, −0.55\] | −2.07 \[−2.49, −1.66\] | −19.1 | −0.025 \[−0.030, −0.021\] | +3.3 \[+1.2, +5.4\] | +0.24 |
| E3 Dr Tran absent | 300 | −0.56 \[−0.73, −0.40\] | −1.82 \[−2.46, −1.21\] | −19.0 | −0.010 \[−0.014, −0.007\] | −5.0 \[−7.0, −3.1\] | +0.31 |
| E3 Overload, 135 requests | 300 | −0.84 \[−1.00, −0.69\] | −2.26 \[−2.82, −1.72\] | −20.1 | −0.015 \[−0.018, −0.011\] | −3.2 \[−5.4, −1.0\] | +0.73 |

The Core demand result is the weakest. As specified, the method did cut mean wait on Core demand (−0.21 \[−0.27, −0.15\]), but it added 33.1 min of overtime a day \[31.7, 34.4\] and 2.7 min to the max wait \[2.0, 3.3\]. Access delay on Core demand has no CI because the plan does not change when only outcomes are redrawn.

**Realised days (E0, one day each, descriptive only).** On the Core day, FCFS → proposed + fix took mean wait from 1.88 to 1.24 min, access delay from 61.8 to 40.8 min and overtime from 37 to 40 min. As specified, overtime was 87 min. On the HighNoShow day, mean wait was 2.24 vs 2.23 min, but the max wait was 43 min (R100) vs 20 under FCFS.

### Ablation: which part does the work (E2, vs FCFS)

| Arm | Mean wait | P90 wait | Max wait | Access delay | Utilisation SD | Overtime |
| --- | --- | --- | --- | --- | --- | --- |
| Planner only | −0.44 \[−0.55, −0.34\] | −1.32 \[−1.71, −0.92\] | −1.19 \[−1.97, −0.43\] | −19.6 | −0.026 | +4.2 \[+2.6, +5.8\] |
| Dispatcher only | −0.62 \[−0.70, −0.54\] | −1.86 \[−2.17, −1.56\] | +1.45 \[+0.69, +2.25\] | 0 | −0.017 | +0.3 \[−1.0, +1.6\] |

The planner delivers all of the access gain and most of the balance gain, and it also trims the worst waits. The dispatcher delivers the larger share of the typical-wait gain, but it lengthens the worst waits, because the urgency bonus moves walk-ins ahead. The overtime problem appears only when the two are combined: pooled "Any GP" patients went to Dr Menon after his 16:00 finish. His overtime rose from 14 to 40 min a day.

### Fairness (E2, all visits pooled across 500 days)

P90 is in whole minutes because waits are recorded in whole minutes. Visit counts are for the proposed + fix arm; FCFS counts differ by under 1%.

| Group | Visits | Mean wait FCFS | Mean wait proposed + fix | P90 FCFS | P90 proposed + fix | > 15 min FCFS | > 15 min proposed + fix |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Age 0–17 | 7,497 | 3.91 | 3.08 | 13 | 10 | 6.9% | 4.4% |
| Age 18–34 | 7,930 | 4.06 | 3.13 | 13 | 11 | 7.3% | 4.5% |
| Age 35–54 | 11,903 | 3.98 | 3.16 | 13 | 10 | 7.2% | 4.6% |
| Age 55–74 | 15,880 | 3.89 | 3.11 | 13 | 10 | 6.5% | 4.5% |
| Age 75+ | 9,072 | 3.98 | 3.20 | 13 | 11 | 6.8% | 4.6% |
| New patient | 6,634 | 3.98 | 3.07 | 13 | 10 | 7.0% | 4.4% |
| Returning patient | 45,648 | 3.95 | 3.14 | 13 | 11 | 6.9% | 4.6% |
| Walk-in (semi-urgent) | 4,701 | 4.35 | 2.86 | 14 | 10 | 8.1% | 3.3% |
| Booked (routine) | 47,581 | 3.91 | 3.16 | 13 | 11 | 6.7% | 4.7% |

No age band or patient type is worse off on average. Mean waits across age bands span 0.12 min with the fix (3.08–3.20) and 0.17 min under FCFS (3.89–4.06). Walk-ins gain most once they arrive, by design. The cost falls on individual routine patients in the tail, not on any group's average.

Walk-ins get worse slots, though: their mean access delay is 110 min (proposed) and 124 min (FCFS), against 30 min for booked patients under the proposed method. They book on the day and get the slots that are left, so the group the urgency proxy is meant to protect ends up furthest from its requested time.

## Checks and limitations

| Issue | Risk to the comparison | How it was handled |
| --- | --- | --- |
| Tuning on test data (leakage) | The weights and λ were chosen while looking at the Core day and development seed 2027 | Validation seeds 31102–31104 were fixed in advance and never used in development. E2 and E3 use demand days the method never saw. The gain is larger on unseen demand than on Core, so there is no sign of overfitting to Core. |
| Fix added after seeing results | The shift-end guard was designed in response to E2 | It enforces an existing clinic rule (rule 3) and has no tuned parameter. Both versions are reported. |
| One real day (n = 1) | The realised sheets cannot support inference | Used as descriptive only; inference comes from simulated days |
| Simulation circularity | Simulated days come from the same model that generated the dataset | The results show the method works under the stated model, not in a real clinic. |
| Generator fidelity | New demand days might not resemble the clinic | 300 generated days vs Core: expected minutes 2,039 vs 2,055, mean no-show 0.116 vs 0.111, walk-ins 11.2 vs 11. GP load is a little lower (1,612 vs 1,685 min), so Core sits at the busy end of the range. The overload test covers heavier days. |
| Missing values | Blank cells in the realised sheet | All 21 blanks are no-shows (120 requests − 99 attendances). They are treated as non-attendance; nothing is imputed. |
| Small groups | Walk-ins are 9% of requests, about 11 a day | Fairness figures pool all visits across 500 days. |
| Multiple comparisons and cheap significance | 7 metrics × several experiments; large simulated N | Conclusions rest on effects whose CIs sit far from zero. A borderline result (E1 mean wait with the fix, p = 0.10) is reported as no detectable effect. |

**Limitations**

- **Simple patient behaviour:** "Any GP" patients accept any GP, arrival times don't respond to waits, and there are no late cancellations.
- **Urgency is a proxy:** walk-ins stand in for urgency, because the data has no triage field.
- **Overtime measure:** overtime only counts the last finish past the roster. A delayed break is not counted.
- **One clinic layout:** only one configuration, five practitioners on fixed shifts, was tested.
- **A real trial would be slow:** detecting the 0.8-minute wait gain in a live clinic, where the same day can't be run both ways, needs about 49 days per method for 80% power. The access-delay gain would show up within days.

## Which scenario each headline figure comes from

| Figure | Value | Scenario |
| --- | --- | --- |
| Access delay cut | 21.0 min (61.8 → 40.8) | Core realised day (E0); identical under Core-demand Monte Carlo (E1) |
| Access delay cut | 19.6 min, −35% (CI 18.9–20.3) | 500 new demand days (E2), the out-of-sample result |
| Mean wait | 3.95 → 3.12 min (−0.83, CI −0.93 to −0.72) | E2, proposed + fix |
| Utilisation spread | −28% (SD 0.114 → 0.082) | E2, proposed + fix |
| Wait gain disappears | −0.05 min (CI −0.11 to +0.01) | Core demand, 1,000 simulated days (E1), proposed + fix |
| Mean wait, realised Core day | 1.88 → 1.24 min | E0, proposed + fix (n = 1) |
| Overtime from the defect | +23.5 min/day (E2), +33.1 min/day (E1) | Proposed as specified |
| Overtime with the fix | +2.5 min/day (CI 0.9–4.1) | E2 |
| 43-min wait (R100) | 43 vs 20 min max under FCFS | HighNoShow realised day (E0) |
| Live trial length | About 49 days per method | Estimate from E2 day-to-day spread, unpaired |

## Reproduce

From the repository root, run `python validate.py`. It takes about one minute and writes every number above to `results/validation.json`. The 45 tests include one for the shift-end guard; run them with `python -m pytest`.

| File | Role |
| --- | --- |
| `validate.py` | Paired experiments E0–E3, bootstrap CIs, Wilcoxon tests, ablation, fairness, generator check |
| `clinic_sched/generator.py` | New demand days from the workbook's stated generation method; the shares it fills in are taken from the Core sheet |
| `clinic_sched/simulator.py` | `shift_guard=True` turns on the fix |
| `results/validation.json` | All results |
