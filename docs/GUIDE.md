# COA Mapping Agent: Step-by-Step Guide

A plain guide to mapping an acquired company's trial balance to your group chart of accounts with
coa-mapping-agent. No coding knowledge needed. A PDF copy of this guide, with the same diagrams,
is in [`COA_Mapping_Agent_Guide.pdf`](COA_Mapping_Agent_Guide.pdf).

For more detail, see [INSTRUCTIONS.md](../INSTRUCTIONS.md) (setup and common problems) and
[HUMAN_IN_THE_LOOP.md](../HUMAN_IN_THE_LOOP.md) (who decides what).

---

## 1. What the agent does

It takes a trial balance from an acquired company, picks the right account in your group chart for
every line, scores how sure it is, and lists the accounts a person needs to check. It never writes
to a ledger.

```mermaid
flowchart LR
    subgraph PY["Python: the math"]
        A["Your files<br/>trial balance + group chart"] --> B["Rules<br/>match and score"]
        E["Roll up and tie out"]
    end
    subgraph CL["Claude Code: the judgment"]
        C["/map-review<br/>picks for unsure accounts"]
    end
    subgraph HU["People: the decisions"]
        F["Review the queue"] --> G["Approve"]
    end
    B -- "under 0.80" --> C
    B -- "0.80 and over" --> E
    C --> E
    E --> F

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

| Who | Does what |
|---|---|
| **Python** | Matches names, scores each match, rolls up balances, checks the totals |
| **Claude Code** | Decides only the accounts the rules aren't sure about, from three candidates each |
| **You** | Check the flagged accounts, correct anything wrong, approve the mapping |

---

## 2. Before you start

1. Install **Python 3.10 or later** from python.org. Check with `python3 --version`.
2. Install **Claude Code**.
3. Download the repo and check it works:

```bash
git clone https://github.com/kamilkolacek/coa-mapping-agent.git
cd coa-mapping-agent
python3 -m unittest discover tests      # ends with "OK"
```

4. Prepare your files in the `data/` folder (formats are in [INSTRUCTIONS.md](../INSTRUCTIONS.md#4-prepare-your-own-files)):
   - your trial balance, one CSV per entity per month
   - your group chart, as `data/target_coa.csv`
   - the acquired chart's number ranges, in `data/source_account_ranges.csv`
   - a materiality level for the entity, in `data/materiality.csv`

---

## 3. The monthly run at a glance

```mermaid
flowchart TD
    IN["1. Your files<br/>trial balance, group chart,<br/>ranges, materiality"] --> RUN["2. Run the agent<br/>python3 -m coa_mapper"]
    RUN --> CAND["candidates.csv<br/>top 3 targets per account"]
    CAND --> MR["3. Claude Code<br/>/map-review"]
    MR --> PICKS["claude_picks.csv<br/>pick, rating, reason"]
    PICKS --> RERUN["Agent reruns<br/>with the picks"]
    RERUN --> OUT["mapping.csv<br/>review_queue.csv<br/>mapped_tb.csv<br/>tieout.md"]
    OUT --> REV["4. You review the queue<br/>and fix mapping.csv"]
    REV --> APP["5. Approve<br/>python3 -m coa_mapper approve"]
    APP --> SAVED[("approved_mappings.csv")]

    classDef py fill:#EEEDFE,stroke:#534AB7,color:#26215C
    classDef cl fill:#E1F5EE,stroke:#0F6E56,color:#04342C
    classDef hu fill:#FAECE7,stroke:#993C1D,color:#4A1B0C
    class IN,RUN,CAND,RERUN,OUT,SAVED py
    class MR,PICKS cl
    class REV,APP hu
```

---

## 4. Step by step

**Step 1. Run the agent on one trial balance.**

```bash
python3 -m coa_mapper data/your_trial_balance.csv
```

It prints how many accounts it matched, how many are waiting for Claude Code, and four checks.

**Step 2. Let Claude Code decide the unsure accounts.**

```bash
claude
> /map-review
```

For each account scored under 0.80, Claude Code picks one of its three candidates (or says none
fits), writes a one-line reason, and rates itself high, medium or low. It then reruns the agent
with its picks.

**Step 3. Check the tie-out.** Open `output/tieout.md`. All four checks should say PASS:

| Check | What it proves |
|---|---|
| Mapped trial balance balances | Debits still equal credits |
| Net income equals the source | Nothing moved between the balance sheet and the income statement |
| Total assets equal the source | Same, for assets |
| Every account mapped once | Nothing was dropped or doubled |

**Step 4. Work the review queue.** Open `output/review_queue.csv`. For each row, approve, override
or reject the pick (see section 6).

**Step 5. Approve, with your name.**

```bash
python3 -m coa_mapper approve output/mapping.csv --by "Your Name"
```

Every account with a target is saved to `data/approved_mappings.csv` with the date and your name,
and each approval is added to `data/approval_log.csv`.

**Step 6. Keep a copy.** Each run overwrites `output/`. Copy it to a dated folder, such as
`runs/2026-10-northbeam/`, before you map the next entity.

---

## 5. How an account reaches the review queue

```mermaid
flowchart TD
    S["Source account"] --> AP{"Approved before,<br/>same name?"}
    AP -- yes --> DONE["Reused at 1.00<br/>no flags"]
    AP -- no --> SU{"Suspense account?"}
    SU -- yes --> SQ["Left unmapped<br/>SUSPENSE"]
    SU -- no --> EX{"Exact name or<br/>synonym match?"}
    EX -- yes --> E95["Score 0.95"]
    EX -- no --> SIM["Similarity score<br/>0.50 to 0.89"]
    SIM --> LOW{"Under 0.80?"}
    LOW -- yes --> CC["Claude Code picks<br/>high 0.85 · medium 0.70 · low 0.50"]
    LOW -- no --> PEN
    CC --> PEN
    E95 --> PEN["Penalties<br/>type clash −0.30 · wrong side −0.10"]
    PEN --> FL{"Any flag?<br/>score under 0.80 · wrong side ·<br/>type mismatch · new account ·<br/>material and under 0.85"}
    FL -- yes --> Q["Review queue"]
    FL -- no --> OK["Mapped, no review needed"]
    SQ --> Q

    classDef q fill:#FAECE7,stroke:#993C1D,color:#4A1B0C
    classDef ok fill:#E1F5EE,stroke:#0F6E56,color:#04342C
    classDef dec fill:#EEEDFE,stroke:#534AB7,color:#26215C
    class Q,SQ q
    class DONE,OK ok
    class AP,SU,EX,LOW,FL dec
