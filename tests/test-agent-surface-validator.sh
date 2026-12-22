#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TMP_DIR="$(mktemp -d)"
trap 'rm -rf "$TMP_DIR"' EXIT

make_fixture() {
  local name="$1"
  local fixture="$TMP_DIR/$name"
  mkdir -p "$fixture"
  git -C "$ROOT_DIR" archive HEAD | tar -xf - -C "$fixture"
  echo "$fixture"
}

run_expect_failure() {
  local fixture="$1"
  local expected="$2"
  local label="$3"
  local output status

  set +e
  output="$(cd "$fixture" && COG_MAINTAINER=1 COG_MAINTAINER_SKIP_TESTS=1 ./scripts/validate-agent-surface.sh 2>&1)"
  status=$?
  set -e

  if [[ $status -eq 0 ]]; then
    echo "expected validator to reject $label" >&2
    echo "$output" >&2
    exit 1
  fi

  if ! grep -Fq "$expected" <<< "$output"; then
    echo "validator failed, but not with the expected diagnostic for $label" >&2
    echo "$output" >&2
    exit 1
  fi
}

antigravity_fixture="$(make_fixture antigravity-drift)"
rm "$antigravity_fixture/.agents/skills/onboarding/SKILL.md"
run_expect_failure \
  "$antigravity_fixture" \
  "Antigravity is missing skill stubs: onboarding" \
  "a missing Antigravity skill stub"

echo "validator rejects a missing Antigravity skill stub"

cursor_fixture="$(make_fixture cursor-drift)"
python3 - "$cursor_fixture/.cursor-plugin/plugin.json" <<'PY'
from pathlib import Path
import json
import sys

path = Path(sys.argv[1])
data = json.loads(path.read_text(encoding='utf-8'))
agents = path.parent.parent / '.claude' / 'agents'
data['agents'] = [f'./.claude/agents/{p.name}' for p in sorted(agents.glob('*.md')) if p.stem != 'fix-agent']
path.write_text(json.dumps(data, indent=2) + '\n', encoding='utf-8')
PY
run_expect_failure \
  "$cursor_fixture" \
  "Cursor plugin is missing agents: fix-agent" \
  "a missing Cursor agent"

echo "validator rejects a missing Cursor agent"

marketplace_fixture="$(make_fixture marketplace-version-drift)"
python3 - "$marketplace_fixture/.github/MARKETPLACE.md" <<'PY'
from pathlib import Path
import re
import sys

path = Path(sys.argv[1])
text = path.read_text(encoding='utf-8')
text, count = re.subn(
    r'Current packaged version: \*\*[^*]+\*\*',
    'Current packaged version: **0.0.0**',
    text,
    count=1,
)
if count != 1:
    raise SystemExit('marketplace version marker not found')
path.write_text(text, encoding='utf-8')
PY
run_expect_failure \
  "$marketplace_fixture" \
  "Marketplace docs version mismatch: .github/MARKETPLACE.md=0.0.0" \
  "marketplace documentation version drift"

echo "validator rejects marketplace documentation version drift"

# Updater backups sit next to the originals. They must not change the counts.
backup_fixture="$(make_fixture updater-backups)"
printf 'old\n' > "$backup_fixture/.gemini/skills/onboarding.md.backup-20260101-000000"
printf 'old\n' > "$backup_fixture/.gemini/commands/onboarding.toml.backup-20260101-000000"
backup_output="$(cd "$backup_fixture" && ./scripts/validate-agent-surface.sh 2>&1)" || {
  echo "validator failed on a tree that only has updater backups" >&2
  echo "$backup_output" >&2
  exit 1
}
if grep -Fq "Expected 7 Gemini" <<< "$backup_output"; then
  echo "validator counted updater backups as Gemini skills or commands" >&2
  echo "$backup_output" >&2
  exit 1
fi

echo "validator ignores updater backup files"

# Count drift: a doc that names the wrong skill count fails.
count_fixture="$(make_fixture count-drift)"
python3 - "$count_fixture/README.md" <<'PY'
from pathlib import Path
import re
import sys

path = Path(sys.argv[1])
text = path.read_text(encoding='utf-8')
text, count = re.subn(r'\b\d+ native skills', '17 native skills', text, count=1)
if count != 1:
    raise SystemExit('README skill count marker not found')
path.write_text(text, encoding='utf-8')
PY
run_expect_failure \
  "$count_fixture" \
  "README.md says 17 skills or commands" \
  "a stale skill count in the README"

echo "validator rejects a stale skill count"

