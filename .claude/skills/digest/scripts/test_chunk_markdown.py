#!/usr/bin/env python3
"""Hermetic tests for chunk_markdown.py. Run: python3 test_chunk_markdown.py"""

import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "chunk_markdown.py")
sys.path.insert(0, HERE)
import chunk_markdown as cm  # noqa: E402

DOC = """# Title

Intro line.

## Alpha

Alpha body one two three.

```
## not a heading
```

## Beta

### Beta one

Beta one body.

### Beta two

Beta two body.
"""


class ChunkTests(unittest.TestCase):
    def test_split_on_top_heading_level(self):
        plan = cm.build_plan(DOC, 2, 1500)
        titles = [c["title"] for c in plan]
        self.assertEqual(titles, ["Preamble", "Alpha", "Beta"])

    def test_fenced_heading_is_ignored(self):
        plan = cm.build_plan(DOC, 2, 1500)
        alpha = [c for c in plan if c["title"] == "Alpha"][0]
        self.assertIn("## not a heading", alpha["text"])
        self.assertEqual(len(plan), 3)

    def test_oversized_chunk_splits_at_next_level(self):
        plan = cm.build_plan(DOC, 2, 8)
        titles = [c["title"] for c in plan]
        self.assertIn("Beta one", titles)
        self.assertIn("Beta two", titles)

    def test_no_headings_splits_paragraphs(self):
        text = "\n\n".join("word " * 40 for _ in range(6))
        plan = cm.build_plan(text, 0, 100)
        self.assertGreater(len(plan), 1)
        for c in plan:
            self.assertLessEqual(c["words"], 100)

    def test_chunks_cover_all_words(self):
        plan = cm.build_plan(DOC, 2, 1500)
        total = sum(c["words"] for c in plan)
        self.assertEqual(total, len(DOC.split()))

    def test_cli_help_and_out_dir(self):
        r = subprocess.run([sys.executable, SCRIPT, "--help"],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 0)
        self.assertIn("--max-words", r.stdout)
        with tempfile.TemporaryDirectory() as d:
            src = os.path.join(d, "doc.md")
            with open(src, "w") as f:
                f.write(DOC)
            out = os.path.join(d, "out")
            r = subprocess.run(
                [sys.executable, SCRIPT, src, "--level", "2",
                 "--out-dir", out], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            data = json.loads(r.stdout)
            self.assertEqual(data["chunk_count"], 3)
            self.assertEqual(sorted(os.listdir(out)),
                             [c["slug"] + ".md" for c in data["chunks"]])

    def test_missing_file_errors(self):
        r = subprocess.run([sys.executable, SCRIPT, "/nonexistent/x.md"],
                           capture_output=True, text=True)
        self.assertNotEqual(r.returncode, 0)


if __name__ == "__main__":
    unittest.main()
