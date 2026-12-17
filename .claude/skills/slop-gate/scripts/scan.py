#!/usr/bin/env python3
"""slop-gate: deterministic scan for AI-slop tells in anything about to be published.

Usage
-----
    python3 scan.py FILE [FILE...]      # scan files
    cat draft.md | python3 scan.py -    # scan stdin
    python3 scan.py --lang pt FILE ...  # Portuguese patterns (default: English)
    python3 scan.py --hook              # Claude Code PreToolUse/Stop hook mode (JSON on stdin)

Exit codes: 0 clean, 1 tells found (so it works in CI and in a pre-commit hook).

Two tiers
---------
HARD tells fail on a single hit. They have no legitimate use in finished prose.
FILLER words fail at SOFT_LIMIT or more, because one is a word choice and five is
decoration.

Text inside backticks or quotation marks is stripped before scanning, so a piece
that quotes a tell as an exhibit does not fail on its own examples.

By default the gate is English-only. `--lang pt` adds Portuguese (pt-BR) patterns.
In Portuguese the em dash is ordinary punctuation, so it is not a per-hit tell
there; it fails only at 5+ per text.
"""
import json
import os
import re
import sys

SOFT_LIMIT = 3

HARD = [
    ("em dash", r"—", 0),
    ("honesty framing",
     r"\b(honestly|to be honest|if I'm being honest|the honest (part|truth|answer|reason)|I'll be honest)\b", re.I),
    ("not-X-it's-Y contrast",
     r"\b(it'?s|this is|that'?s|the (question|point|problem|issue)) (is )?not (just |only |about )?[^.\n]{2,60}[.,;] ?(it'?s|but|it is) ", re.I),
    ("not-X-it's-Y contrast", r"\bnot just [^.\n]{2,40}, (it'?s|but) ", re.I),
    ("not-X-it's-Y contrast",
     r"\b(it|this|that) (is|was) not (about |just |only )?[^.,;\n]{2,50}, (it|this|that) (is|was) ", re.I),
    ("X-not-Y contrast", r"\b[a-z][a-z-]+, not (a |an |the |just |only )?[a-z][a-z -]{1,30}[.;:]", 0),
    ("X-not-Y contrast", r"\b(rather than|instead of) [a-z][a-z -]{1,30}[.;]", re.I),
    ("rhetorical heading",
     r"^\s*(#{1,6}|<h[1-6][^>]*>)\s*(why (this|it) matters|the (key|real) (insight|point|opportunity|truth)|what this is not|the bottom line|the deeper point|the uncomfortable truth|here'?s the thing|the takeaway|so what|what comes next|what'?s next|where (it|this|we) go(es)? (from here|next))\b", re.I | re.M),
    ("The <Noun> heading", r"^\s*(#{1,6}|<h[1-6][^>]*>)\s*The [A-Z][a-z]+\s*(</h[1-6]>)?\s*$", re.M),
    ("verdict kicker",
     r"\bThat (is|was|'s) (the (point|lie|whole (point|thing)|part [a-z ]{3,30})|all [a-z ]{2,30} is for)\.", re.I),
    ("fake-profound closer",
     r"\b(let that sink in|this changes everything|what nobody (tells|talks about)|the part (everyone|most people) miss(es)?|and that'?s not nothing)\b", re.I),
    ("throat-clearing",
     r"\b(here'?s the thing|let me be clear|it'?s worth noting|it is worth noting|it'?s important to note|at the end of the day|in today'?s (fast-paced|ever-evolving|digital))\b", re.I),
    ("sycophancy",
     r"\b(great question|you'?re (absolutely )?right to push back|that'?s on me|you were right to)\b", re.I),
    ("summary-recap ending", r"^\s*(in conclusion|ultimately|overall|to sum up|in summary)\b", re.I | re.M),
    ("emoji heading", r"^\s*#{1,6}\s*[\U0001F300-\U0001FAFF☀-➿]", re.M),
]

