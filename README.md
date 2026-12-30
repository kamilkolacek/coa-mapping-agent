# coa-mapping-agent

![python](https://img.shields.io/badge/python-3.10%2B-blue)
![dependencies](https://img.shields.io/badge/dependencies-none-brightgreen)
![license](https://img.shields.io/badge/license-MIT-lightgrey)

**An open-source Claude Code agent that maps an acquired company's trial balance to the group's standard chart of accounts. It scores every match, explains each pick, ties the mapped trial balance back to the source, and sends only the doubtful or risky accounts to a person for review.**

Part of a series of finance agents. All data is synthetic, for the fictional **Lumina Streaming Co.** and two made-up acquisitions.

> Python does the math. Claude does the judgment. A person approves the mapping. Nothing is written to a ledger.

---

## Media

**[COA Mapping Agent Step-by-Step Video](media/COA%20Mapping%20Agent%20Step-by-Step%20Video.mp4)** (2 minutes 20 seconds, 1080p, narrated, with subtitles): the agent working through one month step by step, from loading the two trial balances through the rules, Claude Code's judgment calls, the review queue, the tie-out and approval, to November's short review. The screens are mock-ups of the sample data, and the voice is Kokoro, an open-source voice model (Apache 2.0). Every figure in it comes from a fresh run of the sample data, the same as [`examples/sample-run/`](examples/sample-run/).

**[COA Mapping Overview Video](media/COA%20Mapping%20Overview%20Video.mp4)** (30 seconds, 1080p, with music): the whole process on the sample data, from loading the two trial balances to the review queue, the tie-out and the second month. Every figure in it comes from [`examples/sample-run/`](examples/sample-run/).

---

## The problem

After an acquisition or an ERP migration, the controller's team must map every source account to the group chart before the first consolidated close. Done by hand in Excel, this takes days, and the easy-looking parts are where mistakes hide:

- **Numbers collide.** Two charts reuse the same account numbers for different things. The acquired company's `1200 Accounts Receivable` would land on the group's `1200 Unbilled receivables` if you matched on number.
- **Names differ.** UK charts say *Trade Debtors*, *Prepayments*, *VAT Liability* and *Profit and Loss Account*; US charts say *Accounts receivable*, *Prepaid expenses*, *Sales tax payable* and *Retained earnings*.
- **Some calls need judgment.** Is a podcast catalog a content asset or an intangible? Is a corporate card balance a payable or an accrual?

## Results on the sample data

88 accounts from two acquisitions at Oct 31, 2026, scored against the answer key in [`data/answer_key.csv`](data/answer_key.csv):

| Approach | Right on the first pick |
|---|---|
| Match on account number | 19 of 88 (22%) |
| Match on account name only | 30 of 88 (34%) |
| **This agent: rules alone** | **82 of 88 (93%)** |
| **This agent: rules plus Claude Code's picks** | **88 of 88 (100%)** |

- **Every risky account reached the review queue:** all 12 accounts the answer key marks must-flag (11 in October, 1 new in November), including both suspense accounts, which stay unmapped.
- **Every number trap mapped correctly:** all 17 accounts that share a number with a different Lumina account.
- **Every tie-out passes:** the mapped trial balance balances, and net income and total assets equal the source.
- **The second month is short.** In November, the 50 accounts approved in October come back at 1.00 with no flags, and the queue holds only the new account and the suspense account.

The saved picks in [`examples/sample-run/claude_picks.csv`](examples/sample-run/claude_picks.csv) were made by Claude Code in a session that had seen the answer key while the sample data was built, so treat 100% as a ceiling. A fresh `/map-review` run is the honest test, and the rules alone already clear the 90% bar.

---

## 2-minute quickstart

**You need:** Python 3.10+ and [Claude Code](https://docs.claude.com/en/docs/claude-code/overview). No packages to install (standard library only).

```bash
# 1. Get the code
git clone https://github.com/kamilkolacek/coa-mapping-agent.git
cd coa-mapping-agent

# 2. Map a trial balance with the rules (a few seconds)
python3 -m coa_mapper data/source_tb_northbeam_2026-10.csv
```

You'll see:

```
Northbeam Audio LLC, 2026-10-31: 51 accounts
  similarity   41
  exact         9
  suspense      1
37 accounts are under 0.80 and waiting for /map-review in Claude Code.
39 accounts in the review queue.
  PASS  Mapped trial balance balances: debits 7,670,439.58, credits 7,670,439.58, difference 0.00
  PASS  Net income equals the source: source 876,539.45, mapped 884,351.80, not mapped yet -7,812.35
  PASS  Total assets equal the source: source 2,812,253.13, mapped 2,812,253.13, not mapped yet 0.00
  PASS  Every account mapped once: 51 source accounts, 51 rows in mapping.csv, 1 not mapped yet
Against the sample answer key: 44 of 50 right on the first pick (88%).
```

```bash
# 3. Let Claude make the judgment calls
claude
> /map-review
```

Claude reads the top three candidates for each account the rules left under 0.80, picks one (or says none fits) with a one-line reason, rates itself high, medium or low, and reruns the agent with its picks.

```bash
# 4. Review output/review_queue.csv, fix anything in output/mapping.csv, then approve
python3 -m coa_mapper approve output/mapping.csv --by "Your Name"

# 5. Next month, only new or renamed accounts come back
python3 -m coa_mapper data/source_tb_northbeam_2026-11.csv

# Run the tests
python3 -m unittest discover tests -v
```

To skip Claude and use the saved picks instead: `python3 -m coa_mapper data/source_tb_northbeam_2026-10.csv --picks examples/sample-run/claude_picks.csv`.

**Using your own trial balances?** [INSTRUCTIONS.md](INSTRUCTIONS.md) walks through preparing the files, running a month, working the review queue, approving, and fixing common problems.

**Want the picture first?** The [step-by-step guide](docs/GUIDE.md) shows the whole process in flow charts, and there's a [PDF copy](docs/COA_Mapping_Agent_Guide.pdf) to share or upload.

---

## What the review queue looks like

[`review_queue.csv`](examples/sample-run/northbeam-2026-10/review_queue.csv) lists the flagged accounts, largest balance first, with the pick, its score, who made it and why. Some rows from Northbeam's first month:

| Source account | Balance | Mapped to | Score | Flags | Reason |
|---|---|---|---|---|---|
| 1600 Podcast Catalog Rights | 1,250,000.00 | 1400 Content assets | 0.70 | LOW_CONFIDENCE, MATERIAL | Catalog rights fit content assets but could be an intangible from the deal; large balance needs a person to confirm |
| 6030 Contractors - Editors | 238,600.00 | 6000 Salaries and wages | 0.70 | LOW_CONFIDENCE, MATERIAL | Contract editors fit contract labor in salaries and wages; could be professional fees depending on the arrangement |
| 2500 Host Royalties Payable | -176,420.00 | 2000 Accounts payable | 0.50 | LOW_CONFIDENCE, MATERIAL | Royalties owed to hosts; Content liabilities (2400) may fit better but was not a candidate |
| 3100 Members' Distributions | 120,000.00 | 3100 Retained earnings | 0.60 | SIGN, LOW_CONFIDENCE | Distributions to LLC members reduce retained earnings; some groups net them against members' capital |
| 6900 Ask My Accountant | 7,812.35 | not mapped | 0.00 | SUSPENSE | Suspense-style account: never mapped automatically |
| 6110 Promo Swaps | -4,500.00 | 6200 Marketing and advertising | 0.60 | SIGN, LOW_CONFIDENCE | Promotional swaps are a marketing program; the credit balance is unusual for an expense and should be checked |

In the first month the queue holds 9 of 51 Northbeam accounts and 5 of 39 Kestrel accounts. A large balance gets the `MATERIAL` flag only when the pick scores under 0.85, so a $1.25M catalog with a judgment call comes back while a $1.71M royalties account Claude is sure about doesn't. Once the first mapping is approved, the queue drops to new and renamed accounts only (2 of 52 in November).

Full outputs for both companies and for November are in [`examples/sample-run/`](examples/sample-run/).

---

## How it works

```mermaid
flowchart LR
    subgraph PY["Python: the math"]
        A["Source trial balance<br/>+ target chart"] --> B["Rules<br/>approved · suspense · exact · similarity"]
        E["Roll up and tie out"]
    end
    subgraph CL["Claude Code: the judgment"]
        C["/map-review<br/>pick from top 3, explain, rate"]
    end
    subgraph HU["People: the decisions"]
        F["Clear the review queue"] --> G["Approve the mapping"]
    end
    B -- "score under 0.80" --> C
    C --> E
    B -- "0.80 and over" --> E
    E --> F
    G -. "reused next period" .-> B

    classDef py fill:#EEEDFE,stroke:#534AB7,color:#26215C
    classDef cl fill:#E1F5EE,stroke:#0F6E56,color:#04342C
    classDef hu fill:#FAECE7,stroke:#993C1D,color:#4A1B0C
    class A,B,E py
    class C cl
    class F,G hu
    style PY fill:#FFFFFF,stroke:#534AB7
    style CL fill:#FFFFFF,stroke:#0F6E56
    style HU fill:#FFFFFF,stroke:#993C1D
```

1. **Reuse** any mapping a person approved in an earlier period, as long as the account name hasn't changed.
2. **Stop** suspense accounts (Suspense, Ask My Accountant, Uncategorized). They are never mapped automatically.
3. **Match** exact names, or names through a general UK and US [synonym list](data/synonyms.csv), to a target of the same type.
4. **Score** the rest by name and description similarity, and keep the top three candidates.
5. **Decide** with Claude Code: for anything still under 0.80, it picks one of the three candidates, gives a one-line reason, and rates its own confidence. It can only pick from the listed candidates and never touches suspense accounts.
6. **Check** that the mapped trial balance still balances, and build the review queue.

The agent never matches on account number alone. The number is used only to look up the account's type from the source chart's own ranges, and a test renumbers every account to prove the picks don't move.

### Confidence score

| Method | Score |
|---|---|
| Approved in an earlier period | 1.00 |
| Exact name or synonym match, same type | 0.95 |
| Name similarity | 0.50 to 0.89 |
| Claude Code pick (high, medium, low) | 0.85, 0.70, 0.50 |
| Type doesn't agree | minus 0.30 |
| Balance on the wrong side for the target | minus 0.10 |

### Review flags

| Flag | When |
|---|---|
| `LOW_CONFIDENCE` | Score under 0.80 |
| `CLOSE_CALL` | The rules picked, and the top two candidates are within 0.10 of each other |
| `TYPE_MISMATCH` | Source and target types differ, or an operating account lands in non-operating other income and expense |
| `SIGN` | Balance on the wrong side, such as an overdrawn bank account |
| `SUSPENSE` | Suspense-style account, left unmapped |
| `MATERIAL` | Balance over the entity's [materiality level](data/materiality.csv), not yet approved, and scored under 0.85 (exact name matches and high-confidence picks are skipped) |
| `NEW_ACCOUNT` | The entity has approved mappings, and this account isn't one of them (new or renamed) |

A reviewer clears the queue and signs off the whole mapping once for the first period. After that, only new or changed accounts come back. Approved accounts carry no flags. Every approval records the reviewer's name and is added to `data/approval_log.csv`, and every CSV the agent writes escapes text that could run as a spreadsheet formula.

---

## Outputs

All written to `output/` (or the folder you give with `--out`):

| File | What it holds |
|---|---|
| `mapping.csv` | One row per source account: target, confidence, method, one-line reason, flags |
| `review_queue.csv` | The flagged rows, largest balance first |
| `mapped_tb.csv` | Source balances rolled up to the target chart, with a "not mapped yet" line for suspense |
| `tieout.md` | Each check marked PASS or FAIL |
| `candidates.csv` | The top three candidates for every account, which `/map-review` reads |

---

## Tests

38 tests with Python's built-in `unittest`, run with `python3 -m unittest discover tests -v`:

1. Each sample trial balance balances.
2. Every source account appears exactly once in `mapping.csv`.
3. The mapped trial balance still balances, and net income and total assets equal the source.
4. At least 90% of mappable accounts match the answer key on the first pick (fails below 90%).
5. Every must-flag account is in the review queue, and both suspense accounts stay unmapped.
6. The number traps map to the right accounts.
7. November reuses October's approved mappings at 1.00 and flags only the new account.
8. Hand-checked three-account examples for loading, matching and roll-up, which you can follow on paper.

Plus checks that renumbering accounts doesn't change any pick, that `MATERIAL` skips high-confidence picks, that output CSVs escape spreadsheet formulas, that approvals record who approved and are logged, that Claude's picks outside the candidates or on suspense accounts are ignored, that a renamed account comes back for review, and that the tie-out catches a balance sheet account moved to the income statement.

---

## The demo data

| File | What it holds |
|---|---|
| `data/target_coa.csv` | Lumina's standard chart, 47 accounts with type, statement line, normal balance and description |
| `data/source_tb_northbeam_2026-10.csv` | Northbeam Audio LLC, a US podcast company with a QuickBooks-style chart, 51 accounts, USD |
| `data/source_tb_kestrel_2026-10.csv` | Kestrel Media Ltd, a UK company with Sage-style codes and UK terms, 39 accounts, GBP |
| `data/source_tb_northbeam_2026-11.csv` | Northbeam a month later, with one new account to test reuse of approved mappings |
| `data/source_account_ranges.csv` | Each source chart's number ranges by account type |
| `data/synonyms.csv` | A general glossary of UK and US accounting terms |
| `data/materiality.csv` | Each entity's materiality level, about 5% of total assets |
| `data/answer_key.csv` | The right target for every account, other acceptable targets, and whether it must be flagged |

Trial balances are at month end, with income statement accounts year to date, and every file balances to zero. The accounts are built to test the hard parts:

| Kind | Northbeam | Kestrel | Example |
|---|---|---|---|
| Easy | 15 | 8 | Chase Savings to Cash |
| Medium | 16 | 16 | Trade Debtors to Accounts receivable |
| Hard | 7 | 9 | Profit and Loss Account to Retained earnings |
| Number trap | 12 | 5 | Kestrel 7000 Gross Wages, not Lumina 7000 Interest expense |
| Suspense | 1 | 1 | Ask My Accountant, never mapped |

**To use your own data**, follow [INSTRUCTIONS.md](INSTRUCTIONS.md). In short: export a trial balance with the same columns (`entity_id, entity_name, period_end, currency, account_number, account_name, debit, credit`), add the source chart's number ranges to `data/source_account_ranges.csv` and a materiality level to `data/materiality.csv`, and swap in your group chart as `data/target_coa.csv`.

---

## Repo layout

```
CLAUDE.md                        agent instructions and hard rules
HUMAN_IN_THE_LOOP.md             who decides what, the review queue, approvals and escalation
INSTRUCTIONS.md                  step-by-step guide for running it on your own data
SECURITY.md                      how to report a problem, and how the agent handles data
CHANGELOG.md                     what changed in each version
.claude/commands/map-review.md   the /map-review judgment step
coa_mapper/                      the Python package
  data.py                        load the CSV files
  match.py                       rules, scores, flags, merging Claude's picks
  rollup.py                      mapped trial balance, tie-out, approve
  agent.py                       runs the whole thing on one trial balance
  __main__.py                    command line: python3 -m coa_mapper
data/                            synthetic inputs and the answer key
examples/sample-run/             Claude's saved picks and full outputs for both companies and November
docs/                            step-by-step guide with diagrams (GUIDE.md) and a PDF copy
media/                           narrated step-by-step video and 30-second overview video
tests/                           unittest tests, one file per build stage
```

---

## What it does not do

- Write journal entries or change any ledger.
- Translate currencies. Kestrel stays in GBP for now.
- Map departments or cost centers.
- Replace a reviewer's sign-off. It drafts the mapping; a person approves it. See [HUMAN_IN_THE_LOOP.md](HUMAN_IN_THE_LOOP.md) for who decides what.

Later versions could add currency translation, department and cost center mapping for planning-system loads, and an audit log of every pick and approval.

---

## Disclaimer

Demo project with synthetic data. It's not accounting advice. See [SECURITY.md](SECURITY.md) for how the agent handles data and how to report a problem. Review your group's mapping policy with your controller before using anything like this on real books.

MIT License · Built by [Kamil Kolacek](https://www.linkedin.com/in/kamil-kolacek) with Claude Code.
