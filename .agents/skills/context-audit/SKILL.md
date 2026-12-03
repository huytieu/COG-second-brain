---
name: context-audit
description: Report-only audit of the always-loaded context (CLAUDE.md, AGENTS.md, GEMINI.md, .cursorrules, skill descriptions). Use when sessions feel slow or sloppy, after adding skills or rules, or monthly. Finds duplicate rules, stale lines, sections that should become skills, and skills with no when-to-use description, ranked by tokens saved.
---

Read `.claude/skills/context-audit/SKILL.md` and execute it exactly as written. That file is the authoritative
playbook. Then follow `.agents/rules/cog.md`.

Antigravity substitution: where the playbook delegates to a `.claude/agents/<name>`
worker, invoke `.agents/agents/<name>.md` via `invoke_subagent` instead.
