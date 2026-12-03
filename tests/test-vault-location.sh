#!/usr/bin/env bash
# Hermetic test for the configurable vault location (cog.local.yaml).
# Covers vault_root() parsing in cog-update.sh and the updater's seed copy into
# an external vault. Uses temporary git repositories only. No network access.
#
# Usage: bash tests/test-vault-location.sh [--help]

set -euo pipefail

if [[ "${1:-}" == "--help" || "${1:-}" == "-h" ]]; then
  cat <<'EOF'
Usage: bash tests/test-vault-location.sh

Checks that cog-update.sh resolves vault_path from cog.local.yaml:
  - no file, ".", or an empty value means the repository
  - a leading ~/ expands to the home folder
  - the repository's own absolute path counts as "."
  - quoted values, spaces and backslashes survive
  - with an external vault, the People CRM templates are copied only when
    missing, and framework files still update
Also checks that the onboarding skill refuses broad vault paths and asks
before editing .claude/settings.local.json.
EOF
  exit 0
fi

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TMP_DIR="$(mktemp -d)"
trap 'rm -rf "$TMP_DIR"' EXIT

fail() { echo "FAIL: $*" >&2; exit 1; }

# ── vault_root() unit checks ─────────────────────────────────────────
# Load only the function, so the test does not run the updater.
fn_file="$TMP_DIR/vault_root.sh"
sed -n '/^vault_root() {/,/^}/p' "$ROOT_DIR/cog-update.sh" > "$fn_file"
[[ -s "$fn_file" ]] || fail "vault_root() not found in cog-update.sh"

work="$TMP_DIR/work"
fake_home="$TMP_DIR/home"
mkdir -p "$work" "$fake_home"
work_real="$(cd "$work" && pwd -P)"

# Run vault_root with a given cog.local.yaml body ("-" means no file).
resolve() {
  local body="$1"
  rm -f "$work/cog.local.yaml"
  if [[ "$body" != "-" ]]; then
    printf '%b' "$body" > "$work/cog.local.yaml"
  fi
  (
    cd "$work"
    HOME="$fake_home"
    LOCAL_CONFIG="cog.local.yaml"
    # shellcheck disable=SC1090
    . "$fn_file"
    vault_root
  )
}

expect() {
  local label="$1" body="$2" want="$3" got
  got="$(resolve "$body")"
  [[ "$got" == "$want" ]] || fail "$label: wanted [$want], got [$got]"
}

expect "no file"            "-"                                        "."
expect "dot"                'vault_path: "."\n'                        "."
expect "empty value"        'vault_path: ""\n'                         "."
expect "missing key"        '# nothing here\n'                         "."
expect "absolute"           'vault_path: "/data/notes"\n'              "/data/notes"
expect "single quotes"      "vault_path: '/data/notes'\n"              "/data/notes"
expect "spaces"             'vault_path: "/data/My Notes"\n'           "/data/My Notes"
expect "unquoted comment"   'vault_path: /data/notes   # my notes\n'   "/data/notes"
expect "crlf line ending"   'vault_path: "/data/notes"\r\n'           "/data/notes"
expect "tilde slash"        'vault_path: "~/vault"\n'                  "$fake_home/vault"
expect "tilde alone"        'vault_path: "~"\n'                        "$fake_home"
expect "tilde in middle"    'vault_path: "/data/~x"\n'                 "/data/~x"
expect "backslashes"        'vault_path: "D:\\new\\table"\n'           'D:\new\table'
expect "repo absolute path" "vault_path: \"$work_real\"\n"             "."

ln -s "$work_real" "$TMP_DIR/link-to-work"
expect "repo via symlink"   "vault_path: \"$TMP_DIR/link-to-work\"\n"  "."

mkdir -p "$work/sub"
expect "subfolder of repo"  "vault_path: \"$work_real/sub\"\n"         "$work_real/sub"

# ── Updater end to end with a local upstream ─────────────────────────
make_upstream() {
  local up="$1"
  git init -q -b main "$up"
  git -C "$up" config user.name "COG Test"
  git -C "$up" config user.email "cog-test@example.invalid"
  mkdir -p "$up/05-knowledge/people" "$up/06-templates"
  printf '9.9.9\n' > "$up/COG-VERSION"
  printf 'new readme\n' > "$up/README.md"
  printf 'new setup\n' > "$up/SETUP.md"
  printf 'upstream people readme\n' > "$up/05-knowledge/people/README.md"
  printf 'upstream people template\n' > "$up/06-templates/people-profile-template.md"
  git -C "$up" add -A
  git -C "$up" commit -q -m "fixture: upstream"
}

make_consumer() {
  local up="$1" con="$2"
  git init -q -b main "$con"
  git -C "$con" config user.name "COG Test"
  git -C "$con" config user.email "cog-test@example.invalid"
  cp "$ROOT_DIR/cog-update.sh" "$con/cog-update.sh"
  printf '1.0.0\n' > "$con/COG-VERSION"
  printf 'old readme\n' > "$con/README.md"
  printf 'old setup\n' > "$con/SETUP.md"
  printf '.DS_Store\n' > "$con/.gitignore"
  printf 'cog.local.yaml\n' >> "$con/.gitignore"
  git -C "$con" add -A
  git -C "$con" commit -q -m "fixture: consumer"
  git -C "$con" remote add cog-upstream "$up"
}

upstream="$TMP_DIR/upstream"
make_upstream "$upstream"

