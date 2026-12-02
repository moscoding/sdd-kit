"""Приёмочные тесты слияния дублей: сценарии M1–M10 из docs/changes/merge/spec.md.

Файл написан до кода и при реализации не меняется.
"""
import copy
import unittest

from helpdesk.merge import MergeRefused, merge_tickets
from helpdesk.models import Ticket
from tests.helpers import msk


def ticket(id, hh=10, mm=0, **kw):
    base = dict(id=id, store_id="s1", priority="normal", status="new", created_at=msk(2026, 11, 2, hh, mm),
                customer_id="c1")
    base.update(kw)
    return Ticket(**base)


class MergeTest(unittest.TestCase):
    def refused(self, first, second):
        with self.assertRaises(MergeRefused) as caught:
            merge_tickets(first, second)
        return caught.exception.reason

    def test_m1_earlier_ticket_stays(self):
        t7, t9 = ticket("T-7", 10), ticket("T-9", 12)
        for merged in (merge_tickets(t7, t9), merge_tickets(t9, t7)):
            self.assertEqual(merged.id, "T-7")
            self.assertEqual(merged.created_at, msk(2026, 11, 2, 10))
            self.assertEqual((merged.store_id, merged.customer_id, merged.language), ("s1", "c1", "ru"))

    def test_m2_same_moment_first_argument_stays(self):
        t7, t9 = ticket("T-7", 10), ticket("T-9", 10)
        self.assertEqual(merge_tickets(t9, t7).id, "T-9")
        self.assertEqual(merge_tickets(t7, t9).id, "T-7")

    def test_m3_higher_priority(self):
        self.assertEqual(merge_tickets(ticket("T-7"), ticket("T-9", 12, priority="high")).priority, "high")
        self.assertEqual(merge_tickets(ticket("T-7", priority="urgent"), ticket("T-9", 12, priority="low")).priority, "urgent")

    def test_m4_status(self):
        self.assertEqual(merge_tickets(ticket("T-7"), ticket("T-9", 12)).status, "new")
        self.assertEqual(merge_tickets(ticket("T-7", status="waiting_customer"), ticket("T-9", 12)).status, "open")
        self.assertEqual(merge_tickets(ticket("T-7", status="resolved"), ticket("T-9", 12, status="open")).status, "open")

    def test_m5_first_response(self):
        late, early = msk(2026, 11, 2, 12, 30), msk(2026, 11, 2, 11)
        self.assertEqual(merge_tickets(ticket("T-7"), ticket("T-9", 12, first_response_at=late)).first_response_at, late)
        self.assertEqual(merge_tickets(ticket("T-7", first_response_at=early),
                                       ticket("T-9", 12, first_response_at=late)).first_response_at, early)
        self.assertIsNone(merge_tickets(ticket("T-7"), ticket("T-9", 12)).first_response_at)

    def test_m6_different_stores(self):
        self.assertEqual(self.refused(ticket("T-7"), ticket("T-9", 12, store_id="s2")), "different_store")

    def test_m7_different_customers(self):
        self.assertEqual(self.refused(ticket("T-7"), ticket("T-9", 12, customer_id="c2")), "different_customer")
        self.assertEqual(self.refused(ticket("T-7", customer_id=""), ticket("T-9", 12, customer_id="")), "different_customer")

    def test_m8_same_ticket(self):
        self.assertEqual(self.refused(ticket("T-7"), ticket("T-7", 12)), "same_ticket")

    def test_m9_closed_and_order_of_refusals(self):
        self.assertEqual(self.refused(ticket("T-7"), ticket("T-9", 12, status="closed")), "closed")
        self.assertEqual(self.refused(ticket("T-7", status="closed"), ticket("T-9", 12, store_id="s2", status="closed")),
                         "different_store")

    def test_m10_arguments_are_not_changed(self):
        t7, t9 = ticket("T-7", priority="low"), ticket("T-9", 12, priority="urgent", status="open")
        before = copy.deepcopy((t7, t9))
        merge_tickets(t7, t9)
        self.assertEqual((t7, t9), before)
        closed = ticket("T-8", 11, status="closed")
        before = copy.deepcopy((t7, closed))
        self.refused(t7, closed)
        self.assertEqual((t7, closed), before)


if __name__ == "__main__":
    unittest.main()
