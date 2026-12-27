---
name: claude-mem
description: Local-first persistent cross-session recall and opt-in memory saving via Claude-Mem's loopback worker or local MCP server
---

Read `.claude/skills/claude-mem/SKILL.md` and execute it exactly as written — that file is the authoritative
playbook. Then follow `.agents/rules/cog.md`.

Antigravity substitution: where the playbook delegates to a `.claude/agents/<name>`
worker, invoke `.agents/agents/<name>.md` via `invoke_subagent` instead.
