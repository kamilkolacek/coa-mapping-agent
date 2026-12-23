# Human in the loop

coa-mapping-agent drafts a chart of accounts mapping. People decide whether it's right. This page
says where a person must decide, what goes to the review queue and why, how a reviewer approves or
changes a pick, and what the agent never does on its own.

## Who decides what

| Decision | Who | How |
|---|---|---|
| Match accounts that the rules can settle (exact names, the synonym list, approved mappings) | Python | Rules in `coa_mapper/match.py` |
| Pick a target for accounts the rules score under 0.80 | Claude Code | `/map-review`, choosing only from that account's own three candidates, or `NONE` |
| Place suspense accounts (Suspense, Ask My Accountant, Uncategorized) | **A person** | The agent never maps them |
| Accept, change or reject every flagged pick | **A person** | Edit `output/mapping.csv` |
| Sign off the whole mapping for the first period | **A person** | `python3 -m coa_mapper approve output/mapping.csv --by "Your Name"` |
| Post anything to a ledger or ERP | **A person, outside this repo** | The agent has no way to do it |

## What the agent never does on its own

- **Write to a ledger.** It makes no journal entries and has no connection to any ERP or ledger.
  Its only outputs are files in `output/` and, when a person runs `approve`, the approved mappings file.
- **Approve its own work.** Approval is a separate command a person runs. Running the agent never
  approves anything, and `/map-review` doesn't run `approve`.
- **Map a suspense account.** Suspense accounts stay unmapped, even if Claude Code is asked to pick one.
- **Pick outside the candidates.** Claude Code's picks must be one of the account's three candidates.
  The code ignores any other pick and prints a warning.
- **Match on account number.** The number is only used to look up the account's type.

## What goes to the review queue, and why

Every row with at least one flag goes to `output/review_queue.csv`, largest balance first.

| Flag | When | Why a person looks |
|---|---|---|
| `LOW_CONFIDENCE` | Score under 0.80 | The agent isn't sure. This covers Claude Code's medium (0.70) and low (0.50) picks, and `NONE` |
| `CLOSE_CALL` | The rules picked, and the top two candidates are within 0.10 of each other | Two targets look equally good |
| `TYPE_MISMATCH` | Source and target types differ, or an operating revenue or expense account lands in non-operating other income and expense | It changes how the statements read |
| `SIGN` | The balance is on the wrong side for the target, such as an overdrawn bank account or an expense with a credit balance | The account may need reclassifying, not just mapping |
| `SUSPENSE` | Suspense-style account | It must be placed by a person before the close |
| `MATERIAL` | Balance at or over the entity's level in `data/materiality.csv`, not yet approved, not an exact name match, and scored under 0.85 | A large balance where the agent isn't highly confident |
| `NEW_ACCOUNT` | The entity has approved mappings, and this account isn't one of them, or its name changed since approval | Nobody has reviewed it yet |

**The 0.85 cutoff.** A pick scored 0.85 or more is treated as high confidence. That's Claude Code's
"high" rating, an exact or synonym match (0.95), or an approved mapping (1.00). Penalties come off
first: minus 0.30 if the types disagree and minus 0.10 if the balance is on the wrong side. So a high
pick with a wrong-side balance scores 0.75 and is flagged.

**Accounts that always need a person.** Whatever the score, these reach the queue: suspense
accounts, balances on the wrong side, type mismatches, Claude Code's medium and low picks, and new or
renamed accounts after the first approval. In the sample data, all 12 accounts the answer key marks
must-flag reach the queue, and a test fails if one doesn't.

**What doesn't come back.** Approved accounts return at 1.00 with no flags, as long as the name
hasn't changed. Claude Code's high picks and exact name matches on large balances don't get the
`MATERIAL` flag. A reviewer should still skim the full `mapping.csv` once for the first period.

## How a reviewer works the queue

1. Open `output/review_queue.csv`. Each row shows the source account, balance, the pick, its score,
   who made it (`method`), a one-line reason and the flags.
