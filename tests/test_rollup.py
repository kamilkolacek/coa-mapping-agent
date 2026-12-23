"""Stage 4 tests: mapped trial balance, tie-out and reuse of approved mappings.

Run with:  python3 -m unittest discover tests -v
"""
import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from coa_mapper.__main__ import main
from coa_mapper.agent import run
from coa_mapper.data import DATA_DIR, load_target_coa, read_csv
from coa_mapper.rollup import approve, rollup, tieout

REPO = Path(__file__).resolve().parent.parent
PICKS = REPO / "examples" / "sample-run" / "claude_picks.csv"
OCTOBER = ["source_tb_northbeam_2026-10.csv", "source_tb_kestrel_2026-10.csv"]


class TestTieOut(unittest.TestCase):

    def test_3_mapped_trial_balance_ties_out(self):
        """Debits equal credits, and net income and total assets equal the source."""
        for name in OCTOBER:
            with self.subTest(file=name), tempfile.TemporaryDirectory() as tmp:
                result = run(DATA_DIR / name, tmp, PICKS, approved_path=None)
                for check, passed, detail in result["checks"]:
                    self.assertTrue(passed, f"{check}: {detail}")
                mapped = read_csv(Path(tmp) / "mapped_tb.csv")
                self.assertEqual(round(sum(float(l["balance"]) for l in mapped), 2), 0.0)
                self.assertIn("| PASS |", (Path(tmp) / "tieout.md").read_text())

    def test_tieout_catches_a_balance_sheet_account_moved_to_the_income_statement(self):
        tb = [
            {"account_number": "1", "source_type": "Asset", "balance": 100.0},
            {"account_number": "2", "source_type": "Revenue", "balance": -100.0},
        ]
        rows = [  # the asset was wrongly mapped to an expense account
            {"account_number": "1", "source_type": "Asset", "balance": 100.0, "target_id": "6900"},
            {"account_number": "2", "source_type": "Revenue", "balance": -100.0, "target_id": "4900"},
        ]
        checks = {c[0]: c[1] for c in tieout(rows, rollup(rows, load_target_coa()), tb)}
        self.assertTrue(checks["Mapped trial balance balances"])
        self.assertFalse(checks["Net income equals the source"])
        self.assertFalse(checks["Total assets equal the source"])

    def test_8_three_account_rollup(self):
        """Two source accounts land on Cash, one on Accounts payable:
           1000 Cash = 300 + 200 = 500 debit; 2000 AP = 500 credit."""
        rows = [
            {"account_number": "a", "source_type": "Asset", "balance": 300.0, "target_id": "1000"},
            {"account_number": "b", "source_type": "Asset", "balance": 200.0, "target_id": "1000"},
            {"account_number": "c", "source_type": "Liability", "balance": -500.0, "target_id": "2000"},
        ]
        lines = {l["target_id"]: l for l in rollup(rows, load_target_coa())}
        self.assertEqual(set(lines), {"1000", "2000"})
        self.assertEqual((lines["1000"]["debit"], lines["1000"]["source_accounts"]), (500.0, 2))
        self.assertEqual(lines["2000"]["credit"], 500.0)


class TestReuse(unittest.TestCase):

    def test_7_november_reuses_october_approvals(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            october = run(DATA_DIR / "source_tb_northbeam_2026-10.csv", tmp / "oct", PICKS, approved_path=None)
            approve(tmp / "oct" / "mapping.csv", tmp / "approved.csv", "Test Reviewer")
            november = run(DATA_DIR / "source_tb_northbeam_2026-11.csv", tmp / "nov", PICKS,
                           approved_path=tmp / "approved.csv")

        october_mapped = {r["account_number"] for r in october["rows"] if r["target_id"]}
        for r in november["rows"]:
            if r["account_number"] in october_mapped:
                self.assertEqual((r["method"], r["confidence"], r["flags"]), ("approved", 1.0, []),
                                 r["account_name"])
        new = [r["account_number"] for r in november["rows"] if "NEW_ACCOUNT" in r["flags"]]
        self.assertEqual(new, ["6120"])
        influencer = next(r for r in november["rows"] if r["account_number"] == "6120")
        self.assertEqual(influencer["target_id"], "6200")
        suspense = next(r for r in november["rows"] if r["account_number"] == "6900")
        self.assertEqual((suspense["target_id"], suspense["flags"]), ("", ["SUSPENSE"]))

    def test_approve_skips_unmapped_rows(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            run(DATA_DIR / "source_tb_kestrel_2026-10.csv", tmp, PICKS, approved_path=None)
            count = approve(tmp / "mapping.csv", tmp / "approved.csv", "Test Reviewer")
            approved = read_csv(tmp / "approved.csv")
        self.assertEqual(count, 38)                       # 39 accounts less the suspense account
        self.assertNotIn("9998", {r["account_number"] for r in approved})

    def test_a_renamed_account_comes_back_for_review(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            run(DATA_DIR / "source_tb_northbeam_2026-10.csv", tmp, PICKS, approved_path=None)
            approve(tmp / "mapping.csv", tmp / "approved.csv", "Test Reviewer")
            text = (tmp / "approved.csv").read_text().replace("Chase Savings", "Old Savings Name")
            (tmp / "approved.csv").write_text(text)
            result = run(DATA_DIR / "source_tb_northbeam_2026-11.csv", tmp / "nov", None,
                         approved_path=tmp / "approved.csv")
        savings = next(r for r in result["rows"] if r["account_number"] == "1020")
        self.assertNotEqual(savings["method"], "approved")
        self.assertIn("NEW_ACCOUNT", savings["flags"])


class TestCommandLine(unittest.TestCase):

    def test_python_m_coa_mapper_runs_end_to_end(self):
        with tempfile.TemporaryDirectory() as tmp, redirect_stdout(io.StringIO()) as out:
            code = main([str(DATA_DIR / OCTOBER[1]), "--picks", str(PICKS), "--out", tmp,
                         "--approved", str(Path(tmp) / "none.csv")])
            files = sorted(p.name for p in Path(tmp).iterdir())
        self.assertEqual(code, 0)
        self.assertEqual(files, ["candidates.csv", "mapped_tb.csv", "mapping.csv",
                                 "review_queue.csv", "tieout.md"])
        self.assertIn("38 of 38 right", out.getvalue())


if __name__ == "__main__":
    unittest.main()
