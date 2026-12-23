"""Tests for the two controls added after stage 5:

1. Spreadsheet formulas in account names are escaped in every CSV the agent writes.
2. Approvals record who approved, and every approval is logged.

Run with:  python3 -m unittest discover tests -v
"""
import csv
import io
import tempfile
import unittest
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path

from coa_mapper.__main__ import main
from coa_mapper.agent import run
from coa_mapper.data import DATA_DIR, read_csv
from coa_mapper.rollup import approval_log_path, approve
from coa_mapper.safe_csv import safe_cell

REPO = Path(__file__).resolve().parent.parent
PICKS = REPO / "examples" / "sample-run" / "claude_picks.csv"

# A small trial balance whose account names try to run as spreadsheet formulas.
NASTY = [
    ("1010", '=HYPERLINK("http://example.invalid","Cash")', "1000.00", "0.00"),
    ("1020", "+SUM(1+1)*cmd", "0.00", "0.00"),
    ("2000", "@Accounts Payable", "0.00", "400.00"),
    ("4000", "-Sales", "0.00", "600.00"),
]


def write_tb(path, accounts):
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["entity_id", "entity_name", "period_end", "currency", "account_number",
                    "account_name", "debit", "credit"])
        for number, name, debit, credit in accounts:
            w.writerow(["NBA", "Demo Co", "2026-10-31", "USD", number, name, debit, credit])


class TestFormulaEscaping(unittest.TestCase):

    def test_safe_cell(self):
        self.assertEqual(safe_cell("=1+1"), "'=1+1")
        self.assertEqual(safe_cell("+cmd"), "'+cmd")
        self.assertEqual(safe_cell("-Sales"), "'-Sales")
        self.assertEqual(safe_cell("@SUM(A1)"), "'@SUM(A1)")
        self.assertEqual(safe_cell("\tTab"), "'\tTab")
        # Numbers and ordinary text are left alone.
        self.assertEqual(safe_cell("-12480.33"), "-12480.33")
        self.assertEqual(safe_cell("Accounts Receivable"), "Accounts Receivable")
        self.assertEqual(safe_cell(0.85), 0.85)

    def test_no_output_csv_starts_a_text_cell_with_a_formula_character(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            write_tb(tmp / "tb.csv", NASTY)
            run(tmp / "tb.csv", tmp / "out", None, approved_path=None)
            approve(tmp / "out" / "mapping.csv", tmp / "approved.csv", "=Reviewer")
            files = [tmp / "out" / n for n in ("mapping.csv", "review_queue.csv", "candidates.csv",
                                                "mapped_tb.csv")]
            files += [tmp / "approved.csv", approval_log_path(tmp / "approved.csv")]
            for path in files:
                with self.subTest(file=path.name):
                    for row in read_csv(path):
                        for value in row.values():
                            if value and value[0] in "=+-@\t\r":
                                float(value)   # only a plain number may start with -

            names = [r["account_name"] for r in read_csv(tmp / "out" / "mapping.csv")]
            self.assertEqual(names[0], "'" + NASTY[0][1])
            self.assertEqual(names[3], "'-Sales")
            balances = [r["balance"] for r in read_csv(tmp / "out" / "mapping.csv")]
            self.assertIn("-600.00", balances)       # negative balances stay numbers
            approver = read_csv(tmp / "approved.csv")[0]["approved_by"]
            self.assertEqual(approver, "'=Reviewer")

    def test_escaped_names_still_reuse_approvals_next_month(self):
        """An escaped name in the approved file still matches the same account next run."""
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            write_tb(tmp / "tb.csv", NASTY)
            run(tmp / "tb.csv", tmp / "oct", None, approved_path=None)
            approve(tmp / "oct" / "mapping.csv", tmp / "approved.csv", "Test Reviewer")
            nov = run(tmp / "tb.csv", tmp / "nov", None, approved_path=tmp / "approved.csv")
        mapped = [r for r in nov["rows"] if r["target_id"]]
        self.assertTrue(mapped)
        self.assertTrue(all(r["method"] == "approved" for r in mapped))


class TestApproverIsRecorded(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        run(DATA_DIR / "source_tb_kestrel_2026-10.csv", self.dir / "out", PICKS, approved_path=None)
        self.mapping = self.dir / "out" / "mapping.csv"
        self.approved = self.dir / "approved.csv"

    def tearDown(self):
        self.tmp.cleanup()

    def test_approval_needs_a_name(self):
        for blank in ("", "   ", None):
            with self.assertRaises(ValueError):
                approve(self.mapping, self.approved, blank)
        self.assertFalse(self.approved.exists())

    def test_name_and_date_are_saved_on_every_approved_row(self):
        count = approve(self.mapping, self.approved, "Jordan Lee")
        rows = read_csv(self.approved)
        self.assertEqual(count, 38)
        self.assertTrue(all(r["approved_by"] == "Jordan Lee" and r["approved_on"] for r in rows))

    def test_log_records_new_changed_and_reconfirmed(self):
        approve(self.mapping, self.approved, "Jordan Lee")
        # A reviewer overrides one account, then a second person approves again.
        rows = read_csv(self.mapping)
        for r in rows:
            if r["account_number"] == "4900":          # Other Income: 7100 -> 4900
                r["target_id"] = "4900"
        with open(self.mapping, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
        approve(self.mapping, self.approved, "Avery Chen")

        log = read_csv(approval_log_path(self.approved))
        self.assertEqual(len(log), 38 * 2)               # the log is only ever added to
        first, second = log[:38], log[38:]
        self.assertTrue(all(r["action"] == "new" and r["approved_by"] == "Jordan Lee" for r in first))
        changed = [r for r in second if r["action"] == "changed"]
        self.assertEqual(len(changed), 1)
        self.assertEqual((changed[0]["account_number"], changed[0]["previous_target_id"],
                          changed[0]["target_id"], changed[0]["approved_by"]),
                         ("4900", "7100", "4900", "Avery Chen"))
        self.assertEqual(sum(r["action"] == "reconfirmed" for r in second), 37)
        saved = {r["account_number"]: r for r in read_csv(self.approved)}
        self.assertEqual((saved["4900"]["target_id"], saved["4900"]["approved_by"]), ("4900", "Avery Chen"))

    def test_command_line_requires_by(self):
        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            main(["approve", str(self.mapping), "--approved", str(self.approved)])
        with redirect_stdout(io.StringIO()) as out:
            code = main(["approve", str(self.mapping), "--approved", str(self.approved), "--by", "Jordan Lee"])
        self.assertEqual(code, 0)
        self.assertIn("by Jordan Lee", out.getvalue())


if __name__ == "__main__":
    unittest.main()
