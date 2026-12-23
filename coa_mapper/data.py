"""Load the CSV files in data/ into plain lists of dicts.

Every loader returns simple Python lists and dicts, so you can print them and
see exactly what the agent is working with. Nothing here does any matching.

A trial balance row looks like this after loading:
    {
        "entity_id": "NBA", "entity_name": "Northbeam Audio LLC",
        "period_end": "2026-10-31", "currency": "USD",
        "account_number": "1200", "account_name": "Accounts Receivable",
        "debit": 684210.40, "credit": 0.0,
        "balance": 684210.40,        # debit minus credit: positive = debit balance
        "source_type": "Asset",      # looked up from source_account_ranges.csv
    }
"""
import csv
from pathlib import Path

# The data/ folder that ships with the repo.
DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def read_csv(path):
    """Read any CSV file into a list of dicts, one dict per row."""
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def load_target_coa(path=DATA_DIR / "target_coa.csv"):
    """Lumina's standard chart: account_id, account_name, account_type,
    fs_line, normal_balance (Debit or Credit) and description."""
    return read_csv(path)


def load_ranges(path=DATA_DIR / "source_account_ranges.csv"):
    """Each source chart's number ranges, e.g. NBA 1000-1999 = Asset."""
    rows = read_csv(path)
    for r in rows:
        # Numbers like "0030" are compared as whole numbers (30).
        r["range_start"] = int(r["range_start"])
        r["range_end"] = int(r["range_end"])
    return rows


def source_type(entity_id, account_number, ranges):
    """Return the account type (Asset, Liability, Equity, Revenue, Expense,
    Other or Suspense) for one source account, using its chart's own ranges.

    This is the only thing the account NUMBER is used for. We never match a
    source account to a target account by number, because two charts reuse
    the same numbers for different things."""
    number = int(account_number)
    for r in ranges:
        if r["entity_id"] == entity_id and r["range_start"] <= number <= r["range_end"]:
            return r["account_type"]
    raise ValueError(f"{entity_id} {account_number} is not in any range in source_account_ranges.csv")


def load_trial_balance(path, ranges=None):
    """Load one source trial balance and add balance and source_type to each row."""
    if ranges is None:
        ranges = load_ranges()
    rows = read_csv(path)
    for r in rows:
        r["debit"] = float(r["debit"] or 0)
        r["credit"] = float(r["credit"] or 0)
        r["balance"] = round(r["debit"] - r["credit"], 2)
        r["source_type"] = source_type(r["entity_id"], r["account_number"], ranges)
    numbers = [r["account_number"] for r in rows]
    if len(numbers) != len(set(numbers)):
        raise ValueError(f"{path}: an account number appears more than once")
    return rows


def total_balance(rows):
    """Sum of debit minus credit. A trial balance that balances returns 0.00."""
    return round(sum(r["balance"] for r in rows), 2)
