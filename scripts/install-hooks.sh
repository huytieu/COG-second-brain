#!/usr/bin/env bash
# install-hooks.sh - opt-in installer for the COG safety hook pack.
#
# Adds two PreToolUse hooks to a Claude Code settings file:
#   .claude/hooks/safety-gate.py    (Bash)
#   .claude/hooks/secrets-guard.py  (Write, Edit, MultiEdit, Bash)
#
# The script is a dry run unless you pass --apply. It merges into the existing
# JSON and never removes entries that it did not add. cog-update.sh does not
# call this script. Hooks stay off until you run it with --apply.
#
# Works on macOS bash 3.2. Uses python3 (standard library) for the JSON merge.

set -eu

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SETTINGS="$ROOT_DIR/.claude/settings.json"
MODE="install"
APPLY=0

usage() {
  cat <<'EOF'
Usage: scripts/install-hooks.sh [options]

Install the COG safety hook pack into a Claude Code settings file.
Default is a dry run that prints the planned change and writes nothing.

Options:
  --apply            Write the change. A backup is saved as <file>.cog-hooks.bak.
  --check            Report which hooks are installed. Changes nothing.
  --uninstall        Remove only the COG hook entries (dry run unless --apply).
  --settings FILE    Settings file to edit. Default: .claude/settings.json
                     in this checkout. Use ~/.claude/settings.json for all projects.
  -h, --help         Show this help.

Examples:
  scripts/install-hooks.sh                 # preview
  scripts/install-hooks.sh --apply         # install
  scripts/install-hooks.sh --check         # status
  scripts/install-hooks.sh --uninstall --apply

Turn the hooks off for one session without editing settings:
  COG_HOOKS_DISABLE=1 claude
EOF
}

while [ $# -gt 0 ]; do
  case "$1" in
    --apply) APPLY=1 ;;
    --check) MODE="check" ;;
    --uninstall) MODE="uninstall" ;;
    --settings)
      if [ $# -lt 2 ]; then echo "error: --settings needs a file path" >&2; exit 2; fi
      SETTINGS="$2"; shift ;;
    -h|--help) usage; exit 0 ;;
    *) echo "error: unknown option $1" >&2; usage >&2; exit 2 ;;
  esac
  shift
done

if ! command -v python3 >/dev/null 2>&1; then
  echo "error: python3 is required" >&2
  exit 1
fi

for f in safety-gate.py secrets-guard.py; do
  if [ ! -f "$ROOT_DIR/.claude/hooks/$f" ]; then
    echo "error: missing $ROOT_DIR/.claude/hooks/$f" >&2
    exit 1
  fi
done

python3 - "$MODE" "$APPLY" "$SETTINGS" "$ROOT_DIR" <<'PY'
import difflib
import json
import os
import shutil
import sys

mode, apply_flag, settings_path, root = sys.argv[1], sys.argv[2] == "1", sys.argv[3], sys.argv[4]

project_claude = os.path.realpath(os.path.join(root, ".claude"))
inside_project = os.path.realpath(os.path.dirname(os.path.abspath(settings_path))) == project_claude
hooks_dir = '$CLAUDE_PROJECT_DIR/.claude/hooks' if inside_project else os.path.join(root, ".claude", "hooks")

HOOKS = [
    ("safety-gate.py", "Bash"),
    ("secrets-guard.py", "Write|Edit|MultiEdit|Bash"),
]


def command_for(name):
    return 'python3 "%s/%s"' % (hooks_dir, name)


def known_commands(name):
    """Every command string this script writes for a hook, in both path forms."""
    return {
        'python3 "%s/%s"' % ('$CLAUDE_PROJECT_DIR/.claude/hooks', name),
        'python3 "%s/%s"' % (os.path.join(root, ".claude", "hooks"), name),
    }


def is_ours(command, name):
    # Exact match only. A user's own hook with the same file name is not ours.
    return isinstance(command, str) and command in known_commands(name)


