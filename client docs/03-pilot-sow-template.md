# Pilot Statement of Work: Chart of Accounts Mapping Agent

Dec 23, 2026 · Kamil Kolacek

**Template.** Replace every item in \[brackets\] before sharing. This statement of work covers a 4-week pilot of the chart of accounts mapping agent for \[Client Name\], from \[Start Date\] to \[End Date\], on one acquired entity’s trial balances. It ends with a go or no-go decision against the acceptance criteria below.

## 1. Purpose and scope

The pilot tests whether the agent maps \[Client Name\]’s acquired-entity accounts to the group chart accurately enough, with a short enough review queue, to use in the monthly close.

**In scope**

- One acquired entity: \[Entity Name\], source system \[Source System\], currency \[Currency\].
- Two consecutive month-end trial balances, \[Period 1\] and \[Period 2\], plus one past period with an approved mapping for a blind test.
- Mapping to \[Client Name\]’s group chart of accounts, a review queue, tie-out checks and approval of the first period’s mapping.
- A readout with results against the acceptance criteria and a go or no-go recommendation.

**Out of scope**

- Posting journal entries or loading anything into a ledger, ERP or consolidation system. The agent has no write access to any of them.
- Currency translation, and department or cost center mapping.
- Changes to \[Client Name\]’s group chart, accounting policies or close calendar.
- Production deployment, integration and support after the pilot, which a separate statement of work would cover.

## 2. Client inputs

The pilot can start once these are in hand. Late inputs move the end date by the same amount.

| Input | Detail | Needed by |
| --- | --- | --- |
| Source trial balances | \[Period 1\] and \[Period 2\] month-end, as CSV with entity, period end, currency, account number, account name, debit and credit | \[Date\] |
| Past approved mapping | One earlier period’s source-to-group mapping, used only to score the blind test | \[Date\] |
| Group chart of accounts | Account number, name, type, statement line, normal balance and a short description for each account | \[Date\] |
| Source chart number ranges | Which number ranges hold assets, liabilities, equity, revenue and expenses | \[Date\] |
| Materiality level | The amount above which a doubtful pick must go to review | \[Date\] |
| Mapping policy notes | Any group rules for judgment calls, such as intangibles or contract labor | \[Date\] |
| Data approval | Written confirmation that the data may be processed by an AI service under \[Client Name\]’s policies | Before Week 1 |
| People | A preparer, an approver, a second reviewer for material accounts, and someone who knows the acquired company’s books | Week 1 |

All files stay on \[Client Name\]-approved machines. Nothing is loaded to a public repository.

## 3. Deliverables

| # | Deliverable | Description | Week |
| --- | --- | --- | --- |
| D1 | Configured agent | The agent set up for \[Client Name\]’s group chart, source ranges, materiality and any added synonyms | 1 |
| D2 | Blind test report | First-pick accuracy on the past period, rules alone and with Claude’s judgment, scored against \[Client Name\]’s approved mapping | 2 |
| D3 | First-period mapping pack | Full mapping, review queue, mapped trial balance and tie-out results for \[Period 1\] | 3 |
| D4 | Approved mapping | The mapping as approved by \[Approver Name\], saved for reuse | 3 |
| D5 | Second-period mapping pack | The same files for \[Period 2\], showing what came back for review after reuse | 4 |
| D6 | Readout and recommendation | Results against each acceptance criterion, open issues, controls observations and a go or no-go recommendation | 4 |

Every deliverable is a file for \[Client Name\]’s team to review. None of them is posted to a ledger.

## 4. Timeline

The pilot runs four weeks, from \[Start Date\] to \[End Date\], with a checkpoint after the blind test and a decision at the end.