```

**The flags**

| Flag | When |
|---|---|
| `LOW_CONFIDENCE` | Score under 0.80, including Claude Code's medium and low picks |
| `CLOSE_CALL` | The rules picked, and the top two candidates are within 0.10 |
| `TYPE_MISMATCH` | Source and target types differ, or an operating account lands in non-operating other income and expense |
| `SIGN` | The balance is on the wrong side, such as an overdrawn bank account |
| `SUSPENSE` | A suspense account, never mapped automatically |
| `MATERIAL` | A balance over the materiality level, not yet approved, and scored under 0.85 |
| `NEW_ACCOUNT` | After the first approval, an account that's new or renamed |

Suspense accounts, wrong-side balances, type mismatches, Claude Code's medium and low picks, and
new accounts always reach the queue.

---

## 6. Working the queue: approve, override or reject

```mermaid
flowchart TD
    R["Row in review_queue.csv"] --> D{"Is the pick right?"}
    D -- yes --> A["Approve<br/>leave the row as it is"]
    D -- "no, I know the right account" --> O["Override<br/>change target_id in mapping.csv"]
    D -- "not sure yet" --> X["Reject for now<br/>clear target_id"]
    D -- "balance looks wrong" --> ESC["Stop and escalate<br/>to the controller"]
    A --> RUN["python3 -m coa_mapper approve"]
    O --> RUN
    X --> BACK["Comes back next month<br/>as NEW_ACCOUNT"]

    classDef hu fill:#FAECE7,stroke:#993C1D,color:#4A1B0C
    classDef py fill:#EEEDFE,stroke:#534AB7,color:#26215C
    classDef stop fill:#FCEBEB,stroke:#A32D2D,color:#501313
    class A,O,X hu
    class RUN,BACK py
    class ESC stop
```

1. **Approve:** if the pick is right, change nothing.
2. **Override:** open `output/mapping.csv`, find the account's row, and change `target_id` to the
   right account in your group chart. Any account is allowed, not just the three candidates.
3. **Reject for now:** clear `target_id`. The account isn't approved and comes back next month.
4. **Suspense accounts:** fill in `target_id` once you know where the balance belongs, or leave it
   blank until it's cleared out of suspense in the source books.
5. **Escalate** before approving if a tie-out check fails, a suspense balance is material, nothing
   in the group chart fits, or a balance looks wrong rather than mapped wrong.

Good practice: the person who runs the agent prepares, and a controller approves. Have a second
reviewer agree every `MATERIAL` row.

---

## 7. Next month

```mermaid
flowchart LR
    M1["October<br/>map, review, approve"] --> SAVE[("approved_mappings.csv")]
    SAVE --> M2["November run"]
    M2 --> SAME["Same account,<br/>same name:<br/>reused at 1.00, no flags"]
    M2 --> NEW["New or renamed account:<br/>NEW_ACCOUNT, to the queue"]
    NEW --> REV2["Review and approve"]
    REV2 --> SAVE

    classDef py fill:#EEEDFE,stroke:#534AB7,color:#26215C
    classDef hu fill:#FAECE7,stroke:#993C1D,color:#4A1B0C
    classDef ok fill:#E1F5EE,stroke:#0F6E56,color:#04342C
    class SAVE,M2 py
    class M1,REV2,NEW hu
    class SAME ok
```

1. Run the new month's trial balance: `python3 -m coa_mapper data/your_next_month.csv`
2. Approved accounts come back at 1.00 with no flags.
3. Only new, renamed and suspense accounts go to the queue. In the sample data, that's 2 of 52.
4. Run `/map-review` if any are waiting, review them, and approve again. Earlier approvals stay.

---

## 8. Quick reference

| Task | Command |
|---|---|
| Map a trial balance | `python3 -m coa_mapper data/your_trial_balance.csv` |
| Map with Claude Code's picks | `python3 -m coa_mapper data/your_trial_balance.csv --picks output/claude_picks.csv` |
| Save results to another folder | add `--out runs/2026-10-entity` |
| Approve a reviewed mapping | `python3 -m coa_mapper approve output/mapping.csv --by "Your Name"` |
| Run the tests | `python3 -m unittest discover tests -v` |

| Output file | What's in it |
|---|---|
| `mapping.csv` | Every account: target, score, method, reason, flags |
| `review_queue.csv` | Flagged accounts, largest balance first |
| `mapped_tb.csv` | Balances rolled up to your group chart |
| `tieout.md` | The four checks, pass or fail |
| `candidates.csv` | The three candidates for each account |

The agent never writes journal entries, never changes a ledger, and never approves its own work.
