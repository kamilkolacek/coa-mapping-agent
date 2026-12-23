"""Stage 1 tests: the sample data loads and every trial balance balances.

Run with:  python3 -m unittest discover tests -v
"""
import csv
import tempfile
import unittest
from pathlib import Path

from coa_mapper.data import (DATA_DIR, load_ranges, load_target_coa,
                             load_trial_balance, source_type, total_balance)

SAMPLE_TBS = [
    "source_tb_northbeam_2026-10.csv",
    "source_tb_kestrel_2026-10.csv",
    "source_tb_northbeam_2026-11.csv",
]


class TestSampleData(unittest.TestCase):
    """Test 1: each sample trial balance balances (debits equal credits)."""

    def test_1_each_sample_trial_balance_balances(self):
        for name in SAMPLE_TBS:
            with self.subTest(file=name):
                tb = load_trial_balance(DATA_DIR / name)
                self.assertEqual(total_balance(tb), 0.0)
                debits = round(sum(r["debit"] for r in tb), 2)
                credits = round(sum(r["credit"] for r in tb), 2)
                self.assertEqual(debits, credits)

    def test_account_counts(self):
        self.assertEqual(len(load_target_coa()), 47)
        self.assertEqual(len(load_trial_balance(DATA_DIR / SAMPLE_TBS[0])), 51)
        self.assertEqual(len(load_trial_balance(DATA_DIR / SAMPLE_TBS[1])), 39)
        self.assertEqual(len(load_trial_balance(DATA_DIR / SAMPLE_TBS[2])), 52)

    def test_every_source_account_has_a_type(self):
        types = {"Asset", "Liability", "Equity", "Revenue", "Expense", "Other", "Suspense"}
        for name in SAMPLE_TBS:
            for r in load_trial_balance(DATA_DIR / name):
                self.assertIn(r["source_type"], types)

    def test_leading_zeros_are_kept(self):
        """Kestrel's Sage codes start with 0 (0030). The text must stay '0030'."""
        tb = load_trial_balance(DATA_DIR / "source_tb_kestrel_2026-10.csv")
        self.assertEqual(tb[0]["account_number"], "0030")
        self.assertEqual(tb[0]["source_type"], "Asset")


class TestHandCheckedExample(unittest.TestCase):
    """Test 8: a three-account example you can follow on paper.

        account               debit      credit     balance   type (from NBA ranges)
        1010 Checking       1,000.00       0.00    1,000.00   Asset    (1000-1999)
        2000 Payable            0.00     250.00     -250.00   Liability (2000-2999)
        4000 Sales              0.00     750.00     -750.00   Revenue  (4000-4999)
                                                   --------
        total                                          0.00   balances
    """

    def test_8_three_account_example(self):
        rows = [
            ["NBA", "Demo Co", "2026-10-31", "USD", "1010", "Checking", "1000.00", "0.00"],
            ["NBA", "Demo Co", "2026-10-31", "USD", "2000", "Payable", "0.00", "250.00"],
            ["NBA", "Demo Co", "2026-10-31", "USD", "4000", "Sales", "0.00", "750.00"],
        ]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "demo_tb.csv"
            with open(path, "w", newline="") as f:
                w = csv.writer(f)
                w.writerow(["entity_id", "entity_name", "period_end", "currency",
                            "account_number", "account_name", "debit", "credit"])
                w.writerows(rows)
            tb = load_trial_balance(path)

        self.assertEqual([r["balance"] for r in tb], [1000.0, -250.0, -750.0])
        self.assertEqual([r["source_type"] for r in tb], ["Asset", "Liability", "Revenue"])
        self.assertEqual(total_balance(tb), 0.0)

    def test_unknown_range_is_an_error(self):
        with self.assertRaises(ValueError):
            source_type("NBA", "9500", load_ranges())


if __name__ == "__main__":
    unittest.main()
