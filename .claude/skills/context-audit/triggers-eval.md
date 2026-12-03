# Trigger eval: context-audit

Last run: not yet run
Catalog size when run: not recorded

How to run: give a fresh context the name and description of every skill (nothing else) and one phrase at a time. Ask which skill it would use, or "none". Record the answer.

| # | Phrase | Expected | Got | Pass |
|---|--------|----------|-----|------|
| 1 | Why does every session start so slowly? What is eating my context | context-audit | | |
| 2 | Which rules in CLAUDE.md are duplicated somewhere else | context-audit | | |
| 3 | Check my skill descriptions for ones that never say when to use them | context-audit | | |
| 4 | How many tokens do my instruction files cost | context-audit | | |
| 5 | Tell me what to cut from my always-loaded files, but do not edit anything | context-audit | | |
| 6 | Review my vault for stale facts in saved notes | memory-hygiene | | |
| 7 | Turn this routine into a skill | skillify | | |
| 8 | Translate this sentence into French | none | | |