FILLER = re.compile(
    r"\b(delve|delves|delving|leverag(e|es|ing)|utiliz(e|es|ing)|seamless(ly)?|robust(ly)?"
    r"|tapestry|game[- ]changer|paradigm shift|cutting-edge|empower(s|ing)?|streamlin(e|es|ing)"
    r"|load-bearing|unlock the (potential|power)|genuinely|quietly|deep dive|dive in(to)?"
    r"|clean|plain|simple|elegant|powerful|lightweight)\b", re.I)

# Portuguese (pt-BR). English stays the default; these only run with --lang pt.
# The em dash is ordinary punctuation in Portuguese, so it is not a per-hit HARD
# rule there: PT_DASH_THRESHOLD or more in one text fails instead.
PT_DASH_THRESHOLD = 5

HARD_PT = [
    ("pt honesty framing",
     r"\b(sinceramente|sendo honesto|a verdade é)\b", re.I),
    ("pt not-X-it's-Y contrast",
     r"\bnão é (só |apenas |sobre )?.{2,60}, é ", re.I),
    ("pt not-X-it's-Y contrast",
     r"\bnão apenas [^.\n]{2,60}, mas ", re.I),
    ("pt throat-clearing",
     r"\b(vale ressaltar|é importante notar|no fim das contas)\b", re.I),
    ("pt fake-profound closer",
     r"\b(isso muda tudo)\b", re.I),
    ("pt sycophancy",
     r"\b(ótima pergunta)\b", re.I),
    ("pt summary-recap ending",
     r"^\s*(em suma|em resumo|concluindo)\b", re.I | re.M),
]

FILLER_PT = re.compile(
    r"\b(robusto|alavancar|jornada|ecossistema|divisor de águas)\b", re.I)

QUOTED = re.compile(r"`[^`\n]*`|\"[^\"\n]{0,160}\"|“[^”\n]{0,160}”|^```.*?^```", re.M | re.S)

TEXT_EXT = {".md", ".mdx", ".html", ".htm", ".txt", ".svg", ".rst", ""}
SKIP_PATH = ("no-ai-slop", "slop-gate", "voice-baseline", "/memory/", "/hooks/", "/logs/",
             "node_modules", "/site/", "/build/", "/dist/")


def strip_quoted(text):
    """Quoted, fenced and code-formatted spans are exhibits, not the author's voice."""
    return QUOTED.sub(" ", text)


def scan(text, soft_limit=SOFT_LIMIT, lang="en"):
    body = strip_quoted(text)
    hits = []
    rules = HARD_PT if lang == "pt" else HARD
    filler = FILLER_PT if lang == "pt" else FILLER
    if lang == "pt":
        dashes = body.count("—")
        if dashes >= PT_DASH_THRESHOLD:
            hits.append("[em dash (5+ per text)] ...%d em dashes in this text..." % dashes)
    for label, rx, flags in rules:
        for m in re.finditer(rx, body, flags):
            frag = body[max(0, m.start() - 28):m.end() + 28].replace("\n", " ").strip()
            hits.append("[%s] ...%s..." % (label, frag))
            if len(hits) >= 12:
                return hits
    soft = []
    for m in re.finditer(filler, body):
        frag = body[max(0, m.start() - 28):m.end() + 28].replace("\n", " ").strip()
        soft.append("[%sfiller word, %d of %d allowed] ...%s..."
                     % ("pt " if lang == "pt" else "", len(soft) + 1, soft_limit, frag))
    if len(soft) >= soft_limit:
        hits.extend(soft[:6])
    return hits


def exempt(path, text):
    if "slop-ok:" in text:
        return True
    if not path:
        return False
    if any(s in path for s in SKIP_PATH):
        return True
    ext = os.path.splitext(path)[1].lower()
    return bool(ext) and ext not in TEXT_EXT


