#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
RESET='\033[0m'

info()  { echo -e "${CYAN}ℹ${RESET}  $*"; }
ok()    { echo -e "${GREEN}✓${RESET}  $*"; }
warn()  { echo -e "${YELLOW}⚠${RESET}  $*"; }
err()   { echo -e "${RED}✗${RESET}  $*" >&2; }

failures=0
warnings=0

record_failure() {
  err "$*"
  failures=$((failures + 1))
}

record_warning() {
  warn "$*"
  warnings=$((warnings + 1))
}

# A check that crashes prints its error to stderr and leaves the report empty.
# That is a failure too, never a pass.
record_report() {
  local report="$1" label="$2" line recorded=0
  while IFS= read -r line; do
    if [[ -n "$line" ]]; then
      record_failure "$line"
      recorded=1
    fi
  done <<< "$report"
  if [[ $recorded -eq 0 ]]; then
    record_failure "$label stopped before it could report; see the error above"
  fi
}

if ! command -v python3 >/dev/null 2>&1; then
  record_failure "python3 is required for validation"
  exit 1
fi

info "Validating packaged agent surfaces from $ROOT_DIR"

validate_json() {
  local file="$1"
  if [[ ! -f "$file" ]]; then
    record_failure "$file is missing"
  elif python3 -m json.tool "$file" >/dev/null 2>&1; then
    ok "$file is valid JSON"
  else
    record_failure "$file is not valid JSON"
  fi
}

validate_json ".claude-plugin/plugin.json"
validate_json ".claude-plugin/catalog.json"
validate_json ".claude-plugin/marketplace.json"
validate_json ".cursor-plugin/plugin.json"
validate_json "marketplace-entry.json"
validate_json "plugin.json"

# Agent Plugins standard surface (agent-plugins.org, spec 1.0.0):
# root plugin.json manifest + root skills/ mirror of .claude/skills/.
if [[ -f plugin.json ]] && python3 - <<'PY' >/dev/null 2>&1
import json
with open('plugin.json') as f:
    data = json.load(f)
assert data['$schema'] == 'https://agent-plugins.org/schemas/1.0.0/plugin.schema.json'
assert data['name'] == 'cog-second-brain'
PY
then
  ok "plugin.json declares the Agent Plugins 1.0.0 schema"
else
  record_failure "plugin.json is missing or does not declare the expected Agent Plugins schema/name"
fi

if [[ -d .claude/skills && -d skills ]] && diff -r -x __pycache__ -x '*.pyc' .claude/skills skills >/dev/null 2>&1; then
  ok "skills/ mirror matches .claude/skills (Agent Plugins surface in sync)"
else
  record_failure "skills/ mirror is missing or drifted from .claude/skills; run ./scripts/build-agent-plugin.sh"
fi

surface_report=""
if surface_report="$(python3 - <<'PY'
from collections import Counter
from pathlib import Path
import json
import re
import sys

errors = []


def add(message):
    errors.append(message)


def skill_names(root):
    base = Path(root)
    if not base.is_dir():
        add(f"{root} is missing")
        return set()
    return {
        entry.name
        for entry in base.iterdir()
        if entry.is_dir() and (entry / "SKILL.md").is_file()
    }


def agent_names(root):
    base = Path(root)
    if not base.is_dir():
        add(f"{root} is missing")
        return set()
    return {path.stem for path in base.glob("*.md") if path.is_file()}


def format_names(names):
    return ", ".join(sorted(names))


claude_skills = skill_names(".claude/skills")
antigravity_skills = skill_names(".agents/skills")
missing_skills = claude_skills - antigravity_skills
extra_skills = antigravity_skills - claude_skills
if missing_skills:
    add(f"Antigravity is missing skill stubs: {format_names(missing_skills)}")
if extra_skills:
    add(f"Antigravity has orphan skill stubs: {format_names(extra_skills)}")

for name in sorted(claude_skills & antigravity_skills):
    stub_path = Path(".agents/skills") / name / "SKILL.md"
    text = stub_path.read_text(encoding="utf-8")
    if not re.search(rf"^name:\s*{re.escape(name)}\s*$", text, re.MULTILINE):
        add(f"{stub_path} does not declare frontmatter name: {name}")
    source = f".claude/skills/{name}/SKILL.md"
    if source not in text:
        add(f"{stub_path} does not point to {source}")
    if ".agents/rules/cog.md" not in text:
        add(f"{stub_path} does not apply .agents/rules/cog.md")
    if "invoke_subagent" not in text:
        add(f"{stub_path} is missing the invoke_subagent substitution")

