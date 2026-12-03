---
name: dream
description: Maintenance pass for the vault. Lints the notes, files inbox captures, adds back-links, consolidates, finds patterns, checks quotes, reports orphans, and writes a morning note where every change has an id you can keep or undo
---

Read `.claude/skills/dream/SKILL.md` and execute it exactly as written. That file is the authoritative
playbook. Then follow `.agents/rules/cog.md`.

Antigravity substitution: where the playbook delegates to a `.claude/agents/<name>`
worker, invoke `.agents/agents/<name>.md` via `invoke_subagent` instead.
