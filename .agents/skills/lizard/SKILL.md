---
name: lizard
description: Mimic-and-adopt skill. Given a repo, article, skill or pasted text, extract ideas, judge each against the current COG setup as ADOPT, ADAPT, DECIDE, EXISTS or REJECT, then apply the adopted ones and write an adoption note
---

Read `.claude/skills/lizard/SKILL.md` and execute it exactly as written. That file is the authoritative
playbook. Then follow `.agents/rules/cog.md`.

Antigravity substitution: where the playbook delegates to a `.claude/agents/<name>`
worker, invoke `.agents/agents/<name>.md` via `invoke_subagent` instead.
