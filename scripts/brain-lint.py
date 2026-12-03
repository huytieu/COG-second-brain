#!/usr/bin/env python3
"""brain-lint: deterministic health checks for a COG vault.

Standard library only. No model call and no network access.

Checks (give one as the first argument, default is "summary"):

  backlinks   Notes that link to an entity page (people and similar) whose
              timeline has no dated line for that note.
  orphans     Notes with no inbound link. Dailies, templates, READMEs,
              inbox config files and digest raw captures (booklets/**/raw.md)
              are excluded.
  inbox-age   Files in 00-inbox older than N days. MY-*.md profile and
              config files are excluded, and so is 00-inbox/archive/.
  quotes      For a note with a `sources:` frontmatter list, every double
              quoted span over 20 characters, every backticked quote
              (a backticked span over 20 characters that contains a space)
              and every Markdown blockquote line (`> text`, over 20
              characters or at least 4 words) must be a verbatim substring
              of one of the source files.
              With --fix, failures are appended to an `unverified_claims`
              frontmatter list. Body text is never changed or deleted.
  relations   `relations:` frontmatter targets must exist, and the type
              must be one of: depends_on, supports, contradicts,
              supersedes (see docs/brain-conventions.md). A `supersedes`
              target that was archived under 00-inbox/archive/ still counts.
  stale       Durable notes (05-knowledge by default) older than N days
              with no `last_verified` field.
  summary     All metrics as JSON.

Both [[wikilinks]] and [text](relative/path.md) links are understood.
Links inside code fences and inline code are ignored.

The vault root is --vault when given. Otherwise it is vault_path from
cog.local.yaml (read from the current folder, then from the repository that
holds this script), and "." when that file or key is absent.
"""
from __future__ import annotations

import argparse
import datetime
import json
import os
import posixpath
import re
import shutil
import sys
import urllib.parse

CHECKS = ("backlinks", "orphans", "inbox-age", "quotes", "relations", "stale", "summary")
RELATION_TYPES = ("depends_on", "supports", "contradicts", "supersedes")
SKIP_DIRS = {"node_modules", "node_modules.nosync", "__pycache__"}
DEFAULT_ENTITY_DIRS = (
    "05-knowledge/people",
    "05-knowledge/companies",
    "05-knowledge/organizations",
    "05-knowledge/entities",
)
DEFAULT_DURABLE_DIRS = ("05-knowledge",)
DONE_STATUSES = {"consolidated", "filed", "archived", "done"}
DATE_RE = re.compile(r"(?<!\d)(\d{4})-(\d{2})-(\d{2})(?!\d)")
SCHEME_RE = re.compile(r"^[A-Za-z][A-Za-z0-9+.\-]*:")
WIKI_RE = re.compile(r"!?\[\[([^\[\]\n|#^]+?)(?:[#^][^\[\]\n|]*)?(?:\|[^\[\]\n]*)?\]\]")
MDLINK_RE = re.compile(
    r"!?\[[^\]\n]*\]\((?:<([^>\n]+)>|([^)\s]+))(?:\s+(?:\"[^\"]*\"|'[^']*'))?\)"
)
INLINE_CODE_RE = re.compile(r"`[^`\n]*`")
BACKTICK_SPAN_RE = re.compile(r"(?<!`)`([^`\n]+)`(?!`)")
DQUOTE_RE = re.compile(r'"([^"\n]*)"')
CURLY_RE = re.compile("“([^“”\n]*)”")
KEY_RE = re.compile(r"""^("[^"]+"|'[^']+'|[^\s:#\-\[{][^:]*?|-[^\s:][^:]*?)\s*:(?:\s+(.*)|)$""")
MIN_QUOTE_LEN = 21  # "over 20 characters"
MIN_BLOCKQUOTE_WORDS = 4  # a short blockquote line is checked when it has this many words
BLOCKQUOTE_RE = re.compile(r"^\s{0,3}>[ \t>]*(.*)$")


# --------------------------------------------------------------------------
# Frontmatter parser (a YAML subset: scalars, inline lists and maps, block
# lists, block lists of maps, one or more levels of nested maps).
# --------------------------------------------------------------------------

def _indent(line):
    return len(line) - len(line.lstrip(" "))


def _split_top(s):
    parts, depth, quote, cur, i = [], 0, None, [], 0
    while i < len(s):
        c = s[i]
        if quote:
            cur.append(c)
            if c == "\\" and quote == '"' and i + 1 < len(s):
                cur.append(s[i + 1])
                i += 1
            elif c == quote:
                quote = None
        elif c in "\"'":
            quote = c
            cur.append(c)
        elif c in "[{":
            depth += 1
            cur.append(c)
        elif c in "]}":
            depth -= 1
            cur.append(c)
        elif c == "," and depth == 0:
            parts.append("".join(cur))
            cur = []
        else:
            cur.append(c)
        i += 1
    tail = "".join(cur)
    if tail.strip():
        parts.append(tail)
    return parts


