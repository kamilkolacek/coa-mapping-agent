# coa-mapping-agent

An open-source agent that maps an acquired company's trial balance to a group's standard chart of accounts, scores every match, and sends only the doubtful or risky accounts to a person for review.

> **Status:** in development. Stages 1 to 4 of 5 are done: the agent maps, scores and flags each account, Claude Code's `/map-review` step decides the rest, and the mapped trial balance is tied out and can be approved for reuse next period (see [Roadmap](#roadmap)). Figures below marked *target* are goals, not results yet.

## The problem

After an acquisition or an ERP migration, the controller's team must map every source account to the group chart before the first consolidated close. Done by hand in Excel, this takes days, and the easy-looking parts are where mistakes hide:

- **Numbers collide.** Two charts reuse the same account numbers for different things. In the sample data, the acquired company's `1200 Accounts Receivable` would land on the group's `1200 Unbilled receivables` if you matched on number.
- **Names differ.** UK charts say *Trade Debtors*, *Prepayments*, *VAT Liability* and *Profit and Loss Account*; US charts say *Accounts receivable*, *Prepaid expenses*, *Sales tax payable* and *Retained earnings*.
- **Some calls need judgment.** Is a podcast catalog a content asset or an intangible? Is a corporate card balance a payable or an accrual?

On the sample data, matching on account number gets 19 of 88 accounts right (22%). Matching on account names gets 30 (34%).

## How it works

Plain Python does the matching math and the checks. Claude Code makes the judgment calls the rules can't settle. A person approves the result. Nothing is written to a ledger.

1. **Reuse** any mapping a person approved in an earlier period.
2. **Stop** suspense accounts (Suspense, Ask My Accountant, Uncategorized). They are never mapped automatically.
3. **Match** exact names, or names in a synonym list, to a target of the same type.
4. **Score** the rest by name and description similarity within the same type, and keep the top three candidates.
5. **Decide** with Claude Code: for anything still under 0.80, it picks one of the three candidates, gives a one-line reason, and rates its own confidence.
6. **Check** that the mapped trial balance still balances, and build the review queue.

The agent never matches on account number alone.

### Confidence score

| Method | Score |
| --- | --- |
| Approved in an earlier period | 1.00 |
| Exact name or synonym match, same type | 0.95 |
| Name similarity, same type | 0.50 to 0.89 |
| Claude Code pick (high, medium, low) | 0.85, 0.70, 0.50 |
| Type doesn't agree | minus 0.30 |
| Balance on the wrong side for the target | minus 0.10 |

### Review flags

| Flag | When |
| --- | --- |
| `LOW_CONFIDENCE` | Score under 0.80 |
| `CLOSE_CALL` | Top two candidates within 0.10 of each other |
| `TYPE_MISMATCH` | Source and target account types differ |
| `SIGN` | Balance on the wrong side, such as an overdrawn bank account |
| `SUSPENSE` | Suspense-style account, left unmapped |
| `MATERIAL` | Balance over the entity's materiality level and not yet approved |
| `NEW_ACCOUNT` | Not in last period's approved mappings |

A reviewer clears the queue and signs off the whole mapping once for the first period. After that, only new or changed accounts come back.

## Quick start

Requires Python 3.10 or later. Standard library only, nothing to install.

```bash
git clone https://github.com/kamilkolacek/coa-mapping-agent.git
cd coa-mapping-agent
python3 -m coa_mapper data/source_tb_northbeam_2026-10.csv   # map one trial balance
python3 -m unittest discover tests -v                        # run the tests
```

Then open the repo in Claude Code and run `/map-review` to have Claude decide the low-confidence accounts.

## Outputs

All written to `output/`:

| File | What it holds |
| --- | --- |
| `mapping.csv` | One row per source account: target, confidence, method, one-line reason, flags |
| `review_queue.csv` | The flagged rows, largest balance first |
| `mapped_tb.csv` | Source balances rolled up to the target chart |
| `tieout.md` | Each check marked pass or fail |

## Sample data

Synthetic data for **Lumina Streaming Co.**, a made-up streaming company, and two made-up acquisitions. All names and figures are fictional. Trial balances are at Oct 31, 2026, with income statement accounts year to date, and every file balances to zero.

| File | What it holds |
| --- | --- |
| `data/target_coa.csv` | Lumina's standard chart, 47 accounts with type, statement line, normal balance and description |
| `data/source_tb_northbeam_2026-10.csv` | Northbeam Audio LLC, a US podcast company with a QuickBooks-style chart, 51 accounts, USD |
| `data/source_tb_kestrel_2026-10.csv` | Kestrel Media Ltd, a UK company with Sage-style codes and UK terms, 39 accounts, GBP |
| `data/source_tb_northbeam_2026-11.csv` | Northbeam a month later, with one new account to test reuse of approved mappings |
| `data/source_account_ranges.csv` | Each source chart's number ranges by account type |
| `data/answer_key.csv` | The right target for every account, other acceptable targets, and whether it must be flagged |

The accounts are built to test the hard parts:

| Kind | Northbeam | Kestrel | Example |
| --- | --- | --- | --- |
| Easy | 15 | 8 | Chase Savings to Cash |
| Medium | 16 | 16 | Trade Debtors to Accounts receivable |
| Hard | 7 | 9 | Profit and Loss Account to Retained earnings |
| Number trap | 12 | 5 | Kestrel 7000 Gross Wages, not Lumina 7000 Interest expense |
| Suspense | 1 | 1 | Ask My Accountant, never mapped |

Twelve accounts must reach the review queue, including a $1.25M podcast catalog, an overdrawn UK bank account, a corporate card balance, an expense account with a credit balance, both suspense accounts, and November's new account. Where reasonable people disagree, the answer key accepts either target but still expects the flag.

## Tests

Python's built-in `unittest`:

1. Each sample trial balance balances.
2. Every source account appears exactly once in `mapping.csv`.
3. The mapped trial balance still balances, and net income and total assets equal the source.
4. At least 90% of mappable accounts match the answer key on the first pick (*target*).
5. Every must-flag account is in the review queue, and both suspense accounts stay unmapped.
6. The number traps map to the right accounts.
7. November reuses October's approved mappings at 1.00 and flags only the new account.
8. A hand-checked three-account example that can be followed on paper.

## Roadmap

| Stage | What it adds | Done when |
| --- | --- | --- |
| 1 | Load the data and check it balances | Tests 1 and 8 pass |
| 2 | Rule matching, scores and flags | Tests 2, 5 and 6 pass |
| 3 | Claude Code judgment step (`/map-review`) | Test 4 passes |
| 4 | Mapped trial balance, tie-out and reuse of approved mappings | Tests 3 and 7 pass |
| 5 | Sample run under `examples/sample-run/` | This README shows real results |

Later: currency translation, department and cost center mapping, and an audit log of every pick and approval.

## What it does not do

- Write journal entries or change any ledger.
- Translate currencies (Kestrel stays in GBP for now).
- Replace a reviewer's sign-off. It drafts the mapping; a person approves it.

## License

MIT. See [LICENSE](LICENSE).
