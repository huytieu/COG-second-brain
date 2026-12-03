#!/usr/bin/env python3
"""COG safety gate: a PreToolUse hook for the Bash tool.

Reads the hook JSON on stdin. Prints a permission decision on stdout when the
command is risky, and prints nothing when it is not.

  deny  rm -r on /, ~, $HOME, a system folder, a variable-only target, or a
        vault content folder (00-inbox to 06-templates)
  ask   git push --force, git reset --hard, git clean -f, drop database,
        curl or wget piped to a shell
  (no output) everything else, so the normal Claude Code permission rules apply

The hook fails open. Any internal error ends in exit 0 with no output.
It is a best-effort guard against mistakes, not a security boundary.
Set COG_HOOKS_DISABLE=1 to switch it off for one session.

Idea credit: the two-tier ask and deny design follows the "careful" guard in
https://github.com/garrytan/gstack. This file is original code.
"""
import json
import os
import re
import shlex
import sys

VAULT_DIRS = (
    "00-inbox", "01-daily", "02-personal", "03-professional",
    "04-projects", "05-knowledge", "06-templates",
)
SYSTEM_DIRS = (
    "/bin", "/boot", "/dev", "/etc", "/lib", "/opt", "/sbin", "/usr", "/var",
    "/System", "/Library", "/Applications", "/Users", "/home", "/private",
)
SHELLS = ("sh", "bash", "zsh", "dash", "ksh", "fish")
INTERPRETERS = ("python", "python3", "perl", "ruby", "node")
FETCHERS = ("curl", "wget")
QUIET_PROGRAMS = ("echo", "printf", "grep", "rg", "egrep", "fgrep", "man", "which", "type")
ENV_ASSIGN = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")
VAR_ONLY = re.compile(r"^\$\{?[A-Za-z_][A-Za-z0-9_]*\}?(/\*?)?$")
MAX_DEPTH = 5

RANK = {"allow": 0, "ask": 1, "deny": 2}


def merge(current, new):
    """Keep the stricter of two (decision, reason) pairs."""
    if RANK[new[0]] > RANK[current[0]]:
        return new
    return current


def strip_heredoc_bodies(cmd):
    pattern = re.compile(
        r"(<<-?\s*['\"]?(\w+)['\"]?[^\n]*\n).*?\n[ \t]*\2[ \t]*(?=\n|$)", re.S)
    return pattern.sub(r"\1", cmd)


def split_segments(cmd):
    """Split a shell line into (operator, text) pairs. Quote aware."""
    segs = []
    buf = []
    op = ""
    quote = None
    depth = 0
    i = 0
    n = len(cmd)

    def flush(next_op):
        text = "".join(buf).strip()
        if text:
            segs.append((op, text))
        del buf[:]
        return next_op

    while i < n:
        c = cmd[i]
        if quote == "'":
            buf.append(c)
            if c == "'":
                quote = None
            i += 1
            continue
        if quote == '"':
            if c == "\\" and i + 1 < n:
                buf.append(cmd[i:i + 2])
                i += 2
                continue
            if c == '"':
                quote = None
            buf.append(c)
            i += 1
            continue
        if c == "\\" and i + 1 < n:
            buf.append(cmd[i:i + 2])
            i += 2
            continue
        if c in ("'", '"'):
            quote = c
            buf.append(c)
            i += 1
            continue
        if c == "$" and i + 1 < n and cmd[i + 1] == "(":
            depth += 1
            buf.append("$(")
            i += 2
            continue
        if depth > 0:
            if c == "(":
                depth += 1
            elif c == ")":
                depth -= 1
            buf.append(c)
            i += 1
            continue
        if c == "#" and (not buf or buf[-1].isspace()):
            while i < n and cmd[i] != "\n":
                i += 1
            continue
        two = cmd[i:i + 2]
        if two in ("&&", "||", "|&"):
            op = flush(two)
            i += 2
            continue
        if c in ";|\n":
            op = flush(c)
            i += 1
            continue
        if c == "&":
            prev = buf[-1] if buf else ""
            nxt = cmd[i + 1] if i + 1 < n else ""
            if prev.endswith((">", "<")) or nxt == ">":
                buf.append(c)
                i += 1
                continue
            op = flush("&")
            i += 1
            continue
        buf.append(c)
        i += 1
    flush("")
    return segs