claude_agents = agent_names(".claude/agents")
antigravity_agents = agent_names(".agents/agents")
missing_agents = claude_agents - antigravity_agents
extra_agents = antigravity_agents - claude_agents
if missing_agents:
    add(f"Antigravity is missing agent stubs: {format_names(missing_agents)}")
if extra_agents:
    add(f"Antigravity has orphan agent stubs: {format_names(extra_agents)}")

for name in sorted(claude_agents & antigravity_agents):
    stub_path = Path(".agents/agents") / f"{name}.md"
    text = stub_path.read_text(encoding="utf-8")
    if not re.search(rf"^name:\s*{re.escape(name)}\s*$", text, re.MULTILINE):
        add(f"{stub_path} does not declare frontmatter name: {name}")
    source = f".claude/agents/{name}.md"
    if source not in text:
        add(f"{stub_path} does not point to {source}")
    if not re.search(r"^subagent:\s*true\s*$", text, re.MULTILINE):
        add(f"{stub_path} does not declare subagent: true")

rules_path = Path(".agents/rules/cog.md")
if not rules_path.is_file():
    add(".agents/rules/cog.md is missing")
else:
    rules = rules_path.read_text(encoding="utf-8")
    if "CLAUDE.md" not in rules:
        add(".agents/rules/cog.md does not point to CLAUDE.md")
    if "invoke_subagent" not in rules:
        add(".agents/rules/cog.md is missing the invoke_subagent substitution")

agents_doc_path = Path("AGENTS.md")
if not agents_doc_path.is_file():
    add("AGENTS.md is missing")
else:
    agents_doc = agents_doc_path.read_text(encoding="utf-8")
    for name in sorted(claude_skills):
        if f"### /{name}" not in agents_doc:
            add(f"AGENTS.md is missing /{name}")

manifest_path = Path(".claude-plugin/catalog.json")
if manifest_path.is_file():
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        entries = manifest.get("skills", [])
        names = [entry.get("name") for entry in entries]
        paths = [entry.get("path") for entry in entries]
        duplicate_names = {name for name, count in Counter(names).items() if name and count > 1}
        duplicate_paths = {path for path, count in Counter(paths).items() if path and count > 1}
        if duplicate_names:
            add(f"Plugin manifest has duplicate skill names: {format_names(duplicate_names)}")
        if duplicate_paths:
            add(f"Plugin manifest has duplicate skill paths: {format_names(duplicate_paths)}")

        manifest_names = {name for name in names if name}
        missing_manifest = claude_skills - manifest_names
        extra_manifest = manifest_names - claude_skills
        if missing_manifest:
            add(f"Plugin manifest is missing Claude skills: {format_names(missing_manifest)}")
        if extra_manifest:
            add(f"Plugin manifest declares unknown skills: {format_names(extra_manifest)}")

        for entry in entries:
            name = entry.get("name")
            path = entry.get("path")
            if not name:
                add("Plugin manifest contains a skill entry without a name")
                continue
            expected_path = f".claude/skills/{name}/SKILL.md"
            if path != expected_path:
                add(f"Plugin manifest path for {name} is {path!r}; expected {expected_path!r}")
            elif not Path(path).is_file():
                add(f"Plugin manifest path missing for {name}: {path}")
    except (OSError, json.JSONDecodeError) as exc:
        add(f"Could not inspect .claude-plugin/catalog.json: {exc}")

