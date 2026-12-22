# COG Setup Guide

Complete step-by-step instructions for setting up your COG (Cognition + Obsidian + Git) agentic second brain system.

## Quick Start (Easiest Way)

### What You Need

1. **AI Agent** (choose one or more):
   - [Claude Code](https://claude.ai/download) - Uses `.claude/skills/` + `.claude/agents/` (49 skills + 10 agents)
   - **Antigravity** - Uses `.agents/skills/` + `.agents/agents/` (49 skills + 10 agents)
   - **Cursor** - Uses `.cursor-plugin/plugin.json` + `.cursorrules` (49 skills + 10 agents)
   - [Kiro](https://kiro.dev/) - Uses `.kiro/powers/` (7 core native powers)
   - [Gemini CLI](https://github.com/google-gemini/gemini-cli) - Uses `GEMINI.md` + `.gemini/commands/` (7 core native commands)
   - Any OpenAI-compatible or markdown-reading agent - Uses `AGENTS.md`
2. **Obsidian** ([Download here](https://obsidian.md/)) - Recommended (optional)
3. **Git** - Already on your system if you can run clone commands

### Installation (2 Steps)

**Step 1: Clone the repo to where you want your second brain**
```bash
git clone https://github.com/huytieu/COG-second-brain.git
cd COG-second-brain
```

**Step 2: Open your AI agent and run onboarding**

**Claude Code:**
```bash
code .
# Ask: "Run onboarding"
```

**Kiro:**
- Open the folder in Kiro
- Say "onboarding" or "setup COG"
- Kiro will activate the cog-onboarding power

**Other Agents:**
- Point the agent to `AGENTS.md` for skill documentation
- Ask it to run the onboarding workflow

That's it! You now have a working second brain.

**What just happened?**
- The cloned `COG-second-brain` folder IS your second brain
- COG now exposes a clear multi-agent support matrix:
  - `.claude/skills/` + `.claude/agents/` - 49 Claude Code skills + 10 agents
  - `.agents/skills/` + `.agents/agents/` - 49 Antigravity skill stubs + 10 agent stubs
  - `.cursor-plugin/plugin.json` + `.cursorrules` - Cursor package with 49 skills + 10 agents
  - `plugin.json` + `skills/` - Agent Plugins 1.0.0 manifest + generated 49-skill mirror
  - `.kiro/powers/` - 7 Kiro powers (core workflows)
  - `.gemini/commands/` + `.gemini/skills/` - 7 Gemini CLI commands (core workflows)
  - `AGENTS.md` - 49 documented commands for Codex and other agents
- Onboarding will create your personalized directory structure
- You can validate the packaged agent surfaces anytime with `./scripts/validate-agent-surface.sh`

**Optional: Use with Obsidian**

If you want to view/edit your notes in Obsidian:
1. Open Obsidian
2. Click "Open folder as vault"
3. Select the `COG-second-brain` folder
4. Done! Now you have both Claude Code AI features AND Obsidian's visual interface

**Recommended: Install Obsidian Tasks Plugin**

COG generates tasks with [Obsidian Tasks emoji format](https://publish.obsidian.md/tasks/Reference/Task+Formats/Tasks+Emoji+Format) (`📅 YYYY-MM-DD`). To use task dashboards and date-based queries:
1. Open Obsidian Settings → Community plugins
2. Browse and install "Tasks" plugin
3. Enable the plugin
4. COG tasks will now appear in your Tasks queries (due today, due this week, etc.)

## First Use

### Day 1: Personalize COG

**In Claude Code, ask:** "Run onboarding"

Onboarding will ask you:
- Your name
- What you do (role/job)
- Topics you're interested in (3-5 areas)
- Where you get your news
- Active projects (optional)
- Companies/people to track (optional)

**Takes 2 minutes. Everything is stored as markdown files you can edit.**

Onboarding creates:
- `00-inbox/MY-PROFILE.md` - Your info, role pack, and projects
- `00-inbox/MY-INTERESTS.md` - Topics for daily briefs
- `00-inbox/MY-INTEGRATIONS.md` - Active/disabled external service integrations
- `03-professional/COMPETITIVE-WATCHLIST.md` - Tracking list (if any)
- Project folders in `04-projects/`

**Role-based personalization:** COG matches your role to a role pack that prioritizes the most relevant skills and integrations for you. Available packs: Product Manager, Engineering Lead, Engineer, Designer, Founder, Marketer.

### Test Your Setup

**Try your first braindump:**
Ask Claude: "I need to braindump"

Share any thoughts on your mind. The system will:
- Capture your raw thoughts
- Analyze themes and patterns
- Extract action items
- Save to appropriate domain folder

**Get your first daily brief:**
Ask Claude: "Give me my daily brief"

COG will generate personalized news based on your interests.

### Week 1: Build the Habit

Use these skills daily:
- **Morning:** "Give me my daily brief" - Get personalized intelligence
- **Throughout day:** "I need to braindump" - Capture thoughts
- **Evening:** Open Obsidian to review your braindumps

### Week 2: Start Reflecting

After a week of braindumps:
- **Weekly:** "Weekly review" or "Weekly checkin" - Pattern analysis
- **Monthly:** "Consolidate my knowledge" - Build frameworks

## Understanding the Directory Structure

After running onboarding, you'll have this structure:

```
COG-second-brain/              # This is your second brain folder
├── AGENTS.md                  # Universal agent documentation
├── .claude/
│   ├── agents/                # 10 agents (6 workers + 4 verifiers)
│   ├── roles/                 # 7 role packs for personalized recommendations
│   └── skills/                # 49 Claude Code skills
│       ├── onboarding/
│       ├── braindump/
│       ├── daily-brief/
│       ├── weekly-checkin/
│       ├── knowledge-consolidation/
│       ├── url-dump/
│       ├── auto-research/
│       ├── create-user-story/
│       ├── generate-prd/
│       ├── generate-release-notes/
│       ├── export-open-issues/
│       ├── publish-to-confluence/
│       └── update-knowledge-base/
├── .kiro/
│   └── powers/                # 7 Kiro powers (core workflows)
│       ├── cog-onboarding/
│       ├── cog-braindump/
│       ├── cog-daily-brief/
│       ├── cog-weekly-checkin/
│       ├── cog-knowledge-consolidation/
│       ├── cog-url-dump/
│       └── cog-update/
├── .gemini/
│   ├── commands/              # 7 Gemini CLI commands (core workflows)
│   └── skills/                # Detailed Gemini command playbooks
├── CLAUDE.md                  # Framework instructions (role packs, integrations)
├── 00-inbox/                  # Config files and unsorted captures (see RESOLVER.md)
├── 01-daily/                  # Daily briefs and check-ins
│   ├── briefs/
│   └── checkins/
├── 02-personal/               # Personal domain (private)
│   └── braindumps/
├── 03-professional/           # Professional domain
│   └── braindumps/
├── 04-projects/               # Project-specific (created by onboarding)
├── 05-knowledge/              # Consolidated insights
│   ├── consolidated/
│   ├── patterns/
│   ├── people/                # People CRM profiles
│   ├── booklets/              # URL bookmarks
│   └── timeline/
└── 06-templates/              # Markdown templates (incl. people profile)
```

### The 00-inbox Folder

`00-inbox/` holds two kinds of file. [RESOLVER.md](RESOLVER.md) is the one place that defines the rules below.

**Config files (permanent).** `MY-PROFILE.md`, `MY-INTERESTS.md`, `MY-INTEGRATIONS.md`, and `WELCOME-TO-COG.md`. Onboarding creates them and skills read them. They stay in the folder.

**Unsorted captures (transient).** A braindump or saved URL that fits no domain lands here as `braindump-*.md` or `url-*.md` with `status: "captured"` in its frontmatter. A capture should leave the inbox within 7 days. Walk the decision tree in `RESOLVER.md` by hand, or run `/dream`, which proposes each move and asks before it applies one. `/knowledge-consolidation` reads captured notes and sets `status: "consolidated"`. It moves a file only after your yes. A capture you decline to move stays, and the healthcheck keeps listing it.

`00-inbox/archive/` holds notes that a newer note superseded and notes you retired. COG creates it on first use. Updates never touch `00-inbox/`.

## Optional: Advanced Configuration

### Keep Your Notes in Another Folder

By default the numbered folders (`00-inbox/` … `06-templates/`) live inside this repository. You can keep them in any other folder, for example a separate Obsidian vault. The framework (skills, agents, scripts) stays here; only the notes move.

**Easiest way:** run `/onboarding` and give the path when it asks where your notes should live.

**By hand:** copy `cog.local.yaml.example` to `cog.local.yaml` and set the path:
```yaml
vault_path: "D:/Second Brain/vault"
```
Use an absolute path with forward slashes. Every agent reads this file at the start of a session and resolves vault paths against it. Without the file, the vault is this repository. `cog.local.yaml` is ignored by Git and `cog-update.sh` never overwrites it.

**Give your agent access to the folder.** Agents only read and write inside the folders you allow:

| Agent | How |
|-------|-----|
| Claude Code | Add the path to `permissions.additionalDirectories` in `.claude/settings.local.json` (onboarding does this after you confirm), or run `/add-dir "<path>"` in a session |
| Codex | `codex --add-dir "<path>"`, or add it to `writable_roots` under `[sandbox_workspace_write]` in `~/.codex/config.toml` |
| Gemini CLI | `gemini --include-directories "<path>"` |
| Kiro / Cursor | Add the folder to the workspace |

**Effect on Git.** Notes in an external folder are outside this repository, so `git add -A` here can no longer commit them. For version history of the notes, run `git init` in the vault folder and keep it local or push it to a private remote.

**Moving existing notes.** Run `/onboarding` and ask to move the vault. It copies the folders, compares file counts, and asks before deleting anything from the old location.

### Git Version Control

Your second brain is already a Git repo (you cloned it). To track your changes:

**Track your personal changes:**
```bash
git add .
git commit -m "Updated my braindumps and profiles"
```

**Create your own GitHub backup:**
```bash
# Remove the original remote
git remote remove origin

# Add your own GitHub repo
git remote add origin https://github.com/yourusername/my-second-brain.git
git push -u origin main
```

**Keep `.gitignore` updated:**
The repo includes a `.gitignore` that excludes Obsidian cache files. If you notice unwanted files being tracked, add them:
```bash
echo "unwanted-folder/" >> .gitignore
git add .gitignore
git commit -m "Update gitignore"
```

### iCloud Sync (Apple Devices)

Want your second brain on iPhone, iPad, and Mac?

**Step 1: Move to iCloud**
```bash
# Move the COG folder to iCloud Obsidian folder
mv COG-second-brain ~/Library/Mobile\ Documents/iCloud~md~obsidian/Documents/
```

**Step 2: Update Obsidian**
- Open Obsidian on Mac
- "Open folder as vault" → Navigate to iCloud location
- Select the COG folder

**Step 3: Install Obsidian Mobile**
- Install Obsidian on iPhone/iPad
- Open the same vault
- iCloud will sync automatically

**Step 4: Claude Code on Mac**
```bash
cd ~/Library/Mobile\ Documents/iCloud~md~obsidian/Documents/COG-second-brain
code .
```

Now your braindumps sync across all Apple devices!

### Customizing Your Interests

**Option 1: Edit directly**
Open `00-inbox/MY-INTERESTS.md` and edit the topics and sources.

**Option 2: Re-run onboarding**
In Claude Code, ask: "Run onboarding" and select "Update interests"

### Choosing a Web Search Provider

`/auto-research` and the research worker use the built-in `WebSearch` and `WebFetch` tools by default. To use a different search provider, register its search and fetch tools in your agent host. Then list it under **Active** in `00-inbox/MY-INTEGRATIONS.md` with one line:

```markdown
- **Web search (MCP)**: <your provider's search and fetch tool names>
```

COG sends only your research question to the provider, asks once per session before the first query, and keeps the source URL and an excerpt for every finding. COG ships no setup for any one provider.

### Adding Projects

**Option 1: Via onboarding**
In Claude Code, ask: "Run onboarding" → "Add new projects"

**Option 2: Manual**
Create project folder manually:
```bash
mkdir -p 04-projects/my-new-project/{braindumps,competitive,content,planning,resources}
```

Then create `04-projects/my-new-project/PROJECT-OVERVIEW.md`:
```markdown
---
type: project-overview
project: My New Project
created: 2025-01-15
status: active
---

# My New Project

## What is this project?
[Brief description]

## Current Status
[What phase you're in]

## Next Steps
- [ ] Action 1
- [ ] Action 2
```

Update `00-inbox/MY-PROFILE.md` to include the new project in your active projects list.

## Customizing Skills

Want to customize how COG works? Skills are defined in multiple formats for different agents.

### For Claude Code

**Edit existing skills:**
```bash
code .claude/skills/braindump/SKILL.md
```

Each `SKILL.md` file contains:
- `name` and `description` (tells Claude when to invoke)
- `When to Invoke` section (trigger patterns)
- `Process Flow` (detailed instructions)

**Create new skills:**
```bash
mkdir -p .claude/skills/my-skill
touch .claude/skills/my-skill/SKILL.md
```

### For Kiro

**Edit existing powers:**
```bash
code .kiro/powers/cog-braindump/POWER.md
```

Each `POWER.md` file contains:
- `name`, `displayName`, `description`, `keywords` in frontmatter
- Onboarding and steering instructions in body

**Create new powers:**
```bash
mkdir -p .kiro/powers/my-power
touch .kiro/powers/my-power/POWER.md
```

### For Other Agents

Edit `AGENTS.md` to add or modify skill documentation. This file serves as universal documentation that any AI agent can read.

### Keeping Skills in Sync

When you add or change a skill in a fork, update every shipped surface that claims to support it:
1. `.claude/skills/[name]/SKILL.md` - Claude Code (required; include `roles` and `integrations` in the frontmatter)
2. `AGENTS.md` - Universal documentation (required)
3. `.claude-plugin/catalog.json` - Package manifest (required). `.cursor-plugin/plugin.json` points at folders and needs no edit
4. `.agents/skills/[name]/SKILL.md` - Antigravity pointer stub (required; copy an existing stub)
5. `skills/` - Agent Plugins mirror, generated by `./scripts/build-agent-plugin.sh` (never edit by hand)
6. `.kiro/powers/cog-[name]/POWER.md` - Kiro (if that surface supports the skill)
7. `.gemini/commands/[name].toml` + `.gemini/skills/[name].md` - Gemini CLI (if that surface supports the skill)
8. `cog-update.sh` - add every shipped file to `FRAMEWORK_FILES`
9. `README.md` / `SETUP.md` / `docs/AGENT-SUPPORT.md` - support matrix docs when counts or support levels change

After changes, run:
```bash
./scripts/build-agent-plugin.sh
./scripts/validate-agent-surface.sh
```

## Troubleshooting

### Skills Not Recognized

**Problem:** Agent doesn't recognize skill invocations

**Solutions for Claude Code:**
1. Check `.claude/skills/` folder exists in your COG folder
2. Verify each skill folder has a `SKILL.md` file
3. Make sure you're running Claude Code from the COG folder root
4. Try restarting Claude Code

**Solutions for Kiro:**
1. Check `.kiro/powers/` folder exists
2. Verify each power folder has a `POWER.md` file
3. Try mentioning specific keywords from the power's `keywords` list

**Solutions for Other Agents:**
1. Ensure `AGENTS.md` exists in the root folder
2. Point the agent to read `AGENTS.md` for available commands
3. Run `./scripts/validate-agent-surface.sh` to confirm packaged docs and manifests are aligned

### Files Saving to Wrong Location

**Problem:** Braindumps or briefs save to unexpected directories

**Solutions:**
1. Make sure you're in the COG folder when running Claude Code
2. Check that all required directories exist (run onboarding if you haven't yet)
3. The directory structure should match the layout shown above

### Obsidian Not Showing Files

**Problem:** Files created by COG don't appear in Obsidian

**Solutions:**
1. In Obsidian, make sure you opened the COG folder as a vault
2. Try refreshing Obsidian (Cmd/Ctrl+R)
3. Check Obsidian settings → Files & Links → "Excluded files" doesn't block COG files

### iCloud Sync Issues

**Problem:** Changes don't sync across devices

**Solutions:**
1. Check iCloud Drive is enabled in System Settings
2. Ensure Obsidian mobile points to the same iCloud vault
3. Wait a few minutes - iCloud can be slow
4. Check available iCloud storage space
5. Try turning iCloud sync off and on again

### Git Conflicts

**Problem:** Git shows merge conflicts

**Solutions:**
COG files are just markdown - conflicts are easy to resolve:
1. Open the conflicted file in a text editor
2. Look for `<<<<<<<`, `=======`, and `>>>>>>>` markers
3. Keep the version you want, delete conflict markers
4. Save the file
5. Run: `git add [filename] && git commit -m "Resolved conflict"`

## Daily Workflow Examples

### Morning Routine (5 minutes)
```
In Claude Code:
"Give me my daily brief"

Review the intelligence, note any actions needed
```

### Throughout the Day
```
Whenever you have thoughts:
"I need to braindump"

Just dump your thoughts - no structure needed
The system will analyze and organize automatically
```

### End of Week (30 minutes)
```
Friday afternoon:
"Weekly review" or "Let's do my weekly checkin"

Reflect on patterns, plan next week
```

### Monthly (1 hour)
```
First of the month:
"Consolidate my knowledge" or "Build frameworks from my notes"

Analyze accumulated braindumps, build frameworks
```

## Keeping COG Updated

When new COG versions are released (new skills, improved docs, bug fixes), you can safely update framework files without touching your personal content.

### Method 1: AI Agent (Recommended)

Ask any supported agent:
```
"Update COG" or /update-cog
```

The agent will:
1. Check your current version against upstream
2. Show what's changed
3. Let you approve updates per-file (with backup option for customized files)
4. Apply updates and suggest a commit
5. Recommend validating packaged surfaces before you publish or share the updated framework

### Method 2: Shell Script

```bash
# Check for available updates (no changes made)
./cog-update.sh --check

# Preview what would change (no changes made)
./cog-update.sh --dry-run

# Interactive update - prompts for each file
./cog-update.sh

# Update everything without prompting
./cog-update.sh --force

# Run packaging/support-surface validation only
./cog-update.sh --validate

# Or run the validator directly
./scripts/validate-agent-surface.sh
```

### Method 3: Manual Git

```bash
# One-time setup: add the upstream remote
git remote add cog-upstream https://github.com/huytieu/COG-second-brain.git

# Fetch latest
git fetch cog-upstream main

# Update specific files (surgical replacement, no merge needed)
git checkout cog-upstream/main -- README.md SETUP.md AGENTS.md
git checkout cog-upstream/main -- .claude/skills/ .kiro/powers/ .gemini/
git checkout cog-upstream/main -- COG-VERSION cog-update.sh

# Commit the update
git add -A && git commit -m "Update COG framework to v$(cat COG-VERSION)"
```

### What Gets Updated vs What Doesn't

| Updated (framework files) | Never touched (your content) |
|---|---|
| Skills (`.claude/skills/`, `.kiro/powers/`, `.gemini/`) | `00-inbox/` (profiles, notes) |
| Docs (`README.md`, `SETUP.md`, `AGENTS.md`, etc.) | `01-daily/` (briefs, checkins) |
| Scripts (`cog-update.sh`, `scripts/`) and hooks (`.claude/hooks/`, never installed into your settings) | `02-personal/` (braindumps) |
| Config (`.gitignore`, `.claude-plugin/plugin.json`, `plugin.json`, `.cursor-plugin/plugin.json`, `marketplace-entry.json`) | `03-professional/` (braindumps) |
| Version (`COG-VERSION`) | `04-projects/` (project files) |
| Two People CRM files: `05-knowledge/people/README.md`, `06-templates/people-profile-template.md` | `05-knowledge/` (consolidated, apart from the file at left) |
| | `06-templates/` (your templates, apart from the file at left) |

### Checking Your Version

```bash
cat COG-VERSION
# or ask any agent: "What version of COG am I running?"
```

## Getting Help

- **Issues:** https://github.com/huytieu/COG-second-brain/issues
- **Discussions:** https://github.com/huytieu/COG-second-brain/discussions
- **Updates:** Watch the repo for improvements

## Next Steps

Once you're comfortable:

1. ✅ Use COG daily for 2 weeks to build the habit
2. ✅ Customize skills to match your workflow
3. ✅ Set up Git backup to your own GitHub
4. ✅ Try iCloud sync for multi-device access
5. ✅ Explore knowledge consolidation features
6. ✅ Share your improvements with the community

---

**Welcome to COG!** Your agentic second brain is ready to learn and evolve with you, powered by whichever AI agent you choose.
