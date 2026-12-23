"""Command line.

Map a trial balance (writes output/):
    python3 -m coa_mapper data/source_tb_northbeam_2026-10.csv
    python3 -m coa_mapper data/source_tb_northbeam_2026-10.csv --picks output/claude_picks.csv

Approve a reviewed mapping, so next period reuses it (your name is recorded):
    python3 -m coa_mapper approve output/mapping.csv --by "Your Name"
"""
import argparse
import sys
from collections import Counter

from .agent import OUTPUT_DIR, run
from .match import APPROVED_FILE, accuracy
from .rollup import approval_log_path, approve


def main(argv):
    if argv and argv[0] == "approve":
        p = argparse.ArgumentParser(prog="python3 -m coa_mapper approve")
        p.add_argument("mapping", help="a reviewed mapping.csv")
        p.add_argument("--by", required=True, help="the reviewer's name, recorded with every approval")
        p.add_argument("--approved", default=APPROVED_FILE, help="approved mappings file to update")
        a = p.parse_args(argv[1:])
        try:
            n = approve(a.mapping, a.approved, a.by)
        except ValueError as err:
            print(f"Not approved: {err}")
            return 1
        print(f"Approved {n} mappings by {a.by.strip()} into {a.approved}")
        print(f"Logged in {approval_log_path(a.approved)}")
        return 0

    p = argparse.ArgumentParser(prog="python3 -m coa_mapper")
    p.add_argument("trial_balance", help="a source trial balance CSV")
    p.add_argument("--picks", help="Claude Code's picks (output/claude_picks.csv from /map-review)")
    p.add_argument("--out", default=OUTPUT_DIR, help="folder for the output files (default output/)")
    p.add_argument("--approved", default=APPROVED_FILE, help="approved mappings from earlier periods")
    a = p.parse_args(argv)

    result = run(a.trial_balance, a.out, a.picks, a.approved)
    rows = result["rows"]
    for w in result["warnings"]:
        print("Warning:", w)
    first = result["tb"][0]
    print(f"{first['entity_name']}, {first['period_end']}: {len(rows)} accounts")
    for method, n in Counter(r["method"] for r in rows).most_common():
        print(f"  {method:<11}{n:>4}")
    waiting = sum(1 for r in rows if r["method"] == "similarity" and r["confidence"] < 0.80)
    if waiting:
        print(f"{waiting} accounts are under 0.80 and waiting for /map-review in Claude Code.")
    print(f"{sum(1 for r in rows if r['flags'])} accounts in the review queue.")
    for name, passed, detail in result["checks"]:
        print(f"  {'PASS' if passed else 'FAIL'}  {name}: {detail}")
    try:
        right, mappable = accuracy(rows)
        print(f"Against the sample answer key: {right} of {mappable} right on the first pick "
              f"({right / mappable:.0%}).")
    except KeyError:
        pass   # not one of the sample trial balances
    print(f"Wrote mapping.csv, review_queue.csv, candidates.csv, mapped_tb.csv and tieout.md to {result['out']}")
    return 0 if all(passed for _, passed, _ in result["checks"]) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
