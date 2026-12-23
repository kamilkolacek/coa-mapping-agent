"""Roll source balances up to the target chart, check the result, and approve it.

mapped_tb.csv  one line per target account, plus an UNMAPPED line for accounts
               a person still has to place (suspense accounts, NONE picks)
tieout.md      each check marked PASS or FAIL
"""
import csv
from datetime import datetime
from pathlib import Path

from .data import read_csv
from .safe_csv import safe_row

INCOME_STATEMENT = ("Revenue", "Expense", "Other")
UNMAPPED = "UNMAPPED"


def rollup(rows, targets):
    """Sum the mapped balances by target account. Returns a list of dicts in
    target chart order, with debit and credit columns like a trial balance."""
    totals = {t["account_id"]: 0.0 for t in targets}
    counts = {t["account_id"]: 0 for t in targets}
    totals[UNMAPPED], counts[UNMAPPED] = 0.0, 0
    for r in rows:
        key = r["target_id"] or UNMAPPED
        totals[key] += r["balance"]
        counts[key] += 1
    lines = []
    for t in targets + [{"account_id": UNMAPPED, "account_name": "Not mapped yet",
                         "account_type": "", "fs_line": ""}]:
        balance = round(totals[t["account_id"]], 2)
        if counts[t["account_id"]] == 0:
            continue          # leave out targets nothing maps to
        lines.append({
            "target_id": t["account_id"], "target_name": t["account_name"],
            "account_type": t["account_type"], "fs_line": t["fs_line"],
            "debit": max(balance, 0.0), "credit": max(-balance, 0.0),
            "balance": balance, "source_accounts": counts[t["account_id"]],
        })
    return lines


def tieout(rows, mapped_tb, tb):
    """The checks from the spec. Returns a list of (check, passed, detail).

    Accounts that are not mapped yet (suspense) are counted on their source
    side, so the checks prove the mapping moved nothing between lines of the
    statements; the UNMAPPED line still has to be cleared by a person."""
    unmapped = [r for r in rows if not r["target_id"]]

    def source_sum(types):
        return round(sum(a["balance"] for a in tb if a["source_type"] in types), 2)

    def mapped_sum(types):
        return round(sum(l["balance"] for l in mapped_tb if l["account_type"] in types), 2)

    def unmapped_sum(types):
        return round(sum(r["balance"] for r in unmapped if r["source_type"] in types), 2)

    checks = []

    total = round(sum(l["balance"] for l in mapped_tb), 2) + 0.0   # + 0.0 turns -0.00 into 0.00
    debits = round(sum(l["debit"] for l in mapped_tb), 2)
    credits = round(sum(l["credit"] for l in mapped_tb), 2)
    checks.append(("Mapped trial balance balances", total == 0,
                   f"debits {debits:,.2f}, credits {credits:,.2f}, difference {total:,.2f}"))

    # Net income is minus the sum of income statement balances (credits are negative).
    src_ni = -source_sum(INCOME_STATEMENT)
    map_ni = -mapped_sum(INCOME_STATEMENT)
    unm_ni = -unmapped_sum(INCOME_STATEMENT)
    checks.append(("Net income equals the source", round(map_ni + unm_ni, 2) == src_ni,
                   f"source {src_ni:,.2f}, mapped {map_ni:,.2f}, not mapped yet {unm_ni:,.2f}"))

    src_assets = source_sum(("Asset",))
    map_assets = mapped_sum(("Asset",))
    unm_assets = unmapped_sum(("Asset",))
    checks.append(("Total assets equal the source", round(map_assets + unm_assets, 2) == src_assets,
                   f"source {src_assets:,.2f}, mapped {map_assets:,.2f}, not mapped yet {unm_assets:,.2f}"))

    source_keys = sorted(a["account_number"] for a in tb)
    mapped_keys = sorted(r["account_number"] for r in rows)
    checks.append(("Every account mapped once", source_keys == mapped_keys,
                   f"{len(tb)} source accounts, {len(rows)} rows in mapping.csv, "
                   f"{len(unmapped)} not mapped yet"))
    return checks


