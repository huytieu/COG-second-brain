#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TMP_DIR="$(mktemp -d)"
trap 'rm -rf "$TMP_DIR"' EXIT

upstream="$TMP_DIR/upstream"
consumer="$TMP_DIR/consumer"

git init -q -b main "$upstream"
git -C "$upstream" config user.name "COG Test"
git -C "$upstream" config user.email "cog-test@example.invalid"
mkdir -p "$upstream/scripts"
printf '#!/usr/bin/env bash\necho executable fixture\n' > "$upstream/scripts/executable-helper.sh"
printf '#!/usr/bin/env bash\necho regular fixture\n' > "$upstream/scripts/regular-helper.sh"
chmod +x "$upstream/scripts/executable-helper.sh"
chmod -x "$upstream/scripts/regular-helper.sh"
git -C "$upstream" add scripts/executable-helper.sh scripts/regular-helper.sh
git -C "$upstream" commit -q -m "fixture: mixed file modes"

git init -q -b main "$consumer"
git -C "$consumer" remote add fixture "$upstream"
git -C "$consumer" fetch -q fixture main
mkdir -p "$consumer/scripts"
cp "$upstream/scripts/regular-helper.sh" "$consumer/scripts/regular-helper.sh"
chmod +x "$consumer/scripts/regular-helper.sh"

(
  cd "$consumer"
  # shellcheck disable=SC1090
  # bash 3.2 (macOS) defines nothing when sourcing a process substitution; use a file.
  sed '/^main "\$@"$/d' "$ROOT_DIR/cog-update.sh" > "$TMP_DIR/cog-update-lib.sh"
  # shellcheck disable=SC1091
  source "$TMP_DIR/cog-update-lib.sh"
  REMOTE_NAME="fixture"
  BRANCH="main"
  REPO_ROOT="$(pwd -P)"

  update_file "scripts/executable-helper.sh"
  update_file "scripts/regular-helper.sh"

  if [[ ! -x scripts/executable-helper.sh ]]; then
    echo "expected update_file to apply upstream 100755 mode" >&2
    exit 1
  fi

  if [[ -x scripts/regular-helper.sh ]]; then
    echo "expected update_file to apply upstream 100644 mode" >&2
    exit 1
  fi

  # The updated files must be readable by group and others, as a checkout would make them.
  if [[ "$(stat -c '%a' scripts/executable-helper.sh 2>/dev/null || stat -f '%Lp' scripts/executable-helper.sh)" != "755" ]]; then
    echo "expected an updated executable to have mode 755" >&2
    exit 1
  fi
  if [[ "$(stat -c '%a' scripts/regular-helper.sh 2>/dev/null || stat -f '%Lp' scripts/regular-helper.sh)" != "644" ]]; then
    echo "expected an updated regular file to have mode 644" >&2
    exit 1
  fi
)

echo "cog-update applies both supported upstream file modes with an initialized repository root"
