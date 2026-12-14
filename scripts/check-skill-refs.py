#!/usr/bin/env python3
"""Report references in skill and agent files that point at nothing.

Scans .claude/skills/*/SKILL.md and .claude/agents/*.md. For each file it
extracts the repo paths, skill names (written as /name) and subagent names
that the text mentions, and lists the ones that do not exist.

The idea of a drift test between skills and the tools they name comes from
gstack's skill-bin-drift test: https://github.com/garrytan/gstack

Standard library only. Runs on Python 3.8 and later.
"""

import argparse
import fnmatch
import glob
import json
import os
import re
import sys

DEFAULT_ALLOWLIST = os.path.join("scripts", "skill-refs-allowlist.txt")

# A token needs one of these extensions, or a known top-level directory,
# before the script treats it as a path.
KNOWN_EXTENSIONS = {
    "md", "sh", "py", "json", "toml", "yml", "yaml", "tsv", "csv", "txt",
    "html", "js", "mjs", "ts", "tsx", "css", "ndjson", "jsonl", "png",
    "jpg", "jpeg", "svg", "gif", "pdf", "mdc",
}

# First path component that marks a token as a repo path even with no extension.
KNOWN_TOP_DIRS = {
    ".claude", ".agents", ".github", ".cursor-plugin", ".claude-plugin",
    ".kiro", ".gemini", "skills", "scripts", "docs", "tests",
    "00-inbox", "01-daily", "02-personal", "03-professional",
    "04-projects", "05-knowledge", "06-templates", "07-public", "08-code",
}

# Slash commands that belong to Claude Code itself, not to this repo.
BUILTIN_COMMANDS = {
    "help", "clear", "compact", "config", "context", "cost", "doctor", "init",
    "login", "logout", "memory", "model", "permissions", "review", "status",
    "mcp", "agents", "hooks", "resume", "rewind", "plan", "loop", "schedule",
    "simplify", "security-review", "code-review", "usage", "vim", "ide",
    "add-dir", "bug", "export", "statusline", "todos", "fast", "effort",
    "terminal-setup", "output-style", "pr-comments", "release-notes",
    "install-github-app", "bashes", "rename", "teleport", "ultrareview",
}

# Subagent types that Claude Code provides.
BUILTIN_AGENTS = {"general-purpose", "explore", "plan", "statusline-setup",
                  "claude-code-guide"}

