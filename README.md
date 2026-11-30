# Service Desk Queue Recovery Simulator

**[Open the interactive Service Desk Capacity Lab](https://jintkim12.github.io/service-desk-queue-recovery-simulator/).** Compare two dispatch policies across 45 scenarios with 1–5 analysts, three arrival patterns and three handling-time levels. Inspect the queue through the shift, compare response targets by priority, and download filtered ticket evidence as CSV. The standalone [dashboard](index.html) uses the same simulation engine as the command line. Rebuild it with `python -B build_demo.py`.

When a morning surge hits a three-person service desk, which ticket should the next available analyst take? This Python project replays the same synthetic service day twice. One policy takes requests in arrival order. The other takes the waiting request with the earliest first-response deadline.

**[Read the one-page policy comparison (PDF)](Queue-Policy-Comparison.pdf)** or inspect [the dispatch trace](dispatch-trace.csv) behind each number. Download [the HTML report](report.html) to explore the full service day in a browser.

## Reference run

The fixture includes 76 requests, 23 of which arrive between 10 and 11 a.m. Both replays use the same three analysts and 1,300 minutes of handling time. No additional capacity is introduced.

| First substantive response | Arrival order | Earliest deadline |
| --- | ---: | ---: |
| All tickets inside target | 57/76 (75.0%) | 70/76 (92.1%) |
| P1 inside 15 minutes | 1/8 | 7/8 |
| P2 inside 45 minutes | 12/24 | 23/24 |
| P3 inside 120 minutes | 44/44 | 40/44 |
| P3 wait, 90th percentile | 71 minutes | 118 minutes |

Both policies finished the last ticket at 16:50. The decision changes who gets service first. A pilot of earliest-deadline dispatch should track the oldest routine request along with urgent response compliance. These figures describe a simulation and do not measure workplace performance.

## Reproduce

### Does the decision change with staffing?

The same 76 tickets produce a different answer on a short-staffed day. The table counts tickets whose first substantive response met its deadline.

| Analysts | Arrival order | Earliest deadline | P1 on time under earliest deadline | P3 on time under earliest deadline |
| ---: | ---: | ---: | ---: | ---: |
| 2 | 22/76 | 17/76 | 5/8 | 8/44 |
| 3 | 57/76 | 70/76 | 7/8 | 40/44 |
| 4 | 66/76 | 76/76 | 8/8 | 44/44 |

With two analysts, deadline ordering still improves urgent response (5/8 versus 1/8), but costs five on-time responses overall. With four, every ticket meets its deadline under that rule. This comparison holds ticket arrivals and service times fixed. It makes the staffing tradeoff visible on this one synthetic day. Run `python -B compare_staffing.py` to reproduce all six comparisons, including routine-ticket P90 wait.

### Run the base scenario

Run the following commands from this directory with Python 3.9 or newer. The standard library is sufficient.

```sh
python -B simulate.py
python -B -m unittest -v
```

To test a fourth analyst on the same workload, write the comparison to a separate directory.

```sh
python -B simulate.py --tickets tickets.csv --analysts 4 --out scenario-four
```

## Model and data

- [tickets.csv](tickets.csv) contains fictional ticket IDs, categorization, arrival times, priorities and fixed handling times. To model another service day, copy the CSV and replace the rows. Arrival must fall between 08:00 and 16:59. Handling time is a positive integer in minutes.
- Each technician handles one ticket at a time and responds substantively at the moment handling begins. All analysts can serve every category. A ticket that has started runs to completion across open hours. First-response targets include the deadline itself.
- The clock counts minutes inside 08:00–17:00 service days. Closed hours suspend work and timers. The model omits breaks, handoffs, reopens and absences. Only the input day receives new tickets.
- Each dispatch considers all tickets arrived by that instant. Earliest deadline orders by arrival minute plus the priority target. Both policies break ties by arrival then ticket ID. Technician ties use analyst number.
- The HTML report shows point-in-time snapshots and nearest-rank P90 waits. The CSV trace includes all arrivals, starts, finishes, waits and SLA results, with one row per ticket per policy. Times in the trace are open minutes since day one at 08:00.

## Implementation

[simulate.py](simulate.py) reads and validates the workload, assigns tickets using priority queues and exports a trace. [report.py](report.py) creates the self-contained HTML report. [test_simulate.py](test_simulate.py) checks deadline boundaries, equivalent deadlines, queue timing, backlog aging, overnight carryover, fixture validation and conservation of tickets and analyst capacity.
