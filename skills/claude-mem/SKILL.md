---
name: claude-mem
description: Local-first persistent cross-session recall and opt-in memory saving via Claude-Mem's loopback worker or local MCP server
roles: [all]
integrations: []
---

# COG Claude-Mem Skill

Recall prior project decisions, debugging context, and cross-session findings from a local [Claude-Mem](https://github.com/thedotmack/claude-mem) worker (`http://127.0.0.1:37777`) without sending vault notes off the machine.

For auditing or cleaning existing vault/memory entries for drift, use `/memory-hygiene`. For capturing raw thoughts into `00-inbox/`, use `/braindump`.

## When to Invoke

- `/claude-mem`
- "Recall what we decided about X" / "search my session memory"
- "Check prior sessions for project Y"
- "Save this decision to claude-mem" (explicit opt-in write only)

## Local-First & Privacy Rules

- Talk only to loopback (`127.0.0.1`, `localhost`, `::1`). Local SQLite/FTS5 reads require zero API keys.
- Require a non-empty `--project` on every read and write so projects stay isolated.
- Never auto-save silently on every turn. Only call `save` when the user explicitly requests it, and never store passwords, access keys, payment details, government IDs, or medical records (`PRIVACY.md`).
- `scripts/claude_mem.py` strips nested `<private>...</private>` blocks and redacts `Bearer` tokens, API keys (`sk-...`, `ghp_...`, `gho_...`, `AIza...`, `AKIA...`, `xox...`), and private key blocks across `text`, `title`, and `metadata` before sending to `/api/memory/save`.

## Process Flow

### 1. Progressive Disclosure Recall (Read)

Keep context small by running the 3-step pipeline (`search` -> `timeline` -> `observations`), or the combined `recall` command:

```bash
python3 .claude/skills/claude-mem/scripts/claude_mem.py health
python3 .claude/skills/claude-mem/scripts/claude_mem.py recall --project "<project>" --query "<topic>" --limit 5
```

Individual steps:
1. `search --project "<project>" --query "<topic>"` (`GET /api/search?format=json`, falling back to `POST /api/context/semantic` only when `len(query.strip()) >= 3`).
2. `timeline --project "<project>" --anchor <id>` (`GET /api/timeline` with `--anchor` or `--query`, mutually exclusive).
3. `observations --project "<project>" --ids <id1> <id2>` (`POST /api/observations/batch` with `countAccess: false` and project filtering).

If the worker is offline, the script returns `"offline": true` and exits `0`; continue using the markdown vault without failing the session.

### 2. Opt-In Save & Verify (Write)

Only when explicitly requested by the user, save with `--confirm`:

```bash
python3 .claude/skills/claude-mem/scripts/claude_mem.py save \
  --project "<project>" --title "<short title>" --text "<decision>" --confirm
```

**Verify:** Inspect the returned JSON (`"saved": true`) and confirm the returned observation ID via `observations --project "<project>" --ids <id>` before reporting success.

See `references/WORKFLOW.md` for route contracts and pinned local MCP configuration (`npx -y claude-mem@17.18.1 mcp`).
