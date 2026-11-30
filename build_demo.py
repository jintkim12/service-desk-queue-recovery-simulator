"""Generate the offline dashboard from the same Python engine as the CLI."""

import json
from dataclasses import replace
from math import ceil

from report import p90, queue_size
from simulate import BASE, DAY, POLICIES, TARGETS, dispatch, load_tickets


def make_scenarios(tickets):
    for analysts in range(1, 6):
        for arrival_mode in ("baseline", "burst", "late"):
            for handling in (100, 125, 150):
                workload = []
                for ticket in tickets:
                    arrival = ticket.arrival
                    if arrival_mode == "burst" and 120 <= arrival < 300:
                        arrival = 120 + (arrival - 120) // 3
                    if arrival_mode == "late" and arrival >= 360:
                        arrival = 480 + (arrival - 360) // 3
                    workload.append(replace(ticket, arrival=arrival,
                                            duration=ceil(ticket.duration * handling / 100)))
                yield f"{analysts}-{arrival_mode}-{handling}", [
                    summarize(dispatch(workload, analysts, policy)) for policy in POLICIES
                ]


def summarize(records):
    priority = {}
    for level in TARGETS:
        group = [row for row in records if row.ticket.priority == level]
        priority[level] = dict(total=len(group), met=sum(row.met for row in group),
                               p90=p90([row.wait for row in group]))
    # A queue can change only at an arrival or a start. Include closing time for comparison.
    events = sorted({0, DAY, *(r.ticket.arrival for r in records), *(r.start for r in records)})
    backlog = [[minute, queue_size(records, minute)] for minute in events]
    return dict(met=sum(r.met for r in records), total=len(records), priority=priority,
                backlog=backlog, peak=max(n for _, n in backlog),
                carry=sum(r.start >= DAY for r in records),
                rows=[[r.ticket.key, r.ticket.priority, r.ticket.category, r.ticket.arrival,
                       r.analyst, r.start, r.end, r.wait, r.met] for r in records])


def main():
    scenarios = dict(make_scenarios(load_tickets(BASE / "tickets.csv")))
    data = json.dumps(scenarios, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    template = (BASE / "dashboard-template.html").read_text(encoding="utf-8")
    assert template.count("__SCENARIO_DATA__") == 1
    (BASE / "index.html").write_text(template.replace("__SCENARIO_DATA__", data), encoding="utf-8")


if __name__ == "__main__":
    main()
