# CLAUDE.md

Notes for Claude Code when working in this repo.

## What this project is

coa-mapping-agent maps an acquired company's trial balance to Lumina Streaming Co.'s
standard chart of accounts (a made-up demo company). It scores every match and sends
only the doubtful or risky accounts to a person for review. It never writes journal
entries or changes a ledger.

Split of work:
- **Plain Python** does the matching math, the scores and the tie-outs.
- **Claude Code** makes the judgment calls the rules can't settle (the `/map-review` command).
- **A person** approves the mapping before anyone uses it.

## Rules

- **Never match on account number alone.** Two charts reuse the same numbers for
  different things (Northbeam 1200 Accounts Receivable is not Lumina 1200 Unbilled
  receivables). The account number is used only to look up the source account's type
  from `data/source_account_ranges.csv`.
- **Never map a suspense account automatically** (Suspense, Ask My Accountant,
  Uncategorized). It stays unmapped with the SUSPENSE flag.
- **Never copy answers from `data/answer_key.csv`** into the code, the synonym list or
  Claude's picks. The answer key is only for scoring.
- Standard-library Python only (no pip installs), tests with `unittest`.
- Keep the code short, with plain comments. The owner is a finance person, not a
  full-time Python developer.
- All data is synthetic. Never add real company data, names of real people, keys or tokens.

## Folder layout

```
coa_mapper/          the Python package
  data.py            load the CSVs into lists of dicts (stage 1)
  match.py           rule matching, scores, review flags, merging Claude's picks (stages 2-3)
  rollup.py          mapped trial balance, tie-out checks, approve step (stage 4)
  agent.py           runs the whole thing on one trial balance
  __main__.py        command line: python3 -m coa_mapper
  safe_csv.py        escapes text that could run as a spreadsheet formula in output CSVs
tests/               unittest tests, one file per stage
.claude/commands/
  map-review.md      the /map-review judgment step (stage 3)
examples/sample-run/
  claude_picks.csv   one reviewed set of Claude Code picks, so tests run without calling Claude
  northbeam-2026-10/, kestrel-2026-10/, northbeam-2026-11/   full outputs of a sample run
data/                sample data: target chart, source trial balances, ranges, answer key
  synonyms.csv       general accounting glossary (UK and US terms), not answers
  materiality.csv    each entity's materiality level, for the MATERIAL flag
  approved_mappings.csv  written by the approve step; reused next period (not in the repo)
  approval_log.csv   every approval, who made it and what changed (added to, never rewritten)
output/              files the agent writes (not committed)
```

## The judgment step (/map-review)

Claude Code decides only the accounts the rules left under 0.80, picking from each
account's own top three candidates in `output/candidates.csv`, or NONE. It rates itself
high (0.85), medium (0.70) or low (0.50). Use medium for policy calls where two targets
could both be right, so a person sees them. Never pick for suspense accounts and never
read the answer key.

## Commands

```bash
python3 -m unittest discover tests -v                                  # run all tests
python3 -m coa_mapper data/source_tb_northbeam_2026-10.csv               # rules, then /map-review
python3 -m coa_mapper data/source_tb_northbeam_2026-10.csv --picks output/claude_picks.csv
python3 -m coa_mapper approve output/mapping.csv --by "Name"             # after a person signs off
```
