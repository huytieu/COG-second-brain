#!/usr/bin/env python3
"""Hermetic tests for scripts/brain-lint.py. Each test builds its own temp vault."""
import contextlib
import datetime
import importlib.util
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(os.path.dirname(HERE), "scripts", "brain-lint.py")
TODAY = "2026-12-03"

spec = importlib.util.spec_from_file_location("brain_lint", SCRIPT)
brain_lint = importlib.util.module_from_spec(spec)
spec.loader.exec_module(brain_lint)


def run(vault, *args):
    """Run main() in process. Return (exit code, stdout)."""
    buf = io.StringIO()
    argv = list(args) + ["--vault", vault, "--today", TODAY]
    with contextlib.redirect_stdout(buf):
        code = brain_lint.main(argv)
    return code, buf.getvalue()


def run_json(vault, *args):
    code, out = run(vault, *(list(args) + ["--json"]))
    return code, json.loads(out)


class VaultCase(unittest.TestCase):
    def setUp(self):
        self.vault = tempfile.mkdtemp(prefix="brain-lint-test-")
        self.addCleanup(shutil.rmtree, self.vault, True)

    def write(self, rel, text, mtime=None):
        path = os.path.join(self.vault, *rel.split("/"))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(text)
        if mtime is not None:
            os.utime(path, (mtime, mtime))
        return path

    def read(self, rel):
        with open(os.path.join(self.vault, *rel.split("/")), encoding="utf-8") as fh:
            return fh.read()


class FrontmatterTests(unittest.TestCase):
    def test_scalars_lists_and_nested(self):
        text = (
            '---\ntitle: "A: title"\ntags: [a, "b c"]\nsources:\n  - 05-knowledge/x.md\n  - "[[y]]"\n'
            "metadata:\n  last_verified: 2026-07-10\n  confidence: high\n"
            "relations:\n  - type: supports\n    target: \"[[a]]\"\n  - {type: contradicts, target: [[b]]}\n"
            "empty:\n---\nbody\n"
        )
        meta, body, line0 = brain_lint.split_frontmatter(text)
        self.assertEqual(meta["title"], "A: title")
        self.assertEqual(meta["tags"], ["a", "b c"])
        self.assertEqual(meta["sources"], ["05-knowledge/x.md", "[[y]]"])
        self.assertEqual(meta["metadata"]["last_verified"], "2026-07-10")
        self.assertEqual(meta["relations"][0], {"type": "supports", "target": "[[a]]"})
        self.assertEqual(meta["relations"][1], {"type": "contradicts", "target": "[[b]]"})
        self.assertIsNone(meta["empty"])
        self.assertEqual(body.strip(), "body")
        self.assertEqual(line0, 15)

    def test_no_frontmatter(self):
        meta, body, line0 = brain_lint.split_frontmatter("# Title\ntext\n")
        self.assertEqual(meta, {})
        self.assertEqual(line0, 0)


class AppendUnverifiedTests(unittest.TestCase):
    def test_no_frontmatter_creates_one(self):
        text, added = brain_lint.append_unverified("# Title\nbody\n", ["claim one"], [])
        self.assertEqual(added, 1)
        self.assertTrue(text.startswith('---\nunverified_claims:\n  - "claim one"\n---\n# Title'))

    def test_crlf_is_kept_and_duplicates_skipped(self):
        src = "---\r\ntitle: x\r\n---\r\nbody\r\n"
        text, added = brain_lint.append_unverified(src, ["a", "a"], [])
        self.assertEqual(added, 1)
        self.assertNotIn("\n\n", text.replace("\r\n", ""))
        self.assertIn("\r\n  - \"a\"\r\n---", text)
        _, added2 = brain_lint.append_unverified(text, ["a"], ["a"])
        self.assertEqual(added2, 0)