def parse_inline(value):
    v = value.strip()
    if not v:
        return None
    if v[0] == '"':
        j, esc = 1, False
        while j < len(v):
            if esc:
                esc = False
            elif v[j] == "\\":
                esc = True
            elif v[j] == '"':
                break
            j += 1
        raw = v[: j + 1]
        try:
            return json.loads(raw)
        except ValueError:
            return raw.strip('"')
    if v[0] == "'":
        j = v.find("'", 1)
        while j != -1 and j + 1 < len(v) and v[j + 1] == "'":
            j = v.find("'", j + 2)
        if j == -1:
            return v.strip("'")
        return v[1:j].replace("''", "'")
    if v.startswith("[[") and v.endswith("]]"):
        return v
    if v[0] == "[" and v[-1] == "]":
        return [parse_inline(p) for p in _split_top(v[1:-1])]
    if v[0] == "{" and v[-1] == "}":
        out = {}
        for part in _split_top(v[1:-1]):
            m = re.match(r"^\s*([^:]+?)\s*:\s*(.*)$", part)
            if m:
                out[m.group(1).strip("\"'")] = parse_inline(m.group(2))
        return out
    v = re.split(r"\s+#", v, 1)[0].rstrip()
    return v


def _next_content(lines, i):
    while i < len(lines):
        s = lines[i].strip()
        if s and not s.startswith("#"):
            return i
        i += 1
    return len(lines)


def _parse_map(lines, i, indent):
    out = {}
    while i < len(lines):
        raw = lines[i].rstrip("\r")
        s = raw.strip()
        if not s or s.startswith("#"):
            i += 1
            continue
        ind = _indent(raw)
        if ind < indent:
            break
        if ind > indent or s.startswith("- ") or s == "-":
            if ind == indent:
                break
            i += 1
            continue
        m = KEY_RE.match(s)
        if not m:
            i += 1
            continue
        key = m.group(1).strip("\"'")
        val = m.group(2)
        if val is not None:
            val = val.strip()
        if val in (None, ""):
            j = _next_content(lines, i + 1)
            if j < len(lines):
                nind = _indent(lines[j].rstrip("\r"))
                ns = lines[j].strip()
                if nind > ind or (nind == ind and (ns.startswith("- ") or ns == "-")):
                    if ns.startswith("- ") or ns == "-":
                        out[key], i = _parse_list(lines, j, nind)
                    else:
                        out[key], i = _parse_map(lines, j, nind)
                    continue
            out[key] = None
            i += 1
        elif re.match(r"^[|>][+\-0-9]*$", val):
            block, i = [], i + 1
            while i < len(lines) and (not lines[i].strip() or _indent(lines[i]) > ind):
                block.append(lines[i].strip())
                i += 1
            out[key] = "\n".join(block).strip()
        else:
            out[key] = parse_inline(val)
            i += 1
    return out, i


def _parse_list(lines, i, indent):
    out = []
    while i < len(lines):
        raw = lines[i].rstrip("\r")
        s = raw.strip()
        if not s or s.startswith("#"):
            i += 1
            continue
        ind = _indent(raw)
        if ind != indent or not (s.startswith("- ") or s == "-"):
            break
        rest = s[1:].strip()
        if not rest:
            j = _next_content(lines, i + 1)
            if j < len(lines) and _indent(lines[j]) > ind:
                if lines[j].strip().startswith("- "):
                    item, i = _parse_list(lines, j, _indent(lines[j]))
                else:
                    item, i = _parse_map(lines, j, _indent(lines[j]))
                out.append(item)
            else:
                out.append(None)
                i += 1
            continue
        if rest[0] not in "\"'[{" and KEY_RE.match(rest):
            offset = ind + (len(s) - len(rest))
            lines[i] = " " * offset + rest
            item, i = _parse_map(lines, i, offset)
            out.append(item)
            continue
        out.append(parse_inline(rest))
        i += 1
    return out, i


def split_frontmatter(text):
    """Return (meta dict, body text, index of first body line)."""
    lines = text.split("\n")
    if not lines or lines[0].rstrip("\r ") != "---":
        return {}, text, 0
    end = None
    for j in range(1, len(lines)):
        if lines[j].rstrip("\r ") in ("---", "..."):
            end = j
            break
    if end is None:
        return {}, text, 0
    meta, _ = _parse_map(list(lines[1:end]), 0, 0)
    return meta, "\n".join(lines[end + 1:]), end + 1


# --------------------------------------------------------------------------
# Vault location (cog.local.yaml)
# --------------------------------------------------------------------------

def read_vault_path(config_path):
    """Return vault_path from a cog.local.yaml file, or None when unset or ".".

    Parses the key the same way cog-update.sh does: first matching line,
    quotes removed, a trailing comment dropped from unquoted values, and a
    leading ~ expanded.
    """
    try:
        with open(config_path, "rb") as fh:
            lines = fh.read().decode("utf-8", errors="replace").splitlines()
    except OSError:
        return None
    value = None
    for line in lines:
        m = re.match(r"^\s*vault_path\s*:(.*)$", line)
        if m:
            value = m.group(1).strip()
            break
    if value is None:
        return None
    if value[:1] in ("'", '"'):
        end = value.find(value[0], 1)
        value = value[1:end] if end != -1 else value[1:]
    else:
        value = re.split(r"\s+#", value, 1)[0].strip()
    if value == "~" or value.startswith("~/"):
        value = os.path.expanduser(value)
    if not value or value == ".":
        return None
    if not os.path.isabs(value):
        value = os.path.join(os.path.dirname(os.path.abspath(config_path)), value)
    return value


