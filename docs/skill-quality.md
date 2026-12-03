# Skill Quality

A skill loads into context every time it runs, and its description loads at the start of every session. Each skill therefore has a cost, and it stays only while it pays for itself. This page sets the policy. The `/skillify` skill applies it.

The ideas come from two public projects, written here in our own words: the skillify meta-skill in [gbrain](https://github.com/garrytan/gbrain) and the cut list and "earn its place" rule in [gstack](https://github.com/garrytan/gstack).

## Every skill earns its place

A skill stays in the catalog when it has all four of these:

1. **A goal**: one sentence in the skill that says what it produces.
2. **A done-means list**: numbered outputs that someone can check by opening a file or counting rows.
3. **A triggers-eval.md file**: phrases that route to it (see below).
4. **A comparison with a bare prompt**: a recorded result showing the skill beats the one-sentence request, or ties it at lower cost.

A step inside a skill follows the same test. If you remove it and the done-means score does not change, remove it.

Skills added in 3.18.0 do not meet item 4 yet. None has an `eval-log.md` or a recorded bare-prompt comparison, and their `triggers-eval.md` files are unrun. Treat them as on probation: record the first comparison and the first trigger run before the next release, and cut a skill that loses.

Two exceptions. A guard that prevents harm (a slop gate, a delete confirmation) stays on its stated reason, and its comparison is optional. A skill with a deterministic script behind it still needs a goal and a done-means list.

## Testing against a bare prompt

Run the same task twice, each in a fresh context.

| Arm | What the model gets |
|-----|---------------------|
| Bare | One sentence that describes the task. The skill is not loaded. |
| Skill | The skill loaded and invoked by its normal phrase. |

Rules:

- Use 3 items taken from real work. Keep the same 3 items for every later comparison of that skill.
- Run in a scratch folder. Stub steps that send, post, publish or delete.
- A reviewer other than the author scores each result against the done-means list. Report items met out of the list length.
- Record one cost number for both arms: tokens, tool calls or minutes. Use the same unit for both.
- If the arms differ by one item, or the costs differ by under 10 percent, run each arm once more before deciding.

**Keep rule**: keep the skill if it scores higher, or ties at lower cost. Cut it, or fold the useful lines into a neighbor, if it scores lower or ties at higher cost. After a cut, add a row to the cut list.

Write the numbers with their units, for example "plain 8 of 10 items, 14k tokens; skill 7 of 10, 33k tokens". A result without units cannot be compared later.

## Editing a skill

An edit may not lower the score. Before the edit, score the current version on the stored task set and the trigger phrases. After the edit, score again. A lower done-means score or a lower trigger score means the edit is undone. The scores live in `eval-log.md` beside the skill, one row per edit. A skill that runs on a schedule gets its baseline run before the edit lands.

An equal score with a longer file (over 20 percent) needs a reason in the log row.

## Trigger-eval convention

Each skill folder holds a `triggers-eval.md` file next to `SKILL.md`. The template is in `.claude/skills/skillify/references/triggers-eval-template.md`.

- At least 5 phrases that should fire the skill. Each uses different words from the description and from the other phrases. People say "make this repeatable", not the exact words in the frontmatter.
- At least 2 near-miss phrases that belong to another skill. They catch overlap.
- At least 1 phrase that needs no skill. A router that always picks something adds noise.
- Run each phrase in a fresh context that sees only the skill names and descriptions. Record the skill it picked in the Got column.
- Every row must pass. A failing positive row means the description is too narrow. A failing near miss means two skills overlap, so sharpen one description or merge them.
- Skills added in 3.18.0 ship with the file marked `Last run: not yet run`. Run each one once, and give an older skill its file when someone next edits it.
- Re-run the file when the description changes and when a new skill lands in the same domain. Re-run it again as the catalog grows, because a result that holds for 10 skills may not hold for 50.

## Reference checks

`scripts/check-skill-refs.py` lists the paths, `/skill` names and subagent names that skills and agents mention but that do not exist. Run it before a release:

```
python3 scripts/check-skill-refs.py --strict
```

Files that skills create at runtime in a user's vault go in `scripts/skill-refs-allowlist.txt`. Everything else it reports is a dangling reference to fix or remove.

## Cut list

Skills removed because a bare prompt did as well, or better. Each row keeps the numbers so the decision can be checked later.

| Skill | Date | Reason | Numbers |
|-------|------|--------|---------|

No skill has been cut yet. Add a row in the same change that deletes the skill.
