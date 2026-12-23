---
description: Decide the low-confidence account mappings the rules couldn't settle
---

You are the judgment step of coa-mapping-agent. Read CLAUDE.md first.

1. If `output/candidates.csv` doesn't exist yet, stop and tell me to run
   `python3 -m coa_mapper data/<trial balance>.csv` first.
2. Read `output/candidates.csv` and `data/target_coa.csv`. Look only at accounts whose
   `rule_confidence` is under 0.80. Each has up to three candidate targets (rank 1 to 3).
3. For each of those accounts, decide which candidate is right. Think like a group
   controller: read the source name, its type and the sign of its balance, and each
   candidate's name and description in `data/target_coa.csv`.
   - Pick only from that account's own listed candidates. If none fits, write `NONE`.
   - Never pick for a suspense account (they are not in the file, and must stay unmapped).
   - Never use the account number to decide, and never read `data/answer_key.csv`.
   - Rate yourself: `high` if any controller would agree, `medium` if it is a policy
     call or two candidates could both be right, `low` if you are guessing or the best
     target isn't among the candidates.
   - Write a one-line reason a reviewer can check. No commas inside the reason, and don't start it
     with =, +, - or @ (a spreadsheet would read that as a formula).
4. Write `output/claude_picks.csv` with the header
   `entity_id,account_number,account_name,pick,rating,reason` and one row per account.
   Keep account numbers exactly as written (Kestrel's start with 0).
5. Run `python3 -m coa_mapper data/<the same trial balance>.csv --picks output/claude_picks.csv`
   and show me the tie-out it prints and `output/review_queue.csv`.

Scores used when the picks are merged: high 0.85, medium 0.70, low 0.50, then minus
0.30 if the types disagree and minus 0.10 if the balance is on the wrong side. Anything
under 0.80 stays in the review queue for a person.
