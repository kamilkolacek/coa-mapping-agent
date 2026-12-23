# Practice One-Pager: Chart of Accounts Mapping Agent

Dec 23, 2026 · Kamil Kolacek

**Internal.** The mapping agent is the practice’s best way into deal and migration work: a narrow problem with a clear trigger event, a result a controller can measure in four weeks, and a natural next step into the close agents. Sample results (82 of 88 accounts right with rules alone, on synthetic data) earn a pilot; a client’s own blind test is what will earn the case study.

## Where it fits in the portfolio

The mapping agent comes first in the close family: a newly acquired entity has to be mapped before reconciliations, flux review and close reporting can run on it.

| Family | Public repos today | What the mapping agent adds |
| --- | --- | --- |
| Close and consolidation | coa-mapping-agent, bs-recon-agent, close-system | The entry point for new entities; its approved mapping feeds every later close step |
| Order to cash | cash-applications-agent, collections-agent, Days-Sales-Outstanding-Agent, cash-forecast-agent | A consistent group chart across entities for cash and receivables reporting |
| Procure to pay | po-req-agent, invoice-exception-agent, procurement-agents, software-renewal-alert-agent | Consistent expense lines across acquired vendors’ books |
| FP&A and planning | headcount-agent, saas-metrics-agent, finance-build-vs-buy | Mapped actuals ready to load to Adaptive, Anaplan or Pigment (department mapping is a later version) |
| Operating model | AI-CoE, ai-finance-transformation, finance-agents-showcase | A worked example of the human-in-the-loop pattern the CoE material describes |

## Target buyers

Each buyer has a dated trigger, which makes the timing of an outreach obvious.

| Buyer | Trigger | Who signs | What they need |
| --- | --- | --- | --- |
| Post-acquisition integration | A deal closes; the first consolidated close is weeks away | Group controller or VP Finance | Acquired books mapped and approved before the first close |
| ERP migration | A new ERP or a redesigned group chart | Finance systems lead or program owner | Every legacy account mapped to the new chart, with an audit trail |
| Multi-entity consolidation | A group that keeps adding entities or reorganizing | Group controller | A repeatable monthly mapping where only new accounts need review |
| Planning system loads | Actuals from several ledgers feed Adaptive, Anaplan or Pigment | FP&A systems lead | Clean, mapped actuals; a later version adds departments |

Channels worth testing: private equity operating partners with roll-up portfolios, and ERP or EPM implementation partners who carry the mapping work inside their projects.

## Pricing approach

These are options to test, not a price list. A fixed-fee pilot tied to acceptance criteria is the easiest first yes.

| Model | How it works | Fits | Watch out for |
| --- | --- | --- | --- |
| Fixed-fee pilot | One entity, four weeks, criteria A1 to A6 in the SOW | First sale to any buyer | Scope creep into currency or department mapping |
| Per-entity onboarding | A set fee for each new entity mapped and approved | Serial acquirers, PE roll-ups | Very different chart sizes per entity |
| Monthly run support | A retainer to run each period and clear the short queue | Multi-entity groups without in-house tooling | Low monthly effort once approvals are reused |
| Bundled into a larger engagement | Mapping priced inside an ERP, EPM or integration project | Implementation partners | Margin goes to the prime contractor |
| Value-based | Priced against the days of manual mapping and close delay avoided | Buyers with a hard close deadline | Needs the client’s own baseline, measured in the pilot |

## Case study outline

Write it after the first pilot, with the client’s written approval to publish and their name left out unless they agree.

1. **Situation:** \[type of company\], \[number\] entities, \[source system\] to \[group chart\], first consolidated close on \[date\].
2. **Complication:** how mapping was done before, and what it cost in days and errors (the client’s own baseline).
3. **Approach:** rules, Claude’s judgment on doubtful accounts, a review queue, and the client’s approval; no ledger access.
4. **Results:**
   - first-pick accuracy on the blind test, rules alone and with Claude;
   - first-month and second-month queue size;
   - tie-out results;
   - reviewer hours against the baseline.
5. **Controls:** how preparer and approver were separated and what the audit trail showed.
6. **Client quote:** \[quote, with approval\].
7. **What came next:** the next entity, or the next agent in the close family.

## Before selling

The two control fixes are done. One test and two decisions remain before the pitch holds up with a controller or an internal audit team.

- [x] Record the approver’s name with each approval, and escape formula characters in output files (done Dec 23, 2026).
- [ ] Run a blind test on a chart the agent has never seen, so there is an honest accuracy figure beyond the sample ceiling.
- [ ] Pick the first pilot target and buyer type.
- [ ] Choose the pilot pricing model and fill the SOW brackets.