cursor_manifest_path = Path(".cursor-plugin/plugin.json")
if cursor_manifest_path.is_file():
    try:
        cursor_manifest = json.loads(cursor_manifest_path.read_text(encoding="utf-8"))
        # The Cursor schema takes one path or a list of paths, and rejects objects.
        def cursor_paths(field):
            value = cursor_manifest.get(field)
            values = [value] if isinstance(value, str) else value
            if not isinstance(values, list) or not values or not all(isinstance(v, str) for v in values):
                add(f"Cursor plugin {field} must be a path or a list of paths")
                return []
            if len(set(values)) != len(values):
                add(f"Cursor plugin has duplicate {field} paths")
            found = []
            for item in values:
                path = Path(item)
                if path.is_absolute() or ".." in path.parts or not path.exists():
                    add(f"Cursor plugin {field} path is missing or leaves the repository: {item}")
                else:
                    found.append(path)
            return found

        cursor_skill_names = set()
        for path in cursor_paths("skills"):
            if path.is_dir() and not (path / "SKILL.md").is_file():
                cursor_skill_names |= skill_names(path)
            else:
                cursor_skill_names.add(path.parent.name if path.is_file() else path.name)
        missing_cursor_skills = claude_skills - cursor_skill_names
        extra_cursor_skills = cursor_skill_names - claude_skills
        if missing_cursor_skills:
            add(f"Cursor plugin is missing Claude skills: {format_names(missing_cursor_skills)}")
        if extra_cursor_skills:
            add(f"Cursor plugin declares unknown skills: {format_names(extra_cursor_skills)}")

        cursor_agents = set()
        for path in cursor_paths("agents"):
            cursor_agents |= agent_names(path) if path.is_dir() else {path.stem}
        missing_cursor_agents = claude_agents - cursor_agents
        extra_cursor_agents = cursor_agents - claude_agents
        if missing_cursor_agents:
            add(f"Cursor plugin is missing agents: {format_names(missing_cursor_agents)}")
        if extra_cursor_agents:
            add(f"Cursor plugin has unknown agents: {format_names(extra_cursor_agents)}")

        author = cursor_manifest.get("author")
        if not isinstance(author, dict) or not author.get("name") or set(author) - {"name", "email"}:
            add("Cursor plugin author must hold a name, and only email besides it")
        for field in ("homepage", "repository", "logo"):
            if not isinstance(cursor_manifest.get(field), str):
                add(f"Cursor plugin {field} must be a string")
        logo = cursor_manifest.get("logo")
        if isinstance(logo, str) and not Path(logo).is_file():
            add(f"Cursor plugin logo is missing: {logo}")
    except (OSError, json.JSONDecodeError) as exc:
        add(f"Could not inspect .cursor-plugin/plugin.json: {exc}")

update_script = Path("cog-update.sh")
if not update_script.is_file():
    add("cog-update.sh is missing")
else:
    text = update_script.read_text(encoding="utf-8")
    match = re.search(r"FRAMEWORK_FILES=\((.*?)^\)", text, re.MULTILINE | re.DOTALL)
    if not match:
        add("Could not parse FRAMEWORK_FILES in cog-update.sh")
    else:
        framework_paths = re.findall(r'^\s*"([^"]+)"\s*$', match.group(1), re.MULTILINE)
        duplicate_framework_paths = {
            path for path, count in Counter(framework_paths).items() if count > 1
        }
        if duplicate_framework_paths:
            add(
                "cog-update.sh FRAMEWORK_FILES has duplicates: "
                + format_names(duplicate_framework_paths)
            )
        declared = set(framework_paths)
        required = {
            *(f".claude/skills/{name}/SKILL.md" for name in claude_skills),
            *(f".agents/skills/{name}/SKILL.md" for name in antigravity_skills),
            *(f".claude/agents/{name}.md" for name in claude_agents),
            *(f".agents/agents/{name}.md" for name in antigravity_agents),
            ".agents/rules/cog.md",
        }
        missing_framework = required - declared
        if missing_framework:
            add(
                "cog-update.sh FRAMEWORK_FILES is missing surface files: "
                + format_names(missing_framework)
            )

        # Every file in a shipped tree must be listed, or installed users never get it.
        shipped_roots = (
            ".claude/skills", ".claude/agents", ".claude/roles", ".claude/lib",
            ".claude/hooks", ".agents", "scripts",
        )
        unlisted = set()
        for root in shipped_roots:
            base = Path(root)
            if not base.is_dir():
                continue
            for path in base.rglob("*"):
                rel = path.as_posix()
                if (
                    not path.is_file()
                    or "__pycache__" in path.parts
                    or path.suffix == ".pyc"
                    or path.name == ".DS_Store"
                    or ".backup-" in path.name
                    # The Codex marketplace file serves the repository, not a vault install.
                    or rel == ".agents/plugins/marketplace.json"
                ):
                    continue
                if rel not in declared:
                    unlisted.add(rel)
        if unlisted:
            add(
                "cog-update.sh FRAMEWORK_FILES does not list shipped files: "
                + format_names(unlisted)
            )

        absent = {path for path in declared if not Path(path).is_file()}
        if absent:
            add(
                "cog-update.sh FRAMEWORK_FILES lists files that do not exist: "
                + format_names(absent)
            )

# Frontmatter contract from CONTRIBUTING.md: every skill declares roles and integrations.
for name in sorted(claude_skills):
    skill_text = Path(f".claude/skills/{name}/SKILL.md").read_text(encoding="utf-8")
    front = re.match(r"^---\n(.*?)\n---\n", skill_text, re.DOTALL)
    front_text = front.group(1) if front else ""
    for key in ("name", "description", "roles", "integrations"):
        if not re.search(rf"^{key}:", front_text, re.MULTILINE):
            add(f".claude/skills/{name}/SKILL.md frontmatter is missing {key}")

