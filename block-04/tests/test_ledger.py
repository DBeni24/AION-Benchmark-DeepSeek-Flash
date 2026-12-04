"""A ledger csomag (summarize / to_csv) tesztjei.

Futtatás a block-04 mappából:

    python -m unittest discover -s tests -v
"""

import os
import sys
import unittest
from decimal import Decimal

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ledger import summarize, to_csv  # noqa: E402  (a public API-t teszteli)


def row(row_id, timestamp, provider, net_huf, status="success"):
    return {
        "id": row_id,
        "timestamp": timestamp,
        "provider": provider,
        "net_huf": net_huf,
        "status": status,
    }


class SummarizeTests(unittest.TestCase):
    def test_empty_list_gives_empty_dict(self):
        self.assertEqual(summarize([], "2024-05"), {})

    def test_single_success_row_in_month(self):
        rows = [row(1, "2024-05-10", "openai", 100)]
        self.assertEqual(summarize(rows, "2024-05"), {"openai": Decimal("127.00")})

    def test_other_months_are_ignored(self):
        rows = [
            row(1, "2024-04-30", "openai", 100),
            row(2, "2024-05-01", "openai", 10),
            row(3, "2024-06-01", "openai", 1000),
        ]
        self.assertEqual(summarize(rows, "2024-05"), {"openai": Decimal("12.70")})

    def test_failed_rows_are_counted(self):
        rows = [
            row(1, "2024-05-01", "openai", 10, "success"),
            row(2, "2024-05-02", "openai", 10, "failed"),
        ]
        self.assertEqual(summarize(rows, "2024-05"), {"openai": Decimal("25.40")})

    def test_cancelled_rows_are_not_counted(self):
        rows = [
            row(1, "2024-05-01", "openai", 10),
            row(2, "2024-05-02", "openai", 10, "cancelled"),
        ]
        self.assertEqual(summarize(rows, "2024-05"), {"openai": Decimal("12.70")})

    def test_unknown_status_is_not_counted(self):
        rows = [row(1, "2024-05-01", "openai", 10, "pending")]
        self.assertEqual(summarize(rows, "2024-05"), {})

    def test_duplicate_id_first_occurrence_wins(self):
        rows = [
            row("a", "2024-05-01", "openai", 10),
            row("a", "2024-05-02", "openai", 999),
        ]
        self.assertEqual(summarize(rows, "2024-05"), {"openai": Decimal("12.70")})

    def test_duplicate_id_first_occurrence_counts_even_if_filtered_out(self):
        # Az első előfordulás cancelled, ezért a későbbi azonos id nem számít.
        rows = [
            row("a", "2024-05-01", "openai", 10, "cancelled"),
            row("a", "2024-05-02", "openai", 10, "success"),
        ]
        self.assertEqual(summarize(rows, "2024-05"), {})

    def test_duplicate_id_across_months(self):
        # Az első előfordulás más hónapban van: a májusi ismétlődés kimarad.
        rows = [
            row("a", "2024-04-30", "openai", 10),
            row("a", "2024-05-02", "openai", 10),
        ]
        self.assertEqual(summarize(rows, "2024-05"), {})

    def test_rows_are_summed_per_provider(self):
        rows = [
            row(1, "2024-05-01", "openai", Decimal("1.11")),
            row(2, "2024-05-02", "openai", Decimal("2.22")),
            row(3, "2024-05-03", "azure", 100),
        ]
        summary = summarize(rows, "2024-05", vat=Decimal("0"))
        self.assertEqual(summary, {"openai": Decimal("3.33"), "azure": Decimal("100.00")})

    def test_rounding_is_half_up_not_bankers(self):
        # 12.345 -> 12.35 (ROUND_HALF_UP), a bankári kerekítés 12.34 lenne.
        rows = [row(1, "2024-05-01", "openai", Decimal("12.345"))]
        self.assertEqual(summarize(rows, "2024-05", vat=0), {"openai": Decimal("12.35")})

    def test_rounding_happens_on_provider_total(self):
        # Két sor egyenként 0.005 lenne 0.01, összegük 0.01 -> a végösszeg dönt.
        rows = [
            row(1, "2024-05-01", "openai", Decimal("0.006")),
            row(2, "2024-05-02", "openai", Decimal("0.006")),
        ]
        self.assertEqual(summarize(rows, "2024-05", vat=0), {"openai": Decimal("0.01")})

    def test_vat_zero_and_custom_vat(self):
        rows = [row(1, "2024-05-01", "openai", 100)]
        self.assertEqual(summarize(rows, "2024-05", vat=0), {"openai": Decimal("100.00")})
        self.assertEqual(
            summarize(rows, "2024-05", vat=0.1), {"openai": Decimal("110.00")}
        )

    def test_vat_accepts_string_and_decimal(self):
        rows = [row(1, "2024-05-01", "openai", 100)]
        self.assertEqual(
            summarize(rows, "2024-05", vat="0.27"), {"openai": Decimal("127.00")}
        )
        self.assertEqual(
            summarize(rows, "2024-05", vat=Decimal("0.27")),
            {"openai": Decimal("127.00")},
        )

    def test_result_values_are_decimal(self):
        summary = summarize([row(1, "2024-05-01", "openai", 100)], "2024-05")
        self.assertIsInstance(summary["openai"], Decimal)

    def test_float_and_string_net_values(self):
        rows = [
            row(1, "2024-05-01", "openai", 10.5),
            row(2, "2024-05-02", "openai", "10.50"),
        ]
        self.assertEqual(summarize(rows, "2024-05", vat=0), {"openai": Decimal("21.00")})

    def test_accepts_date_objects(self):
        import datetime

        rows = [
            {
                "id": 1,
                "timestamp": datetime.date(2024, 5, 10),
                "provider": "openai",
                "net_huf": 100,
                "status": "success",
            }
        ]
        self.assertEqual(summarize(rows, "2024-05"), {"openai": Decimal("127.00")})

    def test_missing_key_raises_value_error(self):
        for key in ("id", "timestamp", "provider", "net_huf", "status"):
            rows = [row(1, "2024-05-01", "openai", 100)]
            del rows[0][key]
            with self.subTest(missing=key):
                with self.assertRaises(ValueError):
                    summarize(rows, "2024-05")

    def test_bad_timestamp_raises_value_error(self):
        for bad in ("2024-13-01", "2024-05-32", "2024/05/01", "20240501", "", None):
            with self.subTest(timestamp=bad):
                with self.assertRaises(ValueError):
                    summarize([row(1, bad, "openai", 100)], "2024-05")

    def test_bad_month_raises_value_error(self):
        for bad in ("2024-13", "2024-1", "202405", "", None, 202405):
            with self.subTest(month=bad):
                with self.assertRaises(ValueError):
                    summarize([row(1, "2024-05-01", "openai", 100)], bad)

    def test_negative_net_raises_value_error(self):
        with self.assertRaises(ValueError):
            summarize([row(1, "2024-05-01", "openai", -1)], "2024-05")

    def test_non_numeric_net_raises_value_error(self):
        for bad in ("abc", "", None, [1], {"a": 1}, float("nan"), float("inf")):
            with self.subTest(net_huf=bad):
                with self.assertRaises(ValueError):
                    summarize([row(1, "2024-05-01", "openai", bad)], "2024-05")

    def test_negative_vat_raises_value_error(self):
        with self.assertRaises(ValueError):
            summarize([], "2024-05", vat=-0.01)

    def test_non_numeric_vat_raises_value_error(self):
        for bad in ("abc", None):
            with self.subTest(vat=bad):
                with self.assertRaises(ValueError):
                    summarize([], "2024-05", vat=bad)

    def test_non_dict_row_raises_value_error(self):
        with self.assertRaises(ValueError):
            summarize([("not-a-dict",)], "2024-05")

    def test_none_rows_raises_value_error(self):
        with self.assertRaises(ValueError):
            summarize(None, "2024-05")

    def test_blank_provider_raises_value_error(self):
        with self.assertRaises(ValueError):
            summarize([row(1, "2024-05-01", "", 100)], "2024-05")


