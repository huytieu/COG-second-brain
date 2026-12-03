# Trigger eval: <skill-name>

Last run: YYYY-MM-DD
Catalog size when run: <number of skills>

How to run: give a fresh context the name and description of every skill (nothing else) and one phrase at a time. Ask which skill it would use, or "none". Record the answer.

| # | Phrase | Expected | Got | Pass |
|---|--------|----------|-----|------|
| 1 | <phrase worded differently from the description> | <skill-name> | | |
| 2 | <another wording> | <skill-name> | | |
| 3 | <another wording> | <skill-name> | | |
| 4 | <another wording> | <skill-name> | | |
| 5 | <another wording> | <skill-name> | | |
| 6 | <near miss that belongs to another skill> | <other-skill> | | |
| 7 | <near miss that belongs to another skill> | <other-skill> | | |
| 8 | <request that needs no skill> | none | | |

Rules: at least 5 rows expect this skill, at least 2 near misses, at least 1 "none". A failing row means the description needs work or two skills overlap.