# Count drift: a skill or command count of 15 or more must equal the skills on disk.
count_docs = (
    "README.md", "SETUP.md", "CLAUDE.md", ".cursorrules", "docs/AGENT-SUPPORT.md",
    ".github/MARKETPLACE.md", "plugin.json", ".claude-plugin/plugin.json",
    ".claude-plugin/catalog.json", ".claude-plugin/marketplace.json",
    ".cursor-plugin/plugin.json", "marketplace-entry.json",
)
count_pattern = re.compile(
    r"\b(\d+)[ -](?:(?:native|documented|Claude Code|Antigravity|Claude|packaged|AI agent|AI|full)[ ])*"
    r"(?:skills?|commands?)\b"
    r"|\"(?:skills|claudeCode|antigravity|agentsMd)\":\s*(\d+)",
    re.IGNORECASE,
)
for doc in count_docs:
    doc_path = Path(doc)
    if not doc_path.is_file():
        continue
    for match in count_pattern.finditer(doc_path.read_text(encoding="utf-8")):
        found = int(match.group(1) or match.group(2))
        if found >= 15 and found != len(claude_skills):
            add(
                f"{doc} says {found} skills or commands ({match.group(0)!r}); "
                f"the repository has {len(claude_skills)} skills"
            )

if errors:
    print("\n".join(errors))
    sys.exit(1)

print(
    "Claude/Antigravity/Cursor parity is aligned "
    f"({len(claude_skills)} skills, {len(claude_agents)} agents); "
    "manifest paths and update coverage are consistent"
)
PY
)"; then
  ok "$surface_report"
else
  record_report "$surface_report" "The surface parity check"
fi

for doc in README.md SETUP.md CONTRIBUTING.md .github/MARKETPLACE.md; do
  if [[ ! -f "$doc" ]]; then
    record_failure "$doc is missing"
  fi
done

if [[ -f README.md && -f SETUP.md && -f CONTRIBUTING.md && -f .github/MARKETPLACE.md ]]; then
  if grep -nH "agents\.md" README.md SETUP.md CONTRIBUTING.md .github/MARKETPLACE.md >/dev/null 2>&1; then
    record_failure "Found lowercase 'agents.md' references in packaging docs; use AGENTS.md consistently"
  else
    ok "Packaging docs consistently use AGENTS.md casing"
  fi
fi

version_report=""
if version_report="$(python3 - <<'PY'
from pathlib import Path
import json
import re
import sys

try:
    marketplace_docs = Path(".github/MARKETPLACE.md").read_text(encoding="utf-8")
    marketplace_match = re.search(
        r"Current packaged version:\s+\*\*([^*]+)\*\*",
        marketplace_docs,
    )
    if not marketplace_match:
        print("Could not read marketplace documentation version")
        sys.exit(1)

    values = {
        ".claude-plugin/plugin.json": json.loads(Path(".claude-plugin/plugin.json").read_text())["version"],
        ".cursor-plugin/plugin.json": json.loads(Path(".cursor-plugin/plugin.json").read_text())["version"],
        ".claude-plugin/marketplace.json": json.loads(Path(".claude-plugin/marketplace.json").read_text())["plugins"][0]["version"],
        "plugin.json": json.loads(Path("plugin.json").read_text())["version"],
        "marketplace-entry.json": json.loads(Path("marketplace-entry.json").read_text())["version"],
        ".github/MARKETPLACE.md": marketplace_match.group(1).strip(),
        "COG-VERSION": Path("COG-VERSION").read_text().strip(),
    }
except (OSError, KeyError, json.JSONDecodeError) as exc:
    print(f"Could not read package versions: {exc}")
    sys.exit(1)

cog_version = values["COG-VERSION"]
marketplace_docs_version = values[".github/MARKETPLACE.md"]
if marketplace_docs_version != cog_version:
    print(
        "Marketplace docs version mismatch: "
        f".github/MARKETPLACE.md={marketplace_docs_version} "
        f"COG-VERSION={cog_version}"
    )
    sys.exit(1)

versions = set(values.values())
if len(versions) != 1:
    detail = " ".join(f"{path}={version}" for path, version in values.items())
    print(f"Version mismatch: {detail}")
    sys.exit(1)

