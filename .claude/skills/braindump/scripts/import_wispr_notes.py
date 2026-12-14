#!/usr/bin/env python3
"""Copy Wispr Flow notes into 00-inbox/ as voice captures.

Standard library only. Calls no model and no network. Opens the local Wispr
Flow database read-only and writes one Markdown file per note in the voice
capture format that RESOLVER.md describes. A note that is already in the
vault (any file with its `wispr_note_id`) is skipped, so a second run only
adds new notes. Prints a JSON report.

The Wispr Flow database is an internal file of the app, not a published
format. If a column this script needs is missing, it stops with exit 2 and
names the column instead of guessing.
"""

import argparse
import datetime
import json
import os
import re
import sqlite3
import sys

NEEDED_COLUMNS = ("id", "title", "content", "createdAt", "isDeleted")
ID_LINE = re.compile(r"^wispr_note_id:\s*\"?([A-Za-z0-9-]+)\"?\s*$", re.MULTILINE)
STAMP = re.compile(
    r"^(\d{4}-\d{2}-\d{2})[ T](\d{2}:\d{2}:\d{2})(?:\.\d+)?\s*(Z|[+-]\d{2}:?\d{2})?$"
)
SKIP_DIRS = {".git", ".obsidian", "node_modules", ".trash"}


def default_db_path():
    if sys.platform == "darwin":
        base = os.path.expanduser("~/Library/Application Support")
    elif os.name == "nt":
        base = os.environ.get("APPDATA", os.path.expanduser("~"))
    else:
        base = os.environ.get("XDG_CONFIG_HOME", os.path.expanduser("~/.config"))
    return os.path.join(base, "Wispr Flow", "flow.sqlite")


def parse_stamp(text):
    """Parse a Wispr timestamp such as '2026-02-05 07:51:42.649 +00:00'."""
    m = STAMP.match((text or "").strip())
    if not m:
        raise ValueError("unrecognized timestamp: %r" % text)
    day, clock, offset = m.groups()
    stamp = datetime.datetime.strptime(day + " " + clock, "%Y-%m-%d %H:%M:%S")
    if offset in (None, "Z"):
        tz = datetime.timezone.utc
    else:
        sign = -1 if offset[0] == "-" else 1
        digits = offset[1:].replace(":", "")
        tz = datetime.timezone(
            sign * datetime.timedelta(hours=int(digits[:2]), minutes=int(digits[2:]))
        )
    return stamp.replace(tzinfo=tz).astimezone()


def slugify(text, words=6):
    slug = re.sub(r"[^a-z0-9]+", "-", (text or "").lower()).strip("-")
    return "-".join(slug.split("-")[:words])[:60].strip("-")


def yaml_quote(text):
    return '"' + text.replace("\\", "\\\\").replace('"', '\\"') + '"'


def imported_ids(vault):
    """Return every wispr_note_id already written anywhere in the vault."""
    found = set()
    for root, dirs, files in os.walk(vault):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for name in files:
            if not name.endswith(".md"):
                continue
            try:
                with open(os.path.join(root, name), encoding="utf-8") as fh:
                    head = fh.read(4096)
            except (OSError, UnicodeDecodeError):
                continue
            found.update(ID_LINE.findall(head))
    return found


def read_notes(db_path):
    uri = "file:" + db_path.replace("\\", "/") + "?mode=ro"
    con = sqlite3.connect(uri, uri=True)
    try:
        cols = {row[1] for row in con.execute("PRAGMA table_info(Notes)")}
        missing = [c for c in NEEDED_COLUMNS if c not in cols]
        if missing:
            raise KeyError(", ".join(missing))
        rows = con.execute(
            "SELECT id, title, content, createdAt FROM Notes "
            "WHERE isDeleted = 0 ORDER BY createdAt"
        ).fetchall()
    finally:
        con.close()
    return rows


def render(note_id, title, content, captured):
    lines = [
        "---",
        "captured_at: " + captured.isoformat(timespec="seconds"),
        "source: wispr-flow",
        "stt_engine: wispr-flow",
        "wispr_note_id: " + note_id,
    ]
    if title:
        lines.append("title: " + yaml_quote(title))
    lines += ["---", "", content.strip(), ""]
    return "\n".join(lines)


def target_path(inbox, captured, title, content):
    slug = slugify(title) or slugify(content)
    base = "voice-" + captured.strftime("%Y-%m-%d-%H%M") + ("-" + slug if slug else "")
    path = os.path.join(inbox, base + ".md")
    n = 2
    while os.path.exists(path):
        path = os.path.join(inbox, "%s-%d.md" % (base, n))
        n += 1
    return path


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--vault", default=".", help="vault root (default: current folder)")
    ap.add_argument("--db", default=None, help="path to flow.sqlite (default: the app's own)")
    ap.add_argument("--since", default=None, help="only notes created on or after YYYY-MM-DD")
    ap.add_argument("--dry-run", action="store_true", help="report, write nothing")
    args = ap.parse_args(argv)

    db_path = args.db or default_db_path()
    if not os.path.isfile(db_path):
        print(json.dumps({"error": "Wispr Flow database not found", "db": db_path}))
        return 2
    try:
        rows = read_notes(db_path)
    except KeyError as exc:
        print(json.dumps({"error": "Wispr Flow schema changed; missing column(s): %s" % exc.args[0]}))
        return 2
    except sqlite3.Error as exc:
        print(json.dumps({"error": "cannot read Wispr Flow database: %s" % exc}))
        return 2

    since = datetime.date.fromisoformat(args.since) if args.since else None
    inbox = os.path.join(args.vault, "00-inbox")
    seen = imported_ids(args.vault)
    written, skipped = [], 0
    for note_id, title, content, created in rows:
        if note_id in seen or not (content or "").strip():
            skipped += 1
            continue
        captured = parse_stamp(created)
        if since and captured.date() < since:
            skipped += 1
            continue
        path = target_path(inbox, captured, (title or "").strip(), content)
        if not args.dry_run:
            os.makedirs(inbox, exist_ok=True)
            with open(path, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(render(note_id, (title or "").strip(), content, captured))
        written.append(os.path.relpath(path, args.vault).replace(os.sep, "/"))
    print(json.dumps({"written": written, "skipped": skipped, "dry_run": args.dry_run}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
