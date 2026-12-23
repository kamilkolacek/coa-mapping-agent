# Sample data: chart of accounts mapping agent

Synthetic data for the Lumina Streaming Co. demo, drafted by Claude on Dec 23, 2026. All companies and figures are made up.

| File | What it is |
| --- | --- |
| target_coa.csv | Lumina's standard chart: 47 accounts with type, statement line, normal balance and a short description |
| source_tb_northbeam_2026-10.csv | Northbeam Audio LLC (US podcast company, QuickBooks-style chart), trial balance at Oct 31, 2026, USD, 51 accounts |
| source_tb_kestrel_2026-10.csv | Kestrel Media Ltd (UK, Sage-style nominal codes), trial balance at Oct 31, 2026, GBP, 39 accounts |
| source_tb_northbeam_2026-11.csv | Northbeam at Nov 30, 2026, with one new account (6120 Influencer Marketing) to test reuse of approved mappings |
| source_account_ranges.csv | Each source chart's own number ranges, used to tell an asset from an expense |
| synonyms.csv | A general glossary of UK and US accounting terms the rules use (not answers) |
| materiality.csv | Each entity's materiality level, about 5% of total assets, for the MATERIAL flag |
| answer_key.csv | The right target for every source account, other acceptable targets, and whether the agent must flag it for review |

Trial balances use separate debit and credit columns; income statement accounts are year to date. Every file balances to zero.
Accounts marked `trap` share a number with a different Lumina account, so matching on number alone gets them wrong.
