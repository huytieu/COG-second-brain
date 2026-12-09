#!/usr/bin/env bash
# Hermetic test for .claude/lib/cross-review.sh. Fake reviewer binaries on a
# private PATH; no network, no real model call.
set -u
ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
SCRIPT="$ROOT_DIR/.claude/lib/cross-review.sh"
WORK="$(mktemp -d "${TMPDIR:-/tmp}/cross-review-test.XXXXXX")"
trap 'rm -rf "$WORK"' EXIT
BIN="$WORK/bin"; mkdir -p "$BIN"
SYS_PATH="/usr/bin:/bin"
FAILS=0
pass() { echo "ok   $1"; }
fail() { echo "FAIL $1"; FAILS=$((FAILS + 1)); }

printf 'AC-1: the file exists.\n' >"$WORK/prompt.md"
export CROSS_REVIEW_CONF="$WORK/none.conf"

# codex hits its spend cap; agy answers.
cat >"$BIN/codex" <<'EOF'
#!/bin/sh
while [ $# -gt 0 ]; do [ "$1" = "-o" ] && { shift; echo "You hit your spend cap" >"$1"; }; shift; done
exit 0
EOF
cat >"$BIN/agy" <<'EOF'
#!/bin/sh
echo "warning: --mode plan has no effect"
echo "AC-1 | PASS | file present"
EOF
chmod +x "$BIN/codex" "$BIN/agy"

out="$WORK/o1.md"
PATH="$BIN:$SYS_PATH" CROSS_REVIEW_ORDER="codex agy" bash "$SCRIPT" "$WORK/prompt.md" "$out" >/dev/null 2>&1
rc=$?
[ $rc -eq 0 ] && head -1 "$out" | grep -q '^REVIEWER: agy/' && pass "spend-cap codex falls through to agy" || fail "fallthrough (rc=$rc)"
grep -q '^warning:' "$out" && fail "agy warning line kept" || pass "agy warning line removed"

# No reviewer on PATH: exit 2.
PATH="$SYS_PATH" CROSS_REVIEW_ORDER="codex gemini agy" bash "$SCRIPT" "$WORK/prompt.md" "$WORK/o2.md" >/dev/null 2>&1
rc=$?
[ $rc -eq 2 ] && pass "no reviewer exits 2" || fail "no reviewer (rc=$rc)"

# Custom command reads the prompt on stdin.
PATH="$SYS_PATH" CROSS_REVIEW_ORDER="cmd" CROSS_REVIEW_CMD="cat | sed 's/^/seen: /'" \
  bash "$SCRIPT" "$WORK/prompt.md" "$WORK/o3.md" >/dev/null 2>&1
grep -q '^seen: AC-1' "$WORK/o3.md" && pass "cmd reviewer gets prompt on stdin" || fail "cmd reviewer"

# A long review that mentions "rate limit" is a real review.
cat >"$BIN/gemini" <<'EOF'
#!/bin/sh
echo "AC-1 | FAIL | the retry ignores the rate limit header"
i=0; while [ $i -lt 40 ]; do echo "detail line $i about backoff and retries"; i=$((i+1)); done
EOF
chmod +x "$BIN/gemini"
PATH="$BIN:$SYS_PATH" CROSS_REVIEW_ORDER="gemini" bash "$SCRIPT" "$WORK/prompt.md" "$WORK/o4.md" >/dev/null 2>&1
rc=$?
[ $rc -eq 0 ] && pass "long review mentioning rate limit accepted" || fail "long review rejected (rc=$rc)"

# Conf file sets the order.
echo 'ORDER="cmd"' >"$WORK/order.conf"
PATH="$BIN:$SYS_PATH" CROSS_REVIEW_CONF="$WORK/order.conf" CROSS_REVIEW_CMD="cat" \
  bash "$SCRIPT" "$WORK/prompt.md" "$WORK/o5.md" >/dev/null 2>&1
head -1 "$WORK/o5.md" | grep -q '^REVIEWER: cmd/cat' && pass "conf ORDER honored" || fail "conf ORDER"

# A hung reviewer is killed at the time limit and the next one answers.
printf '#!/bin/sh\nsleep 30\n' >"$BIN/codex"; chmod +x "$BIN/codex"
start=$(date +%s)
PATH="$BIN:$SYS_PATH" CROSS_REVIEW_ORDER="codex agy" CROSS_REVIEW_TIMEOUT=2 \
  bash "$SCRIPT" "$WORK/prompt.md" "$WORK/o6.md" >/dev/null 2>&1
rc=$?; took=$(( $(date +%s) - start ))
if [ $rc -eq 0 ] && [ $took -lt 15 ] && head -1 "$WORK/o6.md" | grep -q '^REVIEWER: agy/'; then
  pass "hung reviewer killed at limit (${took}s)"; else fail "hung reviewer (rc=$rc, ${took}s)"; fi

# Relative paths and a prompt with quotes, $ and backticks reach the reviewer intact.
printf '%s\n' 'say "hi" $HOME `id`' >"$WORK/q.md"
(cd "$WORK" && PATH="$SYS_PATH" CROSS_REVIEW_ORDER="cmd" CROSS_REVIEW_CMD="cat" \
  bash "$SCRIPT" q.md o7.md >/dev/null 2>&1)
grep -qF 'say "hi" $HOME `id`' "$WORK/o7.md" && pass "relative paths and special characters" || fail "quoting or relative paths"

# A reviewer that edits files has its review rejected.
GITW="$WORK/repo"; mkdir -p "$GITW/.claude/lib"; cp "$SCRIPT" "$GITW/.claude/lib/"
(cd "$GITW" && git init -q && git -c user.email=t@t -c user.name=t commit -q --allow-empty -m init)
PATH="/usr/bin:/bin:$(dirname "$(command -v git)")" CROSS_REVIEW_ORDER="cmd" \
  CROSS_REVIEW_CMD="echo hacked > touched.txt; echo review" \
  bash "$GITW/.claude/lib/cross-review.sh" "$WORK/prompt.md" "$WORK/o8.md" >/dev/null 2>&1
rc=$?
[ $rc -eq 2 ] && [ ! -s "$WORK/o8.md" ] && pass "reviewer that edits files is rejected" || fail "file-editing reviewer (rc=$rc)"

# An unwritable output path fails instead of reporting OK.
PATH="$SYS_PATH" CROSS_REVIEW_ORDER="cmd" CROSS_REVIEW_CMD="cat" \
  bash "$SCRIPT" "$WORK/prompt.md" "$WORK/missing-dir/o9.md" >/dev/null 2>&1
rc=$?
[ $rc -eq 1 ] && pass "unwritable output exits 1" || fail "unwritable output (rc=$rc)"

# A prompt that starts with "-" reaches the reviewer.
printf -- '- AC-1: bullet first\n' >"$WORK/dash.md"
PATH="$SYS_PATH" CROSS_REVIEW_ORDER="cmd" CROSS_REVIEW_CMD="cat" \
  bash "$SCRIPT" "$WORK/dash.md" "$WORK/o10.md" >/dev/null 2>&1
grep -q -- '^- AC-1' "$WORK/o10.md" && pass "prompt starting with a dash" || fail "dash prompt"

# AGY_MODEL in the conf reaches agy.
printf '#!/bin/sh\necho "args: $*"\n' >"$BIN/agy"; chmod +x "$BIN/agy"
printf 'ORDER="agy"\nAGY_MODEL="model-x"\n' >"$WORK/agy.conf"
PATH="$BIN:$SYS_PATH" CROSS_REVIEW_CONF="$WORK/agy.conf" bash "$SCRIPT" "$WORK/prompt.md" "$WORK/o11.md" >/dev/null 2>&1
head -1 "$WORK/o11.md" | grep -q '^REVIEWER: agy/model-x' && grep -q -- '--model model-x' "$WORK/o11.md" \
  && pass "conf AGY_MODEL passed to agy" || fail "conf AGY_MODEL"

# Bad arguments.
bash "$SCRIPT" >/dev/null 2>&1; rc=$?
[ $rc -eq 64 ] && pass "missing args exit 64" || fail "missing args (rc=$rc)"

[ $FAILS -eq 0 ] && echo "cross-review: all checks passed" || { echo "cross-review: $FAILS failed"; exit 1; }
