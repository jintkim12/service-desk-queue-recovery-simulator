"""Simulate two service-desk dispatch policies using open-business minutes."""

import argparse
import csv
import heapq
from dataclasses import dataclass
from pathlib import Path

from report import write_report


TARGETS = {"P1": 15, "P2": 45, "P3": 120}
DAY = 540
POLICIES = ("Arrival order", "Earliest deadline")
BASE = Path(__file__).resolve().parent


@dataclass(frozen=True)
class Ticket:
    key: str
    arrival: int
    priority: str
    duration: int
    category: str

    @property
    def deadline(self):
        return self.arrival + TARGETS[self.priority]


@dataclass(frozen=True)
class Assignment:
    ticket: Ticket
    analyst: int
    start: int

    @property
    def wait(self):
        return self.start - self.ticket.arrival

    @property
    def met(self):
        return self.start <= self.ticket.deadline

    @property
    def end(self):
        return self.start + self.ticket.duration


def load_tickets(path):
    tickets, seen = [], set()
    with path.open(newline="", encoding="utf-8-sig") as file:
        reader = csv.DictReader(file)
        required = {"ticket_id", "arrival", "priority", "handling_min", "category"}
        if required - set(reader.fieldnames or []):
            raise ValueError(f"Required CSV fields: {', '.join(sorted(required))}")
        for line, row in enumerate(reader, 2):
            try:
                key = row["ticket_id"].strip()
                hour, minute = map(int, row["arrival"].split(":"))
                arrival = (hour - 8) * 60 + minute
                priority = row["priority"].strip()
                duration = int(row["handling_min"])
                if not key or key in seen:
                    raise ValueError("ticket_id must be nonempty and unique")
                if not (0 <= minute < 60 and 0 <= arrival < DAY):
                    raise ValueError("arrival must be between 08:00 and 16:59")
                if priority not in TARGETS or duration <= 0:
                    raise ValueError("use P1/P2/P3 and positive integer handling minutes")
                category = row["category"].strip()
            except (ValueError, AttributeError, TypeError) as exc:
                raise ValueError(f"CSV row {line}: {exc}") from exc
            tickets.append(Ticket(key, arrival, priority, duration, category))
            seen.add(key)
    if not tickets:
        raise ValueError("Provide at least one ticket")
    return sorted(tickets, key=lambda t: (t.arrival, t.key))


def dispatch(tickets, analysts, policy):
    if analysts < 1 or policy not in POLICIES:
        raise ValueError("Select a known policy and at least one analyst")
    arrivals = iter(sorted(tickets, key=lambda t: (t.arrival, t.key)))
    upcoming = next(arrivals, None)
    available = [(0, index) for index in range(1, analysts + 1)]
    waiting, assigned = [], []
    now = 0
    while upcoming or waiting:
        ready, analyst = heapq.heappop(available)
        start = max(ready, now)
        if upcoming and not waiting:
            start = max(start, upcoming.arrival)
        now = start
        while upcoming and upcoming.arrival <= start:
            order = upcoming.deadline if policy == POLICIES[1] else upcoming.arrival
            heapq.heappush(waiting, (order, upcoming.arrival, upcoming.key, upcoming))
            upcoming = next(arrivals, None)
        _, _, _, ticket = heapq.heappop(waiting)
        assignment = Assignment(ticket, analyst, start)
        assigned.append(assignment)
        heapq.heappush(available, (assignment.end, analyst))
    return assigned


def export_trace(path, runs):
    with path.open("w", newline="", encoding="utf-8") as file:
        out = csv.writer(file)
        out.writerow(("policy", "ticket_id", "priority", "category", "arrival_min", "target_min",
                      "analyst", "start_min", "finish_min", "wait_min", "met_target"))
        for name, records in zip(POLICIES, runs):
            for r in records:
                t = r.ticket
                out.writerow((name, t.key, t.priority, t.category, t.arrival, TARGETS[t.priority],
                              r.analyst, r.start, r.end, r.wait, int(r.met)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tickets", type=Path, default=BASE / "tickets.csv")
    parser.add_argument("--analysts", type=int, default=3)
    parser.add_argument("--out", type=Path, default=BASE)
    args = parser.parse_args()
    try:
        tickets = load_tickets(args.tickets)
        runs = [dispatch(tickets, args.analysts, p) for p in POLICIES]
        args.out.mkdir(exist_ok=True, parents=True)
        export_trace(args.out / "dispatch-trace.csv", runs)
        write_report(args.out / "report.html", runs, args.analysts, TARGETS,
                     POLICIES, args.tickets.name)
    except (OSError, ValueError) as exc:
        parser.exit(2, f"Could not run scenario: {exc}\n")
    for name, records in zip(POLICIES, runs):
        print(f"{name}: {sum(r.met for r in records)}/{len(records)} met response target")


if __name__ == "__main__":
    main()
