#!/usr/bin/env bash
# Cross-vendor review runner. The author's model never grades its own work:
# this script sends a review prompt to a model from a different vendor.
#
# Usage: cross-review.sh <prompt-file> <out-file>
#   Exit 0:  <out-file> holds the review; line 1 is "REVIEWER: <tool>/<model>".
#   Exit 2:  no cross-vendor reviewer answered. The caller reviews with a
#            fresh-context agent and marks the verdict SAME-VENDOR.
#   Exit 64: bad arguments.
#
# Reviewers, tried in order until one answers:
#   codex  OpenAI Codex CLI, read-only sandbox (enforced)
#   gemini Google Gemini CLI, plan (read-only) approval mode (needs an API key or a
#          supported account)
#   agy    Antigravity CLI, sandboxed terminal
#   cmd    any command in $CROSS_REVIEW_CMD; reads the prompt on stdin,
#          prints the review on stdout
# Order: $CROSS_REVIEW_ORDER, else ORDER="..." in .claude/cross-review.conf,
# else "codex gemini agy". Set models with CROSS_REVIEW_CODEX_MODEL,
# CROSS_REVIEW_GEMINI_MODEL, CROSS_REVIEW_AGY_MODEL (or AGY_MODEL="..." in the conf). Each reviewer gets
# $CROSS_REVIEW_TIMEOUT seconds (default 1200) before it is killed and skipped.
# Every prompt starts with a read-only instruction. Only Codex enforces it, so
# the script also compares `git status` before and after each reviewer and
# rejects the review of any reviewer that changed files (nothing is reverted).

set -u
set -f  # no glob expansion of $ORDER
PROMPT_FILE="${1:-}"; OUT="${2:-}"
if [ -z "$PROMPT_FILE" ] || [ -z "$OUT" ] || [ ! -s "$PROMPT_FILE" ]; then
  echo "usage: cross-review.sh <prompt-file> <out-file>" >&2; exit 64
fi

