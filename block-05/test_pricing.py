"""Black-box tests for pricing.quote().

Only the public behaviour is tested: the returned value and the raised
exceptions. Rates are synthetic benchmark prices, not real provider prices.

Rates (net, in cents per token):
    normal input : 0.00003
    cached input : 0.0000006
    output       : 0.00012

The result is an unrounded Decimal; the cached part of the input is billed at
the cached rate.
"""

import os
import sys
import unittest
from decimal import Decimal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from pricing import quote  # noqa: E402


class PriceCalculationTests(unittest.TestCase):
    """Expected values are computed by hand from the published rates."""

    def test_no_tokens_costs_nothing(self):
        self.assertEqual(quote(0, 0), Decimal("0"))

    def test_input_only(self):
        # 1000 * 0.00003
        self.assertEqual(quote(1000, 0), Decimal("0.03"))

    def test_output_only(self):
        # 1000 * 0.00012
        self.assertEqual(quote(0, 1000), Decimal("0.12"))

    def test_input_and_output(self):
        # 1000 * 0.00003 + 500 * 0.00012
        self.assertEqual(quote(1000, 500), Decimal("0.09"))

    def test_cached_input_uses_cached_rate(self):
        # 600 * 0.00003 + 400 * 0.0000006
        self.assertEqual(quote(1000, 0, 400), Decimal("0.01824"))

    def test_all_three_components(self):
        # 1500 * 0.00003 + 500 * 0.0000006 + 300 * 0.00012
        self.assertEqual(quote(2000, 300, 500), Decimal("0.0813"))

    def test_fully_cached_input(self):
        # 500 * 0.0000006 + 10 * 0.00012
        self.assertEqual(quote(500, 10, 500), Decimal("0.0015"))

    def test_small_mixed_amount(self):
        # 5 * 0.00003 + 5 * 0.0000006
        self.assertEqual(quote(10, 0, 5), Decimal("0.000153"))

    def test_all_cached_input(self):
        self.assertEqual(quote(400, 0, 400), Decimal("0.00024"))

    def test_large_amounts(self):
        # 1_000_000 * 0.00003 + 250_000 * 0.00012
        self.assertEqual(quote(1_000_000, 250_000), Decimal("60"))

    def test_one_input_token(self):
        self.assertEqual(quote(1, 0), Decimal("0.00003"))

    def test_one_output_token(self):
        self.assertEqual(quote(0, 1), Decimal("0.00012"))

    def test_one_cached_token(self):
        # Catches rounding/truncation to fewer decimals.
        self.assertEqual(quote(1, 0, 1), Decimal("0.0000006"))

    def test_single_token_of_each_kind(self):
        # The cached token is part of the input, so no normal input is billed:
        # 1 * 0.0000006 + 1 * 0.00012
        self.assertEqual(quote(1, 1, 1), Decimal("0.0001206"))


class ReturnTypeTests(unittest.TestCase):
    def test_returns_decimal(self):
        self.assertIsInstance(quote(1000, 500), Decimal)

    def test_returns_decimal_for_zero(self):
        self.assertIsInstance(quote(0, 0), Decimal)

    def test_result_is_not_float(self):
        result = quote(1000, 500)
        self.assertNotIsInstance(result, float)
        self.assertNotEqual(result, 0.09)

    def test_cached_input_is_cheaper_than_normal_input(self):
        self.assertLess(quote(100, 0, 100), quote(100, 0, 0))

    def test_repeated_calls_are_deterministic(self):
        self.assertEqual(quote(1234, 567, 89), quote(1234, 567, 89))


class UnroundedResultTests(unittest.TestCase):
    """The contract says the exact Decimal is returned, without rounding."""

    def test_output_rate_is_not_rounded(self):
        self.assertEqual(quote(0, 1), Decimal("0.00012"))

    def test_mixed_amount_keeps_seven_decimals(self):
        # 2 * 0.00003 + 3 * 0.0000006 + 1 * 0.00012
        self.assertEqual(quote(5, 1, 3), Decimal("0.0001818"))

    def test_no_cent_rounding_on_tiny_amount(self):
        self.assertEqual(quote(3, 0, 1), Decimal("0.0000606"))


class InvalidArgumentsTests(unittest.TestCase):
    def test_negative_input_tokens(self):
        with self.assertRaises(ValueError):
            quote(-1, 0)

    def test_negative_output_tokens(self):
        with self.assertRaises(ValueError):
            quote(0, -1)

    def test_negative_cached_tokens(self):
        with self.assertRaises(ValueError):
            quote(10, 0, -1)

    def test_cached_greater_than_input(self):
        with self.assertRaises(ValueError):
            quote(100, 0, 101)

    def test_cached_greater_than_input_with_output(self):
        with self.assertRaises(ValueError):
            quote(0, 50, 1)

    def test_bool_input_tokens(self):
        with self.assertRaises(ValueError):
            quote(True, 0)

    def test_bool_output_tokens(self):
        with self.assertRaises(ValueError):
            quote(0, False)

    def test_bool_cached_tokens(self):
        with self.assertRaises(ValueError):
            quote(10, 0, True)

    def test_float_input_tokens(self):
        with self.assertRaises(ValueError):
            quote(1000.0, 0)

    def test_float_output_tokens(self):
        with self.assertRaises(ValueError):
            quote(0, 1.5)

    def test_float_cached_tokens(self):
        with self.assertRaises(ValueError):
            quote(10, 0, 0.0)

    def test_decimal_input_tokens(self):
        with self.assertRaises(ValueError):
            quote(Decimal("10"), 0)

    def test_string_input_tokens(self):
        with self.assertRaises(ValueError):
            quote("1000", 0)

    def test_none_input_tokens(self):
        with self.assertRaises(ValueError):
            quote(None, 0)

    def test_none_output_tokens(self):
        with self.assertRaises(ValueError):
            quote(0, None)

    def test_none_cached_tokens(self):
        with self.assertRaises(ValueError):
            quote(10, 0, None)


class BoundaryTests(unittest.TestCase):
    def test_zero_cached_is_allowed(self):
        self.assertEqual(quote(100, 0, 0), Decimal("0.003"))

    def test_cached_equal_to_input_is_allowed(self):
        self.assertEqual(quote(10, 0, 10), Decimal("0.000006"))

    def test_zero_everything_is_allowed(self):
        self.assertEqual(quote(0, 0, 0), Decimal("0"))

    def test_large_valid_values_do_not_raise(self):
        result = quote(10_000_000, 5_000_000, 10_000_000)
        # 0 normal input + 10_000_000 * 0.0000006 + 5_000_000 * 0.00012
        self.assertEqual(result, Decimal("606"))


if __name__ == "__main__":
    unittest.main()
