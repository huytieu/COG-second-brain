#!/usr/bin/env python3
"""Split a long Markdown file into chunks by heading.

Standard library only. Calls no model. Prints a JSON plan, and with
--out-dir also writes one file per chunk. Headings inside fenced code
blocks are ignored. A chunk that exceeds --max-words is split again at the
next heading level, and a chunk with no deeper headings is split at
paragraph boundaries.
"""

import argparse
import json
import os
import re
import sys

HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
FENCE = re.compile(r"^\s*(```|~~~)")


def word_count(text):
    return len(text.split())


def slugify(text):
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug[:60] or "section"


def parse_lines(text):
    """Yield (line, level, title). level is 0 for body lines."""
    in_fence = False
    for line in text.splitlines():
        if FENCE.match(line):
            in_fence = not in_fence
            yield line, 0, ""
            continue
        m = None if in_fence else HEADING.match(line)
        if m:
            yield line, len(m.group(1)), m.group(2)
        else:
            yield line, 0, ""


def split_at_level(lines, level):
    """Split a list of (line, lvl, title) at headings of exactly `level`.

    Returns a list of (title, [line text]) pairs. Text before the first
    heading of that level becomes a chunk titled "Preamble".
    """
    chunks = []
    title, body = "Preamble", []
    for line, lvl, head in lines:
        if lvl == level:
            if body and any(b.strip() for b in body):
                chunks.append((title, body))
            title, body = head, [line]
        else:
            body.append(line)
    if body and any(b.strip() for b in body):
        chunks.append((title, body))
    return chunks


def split_paragraphs(title, body, max_words):
    """Last resort: cut at blank lines so no piece exceeds max_words."""
    pieces, cur, cur_words = [], [], 0
    para = []

    def flush_para():
        nonlocal cur, cur_words, para
        if not para:
            return
        w = word_count("\n".join(para))
        if cur and cur_words + w > max_words:
            pieces.append(cur)
            cur, cur_words = [], 0
        cur.extend(para + [""])
        cur_words += w
        para = []

    for line in body:
        if line.strip() == "":
            flush_para()
        else:
            para.append(line)
    flush_para()
    if cur:
        pieces.append(cur)
    if len(pieces) <= 1:
        return [(title, body)]
    return [("%s (part %d)" % (title, i + 1), p) for i, p in enumerate(pieces)]


def refine(title, body, level, max_words):
    """Split one chunk again if it is too long."""
    text = "\n".join(body)
    if word_count(text) <= max_words:
        return [(title, body)]
    lines = list(parse_lines(text))
    for deeper in range(level + 1, 7):
        subs = split_at_level(lines, deeper)
        if len(subs) > 1:
            out = []
            for t, b in subs:
                label = t if t != "Preamble" else title
                out.extend(refine(label, b, deeper, max_words))
            return out
    return split_paragraphs(title, body, max_words)


def plan_chunks(text, level, max_words):
    lines = list(parse_lines(text))
    if not any(lvl for _, lvl, _ in lines):
        return split_paragraphs("Document", text.splitlines(), max_words)
    top = min(lvl for _, lvl, _ in lines if lvl) if level == 0 else level
    chunks = split_at_level(lines, top)
    out = []
    for t, b in chunks:
        out.extend(refine(t, b, top, max_words))
    return out


def build_plan(text, level, max_words):
    chunks = plan_chunks(text, level, max_words)
    plan = []
    for i, (title, body) in enumerate(chunks, 1):
        body_text = "\n".join(body).rstrip() + "\n"
        plan.append({
            "index": i,
            "title": title,
            "slug": "%02d-%s" % (i, slugify(title)),
            "words": word_count(body_text),
            "text": body_text,
        })
    return plan


def main(argv=None):
    ap = argparse.ArgumentParser(
        prog="chunk_markdown.py",
        description="Split a long Markdown file into heading-based chunks. "
                    "Prints a JSON plan. Calls no model.")
    ap.add_argument("file", help="Markdown file to split")
    ap.add_argument("--level", type=int, default=0,
                    help="heading level to split on (default: the highest "
                         "level present, usually 2)")
    ap.add_argument("--max-words", type=int, default=1500,
                    help="split a chunk again when it exceeds this many "
                         "words (default 1500)")
    ap.add_argument("--out-dir",
                    help="also write one <NN>-<slug>.md file per chunk here")
    ap.add_argument("--with-text", action="store_true",
                    help="include the chunk text in the JSON output")
    a = ap.parse_args(argv)

    try:
        with open(a.file, encoding="utf-8") as f:
            text = f.read()
    except (OSError, UnicodeDecodeError) as e:
        sys.exit("error: cannot read %s: %s" % (a.file, e))

    plan = build_plan(text, a.level, a.max_words)

    if a.out_dir:
        os.makedirs(a.out_dir, exist_ok=True)
        for c in plan:
            with open(os.path.join(a.out_dir, c["slug"] + ".md"), "w",
                      encoding="utf-8") as f:
                f.write(c["text"])

    out = {
        "source": a.file,
        "total_words": word_count(text),
        "chunk_count": len(plan),
        "chunks": [
            dict((k, v) for k, v in c.items() if a.with_text or k != "text")
            for c in plan
        ],
    }
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