class BacklinkTests(VaultCase):
    def test_missing_and_present_timeline_lines(self):
        self.write("05-knowledge/people/jane-doe.md",
                   "# Jane Doe\n\n## Compiled Truth\n- Owns billing.\n\n## Timeline\n"
                   "- **2026-11-01** | Referenced in [Kickoff](../../01-daily/meetings/kickoff.md), plan\n"
                   "### 2026-11-05\n- Seen in [[review]] again\n")
        self.write("01-daily/meetings/kickoff.md", "---\ndate: 2026-11-01\n---\n# Kickoff\nTalked to [[jane-doe]].\n")
        self.write("01-daily/meetings/review.md", "---\ndate: 2026-11-05\n---\n# Review\nWith [Jane](../../05-knowledge/people/jane-doe.md).\n")
        self.write("01-daily/meetings/retro.md", "---\ndate: 2026-11-20\n---\n# Retro\nJane [[people/jane-doe|Jane]] joined.\n")
        code, data = run_json(self.vault, "backlinks")
        paths = [f["path"] for f in data["findings"]]
        self.assertEqual(paths, ["01-daily/meetings/retro.md"])
        self.assertEqual(data["findings"][0]["entity"], "05-knowledge/people/jane-doe.md")
        self.assertEqual(data["findings"][0]["suggested_date"], "2026-11-20")
        self.assertTrue(data["findings"][0]["suggested_line"].startswith("- Referenced in [[01-daily/meetings/retro]]"))
        self.assertIn("[[01-daily/meetings/retro]]", data["findings"][0]["suggested_line"])
        self.assertEqual(code, 0)

    def test_undated_timeline_line_does_not_count(self):
        self.write("05-knowledge/people/sam-lee.md", "# Sam\n\n## Timeline\n- seen in [[note-a]]\n")
        self.write("03-professional/note-a.md", "Met [[sam-lee]].\n")
        _, data = run_json(self.vault, "backlinks")
        self.assertEqual(len(data["findings"]), 1)

    def test_no_timeline_section_and_entity_to_entity_ignored(self):
        self.write("05-knowledge/people/a-b.md", "# A\nLinks [[c-d]].\n")
        self.write("05-knowledge/people/c-d.md", "# C\n")
        self.write("03-professional/n.md", "About [[c-d]].\n")
        _, data = run_json(self.vault, "backlinks")
        self.assertEqual([f["path"] for f in data["findings"]], ["03-professional/n.md"])

    def test_links_in_code_fences_are_ignored(self):
        self.write("05-knowledge/people/a-b.md", "# A\n\n## Timeline\n")
        self.write("03-professional/n.md", "```\n[[a-b]]\n```\nand `[[a-b]]`\n")
        _, data = run_json(self.vault, "backlinks")
        self.assertEqual(data["findings"], [])

    def test_strict_exit_code(self):
        self.write("05-knowledge/people/a-b.md", "# A\n\n## Timeline\n")
        self.write("03-professional/n.md", "About [[a-b]].\n")
        self.assertEqual(run(self.vault, "backlinks")[0], 0)
        self.assertEqual(run(self.vault, "backlinks", "--strict")[0], 1)
        self.assertEqual(run(self.vault, "backlinks", "--strict", "--max-backlinks", "1")[0], 0)


