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
  match.py           rule matching, scores and review flags (stage 2)
tests/               unittest tests, one file per stage
data/                sample data: target chart, source trial balances, ranges, answer key
  synonyms.csv       general accounting glossary (UK and US terms), not answers
  materiality.csv    each entity's materiality level, for the MATERIAL flag
output/              files the agent writes (not committed)
```

## Commands

```bash
python3 -m unittest discover tests -v                          # run all tests
python3 -m coa_mapper.match data/source_tb_northbeam_2026-10.csv   # rules only
```
