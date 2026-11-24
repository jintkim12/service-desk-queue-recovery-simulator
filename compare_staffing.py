"""Replay the supplied day with two, three and four analysts."""

import csv
import sys
from math import ceil

from simulate import BASE, POLICIES, dispatch, load_tickets


def staffing_results(tickets):
    for analysts in (2, 3, 4):
        for policy in POLICIES:
            assignments = dispatch(tickets, analysts, policy)
            p1 = [r for r in assignments if r.ticket.priority == "P1"]
            p3 = [r for r in assignments if r.ticket.priority == "P3"]
            waits = sorted(r.wait for r in p3)
            yield (analysts, policy, len(assignments), sum(r.met for r in assignments),
                   sum(r.met for r in p1), len(p1), sum(r.met for r in p3), len(p3),
                   waits[ceil(.9 * len(waits)) - 1] if waits else "")


if __name__ == "__main__":
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(("analysts", "policy", "tickets", "all_on_time", "p1_on_time",
                     "p1_total", "p3_on_time", "p3_total", "p3_p90_wait_min"))
    writer.writerows(staffing_results(load_tickets(BASE / "tickets.csv")))