2. For each row, decide:
   - **Approve the pick:** leave the row in `output/mapping.csv` as it is.
   - **Override it:** change `target_id` (and `target_name`, for your own reference) on that
     account's row in `output/mapping.csv`. Any account in the target chart is allowed, not just the
     three candidates.
   - **Reject it for now:** clear `target_id` on that row. The account isn't approved, so it comes
     back next month as `NEW_ACCOUNT`.
   - **Place a suspense account:** fill in its `target_id`, or leave it blank until the balance is
     cleared out of suspense in the source books.
3. Check `output/tieout.md`. All four checks should pass. The tie-out reflects the agent's run, not
   your edits to `mapping.csv`, so if you moved an account between the balance sheet and the income
   statement, recheck those totals yourself.
4. Approve, with your name: `python3 -m coa_mapper approve output/mapping.csv --by "Your Name"`.
   Every row with a target is saved to `data/approved_mappings.csv` with today's date and your
   name, and added to `data/approval_log.csv`. Earlier approvals for other accounts are kept.
   The command won't run without a name.

## How approvals carry to the next month

The next run reuses each approved account at 1.00, with no flags and no penalties, as long as the
entity and account number match and the account name is the same. A renamed account is treated as
new and comes back for review. Only new, renamed and suspense accounts go to the queue, so after the
first period the review takes minutes. In the sample data, November's queue has 2 of 52 accounts.

To change an approved mapping, edit its row in `data/approved_mappings.csv`, or delete the row so the
account is mapped and reviewed again next run.

## Who should review

These are recommendations; the agent doesn't enforce them.

- **Separate preparing from approving.** The person who runs the agent and `/map-review` shouldn't
  be the only one who signs off. A senior accountant prepares; the controller or assistant
  controller approves.
- **A second reviewer for material accounts.** Have a second person agree every `MATERIAL` row and
  every override of a large balance before running `approve`.
- **Someone who knows the acquired company.** Policy calls, like whether a catalog is a content asset
  or an intangible, or a corporate card is a payable or an accrual, need someone who knows how the
  source books were kept.
- **Re-review after changes.** If the group chart, the synonym list or the materiality levels change,
  review the mapping again rather than relying on old approvals.

## Audit trail

What the files record today:

- `output/mapping.csv`: every account's target, score, method (`approved`, `exact`, `similarity`,
  `claude` or `suspense`), reason and flags.
- `output/candidates.csv`: the three candidates the rules offered for each account.
- `output/claude_picks.csv`: Claude Code's picks, ratings and reasons.
- `output/tieout.md`: the four checks, pass or fail.
- `data/approved_mappings.csv`: each approved account, its target, the approval date and who
  approved it.
- `data/approval_log.csv`: one line for every account each time it's approved, with the time, who
  approved it, the previous target and the new one, and whether it was new, changed or
  reconfirmed. The agent only ever adds to this file.

**Current gaps.**

- The approver's name is typed, not checked against a login, and the files are plain CSVs that
  anyone with access to the folder can edit. Keep the folder access-controlled and keep your own
  close sign-off as well.
- `output/` is overwritten on each run. Copy it to a dated folder (for example
  `runs/2026-10-northbeam/`) or use `--out` to keep each month's evidence.
- Overrides made by editing `mapping.csv` aren't logged separately. Comparing `mapping.csv` with
  `claude_picks.csv` shows what changed.

## When to stop and escalate

Stop, and take it to the controller before approving, when:

- Any check in `tieout.md` fails.
- The source trial balance doesn't balance.
- A suspense account has a material balance.
- Claude Code says `NONE` fits, or no target in the group chart fits an account. The group chart may
  need a new account, which is the controller's decision.
- A balance looks wrong rather than just mapped wrong, such as a large credit on an expense, an
  overdrawn bank account or a debit in a liability.
- The same account keeps coming back as `NEW_ACCOUNT` because its name keeps changing in the source
  system.
- Anything in the data looks like an instruction rather than an account name. Claude Code is told to
  treat data as data, but a person should check it.
