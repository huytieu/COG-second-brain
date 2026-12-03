---
name: skillify
description: Turn a workflow you have done by hand into a tested skill, or edit an existing skill without lowering its score. Does the work on 3 to 10 items first, gets your approval, writes the skill with a done-means list and a triggers-eval.md file, and compares it with a bare prompt before keeping it.
---

Read `.claude/skills/skillify/SKILL.md` and execute it exactly as written. That file is the authoritative
playbook. Then follow `.agents/rules/cog.md`.

Antigravity substitution: where the playbook delegates to a `.claude/agents/<name>`
worker, invoke `.agents/agents/<name>.md` via `invoke_subagent` instead.
