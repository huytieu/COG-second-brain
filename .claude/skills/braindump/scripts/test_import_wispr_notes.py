#!/usr/bin/env python3
"""Hermetic tests for import_wispr_notes.py. Run: python3 test_import_wispr_notes.py"""

import io
import json
import os
import sqlite3
import sys
import tempfile
import unittest
from contextlib import redirect_stdout

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import import_wispr_notes as iw  # noqa: E402

SCHEMA = (
    "CREATE TABLE Notes (id VARCHAR(36) PRIMARY KEY, title VARCHAR(255) NOT NULL, "
    "contentPreview TEXT NOT NULL, content TEXT NOT NULL, createdAt DATETIME NOT NULL, "
    "modifiedAt DATETIME NOT NULL, isDeleted TINYINT(1) NOT NULL DEFAULT 0)"
)


class ImportTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.vault = os.path.join(self.tmp.name, "vault")
        os.makedirs(self.vault)
        self.db = os.path.join(self.tmp.name, "flow.sqlite")
        con = sqlite3.connect(self.db)
        con.execute(SCHEMA)
        con.close()

    def tearDown(self):
        self.tmp.cleanup()

    def add(self, note_id, title, content, created, deleted=0):
        con = sqlite3.connect(self.db)
        con.execute(
            "INSERT INTO Notes VALUES (?, ?, ?, ?, ?, ?, ?)",
            (note_id, title, content[:20], content, created, created, deleted),
        )
        con.commit()
        con.close()

    def run_import(self, *extra):
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = iw.main(["--vault", self.vault, "--db", self.db] + list(extra))
        return code, json.loads(buf.getvalue())

    def test_writes_voice_capture_with_frontmatter(self):
        self.add("a-1", "Pricing idea", "Raise the team tier.\n", "2026-12-01 02:03:04.500 +00:00")
        code, report = self.run_import()
        self.assertEqual(code, 0)
        captured = iw.parse_stamp("2026-12-01 02:03:04.500 +00:00")
        name = "00-inbox/voice-%s-pricing-idea.md" % captured.strftime("%Y-%m-%d-%H%M")
        self.assertEqual(report["written"], [name])
        with open(os.path.join(self.vault, name), encoding="utf-8") as fh:
            text = fh.read()
        self.assertIn("source: wispr-flow\n", text)
        self.assertIn("wispr_note_id: a-1\n", text)
        self.assertIn('title: "Pricing idea"\n', text)
        self.assertIn("captured_at: " + captured.isoformat(timespec="seconds"), text)
        self.assertTrue(text.rstrip().endswith("Raise the team tier."))

    def test_second_run_skips_notes_already_in_vault_even_after_filing(self):
        self.add("a-1", "", "First thought here", "2026-12-01 02:03:04 +00:00")
        _, first = self.run_import()
        moved = os.path.join(self.vault, "04-projects", "x", "braindumps")
        os.makedirs(moved)
        os.rename(os.path.join(self.vault, first["written"][0]), os.path.join(moved, "note.md"))
        _, second = self.run_import()
        self.assertEqual(second["written"], [])
        self.assertEqual(second["skipped"], 1)

    def test_deleted_empty_and_old_notes_are_left_out(self):
        self.add("d", "gone", "deleted body", "2026-12-01 00:00:00 +00:00", deleted=1)
        self.add("e", "empty", "   ", "2026-12-01 00:00:00 +00:00")
        self.add("o", "old", "old body", "2026-01-01 12:00:00 +00:00")
        self.add("n", "new", "new body", "2026-12-05 12:00:00 +00:00")
        _, report = self.run_import("--since", "2026-06-01")
        self.assertEqual(len(report["written"]), 1)
        self.assertIn("-new.md", report["written"][0])

    def test_dry_run_writes_nothing(self):
        self.add("a", "t", "body", "2026-12-01 00:00:00 +00:00")
        _, report = self.run_import("--dry-run")
        self.assertEqual(len(report["written"]), 1)
        self.assertFalse(os.path.exists(os.path.join(self.vault, "00-inbox")))

    def test_same_minute_same_slug_gets_suffix(self):
        self.add("a", "Idea", "one", "2026-12-01 00:00:01 +00:00")
        self.add("b", "Idea", "two", "2026-12-01 00:00:30 +00:00")
        _, report = self.run_import()
        self.assertEqual(len(report["written"]), 2)
        self.assertTrue(report["written"][1].endswith("-idea-2.md"))

    def test_schema_change_exits_2(self):
        con = sqlite3.connect(self.db)
        con.execute("DROP TABLE Notes")
        con.execute("CREATE TABLE Notes (id TEXT, body TEXT)")
        con.close()
        code, report = self.run_import()
        self.assertEqual(code, 2)
        self.assertIn("schema changed", report["error"])

    def test_missing_database_exits_2(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = iw.main(["--vault", self.vault, "--db", os.path.join(self.tmp.name, "none")])
        self.assertEqual(code, 2)

    def test_parse_stamp_handles_offsets(self):
        a = iw.parse_stamp("2026-12-01 10:00:00 +07:00")
        b = iw.parse_stamp("2026-12-01T03:00:00Z")
        self.assertEqual(a, b)


if __name__ == "__main__":
    unittest.main()
