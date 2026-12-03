#!/usr/bin/env python3
"""Estimate the context cost of a COG vault.

Two layers are measured:

  always-loaded  CLAUDE.md, AGENTS.md, GEMINI.md, .cursorrules (when present)
                 plus the frontmatter name and description of every skill.
                 An agent pays this cost at the start of every session.
  on trigger     The body of each SKILL.md. An agent pays this cost only
                 when the skill runs.

Tokens are an estimate: characters divided by 4, rounded up. A real
tokenizer gives different counts, and the gap can reach tens of percent per
file. Use the numbers to compare files and to catch growth, not to bill.

Standard library only. Python 3.8 or later.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import sys

ESTIMATE_NOTE = (
    "Tokens are estimated as characters divided by 4, rounded up. "
    "A real tokenizer gives different counts, and the gap can reach tens of "
    "percent per file. Compare rows with each other; do not treat them as a bill."
)

GENERATED_HEADER = (
    "<!-- GENERATED FILE. Do not edit by hand. "
    "Regenerate with: python3 scripts/context-bill.py --write docs/context-bill.md -->"
)

ALWAYS_FILES = ["CLAUDE.md", "AGENTS.md", "GEMINI.md", ".cursorrules"]
DEFAULT_SKILLS_DIRS = [os.path.join(".claude", "skills"), "skills"]


# ---------------------------------------------------------------- estimates


def estimate_tokens(text: str) -> int:
    """Return the estimated token count for text: ceil(characters / 4)."""
    if not text:
        return 0
    return int(math.ceil(len(text) / 4.0))


def read_text(path: str) -> str:
    with open(path, "r", encoding="utf-8", errors="replace") as handle:
        text = handle.read()
    if text.startswith("﻿"):
        text = text[1:]
    return text.replace("\r\n", "\n").replace("\r", "\n")


# -------------------------------------------------------------- frontmatter

_KEY_RE = re.compile(r"^([A-Za-z0-9_-]+):[ \t]*(.*)$")


def split_frontmatter(text: str):
    """Return (frontmatter_lines, body). Frontmatter is empty when absent."""
    lines = text.split("\n")
    if not lines or lines[0].strip() != "---":
        return [], text
    for index in range(1, len(lines)):
        if lines[index].strip() == "---":
            body = "\n".join(lines[index + 1:])
            return lines[1:index], body
    return [], text


def _unquote(value: str) -> str:
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
        return value[1:-1]
    return value


def parse_frontmatter(lines):
    """Parse top-level scalar keys from frontmatter lines.

    Handles plain, quoted, folded (>) and literal (|) scalars, and plain
    scalars continued on indented lines. Lists and maps come back as raw text.
    """
    result = {}
    index = 0
    while index < len(lines):
        match = _KEY_RE.match(lines[index])
        if not match:
            index += 1
            continue
        key, raw = match.group(1), match.group(2).strip()
        index += 1
        block = []
        while index < len(lines) and (
            lines[index].startswith((" ", "\t")) or lines[index].strip() == ""
        ):
            block.append(lines[index])
            index += 1
        while block and block[-1].strip() == "":
            block.pop()
        indicator = raw.split("#")[0].strip() if raw[:1] in (">", "|") else ""
        if indicator[:1] == ">":
            value = " ".join(part.strip() for part in block if part.strip())
        elif indicator[:1] == "|":
            value = "\n".join(part.strip() for part in block)
        elif raw == "":
            value = " ".join(part.strip() for part in block if part.strip())
        else:
            tail = " ".join(part.strip() for part in block if part.strip())
            value = _unquote(raw) + ((" " + tail) if tail else "")
        result[key] = value
    return result


# ------------------------------------------------------------------ gather


def _rel(root: str, path: str) -> str:
    return os.path.relpath(path, root).replace(os.sep, "/")


def find_skills_dir(root: str, explicit):
    if explicit:
        path = explicit if os.path.isabs(explicit) else os.path.join(root, explicit)
        return path if os.path.isdir(path) else None
    for candidate in DEFAULT_SKILLS_DIRS:
        path = os.path.join(root, candidate)
        if os.path.isdir(path):
            return path
    return None


def collect_always_files(root: str):
    rows = []
    for name in ALWAYS_FILES:
        path = os.path.join(root, name)
        if os.path.isfile(path):
            text = read_text(path)
            rows.append(
                {
                    "kind": "file",
                    "name": name,
                    "path": name,
                    "chars": len(text),
                    "tokens": estimate_tokens(text),
                }
            )
    return rows


def collect_skills(root: str, skills_dir):
    skills = []
    if not skills_dir:
        return skills
    for entry in sorted(os.listdir(skills_dir)):
        skill_file = os.path.join(skills_dir, entry, "SKILL.md")
        if not os.path.isfile(skill_file):
            continue
        text = read_text(skill_file)
        front_lines, body = split_frontmatter(text)
        fields = parse_frontmatter(front_lines)
        name = fields.get("name") or entry
        description = fields.get("description", "")
        front_chars = len(name) + len(description)
        extra_chars = 0
        extra_files = 0
        skill_root = os.path.join(skills_dir, entry)
        for folder, _dirs, files in os.walk(skill_root):
            for filename in files:
                full = os.path.join(folder, filename)
                if full == skill_file:
                    continue
                if not filename.lower().endswith((".md", ".txt", ".py", ".sh", ".json", ".yaml", ".yml", ".toml")):
                    continue
                extra_files += 1
                extra_chars += len(read_text(full))
        front_tokens = int(math.ceil(front_chars / 4.0)) if front_chars else 0
        body_tokens = estimate_tokens(body)
        skills.append(
            {
                "name": name,
                "path": _rel(root, skill_file),
                "description_chars": len(description),
                "frontmatter_tokens": front_tokens,
                "body_tokens": body_tokens,
                "invoked_tokens": front_tokens + body_tokens,
                "on_demand_files": extra_files,
                "on_demand_tokens": int(math.ceil(extra_chars / 4.0)) if extra_chars else 0,
            }
        )
    return skills


def build_bill(root: str, skills_dir_arg=None):
    skills_dir = find_skills_dir(root, skills_dir_arg)
    files = collect_always_files(root)
    skills = collect_skills(root, skills_dir)
    files.sort(key=lambda row: (-row["tokens"], row["name"]))
    skills_by_body = sorted(skills, key=lambda row: (-row["body_tokens"], row["name"]))
    catalog_tokens = sum(row["frontmatter_tokens"] for row in skills)
    files_tokens = sum(row["tokens"] for row in files)
    return {
        "estimate": "characters / 4, rounded up",
        "note": ESTIMATE_NOTE,
        "skills_dir": _rel(root, skills_dir) if skills_dir else None,
        "always_loaded": {
            "files": files,
            "files_tokens": files_tokens,
            "skill_catalog_tokens": catalog_tokens,
            "total_tokens": files_tokens + catalog_tokens,
        },
        "skills": skills_by_body,
        "totals": {
            "skill_count": len(skills),
            "all_skill_bodies_tokens": sum(row["body_tokens"] for row in skills),
        },
    }


# ------------------------------------------------------------------ render


def _fmt(number: int) -> str:
    return "{:,}".format(number)


def render_markdown(bill: dict) -> str:
    always = bill["always_loaded"]
    lines = []
    lines.append("# Context bill")
    lines.append("")
    lines.append(bill["note"])
    lines.append("")
    lines.append("## Always-loaded layer")
    lines.append("")
    lines.append(
        "An agent loads these at session start. Rows are sorted by estimated tokens, highest first. "
        "The total adds every file; one host usually loads only its own instruction file, "
        "so read the total as an upper bound."
    )
    lines.append("")
    lines.append("| Item | Kind | Tokens |")
    lines.append("| --- | --- | ---: |")
    rows = [
        (row["name"], "instruction file", row["tokens"]) for row in always["files"]
    ]
    rows.append(
        (
            "Skill catalog (%d names and descriptions)" % bill["totals"]["skill_count"],
            "frontmatter",
            always["skill_catalog_tokens"],
        )
    )
    rows.sort(key=lambda item: (-item[2], item[0]))
    for name, kind, tokens in rows:
        lines.append("| %s | %s | %s |" % (name, kind, _fmt(tokens)))
    lines.append("| **Total** | | **%s** |" % _fmt(always["total_tokens"]))
    lines.append("")
    lines.append("## Skills")
    lines.append("")
    lines.append(
        "Frontmatter is the name plus description, loaded every session. "
        "Body is the SKILL.md text after the frontmatter, loaded when the skill triggers. "
        "Extra files are references and scripts inside the skill folder, read only on demand. "
        "Rows are sorted by body tokens, highest first."
    )
    lines.append("")
    lines.append("| Skill | Frontmatter | Body | Invoked | Extra files | Extra tokens |")
    lines.append("| --- | ---: | ---: | ---: | ---: | ---: |")
    for row in bill["skills"]:
        lines.append(
            "| %s | %s | %s | %s | %d | %s |"
            % (
                row["name"],
                _fmt(row["frontmatter_tokens"]),
                _fmt(row["body_tokens"]),
                _fmt(row["invoked_tokens"]),
                row["on_demand_files"],
                _fmt(row["on_demand_tokens"]),
            )
        )
    lines.append(
        "| **Total (%d skills)** | **%s** | **%s** | | | |"
        % (
            bill["totals"]["skill_count"],
            _fmt(always["skill_catalog_tokens"]),
            _fmt(bill["totals"]["all_skill_bodies_tokens"]),
        )
    )
    lines.append("")
    return "\n".join(lines)


def render_json(bill: dict) -> str:
    return json.dumps(bill, indent=2, sort_keys=True) + "\n"


# ------------------------------------------------------------------- check


BUDGET_FILE = os.path.join("scripts", "context-budget.txt")


def read_budget_file(root):
    """Return (max_always, max_skill) from scripts/context-budget.txt, or (None, None).

    The file has lines like `max-always 29400`.
    """
    path = os.path.join(root, BUDGET_FILE)
    if not os.path.isfile(path):
        return None, None
    found = {}
    with open(path, "r", encoding="utf-8", errors="replace") as handle:
        for line in handle:
            parts = line.split()
            if len(parts) == 2 and parts[0] in ("max-always", "max-skill") and parts[1].isdigit():
                found[parts[0]] = int(parts[1])
    return found.get("max-always"), found.get("max-skill")


def run_check(bill: dict, max_always, max_skill):
    """Return (ok, message_lines)."""
    messages = []
    ok = True
    always = bill["always_loaded"]
    if max_always is not None:
        total = always["total_tokens"]
        if total > max_always:
            ok = False
            messages.append(
                "OVER BUDGET always-loaded: %s tokens, limit %s (over by %s)"
                % (_fmt(total), _fmt(max_always), _fmt(total - max_always))
            )
            items = [(row["name"], row["tokens"]) for row in always["files"]]
            items.append(
                ("skill catalog (%d descriptions)" % bill["totals"]["skill_count"],
                 always["skill_catalog_tokens"])
            )
            items.sort(key=lambda item: (-item[1], item[0]))
            for name, tokens in items:
                messages.append("  offender: %s, %s tokens" % (name, _fmt(tokens)))
            top = sorted(
                bill["skills"], key=lambda row: (-row["frontmatter_tokens"], row["name"])
            )[:5]
            for row in top:
                messages.append(
                    "  largest description: %s, %s tokens (%s)"
                    % (row["name"], _fmt(row["frontmatter_tokens"]), row["path"])
                )
        else:
            messages.append(
                "ok always-loaded: %s tokens, limit %s" % (_fmt(total), _fmt(max_always))
            )
    if max_skill is not None:
        offenders = [row for row in bill["skills"] if row["body_tokens"] > max_skill]
        if offenders:
            ok = False
            messages.append(
                "OVER BUDGET skill body: %d skill(s) above %s tokens"
                % (len(offenders), _fmt(max_skill))
            )
            for row in offenders:
                messages.append(
                    "  offender: %s, %s tokens, over by %s (%s)"
                    % (
                        row["name"],
                        _fmt(row["body_tokens"]),
                        _fmt(row["body_tokens"] - max_skill),
                        row["path"],
                    )
                )
        else:
            messages.append("ok skill bodies: all at or below %s tokens" % _fmt(max_skill))
    return ok, messages


# --------------------------------------------------------------------- cli


def default_root() -> str:
    here = os.path.dirname(os.path.abspath(__file__))
    return os.path.dirname(here)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="context-bill.py",
        description=(
            "Estimate the context cost of a COG vault: the always-loaded layer "
            "(instruction files plus skill frontmatter) and each skill body. "
            "Tokens are characters divided by 4, an estimate."
        ),
        epilog=(
            "Exit codes: 0 ok, 1 over budget (--check), 2 usage error. "
            "Relative --write and --skills-dir paths resolve against --root."
        ),
    )
    parser.add_argument("--root", default=None, help="vault root (default: the repository containing this script)")
    parser.add_argument("--skills-dir", default=None, help="skills folder (default: .claude/skills, then skills)")
    parser.add_argument("--format", choices=["md", "json"], default="md", help="output format (default: md)")
    parser.add_argument("--write", metavar="PATH", default=None,
                        help="write the markdown table to PATH with a generated-file header")
    parser.add_argument("--check", action="store_true",
                        help="exit 1 when a budget is exceeded; uses --max-always and --max-skill, "
                             "or scripts/context-budget.txt when neither is given")
    parser.add_argument("--max-always", type=int, default=None, metavar="N",
                        help="most tokens the always-loaded layer may use")
    parser.add_argument("--max-skill", type=int, default=None, metavar="N",
                        help="most tokens one skill body may use")
    return parser


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    root = os.path.abspath(args.root) if args.root else default_root()
    if not os.path.isdir(root):
        parser.error("root is not a directory: %s" % root)
    if args.check and args.max_always is None and args.max_skill is None:
        args.max_always, args.max_skill = read_budget_file(root)
        if args.max_always is None and args.max_skill is None:
            parser.error("--check needs --max-always, --max-skill, or both "
                         "(or a %s file under the root)" % BUDGET_FILE.replace(os.sep, "/"))
    for name, value in (("--max-always", args.max_always), ("--max-skill", args.max_skill)):
        if value is not None and value < 0:
            parser.error("%s must not be negative" % name)

    bill = build_bill(root, args.skills_dir)

    if args.write:
        target = args.write if os.path.isabs(args.write) else os.path.join(root, args.write)
        parent = os.path.dirname(target)
        if parent and not os.path.isdir(parent):
            os.makedirs(parent)
        with open(target, "w", encoding="utf-8") as handle:
            handle.write(GENERATED_HEADER + "\n\n" + render_markdown(bill))

    if args.check:
        ok, messages = run_check(bill, args.max_always, args.max_skill)
        sys.stdout.write("\n".join(messages) + "\n")
        return 0 if ok else 1

    if not args.write:
        sys.stdout.write(render_json(bill) if args.format == "json" else render_markdown(bill))
    elif args.format == "json":
        sys.stdout.write(render_json(bill))
    return 0


if __name__ == "__main__":
    sys.exit(main())