class OrphanTests(VaultCase):
    def test_orphans(self):
        self.write("05-knowledge/consolidated/linked.md", "# Linked\n")
        self.write("05-knowledge/consolidated/md-linked.md", "# Md linked\n")
        self.write("05-knowledge/consolidated/lonely.md", "# Lonely\n")
        self.write("05-knowledge/consolidated/fenced-only.md", "# Fenced\n")
        self.write("01-daily/journal/2026-12-01.md", "# Daily\n[[linked]] and [m](../../05-knowledge/consolidated/md-linked.md)\n```\n[[fenced-only]]\n```\n")
        self.write("01-daily/journal/2026-12-02.md", "# Another daily nobody links\n")
        self.write("06-templates/people-profile-template.md", "# Template\n[[path/to/source-note]]\n")
        self.write("00-inbox/MY-PROFILE.md", "---\nagent_mode: solo\n---\n")
        self.write("00-inbox/archive/old.md", "# Archived\n")
        self.write("05-knowledge/people/README.md", "# People\n")
        _, data = run_json(self.vault, "orphans")
        self.assertEqual(
            sorted(f["path"] for f in data["findings"]),
            ["05-knowledge/consolidated/fenced-only.md", "05-knowledge/consolidated/lonely.md"],
        )

    def test_digest_raw_capture_is_not_an_orphan_or_stale(self):
        self.write("05-knowledge/booklets/papers/doc/raw.md", "the full source text\n", mtime=1)
        self.write("05-knowledge/consolidated/lonely.md", "x\n")
        _, data = run_json(self.vault, "orphans")
        self.assertEqual([f["path"] for f in data["findings"]], ["05-knowledge/consolidated/lonely.md"])
        _, data = run_json(self.vault, "stale")
        self.assertNotIn("05-knowledge/booklets/papers/doc/raw.md", [f["path"] for f in data["findings"]])

    def test_self_link_does_not_count(self):
        self.write("05-knowledge/consolidated/self.md", "# Self\n[[self]]\n")
        _, data = run_json(self.vault, "orphans")
        self.assertEqual(len(data["findings"]), 1)

    def test_frontmatter_wikilink_counts_as_inbound(self):
        self.write("05-knowledge/consolidated/report.md", "# Report\n")
        self.write("00-inbox/braindump-1.md", '---\nstatus: "consolidated"\nconsolidated_in: "[[report]]"\n---\ntext\n')
        _, data = run_json(self.vault, "orphans")
        self.assertEqual([f["path"] for f in data["findings"]], ["00-inbox/braindump-1.md"])


class InboxAgeTests(VaultCase):
    def test_inbox_age(self):
        old = time.mktime(datetime.date(2026, 10, 1).timetuple())
        self.write("00-inbox/braindump-old.md", '---\nstatus: "captured"\n---\ntext\n', mtime=old)
        self.write("00-inbox/braindump-dated.md", '---\ncreated: "2026-11-01 09:00"\nstatus: "captured"\n---\n')
        self.write("00-inbox/braindump-new.md", '---\ncreated: "2026-12-01 09:00"\n---\n')
        self.write("00-inbox/braindump-done.md", '---\ncreated: "2026-01-01 09:00"\nstatus: "consolidated"\n---\n')
        self.write("00-inbox/MY-PROFILE.md", "---\nagent_mode: solo\n---\n", mtime=old)
        self.write("00-inbox/MY-CUSTOM-LIST.md", "x\n", mtime=old)
        self.write("00-inbox/WELCOME-TO-COG.md", "x\n", mtime=old)
        self.write("00-inbox/archive/older.md", "x\n", mtime=old)
        self.write("00-inbox/scan.pdf", "pdf", mtime=old)
        _, data = run_json(self.vault, "inbox-age")
        self.assertEqual(
            sorted(f["path"] for f in data["findings"]),
            ["00-inbox/braindump-dated.md", "00-inbox/braindump-old.md", "00-inbox/scan.pdf"],
        )
        _, data = run_json(self.vault, "inbox-age", "--days", "40")
        self.assertEqual(
            sorted(f["path"] for f in data["findings"]),
            ["00-inbox/braindump-old.md", "00-inbox/scan.pdf"],
        )
        _, data = run_json(self.vault, "inbox-age", "--include-done")
        self.assertIn("00-inbox/braindump-done.md", [f["path"] for f in data["findings"]])

    def test_missing_inbox(self):
        self.write("05-knowledge/a.md", "x\n")
        _, data = run_json(self.vault, "inbox-age")
        self.assertEqual(data["findings"], [])


