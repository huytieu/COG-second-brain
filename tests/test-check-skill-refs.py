#!/usr/bin/env python3
"""Hermetic tests for scripts/check-skill-refs.py.

Each test builds a small repo in a temporary directory. Nothing reads the
real repo. Run: python3 tests/test-check-skill-refs.py
"""

import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(os.path.dirname(HERE), "scripts", "check-skill-refs.py")


def write(root, rel, text=""):
    path = os.path.join(root, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)
    return path


def skill(root, name, body):
    write(root, ".claude/skills/%s/SKILL.md" % name,
          "---\nname: %s\ndescription: test\n---\n\n%s\n" % (name, body))


def agent(root, name, body="Agent body."):
    write(root, ".claude/agents/%s.md" % name,
          "---\nname: %s\ndescription: test\n---\n\n%s\n" % (name, body))


def run(root, *extra):
    proc = subprocess.run(
        [sys.executable, SCRIPT, "--root", root] + list(extra),
        stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        universal_newlines=True)
    return proc


def missing(root, *extra):
    proc = run(root, "--json", *extra)
    return [(m["kind"], m["token"]) for m in json.loads(proc.stdout)["missing"]]


class CheckSkillRefsTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = self._tmp.name
        self.addCleanup(self._tmp.cleanup)

    def test_help_exits_zero(self):
        proc = subprocess.run([sys.executable, SCRIPT, "--help"],
                              stdout=subprocess.PIPE, universal_newlines=True)
        self.assertEqual(proc.returncode, 0)
        self.assertIn("--strict", proc.stdout)

    def test_existing_path_is_not_reported(self):
        write(self.root, "scripts/tool.sh", "#!/bin/sh\n")
        skill(self.root, "alpha", "Run `scripts/tool.sh` first.")
        self.assertEqual(missing(self.root), [])

    def test_missing_script_is_reported(self):
        skill(self.root, "alpha", "Run `scripts/gone.py` first.")
        self.assertEqual(missing(self.root), [("path", "scripts/gone.py")])

    def test_missing_known_directory_without_extension(self):
        skill(self.root, "alpha", "Read `docs/guides/` for detail.")
        self.assertEqual(missing(self.root), [("path", "docs/guides/")])

    def test_markdown_link_resolves_from_skill_folder(self):
        write(self.root, ".claude/skills/alpha/references/a.md", "x")
        skill(self.root, "alpha",
              "See [a](references/a.md) and [b](references/b.md).")
        self.assertEqual(missing(self.root), [("path", "references/b.md")])

    def test_external_links_and_anchors_are_skipped(self):
        skill(self.root, "alpha",
              "[x](https://example.com/a.md) [y](#section) [z](mailto:a@b.c)")
        self.assertEqual(missing(self.root), [])

    def test_bare_example_filename_is_not_flagged(self):
        skill(self.root, "alpha", "Save it as `notes.md` or `hero-card.png`.")
        self.assertEqual(missing(self.root), [])

    def test_bare_script_name_is_flagged_unless_present(self):
        skill(self.root, "alpha", "Edit `kit.toml` and run `helper.sh`.")
        write(self.root, "scripts/helper.sh", "x")
        self.assertEqual(missing(self.root), [("path", "kit.toml")])

    def test_placeholders_are_skipped(self):
        skill(self.root, "alpha",
              "Write `01-daily/YYYY-MM-DD.md` and `docs/<name>.md` "
              "and `docs/{slug}.md`.")
        self.assertEqual(missing(self.root, "--allowlist", os.devnull), [])

    def test_line_suffix_and_anchor_are_stripped(self):
        write(self.root, "docs/a.md", "x")
        skill(self.root, "alpha", "See `docs/a.md:12` and `docs/a.md#top`.")
        self.assertEqual(missing(self.root), [])

    def test_fenced_block_checks_only_repo_paths(self):
        skill(self.root, "alpha",
              "```bash\ncat example.md\nbash scripts/missing.sh\n```\n")
        self.assertEqual(missing(self.root), [("path", "scripts/missing.sh")])

    def test_glob_needs_one_match(self):
        write(self.root, "docs/one.md", "x")
        skill(self.root, "alpha", "Read `docs/*.md` and `scripts/*.sh`.")
        self.assertEqual(missing(self.root), [("path", "scripts/*.sh")])

    def test_skill_reference_in_backticks_and_prose(self):
        skill(self.root, "alpha", "Use `/beta` then /gamma and `/help`.")
        skill(self.root, "beta", "Body.")
        self.assertEqual(missing(self.root), [("skill", "/gamma")])

    def test_prose_slash_inside_words_and_paths_is_ignored(self):
        skill(self.root, "alpha", "Pick yes/no and/or read /tmp/file today.")
        self.assertEqual(missing(self.root), [])

    def test_command_file_counts_as_a_skill(self):
        write(self.root, ".claude/commands/ship-it.md", "x")
        skill(self.root, "alpha", "Run `/ship-it`.")
        self.assertEqual(missing(self.root), [])

    def test_subagent_names(self):
        agent(self.root, "worker-file-ops")
        skill(self.root, "alpha",
              'Spawn `worker-file-ops`, `worker-missing` and '
              'subagent_type: "general-purpose" and subagent_type: ghost-agent.')
        self.assertEqual(
            sorted(missing(self.root)),
            [("agent", "ghost-agent"), ("agent", "worker-missing")])

    def test_agent_files_are_scanned_too(self):
        agent(self.root, "checker", "Read `scripts/absent.py`.")
        found = json.loads(run(self.root, "--json").stdout)["missing"]
        self.assertEqual(found[0]["file"], ".claude/agents/checker.md")

    def test_allowlist_patterns(self):
        skill(self.root, "alpha",
              "Read `00-inbox/MY-PROFILE.md`, `MY-INTERESTS.md`, "
              "`04-projects/demo/spec.md` and `scripts/gone.py`.")
        write(self.root, "scripts/skill-refs-allowlist.txt",
              "# runtime files\nMY-*.md\n00-inbox/\n04-projects/\n")
        self.assertEqual(missing(self.root), [("path", "scripts/gone.py")])

    def test_allowlist_slash_entry(self):
        skill(self.root, "alpha", "Run `/external-tool`.")
        write(self.root, "scripts/skill-refs-allowlist.txt", "/external-tool\n")
        self.assertEqual(missing(self.root), [])

    def test_strict_exit_codes(self):
        skill(self.root, "alpha", "Run `scripts/gone.py`.")
        self.assertEqual(run(self.root).returncode, 0)
        self.assertEqual(run(self.root, "--strict").returncode, 1)
        write(self.root, "scripts/gone.py", "x")
        self.assertEqual(run(self.root, "--strict").returncode, 0)

    def test_text_output_names_file_line_and_token(self):
        skill(self.root, "alpha", "Line one.\nRun `scripts/gone.py`.")
        out = run(self.root).stdout
        self.assertIn(".claude/skills/alpha/SKILL.md:", out)
        self.assertIn("missing path: scripts/gone.py", out)
        self.assertIn("1 missing reference(s)", out)

    def test_empty_repo(self):
        proc = run(self.root, "--strict")
        self.assertEqual(proc.returncode, 0)
        self.assertIn("0 file(s) scanned", proc.stdout)


if __name__ == "__main__":
    unittest.main(verbosity=2)