```mermaid
flowchart LR
    W1["Week 1: Set up<br/>Load files and charts<br/>Configure the agent"] --> W2["Week 2: Blind test<br/>Run on a past period<br/>Score vs your mapping"]
    W2 --> CP{"Checkpoint:<br/>accuracy on unseen<br/>data known"}
    CP --> W3["Week 3: Live first period<br/>Work the review queue<br/>Approve the mapping"]
    W3 --> W4["Week 4: Reuse and readout<br/>Run the second period<br/>Results vs criteria"]
    W4 --> GO{"Go or no-go<br/>against criteria<br/>A1 to A6"}
```

If the blind test in Week 2 falls well short of criterion A1, both parties can agree to stop at the checkpoint, on \[early-stop terms\].

## 5. Acceptance criteria

The pilot passes when every criterion below is met. Targets in brackets are proposals to agree before Week 1. The last column shows the result on the agent’s synthetic sample data, for reference only.

| # | Criterion | Target | Measured on | Sample data result |
| --- | --- | --- | --- | --- |
| A1 | First-pick accuracy, rules plus a fresh Claude judgment step | At least \[90\]% of mappable accounts match \[Client Name\]’s approved mapping | Blind test period | 82 of 88 (93%) with rules alone |
| A2 | Risky accounts reach review | 100% of suspense, wrong-side and type-mismatch accounts are in the queue | \[Period 1\] and \[Period 2\] | 12 of 12 must-flag accounts |
| A3 | Suspense accounts stay unmapped | 100% | \[Period 1\] and \[Period 2\] | 2 of 2 |
| A4 | Tie-outs pass | All four checks pass: debits equal credits, net income and total assets equal the source, every account mapped once | \[Period 1\] and \[Period 2\] | All passed |
| A5 | First-month review queue | No more than \[25\]% of source accounts | \[Period 1\] | 9 of 51 and 5 of 39 |
| A6 | Second-month review queue | Only new, renamed and suspense accounts, and no more than \[10\]% of source accounts | \[Period 2\] | 2 of 52 |

If a criterion is missed, the readout states the cause and what would fix it. \[Client Name\] decides whether to proceed, extend the pilot or stop.

## 6. Roles and responsibilities

Preparing and approving stay with different people throughout.

| Role | Who | Responsibilities |
| --- | --- | --- |
| Executive sponsor | \[Name, Title\] | Owns the go or no-go decision; clears blockers |
| Approver | \[Controller or Assistant Controller\] | Signs off the first-period mapping; approves overrides of material balances |
| Preparer | \[Senior Accountant\] | Works the review queue; proposes overrides with a reason |
| Second reviewer | \[Name\] | Agrees every material account and every override of a large balance before approval |
| Entity expert | \[Name\] | Answers policy questions about how the acquired company kept its books |
| Data owner | \[Name\] | Supplies the input files; confirms data handling approval |
| Consultant | Kamil Kolacek | Configures and runs the agent, prepares the mapping packs and the blind test, runs the readout; never approves a mapping |

Time asked of \[Client Name\]’s team: \[hours per week by role, to agree\].

## 7. Commercial terms, assumptions and sign-off

**Fees and payment**

- Pilot fee: \[Fee structure and amount\].
- Expenses: \[Expense policy\].
- Invoicing and payment terms: \[Terms\].

**Assumptions**

- Input files arrive by the dates in section 2 and balance to zero.
- The group chart does not change during the pilot.
- &#91;Client Name\] provides a Claude account or approves the consultant’s account for processing pilot data, under its own data policies.
- The agent produces files for review only. \[Client Name\] remains responsible for its accounting, its mapping decisions and anything posted to its books.
- Results on synthetic sample data are illustrative. Pilot results on \[Client Name\]’s data may differ.

**Change control.** Any change to scope, inputs or timeline is agreed in writing by both parties before work on it starts.

**Confidentiality.** \[Reference to the governing agreement or NDA\].

**Sign-off**

|  | \[Client Name\] | Consultant |
| --- | --- | --- |
| Name | \[Name\] | Kamil Kolacek |
| Title | \[Title\] | \[Title\] |
| Signature |  |  |
| Date | \[Date\] | \[Date\] |
