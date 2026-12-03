#!/usr/bin/env python3
"""COG secrets guard: a PreToolUse hook for Write, Edit, MultiEdit and Bash.

Blocks content that matches a common credential shape when that content
  - would be written into a file that git does not ignore (Write, Edit, MultiEdit), or
  - would be sent out by a network command (curl, wget, nc, scp, gh, and similar).

The reason names the pattern and the line number. It never prints the secret.
Placeholder values (example, your-key, xxxx, redacted) pass.

The hook fails open. Any internal error ends in exit 0 with no output.
It is a best-effort guard against mistakes, not a security boundary.
Set COG_HOOKS_DISABLE=1 to switch it off for one session.

Idea credit: the redaction guard idea comes from
https://github.com/garrytan/gstack. This file is original code.
"""
import json
import os
import re
import subprocess
import sys

PLACEHOLDER = re.compile(
    r"example|placeholder|your[_-]|xxxx|redacted|changeme|dummy|<[^>]*>|\*\*\*|password@|user:pass",
    re.I)

# (name, compiled regex, needs a letter and a digit in the matched value)
PATTERNS = [
    ("AWS access key ID", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b"), False),
    ("GitHub token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{36,}\b"), False),
    ("GitHub fine-grained token", re.compile(r"\bgithub_pat_[A-Za-z0-9_]{22,}\b"), False),
    ("Slack token", re.compile(r"\bxox[abeprs]-[A-Za-z0-9-]{10,}"), False),
    ("private key header",
     re.compile(r"-----BEGIN (?:RSA |EC |DSA |OPENSSH |PGP |ENCRYPTED )?PRIVATE KEY(?: BLOCK)?-----"), False),
    ("Anthropic API key", re.compile(r"\bsk-ant-[A-Za-z0-9_-]{20,}"), False),
    ("OpenAI-style API key", re.compile(r"\bsk-(?:proj-)?[A-Za-z0-9]{32,}\b"), False),
    ("Google API key", re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b"), False),
    ("Stripe live key", re.compile(r"\b[sr]k_live_[0-9A-Za-z]{16,}\b"), False),
    ("URL with embedded credentials", re.compile(r"https?://[^/\s:@]+:[^/\s:@]{6,}@"), False),
    ("bearer token", re.compile(r"(?i)\bbearer\s+([A-Za-z0-9_\-=]{30,})"), True),
    ("generic API key or secret assignment",
     re.compile(r"(?i)\b(?:api[_-]?key|api[_-]?secret|secret[_-]?key|access[_-]?token|auth[_-]?token|client[_-]?secret)"
                r"[\"']?\s*[:=]\s*[\"']?([A-Za-z0-9_\-+/=]{20,})"), True),
]

NETWORK_PROGRAMS = (
    "curl", "wget", "nc", "ncat", "netcat", "scp", "sftp", "ftp", "http", "https",
    "gh", "mail", "sendmail", "rclone",
)
ENV_ASSIGN = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")


def find_secrets(text):
    """Return a list of (pattern name, line number). Never returns the secret."""
    hits = []
    for name, rx, needs_mix in PATTERNS:
        for m in rx.finditer(text):
            value = m.group(1) if m.groups() else m.group(0)
            if PLACEHOLDER.search(m.group(0)):
                continue
            if needs_mix and not (re.search(r"[A-Za-z]", value) and re.search(r"\d", value)):
                continue
            if value.startswith(("$", "{")):
                continue
            line = text.count("\n", 0, m.start()) + 1
            hits.append((name, line))
            break
    return hits


def uses_network(command):
    parts = re.split(r"&&|\|\||[;&|\n`(]|\$\(", command)
    for part in parts:
        words = part.strip().split()
        while words and (ENV_ASSIGN.match(words[0]) or words[0] in ("sudo", "env", "command", "time", "exec")):
            words.pop(0)
        if words and os.path.basename(words[0]) in NETWORK_PROGRAMS:
            return True
    return False


def git_ignored(path, cwd):
    """True when git says the path is ignored. None when git cannot tell."""
    directory = os.path.dirname(os.path.abspath(path))
    while directory and not os.path.isdir(directory):
        parent = os.path.dirname(directory)
        if parent == directory:
            break
        directory = parent
    try:
        proc = subprocess.run(
            ["git", "-C", directory, "check-ignore", "-q", "--no-index", os.path.abspath(path)],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=5)
    except (OSError, subprocess.SubprocessError):
        return None
    if proc.returncode == 0:
        return True
    if proc.returncode == 1:
        return False
    return None


def should_scan_file(path, cwd):
    ignored = git_ignored(path, cwd)
    if ignored is True:
        return False
    if ignored is False:
        return True
    # Not a git repo, or git is missing: scan only files inside the working folder.
    absolute = os.path.abspath(path)
    base = os.path.abspath(cwd or os.getcwd())
    return absolute == base or absolute.startswith(base.rstrip("/") + "/")


def emit(reason):
    out = {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": "COG secrets-guard: " + reason,
        }
    }
    sys.stdout.write(json.dumps(out) + "\n")


def describe(hits):
    seen = []
    for name, line in hits:
        item = "%s (line %d)" % (name, line)
        if item not in seen:
            seen.append(item)
    return ", ".join(seen)


def main():
    if os.environ.get("COG_HOOKS_DISABLE") == "1":
        return
    data = json.loads(sys.stdin.read())
    tool = data.get("tool_name", "")
    tool_input = data.get("tool_input") or {}
    cwd = data.get("cwd") or os.getcwd()

    if tool == "Bash":
        command = tool_input.get("command")
        if not isinstance(command, str) or not uses_network(command):
            return
        hits = find_secrets(command)
        if hits:
            emit("this command sends data out and its text matches: %s. The value is not shown. "
                 "Pass the secret through an environment variable or a credentials file instead." % describe(hits))
        return

    if tool in ("Write", "Edit", "MultiEdit"):
        path = tool_input.get("file_path")
        if not isinstance(path, str) or not path:
            return
        if tool == "Write":
            text = tool_input.get("content")
        elif tool == "Edit":
            text = tool_input.get("new_string")
        else:
            edits = tool_input.get("edits") or []
            text = "\n".join(e.get("new_string", "") for e in edits if isinstance(e, dict))
        if not isinstance(text, str) or not text:
            return
        hits = find_secrets(text)
        if hits and should_scan_file(path, cwd):
            emit("the text for %s matches: %s. The value is not shown. Replace it with a placeholder, "
                 "or keep the real value in a file that .gitignore covers." % (os.path.basename(path), describe(hits)))


if __name__ == "__main__":
    if "--help" in sys.argv[1:] or "-h" in sys.argv[1:]:
        sys.stdout.write(__doc__)
        sys.exit(0)
    try:
        main()
    except Exception:
        pass
    sys.exit(0)