def default_vault(cwd=None, script_dir=None):
    """Vault root when --vault is absent: vault_path from cog.local.yaml, else ".".

    Looks in the current folder first, then in the repository that holds this script.
    """
    cwd = cwd or os.getcwd()
    script_dir = script_dir or os.path.dirname(os.path.abspath(__file__))
    for folder in (cwd, os.path.dirname(script_dir)):
        cfg = os.path.join(folder, "cog.local.yaml")
        if os.path.isfile(cfg):
            return read_vault_path(cfg) or "."
    return "."


# --------------------------------------------------------------------------
# Small helpers
# --------------------------------------------------------------------------

def parse_date(value):
    if not isinstance(value, str):
        return None
    m = DATE_RE.search(value)
    if not m:
        return None
    try:
        return datetime.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    except ValueError:
        return None


def strip_code(text):
    """Blank out fenced code blocks and inline code, keeping line count."""
    out, fence = [], None
    for line in text.split("\n"):
        stripped = line.lstrip()
        if fence:
            if stripped.startswith(fence):
                fence = None
            out.append("")
            continue
        if stripped.startswith("```") or stripped.startswith("~~~"):
            fence = stripped[:3]
            out.append("")
            continue
        out.append(INLINE_CODE_RE.sub(" ", line))
    return "\n".join(out)


def iter_links(text):
    found = []
    for m in WIKI_RE.finditer(text):
        found.append(("wiki", m.group(1).strip()))
    for m in MDLINK_RE.finditer(text):
        found.append(("md", (m.group(1) or m.group(2) or "").strip()))
    return found


def normalize_text(s):
    s = (s.replace("‘", "'").replace("’", "'")
         .replace("“", '"').replace("”", '"'))
    return re.sub(r"\s+", " ", s).strip()


def read_text(path):
    with open(path, "rb") as fh:
        return fh.read().decode("utf-8", errors="replace")


def as_list(value):
    if value is None:
        return []
    if isinstance(value, list):
        return value
    return [value]


class Note(object):
    def __init__(self, rel, abspath, text):
        self.rel = rel
        self.abspath = abspath
        self.text = text
        self.meta, self.body, self.body_line0 = split_frontmatter(text)
        self.base = posixpath.basename(rel)
        self.links = None  # set of resolved rels, filled by Vault

    def meta_get(self, key):
        if key in self.meta:
            return self.meta[key]
        md = self.meta.get("metadata")
        if isinstance(md, dict) and key in md:
            return md[key]
        return None

    def title(self):
        t = self.meta.get("title")
        if isinstance(t, str) and t.strip():
            return t.strip()
        for line in self.body.split("\n"):
            if line.startswith("# "):
                return line[2:].strip()
        return self.base[:-3] if self.base.endswith(".md") else self.base


# --------------------------------------------------------------------------
# Vault
# --------------------------------------------------------------------------

