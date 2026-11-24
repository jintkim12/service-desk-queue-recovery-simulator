import tempfile
import unittest
from pathlib import Path

from report import p90, queue_size, time_label
from simulate import BASE, POLICIES, Ticket, dispatch, load_tickets


def incident(key, arrival, priority="P3", duration=15):
    return Ticket(key, arrival, priority, duration, "Fixture")


class QueueTests(unittest.TestCase):
    def test_late_burst_never_starts_before_arrival(self):
        tickets = [incident(str(n), 200) for n in range(4)]
        result = dispatch(tickets, 3, POLICIES[0])
        self.assertEqual([r.start for r in result], [200, 200, 200, 215])
        self.assertEqual(queue_size(result, 200), 1)
        self.assertEqual(queue_size(result, 215), 0)

    def test_running_ticket_is_not_preempted(self):
        tickets = [incident("routine", 0, duration=30), incident("waiting", 3),
                   incident("urgent", 6, "P1")]
        a, b = (dispatch(tickets, 1, policy) for policy in POLICIES)
        self.assertEqual([r.ticket.key for r in a], ["routine", "waiting", "urgent"])
        self.assertEqual([r.ticket.key for r in b], ["routine", "urgent", "waiting"])
        self.assertEqual(b[1].start, 30)

    def test_first_response_exactly_on_deadline(self):
        for first_duration, expected in ((16, True), (17, False)):
            tickets = [incident("busy", 0, duration=first_duration), incident("u", 1, "P1")]
            with self.subTest(duration=first_duration):
                self.assertEqual(dispatch(tickets, 1, POLICIES[1])[1].met, expected)

    def test_aged_routine_can_outrank_later_urgent_request(self):
        tickets = [incident("busy", 0, duration=130), incident("aged", 1),
                   incident("new", 110, "P1")]
        self.assertEqual(dispatch(tickets, 1, POLICIES[1])[1].ticket.key, "aged")

    def test_equal_deadline_uses_arrival_then_id(self):
        tickets = [incident("busy", 0, duration=125), incident("z", 1), incident("a", 1),
                   incident("urgent", 106, "P1")]
        self.assertEqual([r.ticket.key for r in dispatch(tickets, 1, POLICIES[1])],
                         ["busy", "a", "z", "urgent"])

    def test_wait_clock_pauses_overnight(self):
        records = dispatch([incident("a", 538, duration=10), incident("b", 539)], 1, POLICIES[0])
        self.assertEqual((records[1].wait, time_label(records[1].start)), (9, "Day 2 08:08"))

    def test_reference_run_retains_all_tickets_and_capacity(self):
        tickets = load_tickets(BASE / "tickets.csv")
        for policy, expected in zip(POLICIES, (57, 70)):
            with self.subTest(policy=policy):
                records = dispatch(tickets, 3, policy)
                self.assertEqual(sorted(r.ticket.key for r in records), sorted(t.key for t in tickets))
                self.assertEqual(sum(r.met for r in records), expected)
                for analyst in (1, 2, 3):
                    jobs = sorted((r for r in records if r.analyst == analyst), key=lambda r: r.start)
                    self.assertTrue(all(a.end <= b.start for a, b in zip(jobs, jobs[1:])))
                self.assertTrue(all(r.wait >= 0 for r in records))

    def test_duplicate_ids_and_bad_arrivals(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "tickets.csv"
            for invalid in ("a,08:01,P2,10,VPN", "b,17:02,P2,10,VPN", "b,08:71,P2,10,VPN"):
                with self.subTest(invalid=invalid):
                    path.write_text("ticket_id,arrival,priority,handling_min,category\na,08:00,P1,15,VPN\n"
                                    + invalid, encoding="utf-8")
                    with self.assertRaisesRegex(ValueError, "row 3"):
                        load_tickets(path)

    def test_percentile_uses_nearest_rank(self):
        self.assertEqual(p90(list(range(1, 11))), 9)
        self.assertIsNone(p90([]))


if __name__ == "__main__":
    unittest.main()
