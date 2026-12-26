# COG: The Agentic Second Brain That Actually Self-Evolves

**Cognition + Obsidian + Git** - A self-evolving second brain powered by AI agents, markdown files, and version control. No database, no vendor lock-in - just `.md` files that think.

[Quick Start](#quick-start) | [Skills](#skills) | [Features](#features-at-a-glance) | [FAQ](#faq) | [SETUP.md](SETUP.md)

> Works with [Claude Code](https://claude.ai/download) &bull; Antigravity &bull; [Cursor](https://cursor.com/) &bull; [Kiro](https://kiro.dev/) &bull; [Gemini CLI](https://github.com/google-gemini/gemini-cli) &bull; [OpenAI Codex](https://github.com/openai/codex) &bull; any AI that reads markdown
>
> Inspired by [Garry Tan's gstack](https://github.com/garrytan/gstack) and [gbrain](https://github.com/garrytan/gbrain)

```mermaid
graph LR
    A[You] -- natural language --> B[AI Agent]
    B -- runs --> C[50 Skills]
    C -- delegates to --> W[6 Workers]
    C -- verified by --> V[4 Verification Agents]
    C -- reads & writes --> D[.md Files]
    W -- reads & writes --> D
    V -- observes --> D
    C -- syncs with --> G[GitHub / Linear / Slack / PostHog]
    D --> E[Git]
    D --> F[iCloud]
```

## Quick Start

**1. Clone & enter the repo:**
```bash
git clone https://github.com/huytieu/COG-second-brain.git
cd COG-second-brain
```

**2. Run onboarding in your agent:**

| Agent | Command | How it finds skills |
|---|---|---|
| Claude Code | `code .` → "Run onboarding" | `.claude/skills/` |
| Antigravity | Open folder → "Run onboarding" | `.agents/skills/` + `.agents/rules/cog.md` |
| Cursor | Open folder → "Run onboarding" | `.cursor-plugin/` + `.cursorrules` |
| Kiro | Open folder → "setup COG" | `.kiro/powers/` |
| Gemini CLI | `gemini` → `/onboarding` | `GEMINI.md` + `.gemini/commands/` |
| OpenAI Codex | `codex` → "Run onboarding" | `AGENTS.md` |
| Other agents | Point at `AGENTS.md` → "Run onboarding" | `AGENTS.md` |

**Or install the skills as a Claude Code plugin:**
```bash
claude plugin marketplace add huytieu/COG-second-brain
claude plugin install cog-second-brain@cog-second-brain
```

**Or add the nine core skills to Codex:**
```bash
codex plugin marketplace add huytieu/COG-second-brain
codex plugin add cog-second-brain@cog-second-brain
```

**Or install via [skills.sh](https://skills.sh):**
```bash
npx skills add huytieu/COG-second-brain
```

Done - COG is personalized and ready in ~2 minutes. See [SETUP.md](SETUP.md) for optional config (Git sync, iCloud, Obsidian Tasks, etc.).

## Agent Support Matrix

COG ships a **full Claude Code surface**, a **full Antigravity surface**, plus **core native surfaces** for Kiro and Gemini CLI, with `AGENTS.md` as the universal fallback for Codex and other markdown-reading agents.

| Surface | Current support | Notes |
|---|---|---|
| Claude Code | 50 native skills + 10 agents (6 workers + 4 verifiers) | Full first-class surface |
| Antigravity | 50 skills + 10 agents (pointer-stub format) | Full surface - thin stubs in `.agents/` delegate to the `.claude/` playbooks, which stay authoritative |
| [Agent Plugins](https://agent-plugins.org) standard | Root `plugin.json` + `skills/` (50 skills) | Spec 1.0.0 conformant; any standard-aware client loads COG as a plugin |
| Cursor | Plugin manifest + rules | `.cursor-plugin/plugin.json` + `.cursorrules` |
| Kiro | 7 native powers | Core workflows today |
| Gemini CLI | 7 native commands | Core workflows today |
| `AGENTS.md` | 50 documented commands | Universal fallback for Codex and other agents |

Before publishing or updating framework files, run `./scripts/validate-agent-surface.sh` to catch drift between manifests, docs, and shipped files. See [docs/AGENT-SUPPORT.md](docs/AGENT-SUPPORT.md) for the detailed support matrix and contributor rules.

## Skills

### Core Skills (Personal Knowledge)

| Skill | What it does | Try saying... |
|---|---|---|
| **onboarding** | Personalize COG for your workflow (run first!) | "Run onboarding" |
| **braindump** | Capture raw thoughts with intelligent classification | "I need to braindump" |
| **daily-brief** | Verified news intelligence (7-day freshness) | "Give me my daily brief" |
| **url-dump** | Save URLs with auto-extracted insights | "Save this URL" |
| **weekly-checkin** | Cross-domain pattern analysis | "Weekly review" |
| **knowledge-consolidation** | Build frameworks from scattered notes | "Consolidate my knowledge" |
| **update-cog** | Update framework files without touching your content | "Update COG" |
| **memory-hygiene** | Trust sweep of persistent memory - re-verify claims against the live environment, stamp `last_verified` + confidence | "Audit my memories" |
| **claude-mem** | Local-first cross-session recall (`search` -> `timeline` -> `observations`) and opt-in save via loopback Claude-Mem worker | "Search my session memory" |
| **digest** | Pre-pack a long Markdown file and summarize it in layers, one note per section, with quotes a script can verify | "Digest this document" |

### Vault Maintenance Skills

Filing rules live in [RESOLVER.md](RESOLVER.md). Page layout, citations, relations, and the trust rule for fetched text live in [docs/brain-conventions.md](docs/brain-conventions.md). The weekly and monthly runbook is [BRAIN-MAINTENANCE.md](BRAIN-MAINTENANCE.md), and the metrics are in [BRAIN-HEALTHCHECK.md](BRAIN-HEALTHCHECK.md).

| Skill | What it does | Try saying... |
|---|---|---|
| **dream** | Maintenance pass: lints notes, files inbox captures, adds back-links, checks quotes, reports orphans, and writes a morning note where each change has an id you can keep or undo | "Run the maintenance pass" |
| **context-audit** | Report-only audit of the always-loaded context (instruction files and skill descriptions), ranked by tokens saved | "Audit my context" |

### Skill Building and Selection

| Skill | What it does | Try saying... |
|---|---|---|
| **skillify** | Turn a workflow you did by hand into a tested skill, or edit a skill without lowering its score. A skill stays only if it beats a bare prompt | "Make this repeatable" |
| **lizard** | Fold ideas from a repo, article, or skill into your setup, judging each as adopt, adapt, decide, exists, or reject | "Learn from this repo" |
| **best-of-n** | Generate N candidates, pick the best with pairwise judging in both slots, then gate the winner | "Give me three versions and pick the best" |

### Team Intelligence Skills (for Product & Engineering Leads)

| Skill | What it does | Try saying... |
|---|---|---|
| **team-brief** | Cross-reference GitHub + Linear + Slack + PostHog into a daily team intelligence brief with two-way Linear sync-back | "Team brief" / "What did we ship?" |
| **meeting-transcript** | Process meeting recordings into structured decisions, action items, and team dynamics | "Process this meeting" |
| **comprehensive-analysis** | Deep 7-day analysis for weekly reviews, board prep, or strategic planning (~8-12 min) | "Weekly analysis" / "Board prep" |

### PM Workflow Skills (for Product Managers)

| Skill | What it does | Try saying... |
|---|---|---|
| **create-user-story** | Create user stories with duplicate checking across Linear, GitHub Issues, or Jira | "Create a user story for..." |
| **generate-prd** | Draft PRDs with approval gate before publishing to Confluence/Notion | "Generate a PRD for..." |
| **generate-release-notes** | Generate release notes from GitHub milestones, Linear cycles, or manual input | "Generate release notes for v2.1" |
| **export-open-issues** | Audit and export open issues from any tracker into a structured vault summary | "Export open issues" |
| **publish-to-confluence** | Publish any vault markdown file to Confluence | "Publish this to Confluence" |
| **update-knowledge-base** | Maintain product knowledge base from releases, features, and project changes | "Update the knowledge base with v2.1 changes" |
| **release-comms** | Turn a runsheet and a milestone into a release note with real media, docs updates, and a Slack draft | "Cover today's release" |
| **feature-doc** | Drive the live app, capture screenshots and a recording, and write the docs article | "Write the doc for issue #123" |

> **PM Workflow:** These skills form a complete product management lifecycle: **Research** (`/auto-research`) → **PRD** (`/generate-prd`) → **Stories** (`/create-user-story`) → Development → **Release Notes** (`/generate-release-notes`) → **Knowledge Base** (`/update-knowledge-base`). Use `/export-open-issues` for audits and `/publish-to-confluence` to share externally.

### Strategic Research

| Skill | What it does | Try saying... |
|---|---|---|
| **auto-research** | Deep strategic research engine - decomposes questions into parallel research threads with multiple agents | "Research the future of AI testing tools" |

### Content Creation

| Skill | What it does | Try saying... |
|---|---|---|
| **content-factory** | Autonomous content pipeline - scout announcements, triage by trend momentum + your unique angle, publish with ledger dedup, hard volume caps, and screenshot-verified posting | "Run the content factory" |
| **blog-publish** | Write and publish a post to your own blog, with a markdown twin and social distribution | "Publish this to my blog" |
| **social-media-kit** | Teaser video, GIF, and card images for every social post | "Make the social kit for this post" |
| **youtube-video-kit** | Thumbnail, opening title, music bed, and upload metadata | "Make a thumbnail and intro for this video" |

### Verification Harness

Opt-in. Ask for one of these and work walks a **V**: decompose left into falsifiable criteria, build at the apex, verify right with evidence traced back to each criterion. Say nothing and none of it runs: ordinary work carries no checkpoints and no evidence ledger. Turn it on per request, or by default for build tasks with `verification_harness: on` in `00-inbox/MY-PROFILE.md`. Full lifecycle in [WORKFLOW.md](WORKFLOW.md).

| Skill | What it does | Try saying... |
|---|---|---|
| **closed-loop** | Plan → build → component verify → integration verify → acceptance. The worker never grades its own homework; verifiers observe the artifact, not the worker's summary | "Run this through the closed loop" |
| **ultragoal** | A goal too big for one session, run as a chain of phases with cross-session state and a north-star acceptance gate | "Track this as an ultragoal" |
| **harvest** | Capture session learnings, stage them for approval, propose skill patches. Never writes durable knowledge unapproved | "Harvest what we learned" |
| **retro** | Audit the run's checkpoints and *evidence quality*. A run can pass every gate on weak observations | "Retro this run" |
| **review-cockpit** | One living doc per multi-item session: progress, per-item cards, and an approval slot you edit in place | "Set up a review cockpit" |

### Craft Skills (Writing & Visuals)

| Skill | What it does | Try saying... |
|---|---|---|
| **no-ai-slop** | Sharpen a draft without flattening its voice, or just detect AI-slop patterns | "Make this less AI-sounding" |
| **slop-gate** | Refuse slop tells in anything about to be written, published, or sent; runs in CI or as a hook | "Scan this before I publish" |
| **voice-baseline** | Measure the words and shapes you over-use so an agent stops amplifying your tics | "Why do my drafts all sound the same?" |
| **release-video** | Turn a release into a motion recap and explained per-feature demos, with sound tied to motion | "Make a video for this release" |
| **terminal-replica** | Draw your real terminal and CLI agents in graphics and video frames | "Draw a Claude Code terminal for this post" |
| **vector-cover** | Flat vector cover illustrations rendered to PNG | "Make a cover image for this article" |
| **editorial-illustrations** | Claim → geometry: derive the *right* figure from what the text argues, render it as self-contained theme-aware HTML/SVG | "Make a diagram for this argument" |
| **data-forms** | 20+ chart and diagram forms with when-to-use, failure modes, and the encoding discipline that makes any of them readable | "The bar chart is burying the point" |
| **museum-art** | Real public-domain artwork from museum open-access APIs instead of AI-generated or stock imagery | "Find a hero image for this post" |
| **daily-journal** | A passive work journal the agent keeps for you, plus a guided reflection on request | "Reflect on today" |

### Design Skills (Anti-Slop UI)

A paired set. `taste-skill` owns first-impression surfaces, `product-ui-taste` owns surfaces people use every day. Never run both on the same component.

| Skill | Owns | Try saying... |
|---|---|---|
| **taste-skill** | Landing pages, portfolios, marketing, editorial. States a "Design Read" before writing code so it stops defaulting to one house aesthetic | "Build a landing page for this" |
| **product-ui-taste** | Dashboards, data tables, forms, wizards, settings, admin consoles. Budgets the frame in px first, then survives real data: overflow, long labels, empty/error/permission-denied states | "Build the admin table for this" |

### Agents (Specialist Sessions)

COG uses a worker agent architecture inspired by [garrytan/gstack](https://github.com/garrytan/gstack) specialist sessions and [garrytan/gbrain](https://github.com/garrytan/gbrain) knowledge patterns. Workers handle data-heavy tasks cheaply (Sonnet) while the lead session does reasoning (Opus).

| Agent | What it does | Model |
|---|---|---|
| **worker-data-collector** | Structured extraction from GitHub, Slack, Jira, Linear | Sonnet |
| **worker-researcher** | Web research with source citations | Sonnet |
| **worker-file-ops** | Vault file operations, metadata, profiles | Sonnet |
| **worker-executor** | Pre-approved mutations (Jira, Linear, APIs) | Sonnet |
| **worker-publisher** | Publishing to Slack, Confluence, Notion | Sonnet |
| **brief-people-updater** | Batch-update people profiles from meetings/briefs | Sonnet |

**Verification agents** (`task-verifier` and `integration-verifier` are read-only and cannot edit files or mutate external state; `fix-agent` edits files after a failed check; `harvest-curator` only proposes):

| Agent | What it does | Checkpoint |
|---|---|---|
| **task-verifier** | Checks output against acceptance criteria by observing the artifact | CP-3v |
| **integration-verifier** | Cross-task wiring and global acceptance | CP-4 |
| **fix-agent** | Targeted fixes after a `FAIL:fixable` verdict; max 2 attempts | CP-3v retry |
| **harvest-curator** | Shapes session learnings into adoption notes; propose-only | CP-7 |

> Workers write results to `/tmp/` files and return only a status + path. The lead reads the file for synthesis. This eliminates slow token generation in agent output.
>
> Verifiers receive **paths only**, never a worker's output. Pasted context induces narrativisation: the verifier classifies the framing instead of independently reading the source.

### People CRM (Knowledge-Based Team Profiles)

Track the people you work with using progressive, evidence-based profiles in `05-knowledge/people/`. Profiles auto-escalate via tiered enrichment:

- **Tier 3 (Stub)** - 1 mention: name, role, one-line context
- **Tier 2 (Moderate)** - 3+ mentions: executive snapshot, working style, strengths
- **Tier 1 (Full)** - 8+ mentions or direct meeting: complete profile with all sections

Every observation includes a source citation with confidence level. See `05-knowledge/people/README.md` for details.

### Role Packs (Personalized Recommendations)

COG matches your role during onboarding to a **role pack** that prioritizes the most relevant skills and integrations for you. Available role packs: Product Manager, Engineering Lead, Engineer, Designer, Founder, Marketer - or create your own from the template.

> **New to team skills?** These require GitHub CLI (`gh`) and work best with Linear, Slack, and PostHog MCP integrations. They degrade gracefully - start with just GitHub and add integrations over time. See [SETUP.md](SETUP.md) for configuration.

## The Evolution Cycle

```mermaid
graph TD
    A[Daily: Braindump thoughts] --> B[Daily: News intelligence]
    A --> T[Daily: Team intelligence brief]
    M[Meetings: Process transcripts] --> T
    T -- syncs back to --> L[Linear / GitHub]
    B --> C[Weekly: Pattern analysis]
    T --> CA[Weekly: Comprehensive analysis]
    C --> D[Monthly: Knowledge consolidation]
    CA --> D
    D -- COG learns your patterns --> A
    R[Strategic: Auto-research] --> P[PM: Generate PRD]
    P --> S[PM: Create user stories]
    S -- after development --> RN[PM: Release notes]
    RN --> KB[PM: Update knowledge base]
```

- **Daily capture** - braindump raw thoughts; COG classifies by domain and extracts action items
- **Daily intelligence** - personalized news briefings with verified, sourced news
- **Daily team brief** - cross-reference GitHub, Linear, Slack, PostHog, meetings into one brief with two-way sync
- **Meeting processing** - extract decisions, action items, and team dynamics from transcripts
- **Weekly reflection** - pattern analysis across all domains surfaces insights you'd miss
- **Weekly deep dive** - comprehensive analysis for board prep, retros, and strategic planning
- **Monthly synthesis** - scattered notes become consolidated frameworks and a knowledge base
- **Strategic research** - deep multi-agent investigation of strategic questions with real sources
- **PM workflow** - full product lifecycle from PRD to release notes to knowledge base updates

## Features at a Glance

| | | |
|---|---|---|
| **Self-Evolving** - Learns your patterns, auto-organizes content, builds frameworks | **Self-Maintaining** - `/dream` files captures, adds back-links, and reports orphans and unverified quotes; you keep or undo each change | **Verification-First** - Sources required, 7-day freshness, confidence levels on all analysis |
| **Privacy-First** - Local `.md` files, strict domain separation, no external servers | **Multi-Device** - iCloud sync to iPhone/iPad/Mac; Git for version history | **Obsidian Tasks** - `📅 YYYY-MM-DD` emoji format works with Tasks plugin dashboards |
| **Garry Tan Inspired** - gstack specialist sessions + gbrain knowledge patterns | **Multi-Platform** - Listed on [skills.sh](https://skills.sh), [agentskill.sh](https://agentskill.sh), [cursor.directory](https://cursor.directory) | **Worker Agents** - Sonnet handles I/O, Opus handles thinking |
| **Runtime Trust** - memory hygiene sweeps re-verify stored facts against the live environment | **Post-Condition Checks** - mutating skills observe the artifact before reporting success | **Skill Distillation** - [explore once, execute cheap](docs/SKILL-DISTILLATION.md) with small models |
| **V-Model Closed Loop** - every criterion has a task on the left and an evidence row on the right | **Risk Lanes** - ceremony scales with blast radius | **Cross-Vendor Review** - Codex, Gemini, or any CLI you name checks Claude's work, and each verdict names its reviewer |

## Your Vault

```
COG-second-brain/
├── .claude/skills/          # Claude Code skills (50)
├── .claude/agents/          # Worker and verifier agent definitions (10)
├── .claude/roles/           # Role packs (7) - personalized recommendations
├── .agents/                 # Antigravity (agy CLI + IDE) - pointer stubs to .claude/
├── .kiro/powers/            # Kiro powers
├── .gemini/commands/        # Gemini CLI commands
├── AGENTS.md                # Universal agent docs
├── CLAUDE.md                # Framework instructions
├── 00-inbox/                # Config files and unsorted captures (see RESOLVER.md)
├── 01-daily/                # Briefs & check-ins
├── 02-personal/             # Personal braindumps (private)
├── 03-professional/         # Professional braindumps & strategy
├── 04-projects/             # Per-project tracking
├── 05-knowledge/            # Consolidated insights & patterns
│   └── people/              # People CRM profiles
└── 06-templates/            # Document templates
```

### Choosing the Notes Folder

By default the numbered folders (`00-inbox/` … `06-templates/`) live inside this repository. You can keep them in any other folder, for example an existing Obsidian vault. Skills, agents, and scripts stay in the repository; only the notes move.

**Option 1: during onboarding.** Run `/onboarding`. On the first run it asks where your notes should live. Press Enter to keep them here, or type a path. Onboarding then writes `cog.local.yaml`, creates the folders at that path, and gives Claude Code access to it.

**Option 2: by hand.** Copy `cog.local.yaml.example` to `cog.local.yaml` at the repository root and set the path:

```yaml
vault_path: "D:/Second Brain/vault"
```

- Use an absolute path in double quotes, with forward slashes (`/`) also on Windows. Spaces are fine.
- `"."`, an empty value, or no `cog.local.yaml` at all means the notes stay in this repository.
- Create the folder before you start the agent. If the folder is missing or unreadable, the agent stops and tells you. It never writes into the repository in its place.
- To change the location later, edit the line. Run `/onboarding` and ask to move the vault if your existing notes should go with it.

**Give your agent access to the folder.** Agents only read and write inside folders you allow:

| Agent | How |
|-------|-----|
| Claude Code | `permissions.additionalDirectories` in `.claude/settings.local.json` (onboarding adds it after you confirm), or `/add-dir "<path>"` in a session |
| Codex | `codex --add-dir "<path>"`, or `writable_roots` under `[sandbox_workspace_write]` in `~/.codex/config.toml` |
| Gemini CLI | `gemini --include-directories "<path>"` |
| Kiro / Cursor | Add the folder to the workspace |

**Example: Codex.** Start Codex in the repository folder. Do not start it in the notes folder. Codex loads `AGENTS.md` only from the folder it starts in, and that file carries the `vault_path` rule. Then add the notes folder:

```powershell
cd D:\source\repos\COG-second-brain
codex --add-dir "D:/Second Brain/vault"
```

To skip the flag on every run, set the folder once in `~/.codex/config.toml`:

```toml
sandbox_mode = "workspace-write"
approval_policy = "on-request"

[sandbox_workspace_write]
writable_roots = ["D:/Second Brain/vault"]
network_access = false
```

- `--add-dir` and `writable_roots` only grant write access in the `workspace-write` sandbox. In `read-only` mode Codex can read the notes but not save them.
- Use the path as Codex sees it, in both `cog.local.yaml` and the Codex flag or config. Native Windows Codex uses `D:/Second Brain/vault`; Codex inside WSL uses `/mnt/d/Second Brain/vault`.
- Check that your Codex version lists `--add-dir` in `codex --help`.
- To test, run `/braindump test`. The file must appear under the notes folder, and `git status` in the repository must show nothing new.

`cog.local.yaml` is ignored by Git and `cog-update.sh` never overwrites it. Notes in an external folder are outside this repository, so a `git add -A` here cannot commit them. For history of the notes, run `git init` in the notes folder. Details: [SETUP.md § Keep Your Notes in Another Folder](SETUP.md#keep-your-notes-in-another-folder).

## Keeping COG Updated

COG separates **framework files** (skills, docs, scripts) from **your content** (braindumps, profiles, notes). Updates never touch your personal data.

| Method | Command |
|---|---|
| AI Agent (any) | "Update COG" or `/update-cog` |
| Shell script | `./cog-update.sh` (interactive) &bull; `--check` &bull; `--dry-run` &bull; `--force` |
| Manual Git | `git fetch cog-upstream main` then checkout specific files |

Check your version: `cat COG-VERSION`  
Validate packaged surfaces: `./scripts/validate-agent-surface.sh`

## When COG Is the Wrong Tool

- **Your whole vault fits in one context window.** Paste it, or point an agent at the folder and let it grep. A bare prompt does the job, and COG's folders, conventions, and skills add upkeep you do not need.
- **You need search by meaning across thousands of notes.** COG has no embedding search and no vector index. It finds notes by folder, filename, grep, links, and the filing rules in [RESOLVER.md](RESOLVER.md). A vault that outgrows grep needs a retrieval layer, such as the database approach in [garrytan/gbrain](https://github.com/garrytan/gbrain).
- **You need one shared store for many writers.** COG is plain Markdown in one repository, built around one person's vault.

The always-loaded cost of COG is measured and published in [docs/context-bill.md](docs/context-bill.md). Run `python3 scripts/context-bill.py` for your own numbers.

## FAQ

<details><summary><strong>Why not just use Notion / Roam / Obsidian alone?</strong></summary>

COG adds self-evolving intelligence on top. Its skills analyze your notes and synthesize insights when you run them.
</details>

<details><summary><strong>How much does it cost?</strong></summary>

COG is free and open-source (MIT). You only pay for your AI agent's API usage.
</details>

<details><summary><strong>Is my data private?</strong></summary>

Yes. Everything is local markdown files. The AI agent's API is only called when you invoke a skill. No data stored on external servers.
</details>

<details><summary><strong>Can I customize or add skills?</strong></summary>

Yes - edit any `SKILL.md` / `POWER.md` / `AGENTS.md` file. See [SETUP.md](SETUP.md) for details on creating new skills.
</details>

<details><summary><strong>Will updating overwrite my customizations?</strong></summary>

No. The interactive update lists each changed file and asks before it replaces anything. It saves a backup of every file it replaces. A local edit looks like any other change, so read the diff before you accept.
</details>

<details><summary><strong>What if I don't use Git?</strong></summary>

Git is optional but recommended for version history. COG works fine with just iCloud sync.
</details>

## Roadmap

- [x] ~~Gemini CLI + OpenAI Codex support~~ (shipped in v3.1)
- [x] ~~Upstream update system~~ (shipped in v3.2)
- [x] ~~Role packs & integration discovery~~ (shipped in v3.3)
- [x] ~~PM workflow skills & auto-research~~ (shipped in v3.4)
- [x] ~~Worker agents, people CRM & specialist sessions~~ (shipped in v3.5)
- [x] ~~Loop engineering for iterative skills~~ (shipped in v3.6)
- [x] ~~Runtime trust: memory hygiene, post-condition checks, verifier pass, content factory~~ (shipped in v3.7)
- [x] ~~Closed-loop harness, ultragoals, craft and design skills, configurable vault location~~ (shipped in v3.8 to v3.17)
- [x] ~~Resolver, brain conventions, `/dream` maintenance, context bill, safety hooks, skill quality policy~~ (shipped in v3.18)
- [ ] Web interface for knowledge graph visualization
- [ ] Mobile-first commands (optimized for Obsidian mobile)
- [ ] Team collaboration features (with privacy preservation)
- [ ] Integration with calendar/task management tools

## Contributing & Support

| | | |
|---|---|---|
| [Contribute](CONTRIBUTING.md) | [Report bugs](https://github.com/huytieu/COG-second-brain/issues) | [Discussions](https://github.com/huytieu/COG-second-brain/discussions) |
| [Sponsor on GitHub](https://github.com/sponsors/huytieu) | [Buy me a coffee](https://buymeacoffee.com/0xlight) | [MIT License](LICENSE) |

## Acknowledgments & Inspiration

Built with [Claude Code](https://claude.ai/code), [Cursor](https://cursor.com/), [Kiro](https://kiro.dev/), [Gemini CLI](https://github.com/google-gemini/gemini-cli), [OpenAI Codex](https://github.com/openai/codex), and [Obsidian](https://obsidian.md/).

**Key inspirations:**
- [**Garry Tan's gstack**](https://github.com/garrytan/gstack) - specialist sessions, clear operating gears, repo-local skill distribution. COG's worker agent architecture and model routing borrow directly from gstack's explicit mode separation.
- [**Garry Tan's gbrain**](https://github.com/garrytan/gbrain) - Compiled Truth + Timeline pattern, tiered enrichment for people profiles, brain-first lookup protocol. COG's people CRM and knowledge-first approach are adapted from gbrain's design.
- **Zettelkasten** - atomic, interlinked notes as the foundation of knowledge
- **Building a Second Brain (Tiago Forte)** - PARA organization, progressive summarization
- **GTD (David Allen)** - capture everything, process systematically

---

**TL;DR:** Clone, run onboarding, braindump daily. COG evolves with you. It is just `.md` files and any AI agent, plus a short weekly upkeep pass (`BRAIN-MAINTENANCE.md`).
