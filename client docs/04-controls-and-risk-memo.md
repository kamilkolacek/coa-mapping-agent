# Controls and Risk Memo: Chart of Accounts Mapping Agent

Dec 23, 2026 · Kamil Kolacek

**To:** \[Client Name\] Internal Audit and Risk\
**From:** Kamil Kolacek\
**Re:** Control design of the chart of accounts mapping agent ahead of a pilot

The agent is a preparer’s tool inside an existing manual control: it drafts the mapping, but it cannot post to a ledger or approve its own work, and every pick leaves a file record. Its two most serious gaps were closed on Dec 23, 2026: every approval now records the approver’s name in a running log, and account names that could run as spreadsheet formulas are saved as plain text. What remains is covered by manual controls: the approver’s name is typed rather than tied to a login, run outputs are overwritten unless saved to a dated folder, and reviewer overrides are not logged separately. This memo assesses control design only, on synthetic sample data. It is not an audit opinion or accounting advice.

## Where the agent sits in the close

The agent replaces the preparer’s first draft of the mapping, not the review or the approval. It reads a trial balance and the group chart, and its only outputs are files for people to review.

```mermaid
flowchart LR
    subgraph AG["Agent: drafts files only"]
        A["Trial balance<br/>and group chart"] --> B["Rules match<br/>and score"]
        B --> C["Claude picks<br/>under 0.80 only"]
        C --> D["Tie-out and<br/>review queue"]
    end
    subgraph PE["People: decide and approve"]
        E["Preparer works<br/>flagged rows"] --> F["Approver signs<br/>off the mapping"]
        F --> G["Approved mapping<br/>saved for reuse"]
    end
    L["Ledger and ERP<br/>client's own process<br/>no connection from the agent"]
    D -- "flagged rows only" --> E
    G -. "next period" .-> B
```

Python applies the rules and runs the tie-outs; Claude decides only accounts the rules score under 0.80; a preparer works the flagged rows; an approver signs off. The approved mapping is reused the next period. Posting to the ledger stays in the client’s existing process.

## Control matrix

The agent automates the checks a preparer would do by hand and leaves the judgment and authorization with people. The matrix maps each control objective to what the agent enforces, what the client must add, and the evidence left behind.

| Objective | Risk | Control in the agent | Control the client adds | Evidence |
| --- | --- | --- | --- | --- |
| Completeness | A source account is dropped or mapped twice | Tie-out check: every source account appears once in the mapping | Approver confirms the check passed before sign-off | tieout.md |
| Accuracy of totals | Mapping changes the balances being consolidated | Tie-out checks: mapped trial balance balances; net income and total assets equal the source | Approver confirms; recheck by hand if an override moves an account between statements | tieout.md |
| Accuracy of classification | An account lands on the wrong group line but totals still tie | Scores, three candidates per account, review flags for low confidence, close calls, type mismatch and wrong-side balances | Preparer works every flagged row; approver skims the full mapping once in the first period | mapping.csv, review\_queue.csv |
| Accuracy of judgment | An AI pick is wrong | Picks limited to each account’s three candidates; self-rated; anything under 0.80 goes to review | Second reviewer agrees every MATERIAL row and every override of a large balance | claude\_picks.csv, review\_queue.csv |
| Materiality | A large balance is misclassified | MATERIAL flag on any unapproved balance over the entity’s level that scores under 0.85 | Client sets the materiality level per entity | materiality.csv, review\_queue.csv |
| Unusual items | Suspense or odd balances are mapped as if normal | Suspense accounts never mapped; SIGN flag on wrong-side balances | Suspense cleared or placed by a person before the close | mapping.csv, tieout.md |
| Authorization | A mapping is used before anyone approves it | Approval is a separate command that will not run without the approver’s name; running the agent approves nothing | Named approver, separate from the preparer; sign-off on the close checklist | approved\_mappings.csv, approval\_log.csv, close checklist |
| Change management | Approved mappings or settings are edited without review | Renamed accounts come back as NEW\_ACCOUNT; every approval is logged with the previous and new target | Restrict edit access to approved mappings and settings; re-review after changes to the group chart, synonyms or materiality | approval\_log.csv, version history of the settings files |
| Posting | Mapping errors reach the ledger | No ledger or ERP connection; files only | Posting stays in the client’s existing, controlled process | Not applicable |

## Segregation of duties

The agent separates machine work from human approval, but it does not enforce separation between people. Anyone who can run the agent can also run the approve command, so separation must come from roles and file access.

| Role | Does | Must not |
| --- | --- | --- |
| Preparer | Runs the agent and the judgment step; works the review queue; proposes overrides | Be the only person to approve the mapping |
| Approver (controller or assistant controller) | Reviews the queue and tie-outs; runs or authorizes the approve step | Prepare the same mapping |
| Second reviewer | Agrees every MATERIAL row and every override of a large balance | Approve alone |
| Settings owner | Maintains the group chart, synonyms and materiality levels | Change settings and approve the next mapping in the same cycle |

Recommended: store the approved mappings, the approval log and the settings where only the approver and settings owner can write, and keep the close checklist sign-off. The agent records the name typed at approval but does not check it against a login, so access control is what makes that name reliable.