class QuoteTests(VaultCase):
    SOURCE = ("Alex said we should ship the migration before the end of the quarter.\n"
              "The team agreed that   spacing\nacross lines is fine for the report.\n")

    def make_note(self, extra_fm="", body=None):
        self.write("05-knowledge/booklets/src.md", self.SOURCE)
        body = body or (
            '# Note\n\nAlex said "we should ship the migration before the end of the quarter" in the call.\n'
            'He also said "this sentence was never spoken in the source file" which is wrong.\n'
            'Short "tiny quote" is ignored. Backtick `agreed that spacing across lines` is fine.\n'
            "A wrong backtick `Alex promised a full refund to everyone` appears here.\n"
            "A path `05-knowledge/booklets/some-long-note-name.md` is not a quote.\n"
        )
        return self.write("05-knowledge/consolidated/note.md",
                          "---\ntitle: Note\nsources:\n  - 05-knowledge/booklets/src.md\n  - https://example.com/a\n" + extra_fm + "---\n" + body)

    def test_reports_failures_only(self):
        self.make_note()
        code, data = run_json(self.vault, "quotes")
        quotes = sorted(f["quote"] for f in data["findings"])
        self.assertEqual(quotes, [
            "Alex promised a full refund to everyone",
            "this sentence was never spoken in the source file",
        ])
        self.assertEqual(data["failing"], 2)
        self.assertEqual(run(self.vault, "quotes", "--strict")[0], 1)

    def test_fix_appends_and_never_deletes(self):
        path = self.make_note()
        before = self.read("05-knowledge/consolidated/note.md")
        code, data = run_json(self.vault, "quotes", "--fix")
        after = self.read("05-knowledge/consolidated/note.md")
        self.assertEqual(data["fixed"], ["05-knowledge/consolidated/note.md"])
        self.assertIn("unverified_claims:", after)
        self.assertIn('  - "this sentence was never spoken in the source file"', after)
        self.assertIn('  - "Alex promised a full refund to everyone"', after)
        body_before = before.split("---\n", 2)[2]
        body_after = after.split("---\n", 2)[2]
        self.assertEqual(body_before, body_after)
        self.assertEqual(data["failing"], 0)
        self.assertEqual(code, 0)
        # Re-run: nothing new, claims stay listed, strict passes.
        code, data = run_json(self.vault, "quotes", "--fix", "--strict")
        self.assertEqual(data["fixed"], [])
        self.assertEqual(code, 0)
        self.assertEqual(self.read("05-knowledge/consolidated/note.md"), after)
        self.assertEqual({f["status"] for f in data["findings"]}, {"listed"})
        # Frontmatter still parses.
        meta, _, _ = brain_lint.split_frontmatter(after)
        self.assertEqual(len(meta["unverified_claims"]), 2)
        self.assertEqual(meta["sources"][0], "05-knowledge/booklets/src.md")

    def test_only_limits_findings_and_fix(self):
        self.make_note()
        self.write("05-knowledge/consolidated/other.md",
                   '---\nsources: [05-knowledge/booklets/src.md]\n---\nHe said "an invented sentence that the source never contains".\n')
        _, data = run_json(self.vault, "quotes", "--only", "05-knowledge/consolidated/other.md", "--fix")
        self.assertEqual(data["fixed"], ["05-knowledge/consolidated/other.md"])
        self.assertNotIn("unverified_claims", self.read("05-knowledge/consolidated/note.md"))
        self.assertIn("unverified_claims", self.read("05-knowledge/consolidated/other.md"))

    def test_fix_extends_existing_block_list(self):
        self.make_note(extra_fm='unverified_claims:\n  - "an older claim"\ntags: [x]\n')
        run(self.vault, "quotes", "--fix")
        text = self.read("05-knowledge/consolidated/note.md")
        meta, _, _ = brain_lint.split_frontmatter(text)
        self.assertEqual(meta["unverified_claims"][0], "an older claim")
        self.assertEqual(len(meta["unverified_claims"]), 3)
        self.assertEqual(meta["tags"], ["x"])

    def test_fix_converts_empty_inline_list(self):
        self.make_note(extra_fm="unverified_claims: []\n")
        run(self.vault, "quotes", "--fix")
        meta, _, _ = brain_lint.split_frontmatter(self.read("05-knowledge/consolidated/note.md"))
        self.assertEqual(len(meta["unverified_claims"]), 2)

    def test_fix_keeps_zero_indent_list_valid(self):
        self.make_note(extra_fm='unverified_claims:\n- "an older claim"\ntags: [x]\n')
        run(self.vault, "quotes", "--fix")
        text = self.read("05-knowledge/consolidated/note.md")
        fm = text.split("---\n")[1]
        block = fm.split("unverified_claims:\n", 1)[1].split("tags:", 1)[0]
        item_lines = [l for l in block.split("\n") if l.lstrip().startswith("- ")]
        self.assertEqual(len(item_lines), 3, fm)
        self.assertEqual({len(l) - len(l.lstrip(" ")) for l in item_lines}, {0}, fm)
        meta, _, _ = brain_lint.split_frontmatter(text)
        self.assertEqual(len(meta["unverified_claims"]), 3)
        self.assertEqual(meta["tags"], ["x"])
        try:
            import yaml  # optional: a real YAML parser, when the machine has one
        except ImportError:
            yaml = None
        if yaml is not None:
            data = yaml.safe_load(fm)
            self.assertEqual(len(data["unverified_claims"]), 3)
        # A second run adds nothing and the claims stay listed.
        _, data2 = run_json(self.vault, "quotes", "--fix", "--strict")
        self.assertEqual(data2["fixed"], [])
        self.assertEqual(self.read("05-knowledge/consolidated/note.md"), text)

    def test_fix_skips_note_with_invalid_utf8(self):
        self.write("05-knowledge/booklets/src.md", self.SOURCE)
        path = os.path.join(self.vault, "05-knowledge", "consolidated", "bad.md")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        raw = (b'---\nsources: [05-knowledge/booklets/src.md]\n---\nCaf\xe9 and "an invented sentence the source never contains".\n')
        with open(path, "wb") as fh:
            fh.write(raw)
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            code, data = run_json(self.vault, "quotes", "--fix")
        with open(path, "rb") as fh:
            self.assertEqual(fh.read(), raw)
        self.assertEqual(data["fixed"], [])
        self.assertIn("not valid UTF-8", err.getvalue())

    def test_fix_writes_through_symlink_and_keeps_mode(self):
        self.write("05-knowledge/booklets/src.md", self.SOURCE)
        real = self.write("elsewhere/real-note.md",
                          '---\nsources: [05-knowledge/booklets/src.md]\n---\nHe said "an invented sentence the source never contains".\n')
        os.chmod(real, 0o640)
        link = os.path.join(self.vault, "05-knowledge", "consolidated", "linked.md")
        os.makedirs(os.path.dirname(link), exist_ok=True)
        try:
            os.symlink(real, link)
        except OSError as exc:
            if os.name == "nt" and getattr(exc, "winerror", None) == 1314:
                self.skipTest("Windows symlink privilege unavailable")
            raise
        _, data = run_json(self.vault, "quotes", "--fix")
        self.assertEqual(data["fixed"], ["05-knowledge/consolidated/linked.md"])
        self.assertTrue(os.path.islink(link))
        with open(real, encoding="utf-8") as fh:
            self.assertIn("unverified_claims", fh.read())
        if os.name != "nt":
            self.assertEqual(os.stat(real).st_mode & 0o777, 0o640)

    def test_blockquote_lines_are_checked(self):
        self.write("05-knowledge/booklets/src.md", self.SOURCE)
        self.write("05-knowledge/consolidated/digest.md",
                   "---\nsources: [05-knowledge/booklets/src.md]\n---\n# Section\n\n## Key passages\n"
                   "> Alex said we should ship the migration before the end of the quarter.\n\n"
                   "> The fabricated passage that never appears in the source text at all.\n\n"
                   "> Four fake words here\n\n"
                   "> [!note] a callout is not a quote and is skipped\n\n"
                   "> Not here\n")
        _, data = run_json(self.vault, "quotes", "--strict")
        quotes = sorted(f["quote"] for f in data["findings"])
        self.assertEqual(quotes, ["Four fake words here",
                                  "The fabricated passage that never appears in the source text at all."])
        self.assertEqual({f["kind"] for f in data["findings"]}, {"blockquote"})
        self.assertEqual(run(self.vault, "quotes", "--strict")[0], 1)

    def test_fix_on_note_without_frontmatter_is_not_possible_without_sources(self):
        # A note with no sources: field is not checked, so nothing is touched.
        self.write("05-knowledge/consolidated/plain.md", '# Plain\n"a long quoted sentence that nobody can verify here"\n')
        before = self.read("05-knowledge/consolidated/plain.md")
        run(self.vault, "quotes", "--fix")
        self.assertEqual(self.read("05-knowledge/consolidated/plain.md"), before)

    def test_missing_source_and_url_only(self):
        self.write("05-knowledge/consolidated/a.md",
                   '---\nsources:\n  - 05-knowledge/booklets/nope.md\n---\nHe said "a quote that is long enough to check here".\n')
        self.write("05-knowledge/consolidated/b.md",
                   '---\nsources: [https://example.com/x]\n---\nHe said "a quote that is long enough to check here".\n')
        _, data = run_json(self.vault, "quotes")
        self.assertEqual([(f["path"], f["kind"]) for f in data["findings"]],
                         [("05-knowledge/consolidated/a.md", "missing-source")])

    def test_wikilink_source_and_curly_quotes_and_fences(self):
        self.write("05-knowledge/booklets/meeting.md", "She said it's a hard problem to solve in one week.\n")
        self.write("05-knowledge/consolidated/c.md",
                   "---\nsources:\n  - \"[[meeting]]\"\n---\n"
                   "“it’s a hard problem to solve in one week”\n"
                   "```\n\"a fenced quote that would never match the source\"\n```\n")
        _, data = run_json(self.vault, "quotes")
        self.assertEqual(data["findings"], [])

    def test_unbalanced_quote_does_not_pair_across_text(self):
        self.write("05-knowledge/booklets/src.md", "alpha beta gamma\n")
        self.write("05-knowledge/consolidated/d.md",
                   '---\nsources: [05-knowledge/booklets/src.md]\n---\nHe said "alpha" then a long run of words in between, then "beta".\n')
        _, data = run_json(self.vault, "quotes")
        self.assertEqual(data["findings"], [])