class Vault(object):
    def __init__(self, root, entity_dirs=DEFAULT_ENTITY_DIRS, durable_dirs=DEFAULT_DURABLE_DIRS,
                 exclude_dirs=(), today=None):
        self.root = os.path.abspath(root)
        self.entity_dirs = tuple(d.strip("/") for d in entity_dirs)
        self.durable_dirs = tuple(d.strip("/") for d in durable_dirs)
        self.exclude_dirs = set(d.strip("/") for d in exclude_dirs)
        self.today = today or datetime.date.today()
        self.all_md = []
        self.notes = {}
        self.by_file_lower = {}
        self.by_path = {}
        self.by_base = {}
        self._suffix_cache = {}
        self._scan()
        self._index()
        for note in self.notes.values():
            note.links = self._resolve_all(note)
        self.timeline_refs = {}
        for rel in self.entity_pages():
            self.timeline_refs[rel] = self._timeline_refs(self.notes[rel])

    # -- scanning ---------------------------------------------------------
    def _scan(self):
        for dirpath, dirnames, filenames in os.walk(self.root):
            rel_dir = os.path.relpath(dirpath, self.root).replace(os.sep, "/")
            rel_dir = "" if rel_dir == "." else rel_dir
            keep = []
            for d in sorted(dirnames):
                if d.startswith(".") or d in SKIP_DIRS:
                    continue
                child = posixpath.join(rel_dir, d) if rel_dir else d
                if child in self.exclude_dirs:
                    continue
                keep.append(d)
            dirnames[:] = keep
            for name in sorted(filenames):
                if not name.lower().endswith(".md") or name.startswith("."):
                    continue
                rel = posixpath.join(rel_dir, name) if rel_dir else name
                self.all_md.append(rel)
                parts = rel.split("/")
                if len(parts) > 1 and re.match(r"^\d\d-", parts[0]):
                    abspath = os.path.join(self.root, *parts)
                    try:
                        self.notes[rel] = Note(rel, abspath, read_text(abspath))
                    except OSError:
                        pass

    def _index(self):
        for rel in self.all_md:
            self.by_file_lower[rel.lower()] = rel
            noext = rel[:-3].lower()
            self.by_path.setdefault(noext, []).append(rel)
            self.by_base.setdefault(posixpath.basename(noext), []).append(rel)

    # -- link resolution --------------------------------------------------
    def resolve(self, kind, target, from_rel):
        if kind == "wiki":
            t = target.strip()
            if t.lower().endswith(".md"):
                t = t[:-3]
            tl = t.lower().strip("/")
            if not tl:
                return []
            if "/" in tl:
                if tl in self.by_path:
                    return list(self.by_path[tl])
                if tl not in self._suffix_cache:
                    suffix = "/" + tl
                    self._suffix_cache[tl] = [
                        r for k, rs in self.by_path.items() if k.endswith(suffix) for r in rs
                    ]
                return list(self._suffix_cache[tl])
            return list(self.by_base.get(tl, []))
        t = urllib.parse.unquote(target.strip())
        t = t.split("#")[0].split("?")[0]
        if not t or SCHEME_RE.match(t):
            return []
        if not posixpath.splitext(t)[1]:
            t += ".md"
        if not t.lower().endswith(".md"):
            return []
        base = "" if t.startswith("/") else posixpath.dirname(from_rel)
        p = posixpath.normpath(posixpath.join(base, t.lstrip("/")))
        if p.startswith(".."):
            return []
        hit = self.by_file_lower.get(p.lower())
        return [hit] if hit else []

    def _resolve_all(self, note):
        found = set()
        for kind, target in iter_links(strip_code(note.text)):
            for rel in self.resolve(kind, target, note.rel):
                if rel != note.rel:
                    found.add(rel)
        return found

    # -- classification ---------------------------------------------------
    def is_template(self, note):
        if note.rel.startswith("06-templates/") or "template" in note.base.lower():
            return True
        return str(note.meta.get("type", "")).lower() == "template"

    def is_config(self, note):
        return note.rel.startswith("00-inbox/") and (
            re.match(r"^MY-.*\.md$", note.base) is not None or note.base == "WELCOME-TO-COG.md"
        )

    def is_readme(self, note):
        return note.base.lower() == "readme.md"

    def is_raw_capture(self, note):
        """A digest raw copy (booklets/**/raw.md). It is a source, not a note."""
        return note.base.lower() == "raw.md" and "/booklets/" in "/" + note.rel

    def is_daily(self, note):
        return note.rel.startswith("01-daily/") or re.match(r"^\d{4}-\d{2}-\d{2}\.md$", note.base) is not None

    def is_entity(self, rel):
        note = self.notes.get(rel)
        if note is None or self.is_readme(note) or note.base.startswith("_"):
            return False
        return any(rel.startswith(d + "/") for d in self.entity_dirs)

    def entity_pages(self):
        return [rel for rel in sorted(self.notes) if self.is_entity(rel)]

    def regular_notes(self):
        """Notes that take part in lint checks as ordinary notes."""
        for rel in sorted(self.notes):
            n = self.notes[rel]
            if self.is_template(n) or self.is_config(n):
                continue
            yield n

    def note_date(self, note, keys):
        for k in keys:
            d = parse_date(note.meta.get(k)) if isinstance(note.meta.get(k), str) else None
            if d:
                return d, k
        d = parse_date(note.base)
        if d:
            return d, "filename"
        return self._mtime_date(note.abspath), "mtime"

    def _mtime_date(self, path):
        try:
            return datetime.date.fromtimestamp(os.stat(path).st_mtime)
        except OSError:
            return self.today

    # -- timeline ---------------------------------------------------------
    def _timeline_refs(self, entity):
        refs, in_tl, cur_date = set(), False, None
        for line in entity.text.split("\n"):
            if not in_tl:
                if re.match(r"^\s*<!--\s*timeline\s*-->", line, re.I) or re.match(
                    r"^\s{0,3}#{1,6}\s+timeline\b", line, re.I
                ):
                    in_tl = True
                continue
            h = re.match(r"^\s{0,3}#{1,6}\s+(.*)$", line)
            if h:
                cur_date = parse_date(h.group(1)) if DATE_RE.search(h.group(1)) else None
                continue
            has_date = DATE_RE.search(line) is not None or cur_date is not None
            if not has_date:
                continue
            for kind, target in iter_links(INLINE_CODE_RE.sub(" ", line)):
                for rel in self.resolve(kind, target, entity.rel):
                    refs.add(rel)
        return refs


# --------------------------------------------------------------------------
# Checks. Each returns a list of finding dicts. status is "fail" unless noted.
# --------------------------------------------------------------------------

def finding(check, path, message, status="fail", **extra):
    out = {"check": check, "path": path, "status": status, "message": message}
    out.update(extra)
    return out


def check_backlinks(vault):
    out = []
    for note in vault.regular_notes():
        if vault.is_entity(note.rel) or vault.is_readme(note):
            continue
        for target in sorted(note.links):
            if target not in vault.timeline_refs:
                continue
            if note.rel in vault.timeline_refs[target]:
                continue
            date, _ = vault.note_date(note, ("date", "created", "updated"))
            stem = note.rel[:-3] if note.rel.endswith(".md") else note.rel
            out.append(finding(
                "backlinks", note.rel,
                "links to %s but its timeline has no dated line for this note" % target,
                entity=target,
                suggested_date=date.isoformat(),
                suggested_line=(
                    "- Referenced in [[%s]]: <context>. "
                    "[Source: [[%s]] | %s | confidence: medium]" % (
                        stem, stem, date.isoformat())),
            ))
    return out


