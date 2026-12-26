#!/usr/bin/env bash
# COG Upstream Update Script
# Safely updates framework files (skills, docs, scripts) without touching your personal content.
#
# Usage:
#   ./cog-update.sh            Interactive update
#   ./cog-update.sh --check    Check for available updates (no changes)
#   ./cog-update.sh --dry-run  Show what would change (no changes)
#   ./cog-update.sh --force    Update all framework files without prompting
#   ./cog-update.sh --validate Run packaging validator only
#   ./cog-update.sh --help     Show this help message
#   COG_UPSTREAM_URL=<url> ./cog-update.sh --force   Explicitly trust a different upstream URL

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
REPO_ROOT=""

# ── Configuration ────────────────────────────────────────────────────
REMOTE_NAME="cog-upstream"
DEFAULT_REMOTE_URL="https://github.com/huytieu/COG-second-brain.git"
REMOTE_URL="${COG_UPSTREAM_URL:-$DEFAULT_REMOTE_URL}"
BRANCH="main"
VERSION_FILE="COG-VERSION"
VALIDATOR_SCRIPT="scripts/validate-agent-surface.sh"

# Framework files — these are safe to overwrite (your content is never in this list)
FRAMEWORK_FILES=(
  # Core docs
  "README.md"
  "SETUP.md"
  "AGENTS.md"
  "GEMINI.md"
  "CHANGELOG.md"
  "CONTRIBUTING.md"
  "LICENSE"
  "COG-VERSION"
  "cog-update.sh"
  "docs/AGENT-SUPPORT.md"
  "docs/SKILL-DISTILLATION.md"
  "WORKFLOW.md"
  ".claude/lib/checkpoint.sh"
  ".claude/lib/lane-classify.sh"
  ".claude/lib/cross-review.sh"
  ".github/MARKETPLACE.md"
  "scripts/validate-agent-surface.sh"
  "scripts/render-harness-report.py"

  # Claude Code skills
  ".claude/skills/onboarding/SKILL.md"
  ".claude/skills/braindump/SKILL.md"
  ".claude/skills/daily-brief/SKILL.md"
  ".claude/skills/weekly-checkin/SKILL.md"
  ".claude/skills/knowledge-consolidation/SKILL.md"
  ".claude/skills/url-dump/SKILL.md"
  ".claude/skills/loop-engineering/SKILL.md"
  ".claude/skills/scout/SKILL.md"
  ".claude/skills/update-cog/SKILL.md"
  ".claude/skills/team-brief/SKILL.md"
  ".claude/skills/comprehensive-analysis/SKILL.md"
  ".claude/skills/meeting-transcript/SKILL.md"
  ".claude/skills/auto-research/SKILL.md"
  ".claude/skills/create-user-story/SKILL.md"
  ".claude/skills/generate-prd/SKILL.md"
  ".claude/skills/generate-release-notes/SKILL.md"
  ".claude/skills/export-open-issues/SKILL.md"
  ".claude/skills/publish-to-confluence/SKILL.md"
  ".claude/skills/update-knowledge-base/SKILL.md"
  ".claude/skills/memory-hygiene/SKILL.md"
  ".claude/skills/claude-mem/SKILL.md"
  ".claude/skills/claude-mem/triggers-eval.md"
  ".claude/skills/claude-mem/references/WORKFLOW.md"
  ".claude/skills/claude-mem/scripts/claude_mem.py"
  ".claude/skills/content-factory/SKILL.md"
  ".claude/skills/closed-loop/SKILL.md"
  ".claude/skills/ultragoal/SKILL.md"
  ".claude/skills/harvest/SKILL.md"
  ".claude/skills/retro/SKILL.md"
  ".claude/skills/review-cockpit/SKILL.md"
  ".claude/skills/no-ai-slop/SKILL.md"
  ".claude/skills/no-ai-slop/eval.md"
  ".claude/skills/no-ai-slop/LICENSE"
  ".claude/skills/no-ai-slop/SOURCE.md"
  ".claude/skills/slop-gate/SKILL.md"
  ".claude/skills/slop-gate/scripts/scan.py"
  ".claude/skills/voice-baseline/SKILL.md"
  ".claude/skills/voice-baseline/scripts/census.py"
  ".claude/skills/release-video/SKILL.md"
  ".claude/skills/release-video/scripts/engine.js"
  ".claude/skills/release-video/scripts/render.py"
  ".claude/skills/release-video/scripts/mix_sfx.py"
  ".claude/skills/release-video/scripts/gen_audio.sh"
  ".claude/skills/release-video/scripts/music_check.py"
  ".claude/skills/release-video/scripts/mix_final.sh"
  ".claude/skills/release-video/scripts/compose_demo.py"
  ".claude/skills/release-video/scripts/frames_from_video.sh"
  ".claude/skills/release-video/templates/index.html"
  ".claude/skills/release-video/templates/base.css"
  ".claude/skills/release-video/templates/demo-spec.example.json"
  ".claude/skills/release-video/templates/music-plan.example.json"
  ".claude/skills/blog-publish/SKILL.md"
  ".claude/skills/editorial-illustrations/assets/blog-figure-kit.html"
  ".claude/skills/editorial-illustrations/assets/gallery.html"
  ".claude/skills/editorial-illustrations/references/blog-figure-kit.md"
  ".claude/skills/feature-doc/SKILL.md"
  ".claude/skills/feature-doc/tools/arcade-record.py"
  ".claude/skills/feature-doc/tools/recompose.py"
  ".claude/skills/feature-doc/tools/screenrec.py"
  ".claude/skills/feature-doc/tools/videokit.py"
  ".claude/skills/product-ui-taste/references/house-ui-rules.md"
  ".claude/skills/product-ui-taste/references/semantic-zoom.md"
  ".claude/skills/release-comms/SKILL.md"
  ".claude/skills/release-video/scripts/human_input.py"
  ".claude/skills/release-video/scripts/plain_demo.py"
  ".claude/skills/social-media-kit/SKILL.md"
  ".claude/skills/social-media-kit/scripts/cardrender.py"
  ".claude/skills/social-media-kit/scripts/linearcard.py"
  ".claude/skills/social-media-kit/scripts/terminal_banner.py"
  ".claude/skills/terminal-replica/SKILL.md"
  ".claude/skills/vector-cover/SKILL.md"
  ".claude/skills/vector-cover/render.sh"
  ".claude/skills/vector-cover/template.html"
  ".claude/skills/youtube-video-kit/SKILL.md"
  ".claude/skills/youtube-video-kit/scripts/ytopen.py"
  ".claude/skills/youtube-video-kit/scripts/ytthumb.py"
  ".claude/skills/slop-gate/scripts/model_compare.py"
  ".claude/skills/editorial-illustrations/SKILL.md"
  ".claude/skills/data-forms/SKILL.md"
  ".claude/skills/museum-art/SKILL.md"
  ".claude/skills/daily-journal/SKILL.md"
  ".claude/skills/taste-skill/SKILL.md"
  ".claude/skills/product-ui-taste/SKILL.md"

  # Skill reference files (bundled lookup material, loaded on demand)
  ".claude/skills/closed-loop/references/report-template.html"
  ".claude/skills/closed-loop/references/spec-template.md"
  ".claude/skills/data-forms/references/forms.md"
  ".claude/skills/editorial-illustrations/references/design-system.md"
  ".claude/skills/editorial-illustrations/references/elements.md"
  ".claude/skills/editorial-illustrations/references/worked-examples.md"
  ".claude/skills/knowledge-consolidation/references/templates.md"
  ".claude/skills/museum-art/references/_synthesis.md"
  ".claude/skills/museum-art/references/artic.md"
  ".claude/skills/museum-art/references/cleveland.md"
  ".claude/skills/museum-art/references/getty.md"
  ".claude/skills/museum-art/references/met.md"
  ".claude/skills/museum-art/references/nga.md"
  ".claude/skills/museum-art/references/rijksmuseum.md"
  ".claude/skills/museum-art/references/smithsonian.md"
  ".claude/skills/museum-art/references/smk.md"
  ".claude/skills/onboarding/references/profile-templates.md"
  ".claude/skills/onboarding/references/welcome-guide.md"
  ".claude/skills/retro/references/retro-template.md"
  ".claude/skills/review-cockpit/references/session-review-template.md"
  ".claude/skills/product-ui-taste/references/block-skeletons.md"
  ".claude/skills/product-ui-taste/references/canonical-sources.md"
  ".claude/skills/product-ui-taste/references/install-commands.md"
  ".claude/skills/taste-skill/references/canonical-sources.md"
  ".claude/skills/taste-skill/references/design-systems-install.md"
  ".claude/skills/taste-skill/references/liquid-glass.md"
  ".claude/skills/taste-skill/references/motion-skeletons.md"
  ".claude/skills/taste-skill/references/pattern-vocabulary.md"
  ".claude/skills/team-brief/references/agent-prompts.md"
  ".claude/skills/team-brief/references/brief-frontmatter.md"
  ".claude/skills/team-brief/references/publish-templates.md"

  # Role packs
  ".claude/roles/_template.md"
  ".claude/roles/product-manager.md"
  ".claude/roles/engineer.md"
  ".claude/roles/engineering-lead.md"
  ".claude/roles/designer.md"
  ".claude/roles/founder.md"
  ".claude/roles/marketer.md"

  # Worker agents
  ".claude/agents/worker-data-collector.md"
  ".claude/agents/worker-researcher.md"
  ".claude/agents/worker-file-ops.md"
  ".claude/agents/worker-executor.md"
  ".claude/agents/worker-publisher.md"
  ".claude/agents/brief-people-updater.md"
  ".claude/agents/task-verifier.md"
  ".claude/agents/integration-verifier.md"
  ".claude/agents/fix-agent.md"
  ".claude/agents/harvest-curator.md"

  # Framework config
  "CLAUDE.md"

  # Kiro powers
  ".kiro/powers/cog-onboarding/POWER.md"
  ".kiro/powers/cog-braindump/POWER.md"
  ".kiro/powers/cog-daily-brief/POWER.md"
  ".kiro/powers/cog-weekly-checkin/POWER.md"
  ".kiro/powers/cog-knowledge-consolidation/POWER.md"
  ".kiro/powers/cog-url-dump/POWER.md"
  ".kiro/powers/cog-update/POWER.md"

  # Antigravity (agy CLI + IDE)
  ".agents/rules/cog.md"
  ".agents/skills/auto-research/SKILL.md"
  ".agents/skills/braindump/SKILL.md"
  ".agents/skills/closed-loop/SKILL.md"
  ".agents/skills/comprehensive-analysis/SKILL.md"
  ".agents/skills/content-factory/SKILL.md"
  ".agents/skills/create-user-story/SKILL.md"
  ".agents/skills/daily-brief/SKILL.md"
  ".agents/skills/daily-journal/SKILL.md"
  ".agents/skills/data-forms/SKILL.md"
  ".agents/skills/editorial-illustrations/SKILL.md"
  ".agents/skills/export-open-issues/SKILL.md"
  ".agents/skills/generate-prd/SKILL.md"
  ".agents/skills/generate-release-notes/SKILL.md"
  ".agents/skills/harvest/SKILL.md"
  ".agents/skills/knowledge-consolidation/SKILL.md"
  ".agents/skills/loop-engineering/SKILL.md"
  ".agents/skills/meeting-transcript/SKILL.md"
  ".agents/skills/memory-hygiene/SKILL.md"
  ".agents/skills/claude-mem/SKILL.md"
  ".agents/skills/museum-art/SKILL.md"
  ".agents/skills/no-ai-slop/SKILL.md"
  ".agents/skills/slop-gate/SKILL.md"
  ".agents/skills/voice-baseline/SKILL.md"
  ".agents/skills/release-video/SKILL.md"
  ".agents/skills/feature-doc/SKILL.md"
  ".agents/skills/release-comms/SKILL.md"
  ".agents/skills/blog-publish/SKILL.md"
  ".agents/skills/social-media-kit/SKILL.md"
  ".agents/skills/youtube-video-kit/SKILL.md"
  ".agents/skills/terminal-replica/SKILL.md"
  ".agents/skills/vector-cover/SKILL.md"
  ".agents/skills/onboarding/SKILL.md"
  ".agents/skills/product-ui-taste/SKILL.md"
  ".agents/skills/publish-to-confluence/SKILL.md"
  ".agents/skills/retro/SKILL.md"
  ".agents/skills/review-cockpit/SKILL.md"
  ".agents/skills/scout/SKILL.md"
  ".agents/skills/taste-skill/SKILL.md"
  ".agents/skills/team-brief/SKILL.md"
  ".agents/skills/ultragoal/SKILL.md"
  ".agents/skills/update-cog/SKILL.md"
  ".agents/skills/update-knowledge-base/SKILL.md"
  ".agents/skills/url-dump/SKILL.md"
  ".agents/skills/weekly-checkin/SKILL.md"
  ".agents/agents/brief-people-updater.md"
  ".agents/agents/worker-data-collector.md"
  ".agents/agents/worker-executor.md"
  ".agents/agents/worker-file-ops.md"
  ".agents/agents/worker-publisher.md"
  ".agents/agents/worker-researcher.md"
  ".agents/agents/task-verifier.md"
  ".agents/agents/integration-verifier.md"
  ".agents/agents/fix-agent.md"
  ".agents/agents/harvest-curator.md"

  # Gemini CLI
  ".gemini/commands/onboarding.toml"
  ".gemini/commands/braindump.toml"
  ".gemini/commands/daily-brief.toml"
  ".gemini/commands/weekly-checkin.toml"
  ".gemini/commands/knowledge-consolidation.toml"
  ".gemini/commands/url-dump.toml"
  ".gemini/commands/update-cog.toml"
  ".gemini/skills/onboarding.md"
  ".gemini/skills/braindump.md"
  ".gemini/skills/daily-brief.md"
  ".gemini/skills/weekly-checkin.md"
  ".gemini/skills/knowledge-consolidation.md"
  ".gemini/skills/url-dump.md"
  ".gemini/skills/update-cog.md"

  # Brain conventions, maintenance runbooks, and quality policy
  "RESOLVER.md"
  "BRAIN-HEALTHCHECK.md"
  "BRAIN-MAINTENANCE.md"
  "docs/brain-conventions.md"
  "docs/skill-quality.md"
  "docs/context-bill.md"
  "docs/hooks.md"
  "docs/voice-capture.md"

  # Maintenance scripts and the opt-in safety hook pack (the updater never edits your settings)
  "scripts/brain-lint.py"
  "scripts/check-skill-refs.py"
  "scripts/skill-refs-allowlist.txt"
  "scripts/context-bill.py"
  "scripts/context-budget.txt"
  "scripts/install-hooks.sh"
  ".claude/hooks/safety-gate.py"
  ".claude/hooks/secrets-guard.py"

  # Voice capture importer added in 3.21.0
  ".claude/skills/braindump/scripts/import_wispr_notes.py"
  ".claude/skills/braindump/scripts/test_import_wispr_notes.py"

  # Skills added in 3.18.0
  ".claude/skills/best-of-n/SKILL.md"
  ".claude/skills/best-of-n/triggers-eval.md"
  ".claude/skills/best-of-n/scripts/test_tournament.py"
  ".claude/skills/best-of-n/scripts/tournament.py"
  ".claude/skills/context-audit/SKILL.md"
  ".claude/skills/context-audit/triggers-eval.md"
  ".claude/skills/digest/SKILL.md"
  ".claude/skills/digest/triggers-eval.md"
  ".claude/skills/digest/scripts/chunk_markdown.py"
  ".claude/skills/digest/scripts/test_chunk_markdown.py"
  ".claude/skills/dream/SKILL.md"
  ".claude/skills/dream/triggers-eval.md"
  ".claude/skills/lizard/SKILL.md"
  ".claude/skills/lizard/triggers-eval.md"
  ".claude/skills/lizard/resources/report-template.md"
  ".claude/skills/skillify/SKILL.md"
  ".claude/skills/skillify/references/eval-log-template.md"
  ".claude/skills/skillify/references/triggers-eval-template.md"
  ".claude/skills/skillify/triggers-eval.md"
  ".agents/skills/dream/SKILL.md"
  ".agents/skills/context-audit/SKILL.md"
  ".agents/skills/skillify/SKILL.md"
  ".agents/skills/digest/SKILL.md"
  ".agents/skills/best-of-n/SKILL.md"
  ".agents/skills/lizard/SKILL.md"

  # Plugin metadata
  ".claude-plugin/plugin.json"
  ".claude-plugin/catalog.json"
  ".claude-plugin/marketplace.json"
  ".claude-plugin/icon.png"
  ".cursor-plugin/plugin.json"
  ".cursorrules"
  "marketplace-entry.json"
  "plugin.json"
  "scripts/build-agent-plugin.sh"

  # Git infrastructure
  ".gitignore"

  # Local settings template (the real cog.local.yaml is never listed)
  "cog.local.yaml.example"
)

