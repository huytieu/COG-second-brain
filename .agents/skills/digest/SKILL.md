---
name: digest
description: Pre-pack a long Markdown document and summarize it in layers (raw capture, key passages, core, executive summary, own-words remix) with quotes that a script can verify against the raw file
---

Read `.claude/skills/digest/SKILL.md` and execute it exactly as written. That file is the authoritative
playbook. Then follow `.agents/rules/cog.md`.

Antigravity substitution: where the playbook delegates to a `.claude/agents/<name>`
worker, invoke `.agents/agents/<name>.md` via `invoke_subagent` instead.