def check_orphans(vault):
    inbound = {}
    for note in vault.regular_notes():
        for target in note.links:
            inbound.setdefault(target, set()).add(note.rel)
    out = []
    for note in vault.regular_notes():
        if (vault.is_daily(note) or vault.is_readme(note) or note.base.startswith("_")
                or vault.is_raw_capture(note) or note.rel.startswith("00-inbox/archive/")):
            continue
        if inbound.get(note.rel):
            continue
        out.append(finding("orphans", note.rel, "no inbound link"))
    return out


def check_inbox_age(vault, days, include_done=False):
    out = []
    inbox = os.path.join(vault.root, "00-inbox")
    if not os.path.isdir(inbox):
        return out
    for dirpath, dirnames, filenames in os.walk(inbox):
        rel_dir = os.path.relpath(dirpath, vault.root).replace(os.sep, "/")
        dirnames[:] = sorted(
            d for d in dirnames
            if not d.startswith(".") and d not in SKIP_DIRS
            and posixpath.join(rel_dir, d) != "00-inbox/archive"
        )
        for name in sorted(filenames):
            if name.startswith("."):
                continue
            if re.match(r"^MY-.*\.md$", name) or name in ("WELCOME-TO-COG.md",) or name.lower() == "readme.md":
                continue
            rel = posixpath.join(rel_dir, name)
            status = None
            if rel in vault.notes:
                note = vault.notes[rel]
                date, basis = vault.note_date(note, ("created", "date"))
                status = note.meta.get("status")
            else:
                date, basis = vault._mtime_date(os.path.join(dirpath, name)), "mtime"
            if (not include_done) and isinstance(status, str) and status.lower() in DONE_STATUSES:
                continue
            age = (vault.today - date).days
            if age > days:
                out.append(finding(
                    "inbox-age", rel, "%d days old (limit %d, from %s)" % (age, days, basis),
                    age_days=age, status_field=status,
                ))
    return out


def _quote_spans(note):
    """Yield (line_number, kind, text) for quote candidates in the body."""
    fence = None
    for idx, line in enumerate(note.body.split("\n")):
        stripped = line.lstrip()
        if fence:
            if stripped.startswith(fence):
                fence = None
            continue
        if stripped.startswith("```") or stripped.startswith("~~~"):
            fence = stripped[:3]
            continue
        lineno = note.body_line0 + idx + 1
        found = False
        for m in BACKTICK_SPAN_RE.finditer(line):
            text = m.group(1).strip()
            if len(text) >= MIN_QUOTE_LEN and re.search(r"\s", text):
                found = True
                yield lineno, "backtick", text
        rest = BACKTICK_SPAN_RE.sub(" ", line)
        for rx in (DQUOTE_RE, CURLY_RE):
            for m in rx.finditer(rest):
                text = m.group(1).strip()
                if len(text) >= MIN_QUOTE_LEN:
                    found = True
                    yield lineno, "double-quote", text
        bq = BLOCKQUOTE_RE.match(line)
        if bq and not found:
            text = bq.group(1).strip()
            if text and not text.startswith("[!") and (
                    len(text) >= MIN_QUOTE_LEN or len(text.split()) >= MIN_BLOCKQUOTE_WORDS):
                yield lineno, "blockquote", text


def _find_source(vault, note, ref):
    ref = ref.strip()
    m = re.match(r"^\[\[(.+?)(?:\|.*)?\]\]$", ref)
    if m:
        hits = vault.resolve("wiki", m.group(1).split("#")[0], note.rel)
        return os.path.join(vault.root, *hits[0].split("/")) if hits else None
    ref = ref.split("#")[0]
    candidates = [
        os.path.join(vault.root, *ref.lstrip("/").split("/")),
        os.path.join(os.path.dirname(note.abspath), *ref.split("/")),
    ]
    for c in candidates:
        if os.path.isfile(c):
            return c
    return None


def check_quotes(vault):
    out = []
    cache = {}
    for note in vault.regular_notes():
        sources = as_list(note.meta.get("sources"))
        refs = []
        for s in sources:
            if isinstance(s, dict):
                s = s.get("path") or s.get("file") or s.get("url")
            if isinstance(s, str) and s.strip():
                refs.append(s.strip())
        if not refs:
            continue
        files = [r for r in refs if not SCHEME_RE.match(r) or re.match(r"^\[\[", r)]
        if not files:
            continue  # URL-only sources cannot be read offline
        texts, missing = [], []
        for r in files:
            path = _find_source(vault, note, r)
            if path is None:
                missing.append(r)
                continue
            if path not in cache:
                cache[path] = normalize_text(read_text(path))
            texts.append(cache[path])
        for r in missing:
            out.append(finding("quotes", note.rel, "source file not found: %s" % r,
                               kind="missing-source", source=r))
        if not texts:
            continue
        listed = set(str(x) for x in as_list(note.meta.get("unverified_claims")))
        for lineno, kind, text in _quote_spans(note):
            needle = normalize_text(text)
            if any(needle in t for t in texts):
                out.append(finding("quotes", note.rel, "verified", status="ok",
                                   line=lineno, quote=text))
                continue
            is_listed = text in listed
            out.append(finding(
                "quotes", note.rel,
                "quote not found verbatim in sources" + (" (already in unverified_claims)" if is_listed else ""),
                status="listed" if is_listed else "fail", kind=kind, line=lineno, quote=text,
            ))
    return out