PLACEHOLDER_RE = re.compile(
    r"[<>{}$|\\]|\[|\]|YYYY|MM-DD|HHMM|NNN|XXX|\bpath/to\b|\.\.\.|…|<[^>]*>"
)
INLINE_CODE_RE = re.compile(r"(`{1,2})([^`\n]+?)\1")
LINK_RE = re.compile(r"(?<!!)\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
IMAGE_LINK_RE = re.compile(r"!\[[^\]]*\]\(([^)\s]+)\)")
SUBAGENT_TYPE_RE = re.compile(r"subagent_type\W+([A-Za-z][\w-]*)")
AGENT_NAME_RE = re.compile(
    r"^(worker|brief)-[a-z][a-z0-9-]*$|^[a-z][a-z0-9]*(-[a-z0-9]+)*-"
    r"(verifier|curator|fix-agent)$|^fix-agent$"
)
PROSE_SLASH_RE = re.compile(
    r"(?:(?<=\s)|(?<=\()|(?<=\")|^)/([a-z][a-z0-9]*(?:-[a-z0-9]+)*)(?=[\s).,;:\"'`]|$)"
)
SLASH_TOKEN_RE = re.compile(r"^/([a-z][a-z0-9]*(?:-[a-z0-9]+)*)$")
EXT_RE = re.compile(r"^[^/]*[^/.]\.([A-Za-z0-9]{1,6})$")


def repo_root_default():
    here = os.path.dirname(os.path.abspath(__file__))
    return os.path.dirname(here)


def read_text(path):
    with open(path, "r", encoding="utf-8", errors="replace") as handle:
        return handle.read()


def frontmatter_name(text):
    if not text.startswith("---"):
        return None
    end = text.find("\n---", 3)
    if end == -1:
        return None
    for line in text[3:end].splitlines():
        match = re.match(r"^name:\s*['\"]?([\w.-]+)['\"]?\s*$", line)
        if match:
            return match.group(1)
    return None


class Repo:
    """What exists in the repo: files, skill names, agent names."""

    def __init__(self, root):
        self.root = root
        self.basenames = set()
        self.skills = set()
        self.agents = set(BUILTIN_AGENTS)
        self.commands = set()
        self._index()

    def _index(self):
        skip = {".git", "node_modules", ".venv", "__pycache__"}
        for dirpath, dirnames, filenames in os.walk(self.root):
            dirnames[:] = [d for d in dirnames if d not in skip]
            for name in filenames:
                self.basenames.add(name)
        for base in (os.path.join(self.root, ".claude", "skills"),
                     os.path.join(self.root, "skills")):
            if not os.path.isdir(base):
                continue
            for entry in os.listdir(base):
                skill_file = os.path.join(base, entry, "SKILL.md")
                if os.path.isfile(skill_file):
                    self.skills.add(entry)
                    declared = frontmatter_name(read_text(skill_file))
                    if declared:
                        self.skills.add(declared)
        agent_dir = os.path.join(self.root, ".claude", "agents")
        if os.path.isdir(agent_dir):
            for entry in os.listdir(agent_dir):
                if entry.endswith(".md"):
                    self.agents.add(entry[:-3].lower())
                    declared = frontmatter_name(
                        read_text(os.path.join(agent_dir, entry)))
                    if declared:
                        self.agents.add(declared.lower())
        cmd_dir = os.path.join(self.root, ".claude", "commands")
        if os.path.isdir(cmd_dir):
            for entry in os.listdir(cmd_dir):
                if entry.endswith(".md"):
                    self.commands.add(entry[:-3])

    def path_exists(self, token, source_file):
        """True if the token resolves to a file or directory."""
        trailing_slash = token.endswith("/")
        clean = token.rstrip("/")
        source_dir = os.path.dirname(source_file)
        candidates = [
            os.path.join(self.root, clean),
            os.path.join(source_dir, clean),
            os.path.join(self.root, ".claude", clean),
            os.path.join(self.root, ".claude", "skills", clean),
        ]
        for candidate in candidates:
            if "*" in clean or "?" in clean:
                if glob.glob(candidate):
                    return True
            elif os.path.exists(candidate):
                if not trailing_slash or os.path.isdir(candidate):
                    return True
        if "/" not in clean and "*" not in clean and not trailing_slash:
            return clean in self.basenames
        return False


def load_allowlist(path):
    patterns = []
    if not path or not os.path.isfile(path):
        return patterns
    for raw in read_text(path).splitlines():
        line = raw.split("#", 1)[0].strip()
        if line:
            patterns.append(line)
    return patterns


def allowed(token, patterns):
    norm = token[2:] if token.startswith("./") else token
    base = os.path.basename(norm.rstrip("/"))
    for pattern in patterns:
        if pattern.endswith("/"):
            if norm.startswith(pattern) or (norm + "/") == pattern:
                return True
        if fnmatch.fnmatchcase(norm, pattern):
            return True
        if "/" not in pattern and fnmatch.fnmatchcase(base, pattern):
            return True
    return False


def clean_token(raw):
    token = raw.strip().strip("\"'`,;()")
    token = token.rstrip(".:")
    if "=" in token and not token.startswith(("http", "/")):
        token = token.split("=", 1)[1].strip("\"'")
    token = token.split("#", 1)[0]
    # file.md:12 or file.md:12-14
    token = re.sub(r"(\.[A-Za-z0-9]{1,6}):\d+(?:-\d+)?$", r"\1", token)
    return token


SCRIPT_EXTENSIONS = {"sh", "py", "toml", "tsv"}
SKILL_LOCAL_DIRS = {"references", "scripts", "assets", "templates", "blocks",
                    "lib", "agents", "examples"}


def looks_like_path(token, skill_names=(), from_link=False):
    """Apply the low false-positive rule.

    A token counts as a repo path when it starts with a known top-level
    directory, or when it has a file extension and one of these holds:
    it is a link target, it names a script or config file, it is an
    all-caps markdown name, or it starts with a skill name or a skill-local
    directory such as references/. Bare example names such as notes.md or
    hero-card.png are left alone.
    """
    if not token or " " in token:
        return False
    if token.startswith(("http://", "https://", "mailto:", "/", "~", "@", "-", "$")):
        return False
    if "://" in token or PLACEHOLDER_RE.search(token):
        return False
    norm = token[2:] if token.startswith("./") else token
    first = norm.split("/", 1)[0]
    if first in KNOWN_TOP_DIRS and ("/" in norm or first == norm):
        return True
    base = os.path.basename(norm.rstrip("/"))
    if base.startswith("."):
        return False
    match = EXT_RE.match(base)
    if not match or match.group(1).lower() not in KNOWN_EXTENSIONS:
        return False
    ext = match.group(1).lower()
    if from_link:
        return True
    if "/" in norm:
        return first in skill_names or first in SKILL_LOCAL_DIRS
    if ext in SCRIPT_EXTENSIONS:
        return True
    stem = base[: -(len(ext) + 1)]
    return ext == "md" and stem.upper() == stem and any(c.isalpha() for c in stem)


class Finding(dict):
    pass


def scan_file(repo, path, patterns):
    findings = []
    rel = os.path.relpath(path, repo.root).replace(os.sep, "/")
    text = read_text(path)
    in_fence = False
    fence_marker = ""
    seen = set()

    def report(kind, token, line_no):
        key = (kind, token, line_no)
        if key in seen:
            return
        seen.add(key)
        findings.append(Finding(file=rel, line=line_no, kind=kind, token=token))

    def check_path(raw, line_no, from_link=False):
        token = clean_token(raw)
        if from_link and token.startswith("#"):
            return
        if not looks_like_path(token, repo.skills, from_link):
            return
        if token.startswith("./"):
            token = token[2:]
        if allowed(token, patterns):
            return
        if repo.path_exists(token, path):
            return
        report("path", token, line_no)

    def check_slash(name, line_no):
        token = "/" + name
        if allowed(token, patterns):
            return
        if (name in repo.skills or name in repo.commands
                or name in BUILTIN_COMMANDS):
            return
        report("skill", token, line_no)

    def check_agent(name, line_no):
        if name.lower() in repo.agents or name in repo.skills:
            return
        if allowed(name, patterns):
            return
        report("agent", name, line_no)

    for line_no, line in enumerate(text.splitlines(), start=1):
        stripped = line.strip()
        fence = re.match(r"^(`{3,}|~{3,})", stripped)
        if fence:
            if not in_fence:
                in_fence = True
                fence_marker = fence.group(1)[0]
            elif stripped.startswith(fence_marker * 3):
                in_fence = False
            continue
        if in_fence:
            # Code blocks hold examples. Check only tokens that begin with a
            # known top-level directory, which are real repo paths.
            for raw in re.split(r"\s+", line):
                token = clean_token(raw)
                first = token.split("/", 1)[0]
                if "/" in token and first in KNOWN_TOP_DIRS:
                    check_path(raw, line_no)
            continue

        for match in SUBAGENT_TYPE_RE.finditer(line):
            name = match.group(1)
            if name.lower() not in BUILTIN_AGENTS:
                check_agent(name, line_no)

        # Markdown links.
        for match in LINK_RE.finditer(line):
            target = match.group(1)
            if target.startswith(("http://", "https://", "mailto:", "#")):
                continue
            check_path(target, line_no, from_link=True)
        for match in IMAGE_LINK_RE.finditer(line):
            target = match.group(1)
            if not target.startswith(("http://", "https://", "data:")):
                check_path(target, line_no, from_link=True)

        # Inline code spans.
        for match in INLINE_CODE_RE.finditer(line):
            span = match.group(2).strip()
            first_word = span.split(None, 1)[0] if span else ""
            slash = SLASH_TOKEN_RE.match(first_word)
            if slash and (len(span.split()) == 1 or span.startswith("/")):
                check_slash(slash.group(1), line_no)
                continue
            if AGENT_NAME_RE.match(span):
                check_agent(span, line_no)
                continue
            for raw in span.split():
                check_path(raw, line_no)

        # Slash commands written in prose.
        prose = INLINE_CODE_RE.sub(" ", line)
        prose = LINK_RE.sub(" ", prose)
        prose = re.sub(r"https?://\S+", " ", prose)
        for match in PROSE_SLASH_RE.finditer(prose):
            check_slash(match.group(1), line_no)

    return findings


def target_files(root):
    files = []
    skills = os.path.join(root, ".claude", "skills")
    if os.path.isdir(skills):
        for entry in sorted(os.listdir(skills)):
            candidate = os.path.join(skills, entry, "SKILL.md")
            if os.path.isfile(candidate):
                files.append(candidate)
    agents = os.path.join(root, ".claude", "agents")
    if os.path.isdir(agents):
        for entry in sorted(os.listdir(agents)):
            if entry.endswith(".md"):
                files.append(os.path.join(agents, entry))
    return files


def build_parser():
    parser = argparse.ArgumentParser(
        prog="check-skill-refs.py",
        description=(
            "List repo paths, /skill names and subagent names that skill and "
            "agent files mention but that do not exist. Scans "
            ".claude/skills/*/SKILL.md and .claude/agents/*.md. Fenced code "
            "blocks are checked only for tokens that start with a known "
            "top-level directory."
        ),
    )
    parser.add_argument("--root", default=repo_root_default(),
                        help="repo root (default: the parent of scripts/)")
    parser.add_argument("--allowlist", default=None,
                        help="allowlist file (default: "
                             "scripts/skill-refs-allowlist.txt under --root)")
    parser.add_argument("--strict", action="store_true",
                        help="exit 1 when any reference is missing")
    parser.add_argument("--json", action="store_true",
                        help="print findings as JSON")
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    root = os.path.abspath(args.root)
    allowlist_path = args.allowlist or os.path.join(root, DEFAULT_ALLOWLIST)
    patterns = load_allowlist(allowlist_path)
    repo = Repo(root)
    files = target_files(root)
    findings = []
    for path in files:
        findings.extend(scan_file(repo, path, patterns))

    if args.json:
        print(json.dumps({"files_scanned": len(files),
                          "missing": findings}, indent=2))
    else:
        for item in findings:
            print("%s:%d: missing %s: %s" % (
                item["file"], item["line"], item["kind"], item["token"]))
        print("%d file(s) scanned, %d missing reference(s)." % (
            len(files), len(findings)))
    if args.strict and findings:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