print(next(iter(versions)))
PY
)"; then
  ok "Version is aligned across .claude-plugin/plugin.json, .claude-plugin/marketplace.json, .cursor-plugin/plugin.json, plugin.json, marketplace-entry.json, .github/MARKETPLACE.md, and COG-VERSION ($version_report)"
else
  record_report "$version_report" "The version check"
fi

if [[ -d .kiro/powers ]]; then
  kiro_count=$(find .kiro/powers -name POWER.md | wc -l | tr -d ' ')
else
  kiro_count=0
  record_warning ".kiro/powers is missing"
fi

if [[ -d .gemini/commands ]]; then
  gemini_commands_count=$(find .gemini/commands -type f -name '*.toml' | wc -l | tr -d ' ')
else
  gemini_commands_count=0
  record_warning ".gemini/commands is missing"
fi

if [[ -d .gemini/skills ]]; then
  gemini_skills_count=$(find .gemini/skills -type f -name '*.md' | wc -l | tr -d ' ')
else
  gemini_skills_count=0
  record_warning ".gemini/skills is missing"
fi

if [[ "$kiro_count" == "7" ]]; then
  ok "Kiro core surface count is $kiro_count"
else
  record_warning "Expected 7 Kiro powers, found $kiro_count"
fi

if [[ "$gemini_commands_count" == "7" && "$gemini_skills_count" == "7" ]]; then
  ok "Gemini core surface counts are aligned (commands=$gemini_commands_count, skills=$gemini_skills_count)"
else
  record_warning "Expected 7 Gemini commands and 7 Gemini skills, found commands=$gemini_commands_count skills=$gemini_skills_count"
fi

if [[ -f docs/AGENT-SUPPORT.md ]]; then
  ok "docs/AGENT-SUPPORT.md exists"
else
  record_failure "docs/AGENT-SUPPORT.md is missing"
fi

# Maintainer checks. They run only when COG_MAINTAINER=1, which CI sets. A user's
# clone has tests/ too, and a user's own skills and notes change these numbers.
if [[ "${COG_MAINTAINER:-}" == "1" ]]; then
  info "Running maintainer checks"

  if [[ -f scripts/check-skill-refs.py ]]; then
    if refs_report="$(python3 scripts/check-skill-refs.py --strict 2>&1)"; then
      ok "No dangling skill or agent references"
    else
      record_report "$refs_report" "The reference check"
    fi
  fi

  # The fast tests for the maintenance scripts and the skill scripts. The slower
  # hook test (tests/test-hooks.sh) runs in CI only. Set COG_MAINTAINER_SKIP_TESTS=1 to skip.
  if [[ "${COG_MAINTAINER_SKIP_TESTS:-}" != "1" ]]; then
    for maint_test in \
      tests/test-brain-lint.py \
      tests/test-check-skill-refs.py \
      tests/test-context-bill.py \
      .claude/skills/best-of-n/scripts/test_tournament.py \
      .claude/skills/digest/scripts/test_chunk_markdown.py \
      .claude/skills/braindump/scripts/test_import_wispr_notes.py
    do
      [[ -f "$maint_test" ]] || continue
      if python3 "$maint_test" >/dev/null 2>&1; then
        ok "$maint_test passes"
      else
        record_failure "$maint_test fails; run it to see why"
      fi
    done
  fi

  if [[ -f scripts/context-bill.py && -f scripts/context-budget.txt ]]; then
    max_always="$(awk '$1 == "max-always" { print $2 }' scripts/context-budget.txt)"
    max_skill="$(awk '$1 == "max-skill" { print $2 }' scripts/context-budget.txt)"
    if bill_report="$(python3 scripts/context-bill.py --check --max-always "$max_always" --max-skill "$max_skill" 2>&1)"; then
      ok "Context bill is within the budget in scripts/context-budget.txt"
    else
      record_report "$bill_report" "The context budget check"
    fi

    bill_tmp="$(mktemp "${TMPDIR:-/tmp}/cog-context-bill.XXXXXX")"
    python3 scripts/context-bill.py --write "$bill_tmp" >/dev/null
    if [[ -f docs/context-bill.md ]] && diff -q "$bill_tmp" docs/context-bill.md >/dev/null 2>&1; then
      ok "docs/context-bill.md matches the current bill"
    else
      record_failure "docs/context-bill.md is missing or stale; run python3 scripts/context-bill.py --write docs/context-bill.md"
    fi
    rm -f "$bill_tmp"
  fi
fi

if [[ $failures -gt 0 ]]; then
  echo
  err "Validation failed with $failures error(s) and $warnings warning(s)"
  exit 1
fi

echo
ok "Validation passed with $warnings warning(s)"