def check_relations(vault):
    out = []
    for note in vault.regular_notes():
        if "relations" not in note.meta:
            continue
        for entry in as_list(note.meta.get("relations")):
            rtype, target = None, None
            if isinstance(entry, dict):
                if "type" in entry or "target" in entry:
                    rtype, target = entry.get("type"), entry.get("target")
                elif len(entry) == 1:
                    rtype, target = list(entry.items())[0]
            if not isinstance(rtype, str) or not isinstance(target, str) or not target.strip():
                out.append(finding("relations", note.rel, "relation entry needs a type and a target",
                                   kind="malformed", entry=entry))
                continue
            if rtype not in RELATION_TYPES:
                out.append(finding("relations", note.rel,
                                   "unknown relation type '%s' (expected one of %s)" % (
                                       rtype, ", ".join(RELATION_TYPES)),
                                   kind="unknown-type", type=rtype, target=target))
            if not _relation_target_exists(vault, note, target) and not (
                    rtype == "supersedes" and _archived_target_exists(vault, target)):
                out.append(finding("relations", note.rel,
                                   "%s target not found: %s" % (rtype, target),
                                   kind="missing-target", type=rtype, target=target))
            else:
                out.append(finding("relations", note.rel, "ok", status="ok", type=rtype, target=target))
    return out


def _relation_target_exists(vault, note, target):
    t = target.strip()
    m = re.match(r"^\[\[(.+?)(?:\|.*)?\]\]$", t)
    if m:
        return bool(vault.resolve("wiki", m.group(1).split("#")[0], note.rel))
    if vault.resolve("md", t, note.rel):
        return True
    return bool(vault.resolve("wiki", t.split("#")[0], note.rel))


def _archived_target_exists(vault, target):
    """True when a superseded note was archived: 00-inbox/archive/<name>.md or
    <name>-archived-YYYY-MM-DD.md, where <name> is the target's file name."""
    t = target.strip()
    m = re.match(r"^\[\[(.+?)(?:\|.*)?\]\]$", t)
    if m:
        t = m.group(1)
    t = urllib.parse.unquote(t.split("#")[0].split("?")[0])
    name = posixpath.basename(t.strip().strip("/")).lower()
    if name.endswith(".md"):
        name = name[:-3]
    if not name:
        return False
    for rel in vault.all_md:
        if not rel.startswith("00-inbox/archive/"):
            continue
        base = posixpath.basename(rel)[:-3].lower()
        if base == name or base.startswith(name + "-archived-"):
            return True
    return False


def check_stale(vault, days):
    out = []
    for note in vault.regular_notes():
        if not any(note.rel.startswith(d + "/") for d in vault.durable_dirs):
            continue
        if vault.is_readme(note) or note.base.startswith("_") or vault.is_raw_capture(note):
            continue
        status = note.meta.get("status")
        if isinstance(status, str) and status.lower() in ("archived", "deprecated"):
            continue
        if note.meta_get("last_verified"):
            continue
        date, basis = vault.note_date(note, ("updated", "created", "date"))
        age = (vault.today - date).days
        if age > days:
            out.append(finding("stale", note.rel,
                               "%d days old (limit %d, from %s) and no last_verified" % (age, days, basis),
                               age_days=age))
    return out


# --------------------------------------------------------------------------
# --fix for quotes
# --------------------------------------------------------------------------

def append_unverified(text, claims, existing):
    """Append claims to the unverified_claims frontmatter list. Return (text, added)."""
    eol = "\r\n" if "\r\n" in text else "\n"
    lines = text.replace("\r\n", "\n").split("\n")
    seen = set(str(x) for x in existing)
    new = []
    for c in claims:
        if c not in seen:
            seen.add(c)
            new.append(c)
    if not new:
        return text, 0
    def make_items(values, indent="  "):
        return [indent + "- " + json.dumps(v, ensure_ascii=False) for v in values]

    items = make_items(new)
    end = None
    if lines and lines[0].rstrip(" ") == "---":
        for j in range(1, len(lines)):
            if lines[j].rstrip(" ") in ("---", "..."):
                end = j
                break
    if end is None:
        lines = ["---", "unverified_claims:"] + items + ["---"] + lines
        return eol.join(lines), len(new)
    key = None
    for k in range(1, end):
        if re.match(r"^unverified_claims\s*:", lines[k]):
            key = k
            break
    if key is None:
        lines[end:end] = ["unverified_claims:"] + items
        return eol.join(lines), len(new)
    value = lines[key].split(":", 1)[1].strip()
    # Write new items with the indentation of the first existing item. A list
    # written flush with its key (`- "a"`) is valid YAML, and mixing indents is not.
    indent = "  "
    for k in range(key + 1, end):
        if not lines[k].strip():
            continue
        m = re.match(r"^([ \t]*)-(?:\s|$)", lines[k])
        if m:
            indent = m.group(1)
        break
    items = make_items(new, indent)
    stop = key + 1
    while stop < end and (not lines[stop].strip() or lines[stop][:1] in (" ", "\t", "-")):
        stop += 1
    while stop > key + 1 and not lines[stop - 1].strip():
        stop -= 1
    if value and value != "[]":
        old = parse_inline(value)
        old_items = make_items([str(x) for x in as_list(old)])
        lines[key] = "unverified_claims:"
        lines[key + 1:key + 1] = old_items
        stop += len(old_items)
    elif value == "[]":
        lines[key] = "unverified_claims:"
    lines[stop:stop] = items
    return eol.join(lines), len(new)


