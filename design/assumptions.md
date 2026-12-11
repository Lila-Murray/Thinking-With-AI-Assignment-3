# Assumptions to restate

Some points in the early decomposition notes don't match the workbook. The design follows the data.

| Notes say | Data shows | Design uses |
| --- | --- | --- |
| 3 clinic days, 08:00–18:00 | One day (Tue 9 Feb 2027), rosters 08:00–17:00 | One day; Monte Carlo re-draws give the many-day view |
| Urgency drives priority | No urgency column | Walk-ins = semi-urgent, all others routine (proxy, flagged) |
| Targets 30 / 120 / 480 min | Waits are a few minutes; a 480-min wait is longer than the day | Report the share within target, but treat it as secondary to mean and P90 wait |
| Ignore no-shows | Brief requires a no-show probability; Realised sheets give attendance | No-show probability weights planned load; no-show gaps are filled on the day |
| Ignore breaks | Breaks are rostered and protected (clinic rule 3) | Breaks are blocked when planning and float on the day, keeping full length |
| Offered load ρ = 0.88 | 2,055 expected min ÷ 2,310 rostered min ≈ 0.89 (GP 0.92, Nurse 0.77) | Matches; GPs are the bottleneck |
| Ignore patient preferences | PreferredPractitioner is a soft preference (clinic rule 2) | Penalty μ in the planner cost; FCFS honours it first |

Waiting time follows clinic rule 4: time seen minus the later of arrival and scheduled time. Access delay
(scheduled minus requested time) is reported separately.
