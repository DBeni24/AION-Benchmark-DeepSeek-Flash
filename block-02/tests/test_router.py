"""Tests for block-02/router.route."""

import copy
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from router import route  # noqa: E402


def provider(name, cost=1, quality=5, local=False, vision=False,
             enabled=True, free_left=0):
    return {
        "name": name,
        "local": local,
        "vision": vision,
        "enabled": enabled,
        "cost": cost,
        "quality": quality,
        "free_left": free_left,
    }


def task(private=False, vision=False, max_cost=100, min_quality=0):
    return {
        "private": private,
        "vision": vision,
        "max_cost": max_cost,
        "min_quality": min_quality,
    }


class BaselineTests(unittest.TestCase):
    def test_cheapest_wins(self):
        providers = [provider("pricey", cost=9), provider("cheap", cost=2)]
        self.assertEqual(route(task(), providers), "cheap")

    def test_no_providers_returns_none(self):
        self.assertIsNone(route(task(), []))

    def test_all_excluded_returns_none(self):
        self.assertIsNone(route(task(), [provider("a", enabled=False)]))


class EnabledTests(unittest.TestCase):
    def test_disabled_provider_is_excluded(self):
        providers = [provider("off", cost=1, enabled=False), provider("on", cost=5)]
        self.assertEqual(route(task(), providers), "on")

    def test_disabled_cheapest_does_not_win(self):
        providers = [provider("off", cost=0, local=True, enabled=False),
                     provider("on", cost=7)]
        self.assertEqual(route(task(), providers), "on")


class PrivateTests(unittest.TestCase):
    def test_private_task_excludes_remote(self):
        providers = [provider("remote", cost=1), provider("local", cost=5, local=True)]
        self.assertEqual(route(task(private=True), providers), "local")

    def test_private_task_without_local_returns_none(self):
        self.assertIsNone(route(task(private=True), [provider("remote", cost=1)]))

    def test_public_task_allows_local_and_remote(self):
        providers = [provider("remote", cost=1), provider("local", cost=5, local=True)]
        self.assertEqual(route(task(private=False), providers), "remote")


class VisionTests(unittest.TestCase):
    def test_vision_task_excludes_blind_provider(self):
        providers = [provider("blind", cost=1), provider("seer", cost=6, vision=True)]
        self.assertEqual(route(task(vision=True), providers), "seer")

    def test_vision_task_without_seer_returns_none(self):
        self.assertIsNone(route(task(vision=True), [provider("blind", cost=1)]))

    def test_non_vision_task_allows_vision_provider(self):
        providers = [provider("seer", cost=1, vision=True)]
        self.assertEqual(route(task(vision=False), providers), "seer")


class CostBudgetTests(unittest.TestCase):
    def test_cost_above_max_is_excluded(self):
        providers = [provider("over", cost=11), provider("ok", cost=10)]
        self.assertEqual(route(task(max_cost=10), providers), "ok")

    def test_cost_equal_to_max_is_allowed(self):
        self.assertEqual(route(task(max_cost=10), [provider("a", cost=10)]), "a")

    def test_zero_max_cost_only_allows_free(self):
        providers = [provider("paid", cost=1), provider("free", cost=0, local=True)]
        self.assertEqual(route(task(max_cost=0), providers), "free")


class QualityTests(unittest.TestCase):
    def test_quality_below_min_is_excluded(self):
        providers = [provider("weak", cost=1, quality=3), provider("strong", cost=9, quality=7)]
        self.assertEqual(route(task(min_quality=5), providers), "strong")

    def test_quality_equal_to_min_is_allowed(self):
        self.assertEqual(route(task(min_quality=5), [provider("a", quality=5)]), "a")


class FreeQuotaTests(unittest.TestCase):
    def test_free_remote_without_quota_is_excluded(self):
        providers = [provider("free_remote", cost=0, free_left=0),
                     provider("paid", cost=3)]
        self.assertEqual(route(task(), providers), "paid")

    def test_free_remote_with_quota_is_eligible(self):
        providers = [provider("free_remote", cost=0, free_left=2),
                     provider("paid", cost=3)]
        self.assertEqual(route(task(), providers), "free_remote")

    def test_free_local_needs_no_quota(self):
        providers = [provider("free_local", cost=0, local=True, free_left=0),
                     provider("paid", cost=3)]
        self.assertEqual(route(task(), providers), "free_local")

    def test_negative_free_left_is_excluded(self):
        providers = [provider("free_remote", cost=0, free_left=-1),
                     provider("paid", cost=3)]
        self.assertEqual(route(task(), providers), "paid")

    def test_paid_remote_without_quota_is_unaffected(self):
        providers = [provider("paid_remote", cost=1, free_left=0)]
        self.assertEqual(route(task(), providers), "paid_remote")


class OrderingTests(unittest.TestCase):
    def test_cheaper_beats_higher_quality(self):
        providers = [provider("good", cost=5, quality=10), provider("ok", cost=2, quality=1)]
        self.assertEqual(route(task(), providers), "ok")

    def test_equal_cost_prefers_higher_quality(self):
        providers = [provider("low", cost=4, quality=2), provider("high", cost=4, quality=9)]
        self.assertEqual(route(task(), providers), "high")

    def test_equal_cost_and_quality_prefers_name_ascending(self):
        providers = [provider("zeta", cost=4, quality=5), provider("alpha", cost=4, quality=5)]
        self.assertEqual(route(task(), providers), "alpha")

    def test_name_order_independent_of_input_order(self):
        providers = [provider("beta", cost=4, quality=5), provider("alpha", cost=4, quality=5)]
        self.assertEqual(route(task(), providers), "alpha")

    def test_ordering_ignores_ineligible_providers(self):
        providers = [
            provider("disabled", cost=0, quality=99, enabled=False),
            provider("blind", cost=0, quality=99, vision=False),
            provider("ok", cost=5, quality=6, vision=True),
            provider("other", cost=6, quality=7, vision=True),
        ]
        self.assertEqual(route(task(vision=True), providers), "ok")


class ContractTests(unittest.TestCase):
    def test_returns_provider_name(self):
        self.assertEqual(route(task(), [provider("solo")]), "solo")

    def test_input_is_not_mutated(self):
        task_data = task(private=True, vision=True, max_cost=50, min_quality=2)
        providers = [
            provider("remote", cost=1, vision=True),
            provider("local", cost=3, quality=7, local=True, vision=True),
            provider("off", cost=0, local=True, enabled=False),
        ]
        task_snapshot = copy.deepcopy(task_data)
        providers_snapshot = copy.deepcopy(providers)
        route(task_data, providers)
        self.assertEqual(task_data, task_snapshot)
        self.assertEqual(providers, providers_snapshot)
        self.assertEqual(len(providers), 3)

    def test_combined_constraints(self):
        task_data = task(private=True, vision=True, max_cost=10, min_quality=4)
        providers = [
            provider("cloud_vision", cost=1, quality=10, vision=True),
            provider("local_blind", cost=1, quality=10, local=True),
            provider("local_weak_vision", cost=1, quality=3, local=True, vision=True),
            provider("local_pricey_vision", cost=11, quality=10, local=True, vision=True),
            provider("local_vision", cost=4, quality=6, local=True, vision=True),
            provider("local_vision_premium", cost=4, quality=8, local=True, vision=True),
        ]
        self.assertEqual(route(task_data, providers), "local_vision_premium")


if __name__ == "__main__":
    unittest.main()