# --------------------------------------------------------------------------- hook mode
def hook(lang="en"):
    """Claude Code hook mode. Reads the hook payload on stdin, writes a decision on stdout."""
    try:
        d = json.loads(sys.stdin.read())
    except Exception:
        print("{}")
        return 0
    lang = d.get("lang") or os.environ.get("SLOP_GATE_LANG") or lang

    if d.get("hook_event_name") == "Stop":
        if d.get("stop_hook_active"):
            print("{}")
            return 0
        text, last = "", None
        try:
            with open(d.get("transcript_path", ""), encoding="utf-8") as f:
                for line in f:
                    try:
                        o = json.loads(line)
                    except Exception:
                        continue
                    if o.get("type") == "assistant":
                        last = o
            for c in (last or {}).get("message", {}).get("content", []):
                if c.get("type") == "text":
                    text += c.get("text", "") + "\n"
        except Exception:
            pass
        hits = scan(text, lang=lang)
        if hits:
            print(json.dumps({"decision": "block",
                              "reason": "slop-gate (reply): rewrite without these tells, then stop.\n"
                                        + "\n".join(hits)}))
        else:
            print("{}")
        return 0

    tool = d.get("tool_name", "")
    ti = d.get("tool_input") or {}
    path = ti.get("file_path") or ti.get("path") or ""
    text = ""
    if tool == "Write":
        text = ti.get("content", "") or ""
    elif tool == "Edit":
        text = ti.get("new_string", "") or ""
        if path and os.path.isfile(path):
            try:
                if "slop-ok:" in open(path, encoding="utf-8").read():
                    print("{}")
                    return 0
            except Exception:
                pass
    else:
        # Any message-sending tool: Slack, Confluence, Jira, Linear, email.
        for key in ("message", "text", "body", "content"):
            if ti.get(key):
                text = ti[key] if isinstance(ti[key], str) else json.dumps(ti[key])
                break
        path = ""
        if not text:
            print("{}")
            return 0

    if exempt(path, text) or not text:
        print("{}")
        return 0

    hits = scan(text, lang=lang)
    if hits:
        reason = ("slop-gate: %s blocked. Rewrite without these tells. "
                  "For a deliberate exhibit add `slop-ok: <reason>` to the file.\n" % tool) + "\n".join(hits)
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse",
                                                 "permissionDecision": "deny",
                                                 "permissionDecisionReason": reason}}))
    else:
        print("{}")
    return 0


def parse_lang(argv):
    lang = "en"
    paths = []
    options = True
    i = 0
    while i < len(argv):
        arg = argv[i]
        if arg == "--":
            options = False
        elif options and arg == "--lang":
            i += 1
            if i >= len(argv):
                print("--lang needs a value: en or pt", file=sys.stderr)
                raise SystemExit(2)
            lang = argv[i].lower()
        elif options and arg.startswith("--lang="):
            lang = arg.split("=", 1)[1].lower()
        else:
            paths.append(arg)
        i += 1
    if lang not in ("en", "pt"):
        print("unknown --lang %r (use en or pt)" % lang, file=sys.stderr)
        raise SystemExit(2)
    return lang, paths


def main():
    lang, args = parse_lang(sys.argv[1:])
    if "--hook" in args:
        return hook(lang)
    if not args or "--help" in args or "-h" in args:
        print(__doc__)
        return 0
    failed = 0
    for path in args:
        text = sys.stdin.read() if path == "-" else open(path, encoding="utf-8").read()
        label = "stdin" if path == "-" else path
        if path != "-" and exempt(path, text):
            print("%s: exempt" % label)
            continue
        hits = scan(text, lang=lang)
        if hits:
            failed = 1
            print("%s: %d tell(s)" % (label, len(hits)))
            for h in hits:
                print("  " + h)
        else:
            print("%s: clear" % label)
    return failed


if __name__ == "__main__":
    sys.exit(main())
