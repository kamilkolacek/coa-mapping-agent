# Instructions: Chart of Accounts Mapping Agent

A step-by-step guide for controllers and finance teams. You don't need to know Python. You type a few commands, review a short list of accounts, and approve the mapping.

For what the agent does and how well it scores, see the [README](README.md).

## 1. What you need

- **Python 3.10 or later.** Check with `python3 --version`. If it's missing, install it from [python.org](https://www.python.org/downloads/).
- **Claude Code**, for the judgment step. See [Claude Code](https://docs.claude.com/en/docs/claude-code/overview).
- **Git**, to download the repo. Or use the green **Code → Download ZIP** button on GitHub.

There are no packages to install. Everything uses Python's standard library.

## 2. Install

```bash
git clone https://github.com/kamilkolacek/coa-mapping-agent.git
cd coa-mapping-agent
python3 -m unittest discover tests      # should end with "OK"
```

Run every command in this guide from the `coa-mapping-agent` folder.

## 3. Try it on the sample data first

```bash
python3 -m coa_mapper data/source_tb_northbeam_2026-10.csv --picks examples/sample-run/claude_picks.csv
```

This maps the made-up Northbeam trial balance with the saved Claude picks and writes the results to `output/`. Open `output/review_queue.csv` in Excel to see what a reviewer works through.

## 4. Prepare your own files

All files are CSV (comma-separated) with a header row. Amounts are plain numbers: no thousands separators, no currency symbols, no brackets for negatives. Save from Excel as **CSV UTF-8**.

### Your trial balance (one file per entity per month)

| Column | Example | Notes |
|---|---|---|
| `entity_id` | `NBA` | A short code for the entity, used in the other files too |
| `entity_name` | `Northbeam Audio LLC` | |
| `period_end` | `2026-10-31` | |
| `currency` | `USD` | The agent doesn't translate currencies |
| `account_number` | `1200` | Kept as text, so leading zeros like `0030` stay |
| `account_name` | `Accounts Receivable` | The agent matches mainly on this |
| `debit` | `684210.40` | Use 0 when the balance is a credit |
| `credit` | `0.00` | Use 0 when the balance is a debit |

The file must balance (total debits equal total credits), and each account number may appear only once. Income statement accounts can be year to date or the month; the tie-out works either way.

### Your source chart's number ranges: `data/source_account_ranges.csv`

Add a row for each range in the acquired company's chart. The agent uses this only to tell an asset from an expense. It never matches on the number itself.

```
entity_id,range_start,range_end,account_type
NBA,1000,1999,Asset
NBA,2000,2999,Liability
```

`account_type` must be one of `Asset`, `Liability`, `Equity`, `Revenue`, `Expense`, `Other` (for other income and expense) or `Suspense`. Every account number in the trial balance must fall in a range.

### Your group chart: `data/target_coa.csv`

Replace the Lumina chart with yours, keeping these columns:

| Column | Example | Notes |
|---|---|---|
| `account_id` | `1100` | |
| `account_name` | `Accounts receivable` | |
| `account_type` | `Asset` | `Asset`, `Liability`, `Equity`, `Revenue`, `Expense` or `Other` |
| `fs_line` | `Current assets` | Your statement line |
| `normal_balance` | `Debit` | `Debit` or `Credit`; contra accounts like accumulated depreciation are `Credit` |
| `description` | `Billed amounts owed by customers (trade debtors)` | A short description helps the matching a lot. List common source names here |

### Your materiality level: `data/materiality.csv`

```
entity_id,materiality,currency,basis
NBA,140000,USD,About 5% of total assets
```

A large balance gets the `MATERIAL` flag when the agent isn't highly confident about its pick. If you leave your entity out of this file, nothing gets that flag.

### Optional: add terms to `data/synonyms.csv`

If your companies use their own terms (for example, `debtors` for accounts receivable), add a row with the term and what it means. Keep it to general terms, not one-off account answers.

## 5. Run a month

**Step 1. Map with the rules.**

```bash
python3 -m coa_mapper data/your_trial_balance.csv
```

It prints how many accounts were matched, how many wait for Claude, and the four tie-out checks.

**Step 2. Let Claude decide the rest.** Start Claude Code in the folder and run the command:

```bash
claude
> /map-review
```

Claude looks at each account the rules scored under 0.80, picks one of its three candidates (or says none fits), writes a one-line reason and rates itself high, medium or low. It saves its picks to `output/claude_picks.csv` and reruns the agent with them.

To rerun yourself with the picks:

```bash
python3 -m coa_mapper data/your_trial_balance.csv --picks output/claude_picks.csv
```

**Step 3. Check the tie-out.** Open `output/tieout.md`. All four checks should say PASS. Any account listed under "Not mapped yet" (suspense accounts, and anything Claude said doesn't fit) must be placed by a person before the close.

## 6. Work the review queue and approve

1. Open `output/review_queue.csv`. It lists every flagged account, largest balance first, with the pick, its score, a one-line reason and the flags. The flags are explained in the [README](README.md#review-flags).
2. For each row, agree with the pick or correct it. To correct one, open `output/mapping.csv` and change `target_id` (and `target_name`, for your own reference) on that account's row. For a suspense account you've placed, fill in its `target_id`.
3. Skim the rest of `mapping.csv` too. It's short work, and the first period's approval is what every later month relies on.
4. When you're satisfied, approve with your name:

```bash
python3 -m coa_mapper approve output/mapping.csv --by "Your Name"
```

This saves the mapping to `data/approved_mappings.csv`, with the date and your name on every row, and adds a line for each account to `data/approval_log.csv` (new, changed or reconfirmed, with the previous target). Rows with no target are not approved, so they come back next month.

Each run overwrites `output/`. To keep a month's results, copy the folder first, for example to `runs/2026-10-northbeam/`, or run with `--out runs/2026-10-northbeam`.

Map one entity at a time: run, review and approve it, then start the next one. `/map-review` always reads the files in `output/`.

## 7. Next month

```bash
python3 -m coa_mapper data/your_trial_balance_next_month.csv
```

Every account you approved comes back at 1.00 with no flags. Only new accounts, renamed accounts and suspense accounts go to the review queue, marked `NEW_ACCOUNT` or `SUSPENSE`. Run `/map-review` if any are waiting, review them, and approve again. Approving adds to the saved file; earlier approvals stay.

## 8. Common problems

| What you see | What it means and what to do |
|---|---|
| `python3: command not found` | Install Python 3.10 or later from python.org. On Windows, try `py` instead of `python3` |
| `could not convert string to float: '1,000.00'` | An amount has a comma, currency symbol or bracket. Save the amounts as plain numbers |
| `ZZZ 1010 is not in any range in source_account_ranges.csv` | Add the entity's number ranges to `data/source_account_ranges.csv`, or fix the account number |
| `an account number appears more than once` | Combine the duplicate rows in your trial balance |
| `FAIL  Mapped trial balance balances` | Your source trial balance doesn't balance. Fix the export and rerun |
| `FAIL  Net income equals the source` or `FAIL  Total assets equal the source` | An account was mapped across statements, such as a balance sheet account into an expense. Find it in `mapping.csv` and correct it |
| `/map-review` says to run the agent first | Run step 1 so `output/candidates.csv` exists |
| `Warning: ... pick ... is not one of ...` | Claude picked a target outside that account's candidates, so the agent ignored it and kept the rule's pick. Review that account yourself |
| Nothing has the `MATERIAL` flag | Add your entity to `data/materiality.csv` |
| An approved account came back as `NEW_ACCOUNT` | Its name changed since it was approved. Check it, then approve again |
| `the following arguments are required: --by` | Add your name to the approve command: `--by "Your Name"` |
| An account name shows with a `'` in front in Excel | The agent escaped a name that starts with `=`, `+`, `-` or `@`, so it can't run as a formula. The name itself is unchanged |
| No accuracy line in the output | Normal for your own data. The accuracy line only shows for the sample files, which have an answer key |

## 9. Before you use real data

- This repo is public. Don't commit real trial balances, approved mappings or outputs to it. Keep your own copy private, or keep real files outside the repo folder and point the commands at them.
- The agent drafts the mapping. A person reviews and approves it. It doesn't write journal entries or change any ledger.
- Currency translation, department mapping and consolidation entries are not included yet.

## More

- [README.md](README.md): what the agent does, results, how it works
- [CLAUDE.md](CLAUDE.md): the rules Claude Code follows in this repo
- [.claude/commands/map-review.md](.claude/commands/map-review.md): the exact instructions for the judgment step

## License

MIT. See [LICENSE](LICENSE).
