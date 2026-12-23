"""Stage 3 tests: Claude Code's judgment step.

The tests use the reviewed picks saved in examples/sample-run/claude_picks.csv,
so they run the same way every time without calling Claude.

Run with:  python3 -m unittest discover tests -v
"""
import tempfile
import unittest
from pathlib import Path

from coa_mapper.data import DATA_DIR, load_target_coa, load_trial_balance, read_csv
from coa_mapper.match import (accuracy, apply_picks, load_picks, map_trial_balance,
                              write_review_queue)

REPO = Path(__file__).resolve().parent.parent
SAMPLE_PICKS = REPO / "examples" / "sample-run" / "claude_picks.csv"
OCTOBER = ["source_tb_northbeam_2026-10.csv", "source_tb_kestrel_2026-10.csv"]
ANSWER_KEY = {(r["entity_id"], r["account_number"]): r for r in read_csv(DATA_DIR / "answer_key.csv")}


def map_with_picks(name, picks=None):
    """First-period run of one trial balance with the saved Claude picks merged."""
    targets = load_target_coa()
    rows, candidates = map_trial_balance(load_trial_balance(DATA_DIR / name), targets, approved={})
    picks = load_picks(SAMPLE_PICKS) if picks is None else picks
    warnings = apply_picks(rows, candidates, picks, targets, approved={})
    return rows, candidates, warnings


class TestJudgmentStep(unittest.TestCase):

    def test_4_at_least_90_percent_right_on_first_pick(self):
        right = mappable = 0
        for name in OCTOBER:
            r, m = accuracy(map_with_picks(name)[0])
            right, mappable = right + r, mappable + m
        print(f"\n    With Claude Code's picks: {right} of {mappable} right ({right / mappable:.0%})")
        self.assertGreaterEqual(right / mappable, 0.90)

    def test_5_every_must_flag_account_is_in_the_review_queue(self):
        for name in OCTOBER:
            rows = map_with_picks(name)[0]
            with tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp) / "review_queue.csv"
                write_review_queue(rows, path)
                queue = {(r["entity_id"], r["account_number"]) for r in read_csv(path)}
            for r in rows:
                key = (r["entity_id"], r["account_number"])
                if ANSWER_KEY[key]["must_flag"] == "Y":
                    self.assertIn(key, queue, f"{r['account_name']} is not in the review queue")

    def test_material_skips_high_confidence_picks(self):
        """A big balance gets MATERIAL only when the pick scores under 0.85:
        Host Royalties ($1.71M, high pick at 0.85) is left out, while
        Podcast Catalog Rights ($1.25M, medium pick at 0.70) stays in."""
        for name in OCTOBER:
            for r in map_with_picks(name)[0]:
                if r["confidence"] >= 0.85:
                    self.assertNotIn("MATERIAL", r["flags"], r["account_name"])
        rows = {r["account_number"]: r for r in map_with_picks(OCTOBER[0])[0]}
        self.assertNotIn("MATERIAL", rows["5000"]["flags"])
        self.assertIn("MATERIAL", rows["1600"]["flags"])

    def test_review_queue_is_largest_balance_first(self):
        rows = map_with_picks(OCTOBER[0])[0]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "review_queue.csv"
            write_review_queue(rows, path)
            balances = [abs(float(r["balance"])) for r in read_csv(path)]
        self.assertEqual(balances, sorted(balances, reverse=True))

    def test_6_every_number_trap_is_right_after_judgment(self):
        for name in OCTOBER:
            for r in map_with_picks(name)[0]:
                answer = ANSWER_KEY[(r["entity_id"], r["account_number"])]
                if answer["difficulty"] == "trap":
                    self.assertIn(r["target_id"], answer["acceptable_targets"].split(";"), r["account_name"])

    def test_saved_picks_are_all_used(self):
        """Every saved pick is one of its account's own candidates."""
        for name in OCTOBER:
            self.assertEqual(map_with_picks(name)[2], [], name)

    def test_picks_outside_the_candidates_are_ignored(self):
        rows, _, warnings = map_with_picks(OCTOBER[0], picks={
            ("NBA", "1030"): {"pick": "4000", "rating": "high", "reason": "made up"}})
        stripe = next(r for r in rows if r["account_number"] == "1030")
        self.assertNotEqual(stripe["target_id"], "4000")
        self.assertEqual(len(warnings), 1)

    def test_suspense_accounts_are_never_touched(self):
        rows, _, warnings = map_with_picks(OCTOBER[0], picks={
            ("NBA", "6900"): {"pick": "6900", "rating": "high", "reason": "made up"}})
        ama = next(r for r in rows if r["account_number"] == "6900")
        self.assertEqual((ama["target_id"], ama["flags"]), ("", ["SUSPENSE"]))
        self.assertEqual(len(warnings), 1)

    def test_none_leaves_the_account_unmapped_and_flagged(self):
        rows, _, _ = map_with_picks(OCTOBER[0], picks={
            ("NBA", "1030"): {"pick": "NONE", "rating": "low", "reason": "no fit"}})
        stripe = next(r for r in rows if r["account_number"] == "1030")
        self.assertEqual(stripe["target_id"], "")
        self.assertIn("LOW_CONFIDENCE", stripe["flags"])

    def test_scores_for_each_rating(self):
        rows = {r["account_number"]: r for r in map_with_picks(OCTOBER[0])[0]}
        self.assertEqual(rows["1010"]["confidence"], 0.85)   # high
        self.assertEqual(rows["1030"]["confidence"], 0.70)   # medium
        self.assertEqual(rows["2500"]["confidence"], 0.50)   # low
        self.assertEqual(rows["6110"]["confidence"], 0.60)   # medium, minus 0.10 credit balance on an expense


if __name__ == "__main__":
    unittest.main()