class RelationTests(VaultCase):
    def test_relations(self):
        self.write("05-knowledge/consolidated/target.md", "# Target\n")
        self.write("05-knowledge/consolidated/n.md",
                   "---\nrelations:\n"
                   "  - type: supports\n    target: \"[[target]]\"\n"
                   "  - type: supersedes\n    target: 05-knowledge/consolidated/target.md\n"
                   "  - type: depends_on\n    target: \"[[gone]]\"\n"
                   "  - {type: friends-with, target: \"[[target]]\"}\n"
                   "  - {type: contradicts}\n"
                   "---\n# N\n")
        code, data = run_json(self.vault, "relations", "--strict")
        kinds = sorted((f["kind"]) for f in data["findings"])
        self.assertEqual(kinds, ["malformed", "missing-target", "unknown-type"])
        self.assertEqual(code, 1)

    def test_archived_supersedes_target_still_counts(self):
        self.write("00-inbox/archive/old-roadmap-archived-2026-11-02.md", "# Old\n")
        self.write("05-knowledge/consolidated/new.md",
                   "---\nrelations:\n  - type: supersedes\n    target: \"[[05-knowledge/consolidated/old-roadmap]]\"\n---\n# New\n")
        code, data = run_json(self.vault, "relations", "--strict")
        self.assertEqual((code, data["findings"]), (0, []))
        # The exemption is only for supersedes.
        self.write("05-knowledge/consolidated/dep.md",
                   "---\nrelations:\n  - type: depends_on\n    target: \"[[05-knowledge/consolidated/old-roadmap]]\"\n---\n# Dep\n")
        _, data = run_json(self.vault, "relations")
        self.assertEqual([f["kind"] for f in data["findings"]], ["missing-target"])

    def test_valid_relations_pass(self):
        self.write("05-knowledge/consolidated/t.md", "# T\n")
        self.write("05-knowledge/consolidated/n.md", "---\nrelations:\n  - type: depends_on\n    target: \"[[t]]\"\n---\n")
        code, data = run_json(self.vault, "relations", "--strict")
        self.assertEqual((code, data["findings"]), (0, []))


