# Chart of Accounts Mapping Agent: Executive Brief

Dec 23, 2026 · Kamil Kolacek

The agent maps an acquired company’s trial balance to the group chart of accounts, explains every pick and sends only doubtful or risky accounts to a reviewer. On 88 sample accounts it got 82 right with rules alone, against 19 by matching account numbers, and it never writes to a ledger. A 4-week pilot on your own data is the way to test it.

## The problem

Every acquisition and ERP migration ends with the same task before the first consolidated close: map each source account to the group chart. Most teams still do it by hand in Excel, and the easy-looking parts are where mistakes hide.

- **Numbers collide.** Two charts reuse the same numbers for different things. An acquired company’s 1200 Accounts Receivable lands on the group’s 1200 Unbilled receivables if you match on number.
- **Names differ.** UK charts say Trade Debtors, Prepayments and Profit and Loss Account; US charts say Accounts receivable, Prepaid expenses and Retained earnings.
- **Some calls need judgment.** Is a podcast catalog a content asset or a deal intangible? Is a corporate card balance a payable or an accrual?

A wrong mapping misstates the consolidated statements, and it is hard to spot once balances are rolled up.

## How the agent works

Python does the math, Claude does the judgment, and a person approves the mapping.

1. **Reuse** any mapping a person approved in an earlier period, if the account name is unchanged.
2. **Stop** suspense accounts (Suspense, Ask My Accountant, Uncategorized). They are never mapped automatically.
3. **Match** exact names and a UK and US synonym list to a target of the same account type. Account numbers are used only to look up type, never to match.
4. **Score** the rest by name and description similarity and keep the top three candidates.
5. **Decide** with Claude Code: for anything under 0.80 confidence, Claude picks one of the three candidates or says none fits, gives a one-line reason and rates itself high, medium or low.
6. **Check** that the mapped trial balance balances and that net income and total assets equal the source, then build the review queue.

A reviewer clears the queue and signs off the whole mapping once. The next month, approved accounts come back at full confidence with no flags, and only new, renamed and suspense accounts return for review.

## Results on sample data

On synthetic data, the rules alone got 93% of accounts right on the first pick, more than four times what number matching achieves. The test set is 88 mappable accounts from two made-up acquisitions of a fictional group, Lumina Streaming Co., at Oct 31, 2026: Northbeam Audio LLC (US, QuickBooks-style chart) and Kestrel Media Ltd (UK, Sage-style codes). Each was scored against an answer key.

| Approach | Right on the first pick |
| --- | --- |
| Match on account number | 19 of 88 (22%) |
| Match on account name only | 30 of 88 (34%) |
| Agent: rules alone | 82 of 88 (93%) |
| Agent: rules plus Claude Code’s picks | 88 of 88 (100%), best case |

- **The 100% is a ceiling.** The saved Claude Code picks were made in a session that had seen the answer key. A fresh run on unseen data is the honest test, and the pilot measures exactly that.
- **Every risky account reached review.** All 12 accounts the answer key marks must-flag were queued, including both suspense accounts, which stay unmapped.
- **Every number trap mapped correctly.** All 17 accounts that share a number with a different group account.
- **Every tie-out passed.** The mapped trial balance balances, and net income and total assets equal the source.
- **The queue is short.** In the first month a reviewer sees 9 of 51 Northbeam accounts and 5 of 39 Kestrel accounts. In the second month it is 2 of 52.

## Controls built in, and known limits

The agent drafts; people decide. It cannot post anything, and every judgment call is visible to a reviewer.

- **No ledger access.** It makes no journal entries and has no connection to any ERP. Its only outputs are files.
- **No self-approval.** Approval is a separate command a person runs, and it records the approver’s name in a running log. Running the agent approves nothing.
- **Constrained judgment.** Claude can only choose among each account’s three listed candidates, never maps a suspense account and never matches on account number.
- **Risk-based review.** Accounts go to the queue when confidence is under 0.80, the top two candidates are close, types disagree, the balance sits on the wrong side, or a balance over materiality (about 5% of total assets) scores under 0.85.
- **Data stays local.** The rules run on your own machine with no network calls. Only the judgment step sends account names, numbers and balances to Anthropic’s model, under your Claude account’s terms.

Two limits matter today. The approver’s name is typed rather than tied to a login, so write access to the approval files must be restricted. The agent does not translate currencies or map departments and cost centers.

## Proposed next step: a 4-week pilot

A pilot on one acquired entity answers the only question that matters: how well does the agent do on your charts, on data it has never seen?

| Week | Work | Result |
| --- | --- | --- |
| 1 | Load two months of trial balances, your group chart and one past period’s approved mapping | Agent configured for your charts |
| 2 | Blind test on the past period, scored against your own mapping | First-pick accuracy on unseen data |
| 3 | Live first period: your team works the review queue and approves | An approved mapping and passing tie-outs |
| 4 | Second period reusing the approvals, then a readout | Queue size after reuse and a go or no-go |

Proposed acceptance criteria are at least 90% first-pick accuracy, every suspense, wrong-side and type-mismatch account in the queue, all tie-outs passing, and a second-month queue limited to new, renamed and suspense accounts. The decision needed now is which entity and which two periods to use.
