# Claude-Mem Local-First Workflow & MCP Reference

[Claude-Mem](https://github.com/thedotmack/claude-mem) (`Apache-2.0`) stores cross-session coding memory locally in SQLite/FTS5 with zero required API keys for local reads.

## Verified Loopback Worker Routes (`http://127.0.0.1:37777`)

| Step | Method & Path | Purpose | Invariants |
|---|---|---|---|
| Health | `GET /api/health` | Probe worker status | Exempt from token; return structured offline state if down |
| Step 1 | `GET /api/search?format=json` | Index discovery (`query`, `project`, `type`, `limit`, `format=json`) | Non-empty `project`; filter returned items by `project` |
| Step 1b | `POST /api/context/semantic` | Semantic fallback (`{ q, project, limit, format: "index" }`) | Call **only** when `len(query.strip()) >= 3` |
| Step 2 | `GET /api/timeline` | Chronological context (`project`, `depth_before`, `depth_after`) | Pass `anchor` **or** `query` (mutually exclusive) |
| Step 3 | `POST /api/observations/batch` | Full observations (`{ ids, project, countAccess: false, limit }`) | Always `countAccess: false`; accept list or `{ observations }` |
| Opt-in Write | `POST /api/memory/save` | Explicit save (`{ text, title?, project, metadata?, cwd? }`) | Require explicit opt-in; scrub nested `<private>` & secrets |

### Client Security Headers

- Emit `User-Agent: claude-mem-cog-second-brain/0.1.0`.
- When `CLAUDE_MEM_TOKEN` (or `--token`) is set, send `X-Claude-Mem-Token` and `Authorization: Bearer <token>`.
- Never emit `Origin`, `Referer`, or `Sec-Fetch-*` headers.

## Pinned MCP Transports (Optional)

### Local stdio MCP (Default, Zero API Key)

Run `npx claude-mem install` once to initialize local hooks/worker, then configure:

```json
{
  "mcpServers": {
    "claude-mem": {
      "command": "npx",
      "args": ["-y", "claude-mem@17.18.1", "mcp"]
    }
  }
}
```

Requirements: `Node ^20.19.0 || >=22.12.0` and `Bun >=1.2.16`.

### Hosted Streamable-HTTP MCP (Opt-In Only)

COG defaults strictly to local storage. Only if you explicitly want hosted cross-machine sync via OAuth 2.1 PKCE + RFC 7591 dynamic client registration (`https://cmem.ai/oauth/register`, no static API keys):

- Endpoint: `https://cmem.ai/api/mcp`

## Separate Storage Lifecycle

Confirmed `save` operations write into the Claude-Mem worker's local SQLite store (`~/.claude-mem/claude-mem.db`) outside the COG Markdown vault. Editing, archiving, or deleting Markdown files in your COG vault (or running `memory-hygiene`) does not alter or delete worker records; inspect, edit, or delete worker observations directly through the Claude-Mem worker UI/API when needed.