class StaleTests(VaultCase):
    def test_stale(self):
        self.write("05-knowledge/consolidated/old.md", "---\nupdated: 2026-01-01\n---\n# Old\n")
        self.write("05-knowledge/consolidated/old-verified.md", "---\nupdated: 2026-01-01\nlast_verified: 2026-11-01\n---\n")
        self.write("05-knowledge/consolidated/old-meta.md", "---\nupdated: 2026-01-01\nmetadata:\n  last_verified: 2026-11-01\n---\n")
        self.write("05-knowledge/consolidated/fresh.md", "---\nupdated: 2026-11-30\n---\n")
        self.write("05-knowledge/consolidated/archived.md", "---\nupdated: 2025-01-01\nstatus: archived\n---\n")
        self.write("03-professional/old-but-not-durable.md", "---\nupdated: 2025-01-01\n---\n")
        _, data = run_json(self.vault, "stale")
        self.assertEqual([f["path"] for f in data["findings"]], ["05-knowledge/consolidated/old.md"])
        _, data = run_json(self.vault, "stale", "--days", "400")
        self.assertEqual(data["findings"], [])
        _, data = run_json(self.vault, "stale", "--durable-dir", "03-professional")
        self.assertEqual(len(data["findings"]), 2)


class SummaryAndCliTests(VaultCase):
    def test_summary_json(self):
        self.write("05-knowledge/people/a-b.md", "# A\n\n## Timeline\n")
        self.write("03-professional/n.md", "About [[a-b]].\n")
        self.write("05-knowledge/consolidated/lonely.md", "---\nupdated: 2020-01-01\n---\n")
        code, out = run(self.vault, "summary")
        data = json.loads(out)
        m = data["metrics"]
        for key in ("notes_scanned", "entity_pages", "backlinks_missing", "orphans", "orphan_rate",
                    "inbox_old", "quotes_checked", "quotes_failed", "relations_broken", "stale"):
            self.assertIn(key, m)
        self.assertEqual(m["backlinks_missing"], 1)
        self.assertEqual(m["entity_pages"], 1)
        self.assertEqual(m["stale"], 1)
        self.assertFalse(data["ok"])
        self.assertEqual(code, 0)
        self.assertEqual(run(self.vault, "summary", "--strict")[0], 1)
        # Default check is summary.
        code2, out2 = run(self.vault)
        self.assertEqual(json.loads(out2)["metrics"], m)

    def test_fix_only_for_quotes(self):
        with self.assertRaises(SystemExit) as ctx:
            with contextlib.redirect_stderr(io.StringIO()):
                brain_lint.main(["orphans", "--fix", "--vault", self.vault])
        self.assertEqual(ctx.exception.code, 2)

    def test_missing_vault(self):
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(brain_lint.main(["--vault", os.path.join(self.vault, "nope")]), 2)

    def test_check_option_alias(self):
        self.write("05-knowledge/consolidated/lonely.md", "x\n")
        _, data = run_json(self.vault, "--check", "orphans")
        self.assertEqual(data["check"], "orphans")

    def test_help_runs_as_script(self):
        proc = subprocess.run([sys.executable, SCRIPT, "--help"], stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, universal_newlines=True)
        self.assertEqual(proc.returncode, 0)
        self.assertIn("backlinks", proc.stdout)
        self.assertIn("--fix", proc.stdout)

    def test_script_text_output_and_exit_code(self):
        self.write("05-knowledge/consolidated/lonely.md", "x\n")
        proc = subprocess.run([sys.executable, SCRIPT, "orphans", "--vault", self.vault, "--strict"],
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True)
        self.assertEqual(proc.returncode, 1)
        self.assertIn("orphans fail 05-knowledge/consolidated/lonely.md", proc.stdout)