abspath() { case "$1" in /*) echo "$1" ;; *) echo "$PWD/$1" ;; esac; }
PROMPT_FILE="$(abspath "$PROMPT_FILE")"; OUT="$(abspath "$OUT")"
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
LIMIT="${CROSS_REVIEW_TIMEOUT:-1200}"
CONF="${CROSS_REVIEW_CONF:-$ROOT/.claude/cross-review.conf}"
ORDER_FROM_CONF=""
[ -f "$CONF" ] && ORDER_FROM_CONF="$(sed -n 's/^ORDER="\{0,1\}\([^"]*\)"\{0,1\}$/\1/p' "$CONF" | tail -1)"
ORDER="${CROSS_REVIEW_ORDER-${ORDER_FROM_CONF:-codex gemini agy}}"
CODEX_MODEL="${CROSS_REVIEW_CODEX_MODEL:-}"
GEMINI_MODEL="${CROSS_REVIEW_GEMINI_MODEL:-}"
conf_get() { [ -f "$CONF" ] && sed -n "s/^$1=\"\{0,1\}\([^\"]*\)\"\{0,1\}\$/\1/p" "$CONF" | tail -1; }
AGY_MODEL="${CROSS_REVIEW_AGY_MODEL:-$(conf_get AGY_MODEL)}"
# The leading line also keeps a prompt that starts with "-" from being read as a flag.
PROMPT="Read-only review: do not create, edit or delete any file.
$(cat "$PROMPT_FILE")"
TMP="$(mktemp "${TMPDIR:-/tmp}/cross-review.XXXXXX")"
trap 'rm -f "$TMP" "$TMP.clean" "$TMP.err"' EXIT
cd "$ROOT" || exit 1
tree_state() { git status --porcelain 2>/dev/null; }

# Run "$@" with a time limit (no `timeout` binary on macOS). Returns 124 when
# the limit kills it, so a hung reviewer falls through to the next one.
run_limited() {
  "$@" &
  local pid=$! rc
  (
    s=0
    while kill -0 "$pid" 2>/dev/null; do
      sleep 1; s=$((s + 1))
      if [ "$s" -ge "$LIMIT" ]; then
        pkill -TERM -P "$pid" 2>/dev/null; kill -TERM "$pid" 2>/dev/null
        sleep 2; pkill -KILL -P "$pid" 2>/dev/null; kill -KILL "$pid" 2>/dev/null
        exit 0
      fi
    done
  ) &
  local wd=$!
  wait "$pid"; rc=$?
  kill "$wd" 2>/dev/null; wait "$wd" 2>/dev/null
  [ "$rc" -ge 128 ] && return 124
  return "$rc"
}

bad_output() {  # empty output, or a short reply that is a quota/auth error
  [ ! -s "$1" ] && return 0
  # A real review can mention "rate limit"; only a short error reply counts.
  [ "$(wc -c <"$1" | tr -d ' ')" -gt 600 ] && return 1
  grep -qiE 'spend cap|rate limit|quota exceeded|not logged in|unauthorized|no longer supported|api key' "$1"
}

try_codex() {
  command -v codex >/dev/null || return 1
  local m=(); [ -n "$CODEX_MODEL" ] && m=(-m "$CODEX_MODEL")
  # mcp_servers={} stops an expired MCP login from stalling the call.
  run_limited codex exec --sandbox read-only --skip-git-repo-check --ephemeral \
    -c "mcp_servers={}" ${m[@]+"${m[@]}"} -o "$TMP" "$PROMPT" >/dev/null 2>&1 || return 1
  bad_output "$TMP" && return 1
  REVIEWER="codex/${CODEX_MODEL:-default}"
}

try_gemini() {
  command -v gemini >/dev/null || return 1
  local m=(); [ -n "$GEMINI_MODEL" ] && m=(-m "$GEMINI_MODEL")
  run_limited gemini ${m[@]+"${m[@]}"} --approval-mode plan -p "$PROMPT" >"$TMP" 2>/dev/null || return 1
  bad_output "$TMP" && return 1
  REVIEWER="gemini/${GEMINI_MODEL:-default}"
}

try_agy() {
  command -v agy >/dev/null || return 1
  local m=(); [ -n "$AGY_MODEL" ] && m=(--model "$AGY_MODEL")
  # Plan mode makes agy write a plan and wait for approval, so it stays off;
  # slash-command expansion off keeps the prompt literal.
  run_limited agy -p "$PROMPT" --sandbox --disable-slash-commands ${m[@]+"${m[@]}"} \
    --print-timeout "${LIMIT}s" >"$TMP" 2>/dev/null || return 1
  grep -v '^warning: ' "$TMP" >"$TMP.clean"; mv "$TMP.clean" "$TMP"
  bad_output "$TMP" && return 1
  REVIEWER="agy/${AGY_MODEL:-default}"
}

try_cmd() {
  [ -n "${CROSS_REVIEW_CMD:-}" ] || return 1
  run_limited sh -c 'exec <"$0"; eval "$1"' "$PROMPT_FILE" "$CROSS_REVIEW_CMD" >"$TMP" 2>/dev/null || return 1
  bad_output "$TMP" && return 1
  REVIEWER="cmd/${CROSS_REVIEW_CMD%% *}"
}

for r in $ORDER; do
  case "$r" in
    codex|gemini|agy|cmd) ;;
    *) echo "cross-review: unknown reviewer '$r', skipped" >&2; continue ;;
  esac
  : >"$TMP"
  before="$(tree_state)"
  if "try_$r"; then
    if [ "$(tree_state)" != "$before" ]; then
      echo "cross-review: $r changed files in $ROOT; its review is rejected. Inspect git status." >&2
      continue
    fi
    # A simple command, so a failed redirect returns non-zero on bash 3.2 too.
    if ! printf 'REVIEWER: %s\n' "$REVIEWER" >"$OUT" 2>/dev/null; then
      echo "cross-review: cannot write $OUT" >&2; exit 1
    fi
    cat "$TMP" >>"$OUT"
    echo "OK $REVIEWER -> $OUT"
    exit 0
  fi
  echo "cross-review: $r unavailable, trying next" >&2
done

echo "NO_CROSS_VENDOR: none of [$ORDER] answered; review with a fresh-context agent and mark the verdict SAME-VENDOR" >&2
exit 2