# Case 1: external vault. Seeds are copied once, never overwritten.
consumer="$TMP_DIR/consumer-external"
vault="$TMP_DIR/My Vault"
make_consumer "$upstream" "$consumer"
mkdir -p "$vault/05-knowledge/people"
printf 'my own people readme\n' > "$vault/05-knowledge/people/README.md"
printf 'vault_path: "%s"\n' "$vault" > "$consumer/cog.local.yaml"

set +e
out="$(cd "$consumer" && COG_UPSTREAM_URL="$upstream" bash cog-update.sh --force 2>&1)"
status=$?
set -e
[[ $status -eq 0 ]] || { echo "$out" >&2; fail "external vault: --force exited $status"; }
[[ "$(cat "$consumer/README.md")" == "new readme" ]] || fail "external vault: README.md not updated"
[[ "$(cat "$consumer/SETUP.md")" == "new setup" ]] || fail "external vault: SETUP.md not updated (counter exit under set -e?)"
[[ "$(cat "$vault/05-knowledge/people/README.md")" == "my own people readme" ]] \
  || fail "external vault: existing vault file was overwritten"
[[ "$(cat "$vault/06-templates/people-profile-template.md")" == "upstream people template" ]] \
  || fail "external vault: missing template was not copied"
[[ ! -e "$consumer/05-knowledge/people/README.md" ]] || fail "external vault: seed file leaked into the repository"
[[ ! -e "$consumer/06-templates/people-profile-template.md" ]] || fail "external vault: template leaked into the repository"
case "$out" in
  *"Vault: "*"My Vault"*) ;;
  *) echo "$out" >&2; fail "external vault: the vault path was not printed" ;;
esac

# Case 2: a vault path with backslashes prints literally (no escape expansion).
consumer="$TMP_DIR/consumer-backslash"
make_consumer "$upstream" "$consumer"
printf 'vault_path: "%s"\n' 'C:\new\table' > "$consumer/cog.local.yaml"
out="$(cd "$consumer" && COG_UPSTREAM_URL="$upstream" bash cog-update.sh --check 2>&1 || true)"
case "$out" in
  *'C:\new\table'*) ;;
  *) echo "$out" >&2; fail "backslash path: expected the literal path C:\\new\\table in the output" ;;
esac

# Case 3: vault_path equal to the repository's own path behaves like ".".
consumer="$TMP_DIR/consumer-self"
make_consumer "$upstream" "$consumer"
consumer_real="$(cd "$consumer" && pwd -P)"
printf 'vault_path: "%s"\n' "$consumer_real" > "$consumer/cog.local.yaml"
set +e
out="$(cd "$consumer" && COG_UPSTREAM_URL="$upstream" bash cog-update.sh --force 2>&1)"
status=$?
set -e
[[ $status -eq 0 ]] || { echo "$out" >&2; fail "self path: --force exited $status"; }
[[ "$(cat "$consumer/05-knowledge/people/README.md")" == "upstream people readme" ]] \
  || fail "self path: People README was not installed in the repository vault"
case "$out" in
  *"Vault: "*) fail "self path: treated as an external vault" ;;
esac

# Case 4: no cog.local.yaml keeps the old behaviour.
consumer="$TMP_DIR/consumer-default"
make_consumer "$upstream" "$consumer"
(cd "$consumer" && COG_UPSTREAM_URL="$upstream" bash cog-update.sh --force >/dev/null 2>&1) \
  || fail "default vault: --force failed"
[[ "$(cat "$consumer/06-templates/people-profile-template.md")" == "upstream people template" ]] \
  || fail "default vault: template was not installed"

# Case 5: vault folders that are symlinks (the workaround before vault_path
# existed). The seed files are skipped with a warning and the run finishes.
consumer="$TMP_DIR/consumer-symlink"
linked="$TMP_DIR/linked-knowledge"
make_consumer "$upstream" "$consumer"
mkdir -p "$linked/people"
printf 'my linked people readme\n' > "$linked/people/README.md"
ln -s "$linked" "$consumer/05-knowledge"
set +e
out="$(cd "$consumer" && COG_UPSTREAM_URL="$upstream" bash cog-update.sh --force 2>&1)"
status=$?
set -e
[[ $status -eq 0 ]] || { echo "$out" >&2; fail "symlinked vault folder: --force exited $status"; }
[[ "$(cat "$consumer/README.md")" == "new readme" ]] || fail "symlinked vault folder: README.md not updated"
[[ "$(cat "$linked/people/README.md")" == "my linked people readme" ]] \
  || fail "symlinked vault folder: the linked file was overwritten"
[[ "$(cat "$consumer/06-templates/people-profile-template.md")" == "upstream people template" ]] \
  || fail "symlinked vault folder: the unlinked seed file was not installed"
case "$out" in
  *"crosses a symlink"*) ;;
  *) echo "$out" >&2; fail "symlinked vault folder: no skip warning" ;;
esac
case "$out" in
  *"Updated "*" file(s)"*) ;;
  *) echo "$out" >&2; fail "symlinked vault folder: the run did not reach its summary" ;;
esac

# ── Onboarding text checks ───────────────────────────────────────────
skill="$ROOT_DIR/.claude/skills/onboarding/SKILL.md"
grep -q 'Refuse a path that is too broad' "$skill" || fail "onboarding skill lacks the broad-path refusal"
grep -q 'wait for a yes' "$skill" || fail "onboarding skill does not ask before editing settings.local.json"
grep -q 'Expand a leading `~/`' "$skill" || fail "onboarding skill does not expand ~/"
grep -q 'cog.local.yaml' "$ROOT_DIR/docs/AGENT-SUPPORT.md" || fail "docs/AGENT-SUPPORT.md lacks the vault location line"

echo "vault location: parsing, external seeding, self-path, symlinked folders, and onboarding checks passed"
