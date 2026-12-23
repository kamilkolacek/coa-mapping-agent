# Security Policy

coa-mapping-agent is an open-source demo with synthetic data. It drafts a chart of accounts
mapping for a person to review. It runs on your own computer, and it never writes journal
entries or changes a ledger.

## Supported versions

There are no numbered releases yet. Only the latest code on the `main` branch is supported, and
security fixes go there.

| Version | Supported |
|---|---|
| `main` (latest) | Yes |
| Older commits | No |

## Reporting a vulnerability

Please report security problems privately, not in a public issue:

1. Go to the repo's **Security** tab on GitHub.
2. Click **Report a vulnerability**.
3. Describe the problem, the steps to reproduce it, and what an attacker could do with it.
   Use synthetic data in your report, never real financial data.

Please don't share the details publicly until a fix is out.

## What to expect after a report

- **Acknowledgment** within 7 days.
- **First assessment** within 14 days: whether it's confirmed, how serious it is, and the plan.
- **Fix** on `main` as soon as practical, with credit to you in the advisory if you'd like it.
- If the report isn't accepted, you'll get a short explanation.

This is a personal open-source project maintained in spare time, so these are targets rather
than guarantees.

## How the agent handles data

| What | How |
|---|---|
| Where it runs | Locally, on your computer. The Python code makes no network calls and needs no API key. |
| What it reads | The CSV files you point it at: a trial balance, your group chart, number ranges, materiality and synonyms. |
| What it writes | Files in `output/` (or the folder you choose) and, when you approve, `data/approved_mappings.csv` and `data/approval_log.csv`. Nothing else. |
| Ledgers and ERPs | Never connected, never written to. The agent produces a mapping for a person to approve; posting anything is up to you. |
| What Claude Code sees | When you run `/map-review`, Claude Code reads `output/candidates.csv` and `data/target_coa.csv`. That means account numbers, account names, balances and entity names are sent to Anthropic's model as part of your Claude Code session, under your Claude account's terms. The rules-only run (`python3 -m coa_mapper ...` without `/map-review`) sends nothing anywhere. |

## Keep real data and secrets out of the repo

- **This repo is public.** Don't commit real trial balances, client charts of accounts, approved
  mappings, review queues or any file from `output/`. `output/` is already in `.gitignore`;
  `data/approved_mappings.csv` and `data/approval_log.csv` are not, so check `git status` before
  every commit.
- Keep real files in a private copy of the repo, or outside the repo folder, and point the
  commands at them.
- Before sending client data through `/map-review`, check that your engagement terms allow
  it to be processed by an AI service.
- Never commit secrets: API keys, tokens, passwords, connection strings or `.env` files. The
  agent doesn't need any.
- If you commit something sensitive by mistake, deleting it in a new commit is not enough,
  because it stays in the history. Remove it from the history and rotate any exposed secret.

## Known limitations

- **Spreadsheet formulas in account names: handled.** Every CSV the agent writes escapes a text
  cell that starts with `=`, `+`, `-`, `@`, a tab or a carriage return by adding a leading
  apostrophe, so Excel or Google Sheets shows it as text instead of running it. Numbers, such as
  negative balances, are left alone. `output/claude_picks.csv` is written by Claude Code, not the
  agent; `/map-review` tells it not to start a reason with those characters.
- **Instructions hidden in data.** An account name could contain text that tries to steer
  Claude during `/map-review`. Claude can only pick from each account's own three candidates,
  never maps suspense accounts, and every pick goes through the review queue and a person's
  approval, so a manipulated pick is visible and isn't posted anywhere.
- **Approvals record who approved, but don't verify it.** `python3 -m coa_mapper approve` needs
  `--by "Name"` and saves that name and the date on every approved row. Each approval is also added
  to `approval_log.csv` (new, changed with the previous target, or reconfirmed). The name is typed,
  not checked against a login, and the log is a plain file anyone with access to the folder can
  edit. For audit evidence, keep the folder access-controlled and keep your own close sign-off.