def substitutions(text):
    """Return the inner text of $(...) and backtick substitutions."""
    found = []
    i = 0
    n = len(text)
    in_single = False
    while i < n:
        c = text[i]
        if c == "'":
            in_single = not in_single
        elif not in_single and c == "$" and i + 1 < n and text[i + 1] == "(":
            depth = 1
            j = i + 2
            while j < n and depth:
                if text[j] == "(":
                    depth += 1
                elif text[j] == ")":
                    depth -= 1
                j += 1
            found.append(text[i + 2:j - 1])
            i = j
            continue
        elif not in_single and c == "`":
            j = text.find("`", i + 1)
            if j > i:
                found.append(text[i + 1:j])
                i = j + 1
                continue
        i += 1
    return found


def tokens_of(text):
    text = text.strip().lstrip("({ \t")
    try:
        return shlex.split(text)
    except ValueError:
        return text.split()


def unwrap(tokens):
    """Drop env assignments and wrapper commands. Return the real command tokens."""
    toks = list(tokens)
    for _ in range(10):
        while toks and ENV_ASSIGN.match(toks[0]):
            toks.pop(0)
        if not toks:
            return toks
        prog = os.path.basename(toks[0])
        if prog in ("sudo", "doas"):
            toks.pop(0)
            while toks and toks[0].startswith("-"):
                opt = toks.pop(0)
                if opt in ("-u", "-g", "-C", "-h", "-p", "-r", "-t", "-U") and toks:
                    toks.pop(0)
            continue
        if prog == "env":
            toks.pop(0)
            while toks and (toks[0].startswith("-") or ENV_ASSIGN.match(toks[0])):
                toks.pop(0)
            continue
        if prog in ("command", "builtin", "exec", "time", "nohup", "xargs"):
            toks.pop(0)
            while toks and toks[0].startswith("-"):
                toks.pop(0)
            continue
        if prog in ("nice", "ionice", "stdbuf"):
            toks.pop(0)
            while toks and toks[0].startswith("-"):
                opt = toks.pop(0)
                if opt in ("-n", "-c", "-i", "-o", "-e") and toks and not toks[0].startswith("-"):
                    toks.pop(0)
            continue
        if prog == "timeout":
            toks.pop(0)
            while toks and toks[0].startswith("-"):
                toks.pop(0)
            if toks:
                toks.pop(0)
            continue
        break
    return toks


def is_redirect(tok):
    return bool(re.match(r"^\d*[<>]", tok))


def check_rm_target(target, cwd):
    """Return a reason string when an rm -r target is not allowed."""
    home = os.environ.get("HOME") or os.path.expanduser("~")
    home = os.path.normpath(home)
    if ":?" in target:
        # ${VAR:?} aborts when the variable is empty, which is the safe idiom.
        return None
    bare = re.sub(r"^\$\{?HOME\}?", "~", target)
    if VAR_ONLY.match(target) and not bare.startswith("~"):
        return "rm -r on a variable-only target (%s). An empty variable would widen it." % target
    expanded = bare
    if expanded == "~" or expanded.startswith("~/"):
        expanded = home + expanded[1:]
    expanded = re.sub(r"/+", "/", expanded)
    glob = False
    if expanded.endswith("/*"):
        glob = True
        expanded = expanded[:-2]
    elif expanded.endswith("/."):
        expanded = expanded[:-2]
    expanded = expanded.rstrip("/")
    if expanded == "" and (target.startswith("/") or glob):
        return "rm -r on the filesystem root"
    path = os.path.normpath(expanded) if expanded else ""
    if path == "/":
        return "rm -r on the filesystem root"
    if path == home or re.match(r"^/(Users|home)/[^/]+$", path):
        return "rm -r on a home folder"
    if path in SYSTEM_DIRS:
        return "rm -r on a system folder (%s)" % path
    if path and os.path.basename(path) in VAULT_DIRS:
        return "rm -r on the vault content folder %s" % os.path.basename(path)
    if target in ("*", "./*") and cwd:
        try:
            if any(os.path.isdir(os.path.join(cwd, d)) for d in VAULT_DIRS):
                return "rm -r on a glob that covers the vault content folders"
        except OSError:
            pass
    return None


def check_rm(args, cwd):
    recursive = False
    targets = []
    end_of_opts = False
    skip_next = False
    for tok in args:
        if skip_next:
            skip_next = False
            continue
        if is_redirect(tok):
            skip_next = tok in (">", ">>", "<", "2>", "&>")
            continue
        if not end_of_opts and tok == "--":
            end_of_opts = True
            continue
        if not end_of_opts and tok.startswith("--"):
            if tok == "--recursive":
                recursive = True
            if tok == "--no-preserve-root":
                return ("deny", "rm with --no-preserve-root")
            continue
        if not end_of_opts and tok.startswith("-") and len(tok) > 1:
            if "r" in tok[1:] or "R" in tok[1:]:
                recursive = True
            continue
        targets.append(tok)
    if not recursive:
        return ("allow", "")
    for target in targets:
        reason = check_rm_target(target, cwd)
        if reason:
            return ("deny", reason)
    return ("allow", "")


