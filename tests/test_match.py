"""Stage 2 tests: rule matching, scores and flags.

Run with:  python3 -m unittest discover tests -v
"""
import unittest

from coa_mapper.data import DATA_DIR, load_target_coa, load_trial_balance, read_csv
from coa_mapper.match import accuracy, map_trial_balance

OCTOBER = ["source_tb_northbeam_2026-10.csv", "source_tb_kestrel_2026-10.csv"]
ANSWER_KEY = {(r["entity_id"], r["account_number"]): r for r in read_csv(DATA_DIR / "answer_key.csv")}


def map_file(name):
    """Map one sample trial balance with no approved history (first period)."""
    tb = load_trial_balance(DATA_DIR / name)
    rows, candidates = map_trial_balance(tb, load_target_coa(), approved={})
    return tb, rows, candidates


class TestRuleMatching(unittest.TestCase):

    def test_2_every_source_account_appears_once(self):
        for name in OCTOBER + ["source_tb_northbeam_2026-11.csv"]:
            with self.subTest(file=name):
                tb, rows, _ = map_file(name)
                self.assertEqual(sorted(r["account_number"] for r in rows),
                                 sorted(r["account_number"] for r in tb))

    def test_5_suspense_accounts_stay_unmapped(self):
        for name in OCTOBER:
            _, rows, _ = map_file(name)
            suspense = [r for r in rows if r["method"] == "suspense"]
            self.assertEqual(len(suspense), 1, name)
            self.assertEqual(suspense[0]["target_id"], "")
            self.assertIn("SUSPENSE", suspense[0]["flags"])

    def test_5_must_flag_accounts_carry_a_flag(self):
        """Stage 3 checks the review queue itself; here every must-flag account
        in October must at least carry one flag."""
        for name in OCTOBER:
            _, rows, _ = map_file(name)
            for r in rows:
                if ANSWER_KEY[(r["entity_id"], r["account_number"])]["must_flag"] == "Y":
                    self.assertTrue(r["flags"], f"{r['entity_id']} {r['account_name']} has no flag")

    def test_6_number_traps_go_to_the_right_place(self):
        picks = {}
        for name in OCTOBER:
            for r in map_file(name)[1]:
                picks[(r["entity_id"], r["account_number"])] = r["target_id"]
        # The two traps the spec names.
        self.assertEqual(picks[("NBA", "1200")], "1100")   # Accounts Receivable, not 1200 Unbilled
        self.assertEqual(picks[("KML", "2200")], "2300")   # VAT Liability, not 2200 Deferred revenue
        # Every account the answer key marks as a number trap.
        for key, answer in ANSWER_KEY.items():
            if answer["difficulty"] == "trap":
                with self.subTest(account=key):
                    self.assertIn(picks[key], answer["acceptable_targets"].split(";"))

    def test_account_numbers_do_not_drive_the_match(self):
        """Change every account number and the picks must not move:
        the rules never match on number alone."""
        tb = load_trial_balance(DATA_DIR / OCTOBER[0])
        before, _ = map_trial_balance(tb, load_target_coa(), approved={})
        for r in tb:
            r["account_number"] = "X" + r["account_number"]
        after, _ = map_trial_balance(tb, load_target_coa(), approved={})
        self.assertEqual([r["target_id"] for r in before], [r["target_id"] for r in after])

    def test_top_three_candidates_and_scores(self):
        for name in OCTOBER:
            _, rows, candidates = map_file(name)
            for r in rows:
                if r["method"] == "suspense":
                    continue
                cands = candidates[(r["entity_id"], r["account_number"])]
                self.assertEqual(len(cands), 3)
                self.assertTrue(0 <= r["confidence"] <= 1)

    def test_print_accuracy(self):
        """Accuracy is only printed at this stage. Stage 3 makes it a pass/fail test."""
        right = mappable = 0
        for name in OCTOBER:
            r, m = accuracy(map_file(name)[1])
            right, mappable = right + r, mappable + m
        print(f"\n    Rules alone: {right} of {mappable} right on the first pick ({right / mappable:.0%})")


class TestHandCheckedMatching(unittest.TestCase):
    """Test 8, part 2: three accounts you can follow on paper.

    Trade Debtors (Asset)      -> synonym list says 'accounts receivable'
                                  = Lumina 1100 Accounts receivable, same type -> 0.95, no flags
    Suspense Account           -> never mapped, SUSPENSE flag
    Bank Current Account, a credit (overdrawn) balance
                               -> scored by similarity, so below 0.80: LOW_CONFIDENCE
    """

    def test_8_three_account_mapping(self):
        tb = [
            {"entity_id": "KML", "account_number": "1100", "account_name": "Trade Debtors",
             "source_type": "Asset", "balance": 500.0},
            {"entity_id": "KML", "account_number": "9998", "account_name": "Suspense Account",
             "source_type": "Suspense", "balance": 100.0},
            {"entity_id": "KML", "account_number": "1200", "account_name": "Bank Current Account",
             "source_type": "Asset", "balance": -600.0},
        ]
        rows, _ = map_trial_balance(tb, load_target_coa(), approved={}, materiality={})
        debtors, suspense, bank = rows
        self.assertEqual((debtors["target_id"], debtors["confidence"], debtors["method"]), ("1100", 0.95, "exact"))
        self.assertEqual(debtors["flags"], [])
        self.assertEqual((suspense["target_id"], suspense["flags"]), ("", ["SUSPENSE"]))
        self.assertEqual(bank["method"], "similarity")
        self.assertIn("LOW_CONFIDENCE", bank["flags"])


if __name__ == "__main__":
    unittest.main()
