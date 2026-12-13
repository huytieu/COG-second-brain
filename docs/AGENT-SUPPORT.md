# COG Agent Support Matrix

COG intentionally ships multiple agent surfaces. They do not all use the same packaging format, but every surface must describe its actual coverage truthfully.

This document is the packaging contract for contributors and maintainers: which surfaces are complete, which are intentionally partial, and what must stay in sync before publishing a release.

## Current Support Matrix

| Surface | Shipped format | Coverage | Status |
|---|---|---:|---|
| Claude Code | `.claude/skills/*/SKILL.md` + `.claude/agents/*.md` | 49 skills + 10 agents | Full authoritative surface |
| Antigravity | `.agents/skills/*/SKILL.md` + `.agents/agents/*.md` | 49 skills + 10 agents | Full pointer-stub surface; delegates to `.claude/` |
| Cursor | `.cursor-plugin/plugin.json` + `.cursorrules` | 49 skills + 10 agents | Full packaged metadata/rules surface |
| [Agent Plugins](https://agent-plugins.org) standard | Root `plugin.json` + generated `skills/` | 49 skills | Spec 1.0.0 standard surface |
| Universal agent docs | `AGENTS.md` | 49 commands | Full documented fallback |
| Kiro | `.kiro/powers/*/POWER.md` | 7 powers | Core workflows only |
| Gemini CLI | `.gemini/commands/*.toml` + `.gemini/skills/*.md` | 7 commands | Core workflows only |

## Full vs Core Surfaces

### Full surfaces

The complete public skill set is the 49 directories currently shipped under `.claude/skills/`. That directory is authoritative for skill names and playbook content.

The full surfaces are:
- Claude Code: authoritative skill and agent definitions
- Antigravity: complete pointer stubs for every Claude skill and agent
- Cursor: complete skill and agent declarations in the plugin manifest, with `.cursorrules` for operating guidance
- Agent Plugins: generated root `skills/` mirror for standard-aware clients
- `AGENTS.md`: documented fallback for the complete skill set

Do not maintain a separate hand-written skill-name list here. The validator compares the packaged surfaces to `.claude/skills/` so additions and removals cannot silently leave this contract behind.

### Core surfaces

Kiro and Gemini CLI intentionally expose seven common personal workflows:
- `onboarding`
- `braindump`
- `daily-brief`
- `weekly-checkin`
- `knowledge-consolidation`
- `url-dump`
- `update-cog`

Today, **Kiro** and **Gemini CLI** are core surfaces.

## Vault Location

The numbered note folders can live outside the repository. Every surface reads `vault_path` from `cog.local.yaml` at the repository root and resolves vault paths against it. The file is ignored by Git. If it is absent or the value is empty or `.`, the vault is the repository root. A missing or unreadable vault stops the agent.

The rule text lives in `CLAUDE.md`, `AGENTS.md`, `GEMINI.md`, `.cursorrules`, and every Kiro power. Each agent needs write access to the folder: `/add-dir` or `permissions.additionalDirectories` for Claude Code, `--add-dir` for Codex, `--include-directories` for Gemini CLI, and the workspace folder for Kiro and Cursor. `SETUP.md` has the steps.

## Packaging Rules

If you add, remove, rename, or materially change a public COG skill or agent:

1. Update the authoritative Claude definition under `.claude/`
2. Update the matching Antigravity pointer stub under `.agents/`
3. Update `AGENTS.md` for the universal command surface when a public skill changes
4. Update `.claude-plugin/catalog.json` so its skill manifest stays exact
5. Update `.cursor-plugin/plugin.json` so its skills and agents stay exact
6. Run `./scripts/build-agent-plugin.sh` after Claude skill changes so root `skills/` stays identical to `.claude/skills/`
7. Update Kiro or Gemini files only when that workflow belongs to their intentionally smaller core surface
8. Add every new framework file to `FRAMEWORK_FILES` in `cog-update.sh`
9. Update README, SETUP, marketplace docs, and this file when counts or support claims change. The validator fails on a skill count that disagrees with `.claude/skills/`
10. Add `triggers-eval.md` next to the new skill's `SKILL.md` (see `docs/skill-quality.md`)
11. Run `python3 scripts/check-skill-refs.py --strict` and regenerate `docs/context-bill.md`
12. Run `COG_MAINTAINER=1 ./scripts/validate-agent-surface.sh` (the variable adds the maintainer checks that CI runs)

## Validation

Run this before tagging a release, opening a packaging PR, or after using `./cog-update.sh`:

```bash
./scripts/validate-agent-surface.sh
```

The validator checks:
- JSON validity for Claude, Cursor, general marketplace, and Agent Plugins manifests
- Agent Plugins schema declaration and exact root `skills/` mirror parity
- exact Claude vs Antigravity skill and agent parity
- Antigravity pointer-stub source paths and required delegation substitutions
- exact Claude vs Cursor skill names, skill paths, and agent names
- duplicate manifest entries
- `AGENTS.md` coverage for all Claude skills
- `FRAMEWORK_FILES` coverage for shipped Claude and Antigravity surfaces
- version alignment across package manifests, `COG-VERSION`, and `.github/MARKETPLACE.md`
- common packaging drift such as `agents.md` vs `AGENTS.md`

## Safe Update Workflow

Recommended maintainer flow:

```bash
./cog-update.sh --check
./cog-update.sh
./scripts/validate-agent-surface.sh
```

The updater runs the validator after it applies changes and prints any failure as a warning. A private skill in your vault can fail the strict parity checks, and that must not undo an update. `./cog-update.sh --validate` and CI treat every failure as an error.

The updater compares both file content and Git executable mode. If you have local framework customizations, use interactive mode so you can inspect or back up individual files before replacement.