def apply_quote_fix(vault, findings):
    by_note = {}
    for f in findings:
        if f["check"] == "quotes" and f["status"] == "fail" and "quote" in f:
            by_note.setdefault(f["path"], []).append(f)
    fixed = []
    for rel, items in sorted(by_note.items()):
        note = vault.notes[rel]
        claims = []
        for f in items:
            if f["quote"] not in claims:
                claims.append(f["quote"])
        existing = as_list(note.meta.get("unverified_claims"))
        # Write through the real path so a symlinked note stays a symlink, and
        # decode strictly so a stray byte is never turned into U+FFFD for good.
        real = os.path.realpath(note.abspath)
        try:
            with open(real, "rb") as fh:
                current = fh.read().decode("utf-8")
        except UnicodeDecodeError:
            sys.stderr.write("brain-lint: skipped --fix for %s (not valid UTF-8)\n" % rel)
            continue
        except OSError as exc:
            sys.stderr.write("brain-lint: skipped --fix for %s (%s)\n" % (rel, exc))
            continue
        new_text, added = append_unverified(current, claims, existing)
        if added:
            tmp = real + ".brain-lint.tmp"
            with open(tmp, "wb") as fh:
                fh.write(new_text.encode("utf-8"))
            shutil.copymode(real, tmp)
            os.replace(tmp, real)
            fixed.append(rel)
        for f in items:
            f["status"] = "listed"
            f["fixed"] = True
    return fixed


# --------------------------------------------------------------------------
# Summary and CLI
# --------------------------------------------------------------------------

def fail_count(findings):
    return sum(1 for f in findings if f["status"] == "fail")


def build_summary(vault, args):
    inbox_days = args.inbox_days if args.inbox_days is not None else (args.days if args.days is not None else 7)
    stale_days = args.stale_days if args.stale_days is not None else (args.days if args.days is not None else 90)
    results = {
        "backlinks": check_backlinks(vault),
        "orphans": check_orphans(vault),
        "inbox-age": check_inbox_age(vault, inbox_days, args.include_done),
        "quotes": check_quotes(vault),
        "relations": check_relations(vault),
        "stale": check_stale(vault, stale_days),
    }
    candidates = [n for n in vault.regular_notes()
                  if not (vault.is_daily(n) or vault.is_readme(n) or n.base.startswith("_")
                          or vault.is_raw_capture(n) or n.rel.startswith("00-inbox/archive/"))]
    quotes = results["quotes"]
    rel_all = results["relations"]
    metrics = {
        "notes_scanned": len(vault.notes),
        "entity_pages": len(vault.entity_pages()),
        "backlinks_missing": len(results["backlinks"]),
        "orphans": len(results["orphans"]),
        "orphan_rate": round(len(results["orphans"]) / float(len(candidates)), 4) if candidates else 0.0,
        "inbox_old": len(results["inbox-age"]),
        "quotes_checked": sum(1 for f in quotes if "quote" in f),
        "quotes_failed": sum(1 for f in quotes if "quote" in f and f["status"] == "fail"),
        "quotes_listed_unverified": sum(1 for f in quotes if f["status"] == "listed"),
        "quotes_missing_sources": sum(1 for f in quotes if f.get("kind") == "missing-source"),
        "relations_checked": len(rel_all),
        "relations_broken": fail_count(rel_all),
        "stale": len(results["stale"]),
    }
    maxes = {
        "backlinks": args.max_backlinks, "orphans": args.max_orphans,
        "inbox-age": args.max_inbox_old, "quotes": args.max_quotes,
        "relations": args.max_relations, "stale": args.max_stale,
    }
    failing = sorted(name for name, found in results.items() if fail_count(found) > maxes[name])
    return {
        "vault": vault.root,
        "date": vault.today.isoformat(),
        "metrics": metrics,
        "thresholds": {
            "max_" + ("inbox_old" if k == "inbox-age" else k): v for k, v in maxes.items()
        },
        "failed_checks": failing,
        "ok": not failing,
    }, results