def write_mapped_tb(lines, path):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    cols = ["target_id", "target_name", "account_type", "fs_line", "debit", "credit", "balance",
            "source_accounts"]
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for l in lines:
            w.writerow(safe_row({**l, "debit": f"{l['debit']:.2f}", "credit": f"{l['credit']:.2f}",
                                 "balance": f"{l['balance']:.2f}"}))


def write_tieout(checks, rows, tb, path):
    entity = f"{tb[0]['entity_name']} ({tb[0]['entity_id']}), {tb[0]['period_end']}, {tb[0]['currency']}"
    lines = [f"# Tie-out: {entity}", "", "| Check | Result | Detail |", "| --- | --- | --- |"]
    for name, passed, detail in checks:
        lines.append(f"| {name} | {'PASS' if passed else 'FAIL'} | {detail} |")
    unmapped = [r for r in rows if not r["target_id"]]
    if unmapped:
        lines += ["", "Not mapped yet (a person must place these before the close):", ""]
        lines += [f"- {r['account_number']} {r['account_name']}: {r['balance']:,.2f}" for r in unmapped]
    flagged = sum(1 for r in rows if r["flags"])
    lines += ["", f"{flagged} of {len(rows)} accounts are in review_queue.csv."]
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text("\n".join(lines) + "\n", encoding="utf-8")


APPROVED_COLUMNS = ["entity_id", "account_number", "account_name", "target_id", "approved_on",
                    "approved_by"]
LOG_COLUMNS = ["approved_at", "approved_by", "entity_id", "account_number", "account_name",
               "previous_target_id", "target_id", "action"]


def approve(mapping_path, approved_path, approved_by):
    """Copy a reviewed mapping.csv into the approved mappings file, and record
    who approved it.

    Run this only after a person has worked through review_queue.csv and
    corrected mapping.csv. Rows with no target (suspense) are not approved.
    Earlier approvals for other accounts are kept.

    approved_by is the reviewer's name. It is saved on every approved row and
    in approval_log.csv (next to the approved file), which gets one line per
    account each time it is approved: new, changed (with the previous target)
    or reconfirmed. The log is only ever added to. Returns rows approved."""
    approved_by = (approved_by or "").strip()
    if not approved_by:
        raise ValueError("approve needs the reviewer's name, for example --by \"Jordan Lee\"")
    approved = {}
    if Path(approved_path).exists():
        approved = {(r["entity_id"], r["account_number"]): r for r in read_csv(approved_path)}
    now = datetime.now().replace(microsecond=0)
    log = []
    for r in read_csv(mapping_path):
        if not r["target_id"]:
            continue
        key = (r["entity_id"], r["account_number"])
        previous = approved.get(key, {}).get("target_id", "")
        action = "new" if key not in approved else ("changed" if previous != r["target_id"] else "reconfirmed")
        approved[key] = {
            "entity_id": r["entity_id"], "account_number": r["account_number"],
            "account_name": r["account_name"], "target_id": r["target_id"],
            "approved_on": now.date().isoformat(), "approved_by": approved_by,
        }
        log.append({"approved_at": now.isoformat(sep=" "), "approved_by": approved_by,
                    "entity_id": r["entity_id"], "account_number": r["account_number"],
                    "account_name": r["account_name"], "previous_target_id": previous,
                    "target_id": r["target_id"], "action": action})

    Path(approved_path).parent.mkdir(parents=True, exist_ok=True)
    with open(approved_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=APPROVED_COLUMNS, restval="")
        w.writeheader()
        for key in sorted(approved):
            w.writerow(safe_row({c: approved[key].get(c, "") for c in APPROVED_COLUMNS}))

    log_path = approval_log_path(approved_path)
    new_file = not log_path.exists()
    with open(log_path, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=LOG_COLUMNS)
        if new_file:
            w.writeheader()
        for row in log:
            w.writerow(safe_row(row))
    return len(log)


def approval_log_path(approved_path):
    """approval_log.csv sits in the same folder as the approved mappings file."""
    return Path(approved_path).parent / "approval_log.csv"
