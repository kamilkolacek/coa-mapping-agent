# Changelog

All notable changes to coa-mapping-agent are recorded here.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project
aims to use [Semantic Versioning](https://semver.org/spec/v2.0.0.html). No version has been
tagged yet; 0.1.0 below is the proposed first release.

## [Unreleased]

### Added

- `HUMAN_IN_THE_LOOP.md`: who decides what, what the agent never does on its own, each review flag
  and the 0.85 cutoff, how a reviewer approves, overrides or rejects a pick, how approvals carry to
  the next month, who should review, the audit trail and its gaps, and when to escalate.
- Step-by-step guide in `docs/GUIDE.md`, with five flow charts that render on GitHub, and a 7-page
  PDF copy in `docs/COA_Mapping_Agent_Guide.pdf` for sharing or uploading.
- `data/approval_log.csv`: one line for every account each time it's approved, with the time, who
  approved it, the previous and new target, and whether it was new, changed or reconfirmed. The
  agent only ever adds to it.
- `client docs/`: an executive brief, a 10-slide client pitch deck, a pilot statement of work
  template, a controls and risk memo, and an internal practice one-pager, each as a PDF with a
  Markdown or PowerPoint copy.

### Changed

- `python3 -m coa_mapper approve` now needs `--by "Name"` and saves the reviewer's name on every
  row of `data/approved_mappings.csv` (new `approved_by` column).

### Security

- Every CSV the agent writes now escapes text that starts with `=`, `+`, `-`, `@`, a tab or a
  carriage return, so an account name can't run as a spreadsheet formula. Numbers are unchanged.

## [0.1.0] - 2026-12-23

First working version: maps an acquired company's trial balance to Lumina Streaming Co.'s
standard chart of accounts, with Claude Code making the judgment calls and a person approving
the result.

### Added

- **Sample data:** Lumina's 47-account standard chart, trial balances for two made-up
  acquisitions (Northbeam Audio LLC, US, and Kestrel Media Ltd, UK) at Oct 31, 2026, a
  November Northbeam file with one new account, source number ranges and an answer key.
- **Loading and checks (stage 1):** loads the target chart, source ranges and trial balances,
  and checks that every trial balance balances. Account numbers are used only to look up each
  account's type, never to match.
- **Rule matching (stage 2):** reuses approved mappings, stops suspense accounts, matches exact
  names and a general UK and US synonym list, and scores the rest by name and description
  similarity with the top three candidates kept. Adds the confidence score, the type and sign
  penalties, and the review flags `LOW_CONFIDENCE`, `CLOSE_CALL`, `TYPE_MISMATCH`, `SIGN`,
  `SUSPENSE`, `MATERIAL` and `NEW_ACCOUNT`. Writes `mapping.csv` and `candidates.csv`.
- **Claude Code judgment step (stage 3):** the `/map-review` command has Claude Code pick from
  each low-confidence account's own candidates, with a one-line reason and a high, medium or low
  rating. Picks outside the candidates or on suspense accounts are ignored. Writes
  `review_queue.csv`, largest balance first. A saved set of picks lets the tests run without
  calling Claude.
- **Tie-out and reuse (stage 4):** rolls balances up to the target chart (`mapped_tb.csv`) and
  writes `tieout.md` with four checks: debits equal credits, net income and total assets equal
  the source, and every account mapped once. The `approve` command saves a reviewed mapping, and
  the next period reuses it at 1.00 with no flags; renamed accounts come back for review.
  `python3 -m coa_mapper` runs the whole thing.
- **Sample run and README (stage 5):** full outputs for both companies and for November under
  `examples/sample-run/`, and a README written for CFOs and controllers.
- `INSTRUCTIONS.md`: a step-by-step guide for running the agent on your own data.
- `SECURITY.md`: how to report a problem privately and how the agent handles data.
- MIT license.

### Changed

- The `MATERIAL` flag now skips picks scored 0.85 or higher, so sure picks on large balances no
  longer crowd the first-month review queue (Northbeam 20 to 9 of 51 accounts, Kestrel 17 to 5
  of 39). Every must-flag account still reaches the queue.

### Results on the sample data

- Rules alone: 82 of 88 October accounts right on the first pick (93%).
- Rules plus the saved Claude Code picks: 88 of 88. Those picks were made in a session that had
  seen the answer key, so treat this as a ceiling.
- 31 tests pass.