class ToCsvTests(unittest.TestCase):
    def test_header_and_sorted_rows(self):
        summary = {"zeta": Decimal("1.00"), "alpha": Decimal("2.50")}
        self.assertEqual(
            to_csv(summary),
            "provider,gross_huf\nalpha,2.50\nzeta,1.00\n",
        )

    def test_empty_summary_is_header_only(self):
        self.assertEqual(to_csv({}), "provider,gross_huf\n")

    def test_two_decimals_always_present(self):
        self.assertEqual(
            to_csv({"openai": Decimal("127")}),
            "provider,gross_huf\nopenai,127.00\n",
        )

    def test_rounding_half_up(self):
        self.assertEqual(
            to_csv({"openai": Decimal("12.345")}),
            "provider,gross_huf\nopenai,12.35\n",
        )

    def test_standard_quoting(self):
        summary = {'Acme, Inc': Decimal("10.00"), 'He said "hi"': Decimal("1.00")}
        self.assertEqual(
            to_csv(summary),
            'provider,gross_huf\n"Acme, Inc",10.00\n"He said ""hi""",1.00\n',
        )

    def test_lf_line_endings_only(self):
        text = to_csv({"openai": Decimal("1.00"), "azure": Decimal("2.00")})
        self.assertNotIn("\r", text)
        self.assertTrue(text.endswith("\n"))
        self.assertEqual(text.count("\n"), 3)

    def test_end_to_end_from_summarize(self):
        rows = [
            row(1, "2024-05-01", "openai", 100),
            row(2, "2024-05-02", "azure", Decimal("10.50"), "failed"),
            row(3, "2024-05-03", "openai", 5),
            row(4, "2024-04-30", "beta", 500),
        ]
        summary = summarize(rows, "2024-05")
        self.assertEqual(
            to_csv(summary),
            "provider,gross_huf\nazure,13.34\nopenai,133.35\n",
        )

    def test_none_summary_raises_value_error(self):
        with self.assertRaises(ValueError):
            to_csv(None)

    def test_non_mapping_raises_value_error(self):
        with self.assertRaises(ValueError):
            to_csv([("openai", 1)])


class PublicApiTests(unittest.TestCase):
    def test_exports_are_callable(self):
        import ledger

        self.assertTrue(callable(ledger.summarize))
        self.assertTrue(callable(ledger.to_csv))


if __name__ == "__main__":
    unittest.main()