def load():
    if not os.path.exists(settings_path):
        return {}, False
    with open(settings_path) as fh:
        text = fh.read()
    if not text.strip():
        return {}, True
    try:
        data = json.loads(text)
    except ValueError as exc:
        sys.stderr.write("error: %s is not valid JSON (%s). Nothing changed.\n" % (settings_path, exc))
        sys.exit(1)
    if not isinstance(data, dict):
        sys.stderr.write("error: %s does not hold a JSON object. Nothing changed.\n" % settings_path)
        sys.exit(1)
    return data, True


def groups_of(data):
    hooks = data.get("hooks")
    if not isinstance(hooks, dict):
        return []
    pre = hooks.get("PreToolUse")
    return pre if isinstance(pre, list) else []


def installed(data, name):
    for group in groups_of(data):
        for hook in (group.get("hooks") or []) if isinstance(group, dict) else []:
            if isinstance(hook, dict) and is_ours(hook.get("command"), name):
                return True
    return False


def add(data):
    if "hooks" in data and not isinstance(data["hooks"], dict):
        sys.stderr.write("error: \"hooks\" in %s is not a JSON object. Nothing changed.\n" % settings_path)
        sys.exit(1)
    hooks = data.setdefault("hooks", {})
    if "PreToolUse" in hooks and not isinstance(hooks["PreToolUse"], list):
        sys.stderr.write("error: \"hooks.PreToolUse\" in %s is not a JSON list. Nothing changed.\n" % settings_path)
        sys.exit(1)
    pre = hooks.setdefault("PreToolUse", [])
    for name, matcher in HOOKS:
        if installed(data, name):
            continue
        pre.append({"matcher": matcher,
                    "hooks": [{"type": "command", "command": command_for(name)}]})
    return data


def remove(data):
    hooks = data.get("hooks")
    if not isinstance(hooks, dict) or not isinstance(hooks.get("PreToolUse"), list):
        return data
    kept = []
    for group in hooks["PreToolUse"]:
        if not isinstance(group, dict) or not isinstance(group.get("hooks"), list):
            kept.append(group)
            continue
        left = [h for h in group["hooks"]
                if not (isinstance(h, dict) and any(is_ours(h.get("command"), n) for n, _ in HOOKS))]
        if len(left) == len(group["hooks"]):
            kept.append(group)
        elif left:
            group["hooks"] = left
            kept.append(group)
    if kept:
        hooks["PreToolUse"] = kept
    else:
        del hooks["PreToolUse"]
    if not hooks:
        del data["hooks"]
    return data


def dump(data):
    return json.dumps(data, indent=2) + "\n"


data, existed = load()

if mode == "check":
    print("Settings file: %s (%s)" % (settings_path, "found" if existed else "not found"))
    for name, matcher in HOOKS:
        state = "installed" if installed(data, name) else "not installed"
        print("  %-18s %s" % (name, state))
    sys.exit(0)

before = dump(data) if existed else ""
after_data = add(json.loads(json.dumps(data))) if mode == "install" else remove(json.loads(json.dumps(data)))
after = dump(after_data)

if before == after or (not existed and mode == "uninstall"):
    print("Nothing to change in %s." % settings_path)
    sys.exit(0)

if not apply_flag:
    print("Dry run. Planned change to %s (pass --apply to write it):" % settings_path)
    for line in difflib.unified_diff(before.splitlines(), after.splitlines(),
                                     "current", "planned", lineterm=""):
        print(line)
    sys.exit(0)

parent = os.path.dirname(os.path.abspath(settings_path))
os.makedirs(parent, exist_ok=True)
if existed:
    shutil.copyfile(settings_path, settings_path + ".cog-hooks.bak")
tmp = settings_path + ".cog-hooks.tmp"
with open(tmp, "w") as fh:
    fh.write(after)
os.replace(tmp, settings_path)
print("%s: %s" % ("Installed hooks into" if mode == "install" else "Removed COG hooks from", settings_path))
if existed:
    print("Backup: %s.cog-hooks.bak" % settings_path)
if mode == "install":
    print("Restart Claude Code or open /hooks to load them. Turn off for one session with COG_HOOKS_DISABLE=1.")
PY
