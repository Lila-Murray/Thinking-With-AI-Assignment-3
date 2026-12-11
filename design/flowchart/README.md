# Flowchart

![Clinic scheduling flowchart](clinic_scheduling_flowchart.png)

The same loop runs for every scenario (Core, HighNoShow, Absence, Mini_Test) under both methods. The two
pink boxes are the only steps where FCFS and the proposed method differ.

| Colour | Meaning |
| --- | --- |
| Purple | Setup / experiment harness |
| Blue | Stage 1 step (planning) |
| Green | Stage 2 step (day simulation) |
| Orange | Decision |
| Pink | Where the methods differ |
| Red | Exception (unscheduled request) |
| Teal | Output |

Files: `clinic_scheduling_flowchart.png` (high resolution, for the report) and
`clinic_scheduling_flowchart.svg` (editable source).