def parse_args(argv):
    p = argparse.ArgumentParser(
        prog="brain-lint.py",
        description="Deterministic health checks for a COG vault. No model call, no network.",
        epilog=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument("check", nargs="?", choices=CHECKS, help="check to run (default: summary)")
    p.add_argument("--check", dest="check_opt", choices=CHECKS, help="same as the positional check name")
    p.add_argument("--vault", default=None,
                   help="vault root (default: vault_path from cog.local.yaml, else the current directory)")
    p.add_argument("--json", action="store_true", help="print findings as JSON (summary is always JSON)")
    p.add_argument("--days", type=int, help="age limit for inbox-age (default 7) and stale (default 90)")
    p.add_argument("--inbox-days", type=int, help="age limit for inbox-age only")
    p.add_argument("--stale-days", type=int, help="age limit for stale only")
    p.add_argument("--include-done", action="store_true",
                   help="inbox-age: also list files whose status is consolidated, filed, archived or done")
    p.add_argument("--fix", action="store_true",
                   help="quotes only: append failing quotes to the unverified_claims frontmatter list")
    p.add_argument("--only", action="append", default=[], metavar="PATH",
                   help="limit findings (and --fix) to this note, relative to the vault (repeatable)")
    p.add_argument("--strict", action="store_true", help="exit 1 when a check exceeds its --max-* threshold")
    for name in ("backlinks", "orphans", "quotes", "relations", "stale"):
        p.add_argument("--max-" + name, type=int, default=0, help="--strict threshold for %s (default 0)" % name)
    p.add_argument("--max-inbox-old", type=int, default=0, help="--strict threshold for inbox-age (default 0)")
    p.add_argument("--entity-dir", action="append", default=[],
                   help="extra entity folder, relative to the vault (repeatable)")
    p.add_argument("--durable-dir", action="append", default=[],
                   help="extra durable folder for the stale check (repeatable)")
    p.add_argument("--exclude-dir", action="append", default=[],
                   help="folder to skip entirely, relative to the vault (repeatable)")
    p.add_argument("--today", help="override today's date, YYYY-MM-DD (for tests and replays)")
    args = p.parse_args(argv)
    args.check = args.check_opt or args.check or "summary"
    return p, args


def _vault_rel(vault, path):
    p = path.replace(os.sep, "/")
    root = vault.root.replace(os.sep, "/").rstrip("/") + "/"
    if p.startswith(root):
        p = p[len(root):]
    while p.startswith("./"):
        p = p[2:]
    return p


def main(argv=None):
    parser, args = parse_args(sys.argv[1:] if argv is None else argv)
    if args.fix and args.check != "quotes":
        parser.error("--fix is only valid with the quotes check")
    if args.vault is None:
        args.vault = default_vault()
    if not os.path.isdir(args.vault):
        sys.stderr.write("brain-lint: vault not found: %s\n" % args.vault)
        return 2
    today = None
    if args.today:
        today = parse_date(args.today)
        if today is None:
            parser.error("--today must look like YYYY-MM-DD")
    vault = Vault(
        args.vault,
        entity_dirs=tuple(DEFAULT_ENTITY_DIRS) + tuple(args.entity_dir),
        durable_dirs=tuple(DEFAULT_DURABLE_DIRS) + tuple(args.durable_dir),
        exclude_dirs=args.exclude_dir,
        today=today,
    )
    if args.check == "summary":
        summary, _ = build_summary(vault, args)
        print(json.dumps(summary, indent=2))
        return 1 if (args.strict and not summary["ok"]) else 0

    inbox_days = args.inbox_days if args.inbox_days is not None else (args.days if args.days is not None else 7)
    stale_days = args.stale_days if args.stale_days is not None else (args.days if args.days is not None else 90)
    runners = {
        "backlinks": lambda: check_backlinks(vault),
        "orphans": lambda: check_orphans(vault),
        "inbox-age": lambda: check_inbox_age(vault, inbox_days, args.include_done),
        "quotes": lambda: check_quotes(vault),
        "relations": lambda: check_relations(vault),
        "stale": lambda: check_stale(vault, stale_days),
    }
    maxes = {
        "backlinks": args.max_backlinks, "orphans": args.max_orphans, "inbox-age": args.max_inbox_old,
        "quotes": args.max_quotes, "relations": args.max_relations, "stale": args.max_stale,
    }
    findings = runners[args.check]()
    if args.only:
        only = set(_vault_rel(vault, o) for o in args.only)
        findings = [f for f in findings if f["path"] in only]
    fixed = []
    if args.fix:
        fixed = apply_quote_fix(vault, findings)
    shown = [f for f in findings if f["status"] != "ok"]
    failing = fail_count(findings)
    if args.json:
        print(json.dumps({
            "check": args.check, "findings": shown, "failing": failing, "fixed": fixed,
            "ok": failing <= maxes[args.check],
        }, indent=2))
    else:
        for f in shown:
            where = f["path"] + (":%d" % f["line"] if "line" in f else "")
            print("%s %s %s: %s" % (f["check"], f["status"], where, f["message"]))
        print("%s: %d failing, %d listed" % (
            args.check, failing, sum(1 for f in shown if f["status"] == "listed")))
        for rel in fixed:
            print("fixed %s" % rel)
    return 1 if (args.strict and failing > maxes[args.check]) else 0


if __name__ == "__main__":
    sys.exit(main())
