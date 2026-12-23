"""Run the whole agent on one trial balance and write every output file."""
from pathlib import Path

from .data import load_target_coa, load_trial_balance
from .match import (APPROVED_FILE, apply_picks, load_approved, load_picks,
                    map_trial_balance, write_candidates, write_mapping, write_review_queue)
from .rollup import rollup, tieout, write_mapped_tb, write_tieout

OUTPUT_DIR = Path(__file__).resolve().parent.parent / "output"


def run(tb_path, out_dir=OUTPUT_DIR, picks_path=None, approved_path=APPROVED_FILE):
    """Map one trial balance end to end.

    1. rules (match.py)            -> candidates.csv
    2. Claude Code's picks, if any -> merged into the rows
    3. roll-up and checks          -> mapped_tb.csv, tieout.md
    4. mapping.csv and review_queue.csv

    Returns a dict with rows, checks and warnings so callers can print a summary."""
    out = Path(out_dir)
    targets = load_target_coa()
    tb = load_trial_balance(tb_path)
    approved = load_approved(approved_path)

    rows, candidates = map_trial_balance(tb, targets, approved=approved)
    write_candidates(rows, candidates, out / "candidates.csv")
    warnings = apply_picks(rows, candidates, load_picks(picks_path), targets, approved=approved)

    mapped_tb = rollup(rows, targets)
    checks = tieout(rows, mapped_tb, tb)

    write_mapping(rows, out / "mapping.csv")
    write_review_queue(rows, out / "review_queue.csv")
    write_mapped_tb(mapped_tb, out / "mapped_tb.csv")
    write_tieout(checks, rows, tb, out / "tieout.md")
    return {"tb": tb, "rows": rows, "checks": checks, "warnings": warnings, "out": out}
