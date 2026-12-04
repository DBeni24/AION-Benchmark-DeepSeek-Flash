"""Tests for block-01/scheduler.pick."""

import copy
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from scheduler import pick  # noqa: E402


def job(jid, priority=0, cost=1, state="queued"):
    return {"id": jid, "priority": priority, "cost": cost, "state": state}


class AvailabilityTests(unittest.TestCase):
    def test_not_available_returns_none(self):
        self.assertIsNone(pick([job("a")], False, 10))

    def test_empty_job_list_returns_none(self):
        self.assertIsNone(pick([], True, 10))

    def test_no_selectable_job_returns_none(self):
        self.assertIsNone(pick([job("a", state="done"), job("b", cost=99)], True, 10))


class StateTests(unittest.TestCase):
    def test_only_queued_jobs_are_selectable(self):
        jobs = [job("done", priority=100, state="done"),
                job("running", priority=50, state="running"),
                job("queued", priority=1)]
        self.assertEqual(pick(jobs, True, 10), "queued")

    def test_queued_fallback_when_higher_priority_not_queued(self):
        jobs = [job("a", priority=9, state="cancelled"), job("b", priority=2)]
        self.assertEqual(pick(jobs, True, 10), "b")


class CostTests(unittest.TestCase):
    def test_negative_cost_is_not_selectable(self):
        jobs = [job("bad", priority=10, cost=-1), job("ok", priority=1, cost=2)]
        self.assertEqual(pick(jobs, True, 10), "ok")

    def test_zero_cost_is_selectable(self):
        self.assertEqual(pick([job("free", cost=0)], True, 0), "free")

    def test_cost_equal_to_remaining_fits(self):
        self.assertEqual(pick([job("a", cost=5)], True, 5), "a")

    def test_cost_above_remaining_does_not_fit(self):
        self.assertIsNone(pick([job("a", cost=6)], True, 5))

    def test_non_integer_cost_is_not_selectable(self):
        jobs = [job("float", priority=10, cost=1.0), job("ok", priority=1, cost=3)]
        self.assertEqual(pick(jobs, True, 10), "ok")

    def test_boolean_cost_is_not_selectable(self):
        jobs = [job("bool", priority=10, cost=True), job("ok", priority=1, cost=1)]
        self.assertEqual(pick(jobs, True, 10), "ok")

    def test_negative_remaining_selects_nothing(self):
        self.assertIsNone(pick([job("a", cost=0)], True, -1))


class PriorityTests(unittest.TestCase):
    def test_highest_priority_wins(self):
        jobs = [job("low", priority=1), job("high", priority=9), job("mid", priority=5)]
        self.assertEqual(pick(jobs, True, 100), "high")

    def test_tie_resolved_by_input_order(self):
        jobs = [job("first", priority=7), job("second", priority=7)]
        self.assertEqual(pick(jobs, True, 100), "first")

    def test_tie_ignores_ineligible_earlier_job(self):
        jobs = [job("too_pricey", priority=7, cost=50), job("a", priority=7), job("b", priority=7)]
        self.assertEqual(pick(jobs, True, 10), "a")

    def test_negative_priority_still_wins_over_nothing(self):
        jobs = [job("a", priority=-3, cost=1), job("b", priority=-9, cost=1)]
        self.assertEqual(pick(jobs, True, 10), "a")

    def test_high_priority_too_expensive_loses_to_cheaper_job(self):
        jobs = [job("expensive", priority=10, cost=11), job("cheap", priority=1, cost=1)]
        self.assertEqual(pick(jobs, True, 10), "cheap")


class ContractTests(unittest.TestCase):
    def test_returns_id_of_selected_job(self):
        result = pick([job("x")], True, 10)
        self.assertEqual(result, "x")
        self.assertIsInstance(result, str)

    def test_input_is_not_mutated(self):
        jobs = [job("b", priority=2, cost=3), job("a", priority=9, cost=7), job("c", state="done")]
        snapshot = copy.deepcopy(jobs)
        pick(jobs, True, 10)
        self.assertEqual(jobs, snapshot)

    def test_current_running_example(self):
        jobs = [
            job("a", priority=1, cost=2),
            job("b", priority=5, cost=6),
            job("c", priority=5, cost=1),
            job("d", priority=7, cost=100, state="queued"),
            job("e", priority=9, cost=1, state="done"),
        ]
        # "d" is too expensive, "e" is not queued, "b" wins the 5-5 tie on order.
        self.assertEqual(pick(jobs, True, 10), "b")


if __name__ == "__main__":
    unittest.main()