## Data handling

Only the judgment step sends data outside the machine it runs on, and what it sends is limited to account-level fields.

| Step | Where it runs | What leaves the machine |
| --- | --- | --- |
| Rules, scoring, tie-outs, approval | Locally, standard-library Python, no network calls, no API key | Nothing |
| Judgment step (Claude Code /map-review) | Claude Code session on the same machine | Account numbers, account names, balances and entity names for accounts under 0.80, plus the group chart, sent to Anthropic’s model under the Claude account’s terms |

Client actions before the pilot:

1. Confirm in writing that trial balance data may be processed by an AI service under \[Client Name\]’s policies and engagement terms.
2. Decide whose Claude account runs the judgment step, and review that account’s data retention and training terms.
3. Keep all client files out of the agent’s public repository. The output folder is excluded from version control by default; the approved mappings file and the approval log are not, so both must live in a private location.
4. Run the rules-only mode if any entity’s data may not leave the client environment. It sends nothing, at the cost of more accounts in the review queue (on the sample data, 82 of 88 right on the first pick).

## Audit trail and its gaps

Each run leaves a reviewable file trail, and since Dec 23, 2026 every approval records who approved, when, and what changed. An auditor can trace each account from the rules’ candidates to Claude’s pick, the reviewer’s decision and the approval.

| Recorded today | File |
| --- | --- |
| Every account’s target, score, method (approved, exact, similarity, Claude or suspense), one-line reason and flags | mapping.csv |
| The three candidates the rules offered for each account | candidates.csv |
| Claude’s picks, self-ratings and reasons | claude\_picks.csv |
| The four tie-out checks, pass or fail | tieout.md |
| Each approved account, its target, the approval date and the approver’s name | approved\_mappings.csv |
| One line per account each time it is approved: time, approver, previous and new target, and whether it was new, changed or reconfirmed; the agent only adds to this file | approval\_log.csv |

**Gaps**

- **Approver identity is typed, not verified.** The name given at approval is not checked against a login, and the log is a plain file anyone with write access to the folder can edit.
- **Run history.** The output folder is overwritten on each run unless a dated folder is set.
- **Overrides.** A reviewer’s override of a pick is not logged separately or with a reason; it shows only by comparing the mapping with Claude’s picks. A later change to an approved mapping does show in the approval log.

## AI-specific risks

The design limits what a wrong or manipulated AI pick can do: it can only choose among listed candidates, and every doubtful pick goes to a person.

| Risk | How it could happen | Mitigation in the design | Residual risk |
| --- | --- | --- | --- |
| Wrong judgment | Claude picks a plausible but wrong candidate | Limited to three candidates; medium and low picks always reviewed; high picks on material balances skip review only at 0.85 or above | A confident wrong pick on a non-material account can pass without review; the first-period skim of the full mapping covers it |
| Instructions hidden in data | An account name contains text meant to steer Claude | Data is treated as data; picks outside the candidates are ignored; suspense accounts are never picked; every pick is visible in the review files | Low, since nothing is posted, but a reviewer should flag any account name that reads like an instruction |
| Spreadsheet formulas in account names | A name starting with =, +, - or @ runs as a formula when an output file opens in Excel | Text cells that start with =, +, -, @, a tab or a carriage return are saved with a leading apostrophe; numbers are left alone | Low. Claude’s picks file is written by Claude Code, not the agent, and Claude is told not to start a reason with those characters |
| Different results between runs | A fresh judgment run may pick differently from an earlier one | Picks are saved to a file and merged by the rules, so a run can be repeated from saved picks | Keep each period’s saved picks with the run evidence |
| Overstated accuracy | Sample results are read as a promise | The 100% sample result is labeled a ceiling because the saved picks were made after the answer key was seen | The pilot’s blind test measures accuracy on the client’s own unseen data |

## Gaps and remediation

Two of the six gaps were closed in the agent on Dec 23, 2026, and a third is closed except that the approver’s name is typed rather than tied to a login. The rest are covered by manual controls during a pilot.

| Gap | Status | Control now | Next step | Needed by |
| --- | --- | --- | --- | --- |
| Approval did not record who approved | Partly closed | Approval will not run without a name; the name is saved on each approved account and in the approval log. The name is typed, not tied to a login | Restrict write access to the approval files, or tie the name to a login | Production |
| Formula characters in account names not escaped | Closed | Text cells starting with =, +, -, @, a tab or a carriage return get a leading apostrophe in every output file | None | Done |
| Previous target not kept when a mapping changes | Closed | The approval log records the previous and new target and whether each approval was new, changed or reconfirmed | None | Done |
| Output overwritten each run | Open | Write each run to a dated folder | Make dated run folders the default | Pilot |
| Overrides not logged separately | Open | Preparer notes each override and its reason in the review queue file | Log overrides with the reviewer and reason | Production |
| No enforced separation of duties | Open | Role separation and restricted write access to approvals and settings | Not in scope for a file-based tool; rely on client access controls | Pilot |

The pilot readout will report how each compensating control worked in practice.