# Local settings file (ignored by Git, never in FRAMEWORK_FILES). Its vault_path
# key moves the numbered note folders outside the repository.
LOCAL_CONFIG="cog.local.yaml"

# Files the framework ships into the vault (People CRM). With the vault in the
# repository they update like framework files. With an external vault they are
# only copied there when missing, so user edits are never overwritten.
VAULT_SEED_FILES=(
  "05-knowledge/people/README.md"
  "06-templates/people-profile-template.md"
)

# ── Helpers ──────────────────────────────────────────────────────────
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
BOLD='\033[1m'
RESET='\033[0m'

info()  { echo -e "${CYAN}ℹ${RESET}  $*"; }
ok()    { echo -e "${GREEN}✓${RESET}  $*"; }
warn()  { echo -e "${YELLOW}⚠${RESET}  $*"; }
err()   { echo -e "${RED}✗${RESET}  $*" >&2; }

# Print one file from the upstream branch. Git Bash and MSYS2 on Windows rewrite
# arguments that look like POSIX path lists, so "cog-upstream/main:.gitignore"
# reached git as "cog-upstream\main;.gitignore" and every dot-path file looked
# absent upstream. Disable that rewrite for this call only.
upstream_show() {
  MSYS_NO_PATHCONV=1 MSYS2_ARG_CONV_EXCL='*' git show "${REMOTE_NAME}/${BRANCH}:$1"
}