# Frontmatter contract: every skill declares roles and integrations.
front_fixture="$(make_fixture frontmatter-contract)"
python3 - "$front_fixture/.claude/skills/memory-hygiene/SKILL.md" <<'PY'
from pathlib import Path
import sys

path = Path(sys.argv[1])
lines = [line for line in path.read_text(encoding='utf-8').split('\n') if not line.startswith('roles:')]
path.write_text('\n'.join(lines), encoding='utf-8')
PY
run_expect_failure \
  "$front_fixture" \
  "memory-hygiene/SKILL.md frontmatter is missing roles" \
  "a skill without roles frontmatter"

echo "validator rejects a skill without roles frontmatter"

# FRAMEWORK_FILES coverage runs both ways.
unlisted_fixture="$(make_fixture unlisted-shipped-file)"
printf '#!/usr/bin/env python3\n' > "$unlisted_fixture/scripts/extra-tool.py"
run_expect_failure \
  "$unlisted_fixture" \
  "does not list shipped files: scripts/extra-tool.py" \
  "a shipped file missing from FRAMEWORK_FILES"

echo "validator rejects a shipped file that FRAMEWORK_FILES omits"

absent_fixture="$(make_fixture listed-file-missing)"
rm "$absent_fixture/docs/hooks.md"
run_expect_failure \
  "$absent_fixture" \
  "lists files that do not exist: docs/hooks.md" \
  "a FRAMEWORK_FILES entry with no file"

echo "validator rejects a FRAMEWORK_FILES entry with no file"

# Maintainer checks run in a source checkout, where tests/ exists.
refs_fixture="$(make_fixture dangling-reference)"
printf '\nSee `docs/does-not-exist.md` for details.\n' >> "$refs_fixture/.claude/skills/memory-hygiene/SKILL.md"
run_expect_failure \
  "$refs_fixture" \
  "missing path: docs/does-not-exist.md" \
  "a dangling skill reference"

echo "validator rejects a dangling skill reference"

budget_fixture="$(make_fixture context-budget)"
printf 'max-always 1\nmax-skill 1\n' > "$budget_fixture/scripts/context-budget.txt"
run_expect_failure \
  "$budget_fixture" \
  "OVER BUDGET always-loaded" \
  "a context bill over budget"

echo "validator rejects a context bill over budget"

stale_bill_fixture="$(make_fixture stale-context-bill)"
printf 'stale\n' >> "$stale_bill_fixture/docs/context-bill.md"
run_expect_failure \
  "$stale_bill_fixture" \
  "docs/context-bill.md is missing or stale" \
  "a stale context bill document"

echo "validator rejects a stale context bill document"

# The maintainer path runs the fast script tests unless COG_MAINTAINER_SKIP_TESTS=1.
broken_test_fixture="$(make_fixture maintainer-test-fails)"
printf 'raise SystemExit(1)\n' > "$broken_test_fixture/tests/test-context-bill.py"
set +e
broken_test_output="$(cd "$broken_test_fixture" && COG_MAINTAINER=1 ./scripts/validate-agent-surface.sh 2>&1)"
broken_test_status=$?
set -e
if [[ $broken_test_status -eq 0 ]] || ! grep -Fq "tests/test-context-bill.py fails" <<< "$broken_test_output"; then
  echo "validator did not report a failing maintainer test" >&2
  echo "$broken_test_output" >&2
  exit 1
fi

echo "validator reports a failing maintainer test"

# Without COG_MAINTAINER=1 the maintainer checks stay off, because a user's clone
# has tests/ too and a user's own skills and notes change the numbers.
plain_fixture="$(make_fixture maintainer-checks-off)"
printf '\nSee `docs/does-not-exist.md` for details.\n' >> "$plain_fixture/.claude/skills/memory-hygiene/SKILL.md"
cp "$plain_fixture/.claude/skills/memory-hygiene/SKILL.md" "$plain_fixture/skills/memory-hygiene/SKILL.md"
printf 'max-always 1\nmax-skill 1\n' > "$plain_fixture/scripts/context-budget.txt"
plain_output="$(cd "$plain_fixture" && env -u COG_MAINTAINER ./scripts/validate-agent-surface.sh 2>&1)" || {
  echo "validator failed on a user clone that does not set COG_MAINTAINER=1" >&2
  echo "$plain_output" >&2
  exit 1
}
if grep -Fq "Running maintainer checks" <<< "$plain_output"; then
  echo "validator ran maintainer checks without COG_MAINTAINER=1" >&2
  exit 1
fi

echo "validator skips maintainer checks without COG_MAINTAINER=1"