class DefaultVaultTests(VaultCase):
    def test_read_vault_path_forms(self):
        cfg = os.path.join(self.vault, "cog.local.yaml")
        cases = [
            ('vault_path: "/data/My Notes"\n', "/data/My Notes"),
            ("vault_path: '/data/notes'\n", "/data/notes"),
            ("vault_path: /data/notes   # my notes\n", "/data/notes"),
            ('vault_path: "/data/notes"\r\n', "/data/notes"),
            ('vault_path: "~/vault"\n', os.path.expanduser("~/vault")),
            ('vault_path: "."\n', None),
            ('vault_path: ""\n', None),
            ("# nothing\n", None),
        ]
        for body, want in cases:
            if want is not None and want.startswith("/data/") and os.name == "nt":
                drive = os.path.splitdrive(os.path.abspath(cfg))[0]
                body = body.replace("/data/", drive + "/data/")
                want = drive + want
            with open(cfg, "w", encoding="utf-8", newline="") as fh:
                fh.write(body)
            self.assertEqual(brain_lint.read_vault_path(cfg), want, body)

    def test_default_vault_follows_cog_local_yaml(self):
        repo = os.path.join(self.vault, "repo")
        external = os.path.join(self.vault, "external vault")
        os.makedirs(os.path.join(repo, "scripts"))
        os.makedirs(os.path.join(external, "05-knowledge", "consolidated"))
        with open(os.path.join(repo, "cog.local.yaml"), "w", encoding="utf-8") as fh:
            fh.write('vault_path: "%s"\n' % external)
        script_dir = os.path.join(repo, "scripts")
        self.assertEqual(brain_lint.default_vault(cwd=repo, script_dir=script_dir), external)
        # Run from another folder: the repository that holds the script wins.
        other = os.path.join(self.vault, "other")
        os.makedirs(other)
        self.assertEqual(brain_lint.default_vault(cwd=other, script_dir=script_dir), external)
        # No file means the current directory.
        bare = os.path.join(self.vault, "bare")
        os.makedirs(os.path.join(bare, "scripts"))
        self.assertEqual(brain_lint.default_vault(cwd=other, script_dir=os.path.join(bare, "scripts")), ".")

    def test_cli_reads_the_external_vault_without_vault_flag(self):
        repo = os.path.join(self.vault, "repo")
        external = os.path.join(self.vault, "external vault")
        os.makedirs(os.path.join(repo, "05-knowledge", "consolidated"))
        os.makedirs(os.path.join(external, "05-knowledge", "consolidated"))
        with open(os.path.join(external, "05-knowledge", "consolidated", "lonely.md"), "w", encoding="utf-8") as fh:
            fh.write("x\n")
        with open(os.path.join(repo, "cog.local.yaml"), "w", encoding="utf-8") as fh:
            fh.write('vault_path: "%s"\n' % external)
        proc = subprocess.run([sys.executable, SCRIPT, "orphans", "--strict"], cwd=repo,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True)
        self.assertEqual(proc.returncode, 1, proc.stderr)
        self.assertIn("05-knowledge/consolidated/lonely.md", proc.stdout)
        # A vault_path that does not exist is an error, never a silent fallback.
        with open(os.path.join(repo, "cog.local.yaml"), "w", encoding="utf-8") as fh:
            fh.write('vault_path: "%s"\n' % os.path.join(self.vault, "missing"))
        proc = subprocess.run([sys.executable, SCRIPT, "orphans"], cwd=repo,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True)
        self.assertEqual(proc.returncode, 2)
        self.assertIn("vault not found", proc.stderr)