assert_safe_framework_path() {
  local file="$1"
  local current="" component
  local -a components

  case "$file" in
    ""|/*|.|..|../*|*/../*|*/..)
      err "Refusing unsafe framework path: $file"
      return 1
      ;;
  esac

  IFS='/' read -r -a components <<< "$file"
  for component in "${components[@]}"; do
    if [[ -z "$component" || "$component" == "." || "$component" == ".." ]]; then
      err "Refusing unsafe framework path component in: $file"
      return 1
    fi
    current="${current:+$current/}$component"
    if [[ -L "$current" ]]; then
      err "Refusing framework path containing symlink: $current (for $file)"
      return 1
    fi
  done
}

preflight_framework_paths() {
  local file
  for file in "${FRAMEWORK_FILES[@]}"; do
    assert_safe_framework_path "$file" || return 1
  done
}

assert_parent_inside_repo() {
  local file="$1"
  local dir physical_dir trusted_root

  if [[ -z "${REPO_ROOT:-}" || "$REPO_ROOT" != /* ]]; then
    err "Repository root is not initialized for framework writes"
    return 1
  fi

  trusted_root=$(git -C "$REPO_ROOT" rev-parse --show-toplevel 2>/dev/null) || {
    err "Repository root is not a valid Git checkout: $REPO_ROOT"
    return 1
  }
  trusted_root=$(cd "$trusted_root" && pwd -P) || return 1
  if [[ "$trusted_root" != "$REPO_ROOT" ]]; then
    err "Repository root must be a physical checkout path: $REPO_ROOT"
    return 1
  fi

  dir=$(dirname "$file")
  physical_dir=$(cd "$dir" 2>/dev/null && pwd -P) || {
    err "Could not resolve framework parent directory: $dir"
    return 1
  }
  case "$physical_dir/" in
    "$trusted_root/"*) return 0 ;;
    *)
      err "Refusing framework path outside repository root: $file"
      return 1
      ;;
  esac
}

assert_existing_ancestor_inside_repo() {
  local dir="$1"
  local existing="$dir"
  while [[ ! -d "$existing" ]]; do
    if [[ -L "$existing" ]]; then
      err "Refusing framework path through symlink: $existing"
      return 1
    fi
    existing=$(dirname "$existing")
  done
  assert_parent_inside_repo "$existing/placeholder"
}

usage() {
  cat <<'EOF'
COG Upstream Update Script

Updates framework files (skills, docs, scripts) from the official COG repo
without touching your personal content (braindumps, profiles, notes).

Usage:
  ./cog-update.sh            Interactive update (prompts per file)
  ./cog-update.sh --check    Check for available updates (no changes)
  ./cog-update.sh --dry-run  Show what would change (no changes)
  ./cog-update.sh --force    Update all framework files without prompting
  ./cog-update.sh --validate Run packaging validator only
  ./cog-update.sh --help     Show this help message
  COG_UPSTREAM_URL=<url> ./cog-update.sh --force   Explicitly trust a different upstream URL

How it works:
  1. Adds/fetches the upstream remote (cog-upstream)
  2. Compares each framework file against the upstream version
  3. Offers to update changed files (interactive mode) or updates all (--force)
  4. Warns if your working tree is already dirty before replacing framework files
  5. Runs the packaging validator after updates when available
  6. Your content folders (00-inbox, 01-daily, etc.) are NEVER modified
  7. With vault_path set in cog.local.yaml, People CRM templates are copied
     into that vault only when missing there

Safe to run anytime — your notes, profiles, and braindumps are never touched.
EOF
}

# ── Ensure remote exists & fetch ─────────────────────────────────────
normalize_remote_url() {
  local url="$1"
  url="${url%/}"

  case "$url" in
    https://github.com/*)
      url="${url%.git}"
      printf '%s\n' "$url"
      ;;
    git@github.com:*)
      url="${url#git@github.com:}"
      url="${url%.git}"
      printf 'https://github.com/%s\n' "$url"
      ;;
    ssh://git@github.com/*)
      url="${url#ssh://git@github.com/}"
      url="${url%.git}"
      printf 'https://github.com/%s\n' "$url"
      ;;
    *)
      printf '%s\n' "$url"
      ;;
  esac
}

remote_urls_match() {
  local actual="$1" expected="$2"
  [[ "$(normalize_remote_url "$actual")" == "$(normalize_remote_url "$expected")" ]]
}

ensure_remote() {
  local actual_url

  if actual_url=$(git remote get-url "$REMOTE_NAME" 2>/dev/null); then
    if ! remote_urls_match "$actual_url" "$REMOTE_URL"; then
      err "Refusing to fetch: remote ${REMOTE_NAME} points to ${actual_url}"
      err "Expected trusted upstream: ${REMOTE_URL}"
      err "Set COG_UPSTREAM_URL explicitly only when a different upstream is intentional"
      return 1
    fi
  else
    info "Adding remote ${BOLD}${REMOTE_NAME}${RESET} → ${REMOTE_URL}"
    git remote add "$REMOTE_NAME" "$REMOTE_URL"
  fi

  info "Fetching latest from ${BOLD}${REMOTE_NAME}/${BRANCH}${RESET}..."
  git fetch "$REMOTE_NAME" "$BRANCH" --quiet
}

# ── Get local and upstream versions ──────────────────────────────────
local_version() {
  if [[ -f "$VERSION_FILE" ]]; then
    cat "$VERSION_FILE" | tr -d '[:space:]'
  else
    echo "unknown"
  fi
}

upstream_version() {
  upstream_show "${VERSION_FILE}" 2>/dev/null | tr -d '[:space:]' || echo "unknown"
}

upstream_file_mode() {
  local file="$1"
  git ls-tree "${REMOTE_NAME}/${BRANCH}" -- "$file" | awk 'NR == 1 {print $1}'
}

# ── Diff a single file ──────────────────────────────────────────────
file_has_changes() {
  local file="$1"
  # File exists upstream?
  if ! upstream_show "${file}" &>/dev/null; then
    return 1  # no upstream version
  fi
  # File differs from upstream?
  if [[ -f "$file" ]]; then
    if ! diff -q <(upstream_show "${file}" 2>/dev/null) "$file" &>/dev/null; then
      return 0
    fi

    case "$(upstream_file_mode "$file")" in
      100755) [[ ! -x "$file" ]] ;;
      100644) [[ -x "$file" ]] ;;
      *) return 1 ;;
    esac
  else
    return 0  # file missing locally → counts as changed
  fi
}

# ── Update a single file from upstream ───────────────────────────────
update_file() {
  local file="$1"
  local dir mode tmp

  assert_safe_framework_path "$file" || return 1
  dir=$(dirname "$file")
  assert_existing_ancestor_inside_repo "$dir" || return 1
  [[ "$dir" != "." ]] && mkdir -p "$dir"
  assert_parent_inside_repo "$file" || return 1

  tmp=$(mktemp "${dir}/.cog-update.XXXXXX") || return 1
  if ! upstream_show "${file}" > "$tmp" 2>/dev/null; then
    rm -f "$tmp"
    return 1
  fi

  mode=$(upstream_file_mode "$file")
  case "$mode" in
    # Set the full mode. mktemp creates the file as 0600, and a bare +x would leave it 0711.
    100755) chmod 755 "$tmp" || { rm -f "$tmp"; return 1; } ;;
    100644) chmod 644 "$tmp" || { rm -f "$tmp"; return 1; } ;;
    *)
      rm -f "$tmp"
      err "Unsupported upstream file mode for $file: ${mode:-unknown}"
      return 1
      ;;
  esac

  assert_safe_framework_path "$file" || { rm -f "$tmp"; return 1; }
  assert_parent_inside_repo "$file" || { rm -f "$tmp"; return 1; }
  mv -f "$tmp" "$file"
}

# ── Backup a file before overwriting ─────────────────────────────────
backup_file() {
  local file="$1"
  assert_safe_framework_path "$file" || return 1
  assert_parent_inside_repo "$file" || return 1
  if [[ -f "$file" && ! -L "$file" ]]; then
    local backup="${file}.backup-$(date +%Y%m%d-%H%M%S)"
    if [[ -e "$backup" || -L "$backup" ]]; then
      err "Refusing to overwrite existing backup path: $backup"
      return 1
    fi
    cp "$file" "$backup"
    echo "$backup"
  fi
}

# Print vault_path from cog.local.yaml, or "." when unset (vault = repository).
vault_root() {
  local line value
  if [[ ! -f "$LOCAL_CONFIG" ]]; then
    echo "."
    return
  fi
  line=$(grep -E '^[[:space:]]*vault_path[[:space:]]*:' "$LOCAL_CONFIG" | head -n 1 | tr -d '\r') || true
  value="${line#*:}"
  value="${value#"${value%%[![:space:]]*}"}"
  case "$value" in
    \"*) value="${value#\"}"; value="${value%%\"*}" ;;
    \'*) value="${value#\'}"; value="${value%%\'*}" ;;
    *)   value="${value%%[[:space:]]#*}"; value="${value%"${value##*[![:space:]]}"}" ;;
  esac
  # Expand a leading ~ the way a shell would; the YAML value is never shell-expanded.
  case "$value" in
    "~")   value="$HOME" ;;
    "~/"*) value="${HOME}/${value#\~/}" ;;
  esac
  # A vault_path that names the repository itself means "vault in the repository".
  if [[ -n "$value" && "$value" != "." && -d "$value" ]]; then
    if [[ "$(cd "$value" && pwd -P)" == "$(pwd -P)" ]]; then
      value="."
    fi
  fi
  printf '%s\n' "${value:-.}"
}

# True when any component of a relative path is a symlink.
path_crosses_symlink() {
  local file="$1" current="" component
  local -a components
  IFS='/' read -r -a components <<< "$file"
  for component in "${components[@]}"; do
    current="${current:+$current/}$component"
    [[ -L "$current" ]] && return 0
  done
  return 1
}

# Copy one vault seed file from upstream into the external vault.
seed_vault_file() {
  local vault="$1" file="$2"
  mkdir -p "$(dirname "${vault}/${file}")"
  upstream_show "${file}" > "${vault}/${file}" 2>/dev/null
}

worktree_is_dirty() {
  [[ -n "$(git status --porcelain)" ]]
}

warn_if_dirty() {
  if worktree_is_dirty; then
    warn "Your working tree has uncommitted changes. Framework updates are still safe, but review carefully before committing."
  fi
}

# Regenerate the Agent Plugins standard mirror (root skills/) after framework
# updates so it never drifts from the updated .claude/skills/.
rebuild_agent_plugin() {
  if [[ -x "scripts/build-agent-plugin.sh" ]]; then
    if ! ./scripts/build-agent-plugin.sh; then
      warn "Agent plugin mirror rebuild failed; run ./scripts/build-agent-plugin.sh manually"
      return 1
    fi
  fi
  return 0
}

run_validator() {
  if [[ -x "$VALIDATOR_SCRIPT" ]]; then
    echo ""
    info "Running ${BOLD}${VALIDATOR_SCRIPT}${RESET}..."
    if "$VALIDATOR_SCRIPT"; then
      ok "Packaging validation passed"
      return 0
    else
      warn "Packaging validation reported issues. Review before committing."
      return 1
    fi
  else
    warn "Validator not found at ${VALIDATOR_SCRIPT}; skipping packaging validation"
    return 0
  fi
}

# After a user update the validator only warns. A vault can hold private skills
# that the strict parity checks reject, and that must not fail an update that
# already applied. --validate and CI call run_validator directly and stay strict.
run_validator_after_update() {
  if ! run_validator; then
    warn "Update applied. The validator reported issues; a private skill you added often causes them."
    warn "Run ${BOLD}./cog-update.sh --validate${RESET} for the full list."
  fi
  return 0
}

# Finish an update whose first pass replaced this script and restarted it.
finish_after_restart() {
  if ! rebuild_agent_plugin; then
    err "Update applied, but Agent Plugins mirror rebuild failed. Review the working tree before committing."
    return 1
  fi
  run_validator_after_update
}

# ── Main logic ───────────────────────────────────────────────────────
main() {
  local mode="interactive"
  local -a original_args=("$@")
  local self_updated=0

  while [[ $# -gt 0 ]]; do
    case "$1" in
      --check)    mode="check";    shift ;;
      --dry-run)  mode="dry-run";  shift ;;
      --force)    mode="force";    shift ;;
      --validate) mode="validate"; shift ;;
      --help|-h)  usage; exit 0 ;;
      *) err "Unknown option: $1"; usage; exit 1 ;;
    esac
  done

  # Anchor all relative framework paths to the checkout that owns this script.
  if ! REPO_ROOT=$(git -C "$SCRIPT_DIR" rev-parse --show-toplevel 2>/dev/null); then
    err "cog-update.sh is not inside a Git checkout. Run the copy shipped with your COG repository."
    exit 1
  fi
  REPO_ROOT=$(cd "$REPO_ROOT" && pwd -P)
  cd "$REPO_ROOT"

  if ! preflight_framework_paths; then
    err "Framework path safety preflight failed; no update was attempted."
    exit 1
  fi

  if [[ "$mode" == "validate" ]]; then
    run_validator
    exit $?
  fi

  echo ""
  echo -e "${BOLD}COG Upstream Update${RESET}"
  echo -e "─────────────────────"
  echo ""

  ensure_remote

  local lv uv
  lv=$(local_version)
  uv=$(upstream_version)

  info "Local version:    ${BOLD}${lv}${RESET}"
  info "Upstream version: ${BOLD}${uv}${RESET}"
  echo ""

  if [[ "$mode" == "interactive" || "$mode" == "force" ]]; then
    warn_if_dirty
    [[ -n "$(git status --porcelain)" ]] && echo ""
  fi

  if [[ "$uv" == "unknown" ]]; then
    err "Could not read upstream version. Check your internet connection."
    exit 1
  fi

  # With the vault in the repository, seed files update like framework files.
  # With an external vault, they are only copied there when missing.
  local vault files=("${FRAMEWORK_FILES[@]}") seeds=()
  vault=$(vault_root)
  if [[ "$vault" == "." ]]; then
    # A seed path that crosses a symlink (a linked 05-knowledge or 06-templates)
    # is skipped with a warning. The framework path guard never sees seed files,
    # so a linked vault folder cannot abort the run.
    local seed
    for seed in "${VAULT_SEED_FILES[@]}"; do
      if path_crosses_symlink "$seed"; then
        warn "Skipping ${seed}: its path crosses a symlink. Set vault_path in ${LOCAL_CONFIG} to update vault templates."
      else
        files+=("$seed")
      fi
    done
  else
    # printf keeps backslashes in a Windows path from being read as escapes.
    printf '%b  Vault: %b%s%b (from %s)\n' "${CYAN}ℹ${RESET}" "${BOLD}" "$vault" "${RESET}" "$LOCAL_CONFIG"
    if [[ ! -d "$vault" ]]; then
      warn "Vault folder not found; People CRM templates will not be copied into it"
    else
      for file in "${VAULT_SEED_FILES[@]}"; do
        if [[ ! -f "${vault}/${file}" ]] && upstream_show "${file}" &>/dev/null; then
          seeds+=("$file")
        fi
      done
    fi
    echo ""
  fi

  # Collect changed files
  local changed=()
  local new_files=()
  for file in "${files[@]}"; do
    if file_has_changes "$file"; then
      if [[ -f "$file" ]]; then
        changed+=("$file")
      else
        new_files+=("$file")
      fi
    fi
  done

  local total=$(( ${#changed[@]} + ${#new_files[@]} ))

  if [[ $total -eq 0 && ${#seeds[@]} -eq 0 ]]; then
    if [[ "${COG_UPDATE_REEXEC:-0}" == "1" && "$mode" != "check" && "$mode" != "dry-run" ]]; then
      # The pre-restart pass already applied files; finish what it skipped.
      finish_after_restart || return 1
    fi
    ok "Everything is up to date! (v${lv})"
    exit 0
  fi

  info "${BOLD}${#changed[@]}${RESET} file(s) changed, ${BOLD}${#new_files[@]}${RESET} new file(s) available"
  [[ ${#seeds[@]} -gt 0 ]] && info "${BOLD}${#seeds[@]}${RESET} People CRM template(s) missing from the vault"
  echo ""

  # Seed files are only ever created, never overwritten, so every
  # writing mode copies them without a prompt.
  if [[ ${#seeds[@]} -gt 0 && "$mode" != "check" && "$mode" != "dry-run" ]]; then
    for f in "${seeds[@]}"; do
      seed_vault_file "$vault" "$f"
      printf '%b  Copied into vault: %s/%s\n' "${GREEN}✓${RESET}" "$vault" "$f"
    done
    echo ""
    if [[ $total -eq 0 ]]; then
      ok "Framework files are up to date! (v${lv})"
      exit 0
    fi
  fi

  # ── Check mode ───────────────────────────────────────────────────
  if [[ "$mode" == "check" ]]; then
    if [[ ${#changed[@]} -gt 0 ]]; then
      echo -e "${BOLD}Changed:${RESET}"
      for f in "${changed[@]}"; do echo "  ~ $f"; done
    fi
    if [[ ${#new_files[@]} -gt 0 ]]; then
      echo -e "${BOLD}New:${RESET}"
      for f in "${new_files[@]}"; do echo "  + $f"; done
    fi
    if [[ ${#seeds[@]} -gt 0 ]]; then
      echo -e "${BOLD}Missing from vault:${RESET}"
      for f in "${seeds[@]}"; do echo "  + ${vault}/${f}"; done
    fi
    echo ""
    info "Run ${BOLD}./cog-update.sh${RESET} to update, or ${BOLD}./cog-update.sh --dry-run${RESET} to preview."
    exit 0
  fi

  # ── Dry-run mode ─────────────────────────────────────────────────
  if [[ "$mode" == "dry-run" ]]; then
    echo -e "${BOLD}Dry run — no changes will be made:${RESET}"
    echo ""
    if [[ ${#changed[@]} -gt 0 ]]; then
      echo "Would update:"
      for f in "${changed[@]}"; do echo "  ~ $f"; done
    fi
    if [[ ${#new_files[@]} -gt 0 ]]; then
      echo "Would create:"
      for f in "${new_files[@]}"; do echo "  + $f"; done
    fi
    if [[ ${#seeds[@]} -gt 0 ]]; then
      echo "Would copy into vault:"
      for f in "${seeds[@]}"; do echo "  + ${vault}/${f}"; done
    fi
    echo ""
    info "Run ${BOLD}./cog-update.sh --force${RESET} to apply all, or ${BOLD}./cog-update.sh${RESET} for interactive mode."
    exit 0
  fi

  # ── Force mode ───────────────────────────────────────────────────
  if [[ "$mode" == "force" ]]; then
    local updated=0
    for f in ${changed:+"${changed[@]}"} ${new_files:+"${new_files[@]}"}; do
      if [[ -f "$f" ]]; then
        backup_file "$f" >/dev/null
      fi
      update_file "$f"
      ok "Updated: $f"
      updated=$((updated + 1))
      [[ "$f" == "cog-update.sh" ]] && self_updated=1
    done

    if [[ $self_updated -eq 1 ]]; then
      if [[ "${COG_UPDATE_REEXEC:-0}" == "1" ]]; then
        err "Updater changed again after its one allowed restart; refusing a restart loop."
        return 1
      fi
      info "Updater changed; restarting once to load the new framework file list..."
      export COG_UPDATE_REEXEC=1
      exec bash "$REPO_ROOT/cog-update.sh" "${original_args[@]}"
    fi

    echo ""
    ok "Updated ${updated} file(s) to v${uv}"
    info "Backups saved as *.backup-YYYYMMDD-HHMMSS alongside originals"
    if ! rebuild_agent_plugin; then
      err "Update applied, but Agent Plugins mirror rebuild failed. Review the working tree before committing."
      return 1
    fi
    run_validator_after_update
    exit 0
  fi

  # ── Interactive mode ─────────────────────────────────────────────
  local updated=0 skipped=0

  # New files first
  if [[ ${#new_files[@]} -gt 0 ]]; then
    echo -e "${BOLD}New files available:${RESET}"
    for f in "${new_files[@]}"; do
      echo -ne "  ${GREEN}+${RESET} ${f} — add? [Y/n] "
      read -r answer
      if [[ -z "$answer" || "$answer" =~ ^[Yy] ]]; then
        update_file "$f"
        ok "Added: $f"
        updated=$((updated + 1))
        [[ "$f" == "cog-update.sh" ]] && self_updated=1
      else
        warn "Skipped: $f"
        skipped=$((skipped + 1))
      fi
    done
    echo ""
  fi

  # Changed files
  if [[ ${#changed[@]} -gt 0 ]]; then
    echo -e "${BOLD}Changed files:${RESET}"
    for f in "${changed[@]}"; do
      echo -ne "  ${YELLOW}~${RESET} ${f} — update? [Y/n/d(iff)/b(ackup+update)] "
      read -r answer
      case "$answer" in
        d|D|diff)
          diff --color=auto <(cat "$f") <(upstream_show "${f}") || true
          echo -ne "  Update this file? [Y/n/b] "
          read -r answer2
          if [[ -z "$answer2" || "$answer2" =~ ^[Yy] ]]; then
            update_file "$f"
            ok "Updated: $f"
            updated=$((updated + 1))
            [[ "$f" == "cog-update.sh" ]] && self_updated=1
          elif [[ "$answer2" =~ ^[Bb] ]]; then
            local bk
            bk=$(backup_file "$f")
            update_file "$f"
            ok "Updated: $f (backup: $bk)"
            updated=$((updated + 1))
            [[ "$f" == "cog-update.sh" ]] && self_updated=1
          else
            warn "Skipped: $f"
            skipped=$((skipped + 1))
          fi
          ;;
        b|B)
          local bk
          bk=$(backup_file "$f")
          update_file "$f"
          ok "Updated: $f (backup: $bk)"
          updated=$((updated + 1))
          [[ "$f" == "cog-update.sh" ]] && self_updated=1
          ;;
        n|N)
          warn "Skipped: $f"
          skipped=$((skipped + 1))
          ;;
        *)
          update_file "$f"
          ok "Updated: $f"
          updated=$((updated + 1))
          [[ "$f" == "cog-update.sh" ]] && self_updated=1
          ;;
      esac
    done
  fi

  if [[ $self_updated -eq 1 ]]; then
    if [[ $skipped -gt 0 ]]; then
      err "Updater changed while some framework files were skipped. Run cog-update.sh again to load the new framework file list without replaying skipped choices."
      return 1
    fi
    if [[ "${COG_UPDATE_REEXEC:-0}" == "1" ]]; then
      err "Updater changed again after its one allowed restart; refusing a restart loop."
      return 1
    fi
    info "Updater changed; restarting once to load the new framework file list..."
    export COG_UPDATE_REEXEC=1
    exec bash "$REPO_ROOT/cog-update.sh" ${original_args:+"${original_args[@]}"}
  fi

  echo ""
  echo -e "${BOLD}Summary:${RESET}"
  ok "${updated} file(s) updated"
  [[ $skipped -gt 0 ]] && warn "${skipped} file(s) skipped"
  echo ""

  if [[ $updated -gt 0 ]]; then
    if ! rebuild_agent_plugin; then
      err "Update applied, but Agent Plugins mirror rebuild failed. Review the working tree before committing."
      return 1
    fi
    run_validator_after_update
    info "Review changes with ${BOLD}git diff${RESET}, then commit when ready:"
    echo "  git add -A && git commit -m \"Update COG framework to v${uv}\""
  fi
}

main "$@"