def git_subcommand(args):
    """Return (subcommand, rest) after the global git options."""
    i = 0
    while i < len(args):
        tok = args[i]
        if tok in ("-C", "-c", "--git-dir", "--work-tree", "--namespace", "--exec-path") and i + 1 < len(args):
            i += 2
            continue
        if tok.startswith("-"):
            i += 1
            continue
        return tok, args[i + 1:]
    return "", []


def check_git(args):
    sub, rest = git_subcommand(args)
    if sub == "push":
        for tok in rest:
            if tok in ("--force", "--force-with-lease", "--force-if-includes") or tok.startswith("--force-with-lease="):
                return ("ask", "git push with force rewrites remote history")
            if re.match(r"^-[A-Za-z]*f[A-Za-z]*$", tok):
                return ("ask", "git push with force rewrites remote history")
    elif sub == "reset":
        if "--hard" in rest:
            return ("ask", "git reset --hard discards uncommitted work")
    elif sub == "clean":
        dry = any(t == "--dry-run" or re.match(r"^-[A-Za-z]*n[A-Za-z]*$", t) for t in rest)
        force = any(t == "--force" or re.match(r"^-[A-Za-z]*f[A-Za-z]*$", t) for t in rest)
        if force and not dry:
            return ("ask", "git clean -f deletes untracked files for good")
    return ("allow", "")


def check_segments(cmd, cwd, depth):
    result = ("allow", "")
    if depth > MAX_DEPTH:
        return result
    cmd = strip_heredoc_bodies(cmd)
    pipeline = []
    for op, text in split_segments(cmd):
        if op not in ("|", "|&"):
            pipeline = []
        for inner in substitutions(text):
            result = merge(result, check_segments(inner, cwd, depth + 1))
        toks = unwrap(tokens_of(text))
        if not toks:
            continue
        prog = os.path.basename(toks[0])
        args = toks[1:]
        quiet = prog in QUIET_PROGRAMS or (prog == "git" and git_subcommand(args)[0] in ("commit", "log", "tag", "notes"))

        if prog in SHELLS or prog in INTERPRETERS:
            if op in ("|", "|&") and any(p in FETCHERS for p in pipeline):
                result = merge(result, ("ask", "a download is piped into %s" % prog))
            for i, tok in enumerate(args):
                if tok.startswith("-") and not tok.startswith("--") and "c" in tok[1:] and i + 1 < len(args):
                    result = merge(result, check_segments(args[i + 1], cwd, depth + 1))
                    if re.search(r"\$\(\s*(curl|wget)\b|`\s*(curl|wget)\b", args[i + 1]):
                        result = merge(result, ("ask", "a download is run through %s -c" % prog))
                    break
            if any(re.match(r"^<\(\s*(curl|wget)\b", a) for a in args):
                result = merge(result, ("ask", "a download is run through process substitution"))
        if prog == "eval":
            result = merge(result, check_segments(" ".join(args), cwd, depth + 1))
        if prog == "rm":
            result = merge(result, check_rm(args, cwd))
        elif prog == "git":
            result = merge(result, check_git(args))
        if not quiet and re.search(r"\bdrop\s+(database|schema)\b", text, re.I):
            result = merge(result, ("ask", "SQL drop database or schema"))
        pipeline.append(prog)
    return result


def emit(decision, reason):
    out = {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": decision,
            "permissionDecisionReason": "COG safety-gate: " + reason,
        }
    }
    sys.stdout.write(json.dumps(out) + "\n")


def main():
    if os.environ.get("COG_HOOKS_DISABLE") == "1":
        return
    data = json.loads(sys.stdin.read())
    tool_input = data.get("tool_input") or {}
    if data.get("tool_name", "Bash") != "Bash":
        return
    cmd = tool_input.get("command")
    if not isinstance(cmd, str) or not cmd.strip():
        return
    decision, reason = check_segments(cmd, data.get("cwd") or os.getcwd(), 0)
    if decision != "allow":
        emit(decision, reason)


if __name__ == "__main__":
    if "--help" in sys.argv[1:] or "-h" in sys.argv[1:]:
        sys.stdout.write(__doc__)
        sys.exit(0)
    try:
        main()
    except Exception:
        pass
    sys.exit(0)