class PerformanceTests(VaultCase):
    def test_2000_notes_under_five_seconds(self):
        self.write("05-knowledge/people/p-one.md", "# P\n\n## Timeline\n- **2026-11-01** | [[note-0]]\n")
        self.write("05-knowledge/booklets/src.md", "the quick brown fox jumps over the lazy dog every day\n")
        for i in range(2000):
            folder = ("03-professional", "05-knowledge/consolidated", "04-projects/x")[i % 3]
            body = "---\nupdated: 2026-0%d-01\nsources: [05-knowledge/booklets/src.md]\n---\n# Note %d\n" % (i % 9 + 1, i)
            body += "Link [[note-%d]] and [n](../%s/note-%d.md) and [[p-one]].\n" % ((i + 1) % 2000, "03-professional", (i + 3) % 2000)
            body += 'A quote "the quick brown fox jumps over the lazy dog" here.\n'
            self.write("%s/note-%d.md" % (folder, i), body)
        start = time.time()
        code, out = run(self.vault, "summary")
        elapsed = time.time() - start
        data = json.loads(out)
        self.assertGreaterEqual(data["metrics"]["notes_scanned"], 2000)
        self.assertEqual(data["metrics"]["quotes_failed"], 0)
        self.assertLess(elapsed, 5.0, "summary took %.2fs" % elapsed)


if __name__ == "__main__":
    unittest.main()
