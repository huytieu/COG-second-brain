#!/usr/bin/env python3
"""Hermetic tests for scripts/context-bill.py.

Every test builds a throwaway vault in a temporary directory and passes it
with --root. Nothing reads the real repository content.

Run: python3 tests/test-context-bill.py
"""

import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(os.path.dirname(HERE), "scripts", "context-bill.py")

_spec = importlib.util.spec_from_file_location("context_bill", SCRIPT)
bill_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(bill_mod)


def write(path, text):
    folder = os.path.dirname(path)
    if folder and not os.path.isdir(folder):
        os.makedirs(folder)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)


def skill_text(name, description, body):
    return "---\nname: %s\ndescription: %s\n---\n%s" % (name, description, body)


def run(args):
    proc = subprocess.run(
        [sys.executable, SCRIPT] + args,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        universal_newlines=True,
    )
    return proc.returncode, proc.stdout, proc.stderr


class VaultCase(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="context-bill-test-")
        self.addCleanup(shutil.rmtree, self.root, True)
        write(os.path.join(self.root, "CLAUDE.md"), "a" * 400)  # 100 tokens
        write(os.path.join(self.root, "AGENTS.md"), "b" * 800)  # 200 tokens
        write(os.path.join(self.root, ".cursorrules"), "c" * 40)  # 10 tokens
        skills = os.path.join(self.root, ".claude", "skills")
        write(
            os.path.join(skills, "small", "SKILL.md"),
            skill_text("small", "Use when small.", "x" * 40),
        )
        write(
            os.path.join(skills, "big", "SKILL.md"),
            skill_text("big", "Use when big things happen.", "y" * 4000),
        )
        write(os.path.join(skills, "big", "references", "more.md"), "z" * 80)


class EstimateTests(unittest.TestCase):
    def test_empty_is_zero(self):
        self.assertEqual(bill_mod.estimate_tokens(""), 0)

    def test_rounds_up(self):
        self.assertEqual(bill_mod.estimate_tokens("abcd"), 1)
        self.assertEqual(bill_mod.estimate_tokens("abcde"), 2)


class FrontmatterTests(unittest.TestCase):
    def parse(self, text):
        lines, body = bill_mod.split_frontmatter(text)
        return bill_mod.parse_frontmatter(lines), body

    def test_plain_and_quoted(self):
        fields, body = self.parse('---\nname: a\ndescription: "Use when X: Y"\n---\nBody')
        self.assertEqual(fields["name"], "a")
        self.assertEqual(fields["description"], "Use when X: Y")
        self.assertEqual(body, "Body")

    def test_folded_scalar(self):
        fields, _ = self.parse("---\nname: a\ndescription: >\n  one\n  two\nroles: [all]\n---\n")
        self.assertEqual(fields["description"], "one two")
        self.assertEqual(fields["roles"], "[all]")

    def test_literal_scalar(self):
        fields, _ = self.parse("---\ndescription: |\n  one\n  two\n---\n")
        self.assertEqual(fields["description"], "one\ntwo")

    def test_plain_continuation(self):
        fields, _ = self.parse("---\ndescription: first\n  second\n---\n")
        self.assertEqual(fields["description"], "first second")

    def test_no_frontmatter(self):
        fields, body = self.parse("# Title\ntext")
        self.assertEqual(fields, {})
        self.assertEqual(body, "# Title\ntext")

    def test_unclosed_frontmatter_is_body(self):
        fields, body = self.parse("---\nname: a\nno end")
        self.assertEqual(fields, {})
        self.assertTrue(body.startswith("---"))


class BillTests(VaultCase):
    def test_always_layer_counts(self):
        bill = bill_mod.build_bill(self.root)
        files = {row["name"]: row["tokens"] for row in bill["always_loaded"]["files"]}
        self.assertEqual(files, {"CLAUDE.md": 100, "AGENTS.md": 200, ".cursorrules": 10})
        self.assertEqual(bill["always_loaded"]["files_tokens"], 310)
        # small: len("small")+len("Use when small.")=5+15=20 chars -> 5 tokens
        # big: 3+27=30 chars -> 8 tokens
        self.assertEqual(bill["always_loaded"]["skill_catalog_tokens"], 13)
        self.assertEqual(bill["always_loaded"]["total_tokens"], 323)

    def test_missing_optional_files_skipped(self):
        bill = bill_mod.build_bill(self.root)
        names = [row["name"] for row in bill["always_loaded"]["files"]]
        self.assertNotIn("GEMINI.md", names)

    def test_skills_sorted_by_body_cost(self):
        bill = bill_mod.build_bill(self.root)
        self.assertEqual([row["name"] for row in bill["skills"]], ["big", "small"])
        big = bill["skills"][0]
        self.assertEqual(big["body_tokens"], 1000)
        self.assertEqual(big["on_demand_files"], 1)
        self.assertEqual(big["on_demand_tokens"], 20)
        self.assertEqual(big["invoked_tokens"], 1008)

    def test_name_falls_back_to_folder(self):
        write(
            os.path.join(self.root, ".claude", "skills", "nameless", "SKILL.md"),
            "---\ndescription: Use when nameless.\n---\nbody",
        )
        bill = bill_mod.build_bill(self.root)
        self.assertIn("nameless", [row["name"] for row in bill["skills"]])

    def test_root_skills_dir_fallback(self):
        other = tempfile.mkdtemp(prefix="context-bill-test-")
        self.addCleanup(shutil.rmtree, other, True)
        write(os.path.join(other, "skills", "only", "SKILL.md"), skill_text("only", "Use when.", "body"))
        bill = bill_mod.build_bill(other)
        self.assertEqual(bill["skills_dir"], "skills")
        self.assertEqual(len(bill["skills"]), 1)

    def test_no_skills_dir(self):
        empty = tempfile.mkdtemp(prefix="context-bill-test-")
        self.addCleanup(shutil.rmtree, empty, True)
        bill = bill_mod.build_bill(empty)
        self.assertEqual(bill["skills"], [])
        self.assertEqual(bill["always_loaded"]["total_tokens"], 0)

    def test_crlf_matches_lf(self):
        lf = tempfile.mkdtemp(prefix="context-bill-test-")
        crlf = tempfile.mkdtemp(prefix="context-bill-test-")
        self.addCleanup(shutil.rmtree, lf, True)
        self.addCleanup(shutil.rmtree, crlf, True)
        text = skill_text("a", "Use when.", "line1\nline2\n")
        write(os.path.join(lf, "skills", "a", "SKILL.md"), text)
        os.makedirs(os.path.join(crlf, "skills", "a"))
        with open(os.path.join(crlf, "skills", "a", "SKILL.md"), "w", newline="") as handle:
            handle.write(text.replace("\n", "\r\n"))
        self.assertEqual(
            bill_mod.build_bill(lf)["skills"][0]["body_tokens"],
            bill_mod.build_bill(crlf)["skills"][0]["body_tokens"],
        )


class CliTests(VaultCase):
    def test_help(self):
        code, out, _ = run(["--help"])
        self.assertEqual(code, 0)
        self.assertIn("--check", out)
        self.assertIn("--max-always", out)

    def test_markdown_default(self):
        code, out, _ = run(["--root", self.root])
        self.assertEqual(code, 0)
        self.assertIn("| AGENTS.md | instruction file | 200 |", out)
        self.assertIn("estimated as characters divided by 4", out)
        # big sorts above small
        self.assertLess(out.index("| big |"), out.index("| small |"))
        # AGENTS.md (200) sorts above CLAUDE.md (100)
        self.assertLess(out.index("| AGENTS.md |"), out.index("| CLAUDE.md |"))

    def test_json_format(self):
        code, out, _ = run(["--root", self.root, "--format", "json"])
        self.assertEqual(code, 0)
        data = json.loads(out)
        self.assertEqual(data["always_loaded"]["total_tokens"], 323)
        self.assertEqual(data["skills"][0]["name"], "big")

    def test_check_passes(self):
        code, out, _ = run(["--root", self.root, "--check", "--max-always", "1000", "--max-skill", "2000"])
        self.assertEqual(code, 0)
        self.assertIn("ok always-loaded", out)

    def test_check_fails_always_and_names_offenders(self):
        code, out, _ = run(["--root", self.root, "--check", "--max-always", "300"])
        self.assertEqual(code, 1)
        self.assertIn("OVER BUDGET always-loaded", out)
        self.assertIn("offender: AGENTS.md", out)
        self.assertIn("largest description: big", out)

    def test_check_fails_skill_and_names_offender(self):
        code, out, _ = run(["--root", self.root, "--check", "--max-skill", "500"])
        self.assertEqual(code, 1)
        self.assertIn("offender: big", out)
        self.assertNotIn("offender: small", out)

    def test_check_boundary_is_inclusive(self):
        code, _, _ = run(["--root", self.root, "--check", "--max-skill", "1000"])
        self.assertEqual(code, 0)

    def test_check_needs_a_limit(self):
        code, _, err = run(["--root", self.root, "--check"])
        self.assertEqual(code, 2)
        self.assertIn("--max-always", err)

    def test_check_reads_the_budget_file_by_default(self):
        os.makedirs(os.path.join(self.root, "scripts"))
        with open(os.path.join(self.root, "scripts", "context-budget.txt"), "w", encoding="utf-8") as handle:
            handle.write("# comment\nmax-always 300\nmax-skill 5000\n")
        code, out, _ = run(["--root", self.root, "--check"])
        self.assertEqual(code, 1)
        self.assertIn("OVER BUDGET always-loaded", out)
        # An explicit flag wins over the file.
        code, _, _ = run(["--root", self.root, "--check", "--max-always", "100000", "--max-skill", "100000"])
        self.assertEqual(code, 0)

    def test_negative_limit_rejected(self):
        code, _, _ = run(["--root", self.root, "--check", "--max-skill", "-1"])
        self.assertEqual(code, 2)

    def test_bad_root(self):
        code, _, _ = run(["--root", os.path.join(self.root, "missing")])
        self.assertEqual(code, 2)

    def test_write_adds_generated_header(self):
        code, out, _ = run(["--root", self.root, "--write", "docs/context-bill.md"])
        self.assertEqual(code, 0)
        self.assertEqual(out, "")
        with open(os.path.join(self.root, "docs", "context-bill.md"), encoding="utf-8") as handle:
            text = handle.read()
        self.assertTrue(text.startswith("<!-- GENERATED FILE. Do not edit by hand."))
        self.assertIn("## Always-loaded layer", text)
        self.assertIn("| big |", text)

    def test_write_is_deterministic(self):
        run(["--root", self.root, "--write", "out.md"])
        with open(os.path.join(self.root, "out.md"), encoding="utf-8") as handle:
            first = handle.read()
        run(["--root", self.root, "--write", "out.md"])
        with open(os.path.join(self.root, "out.md"), encoding="utf-8") as handle:
            self.assertEqual(first, handle.read())

    def test_does_not_modify_inputs(self):
        before = {}
        for folder, _d, files in os.walk(self.root):
            for name in files:
                path = os.path.join(folder, name)
                with open(path, "rb") as handle:
                    before[path] = handle.read()
        run(["--root", self.root])
        run(["--root", self.root, "--format", "json"])
        run(["--root", self.root, "--check", "--max-always", "1"])
        after = {}
        for folder, _d, files in os.walk(self.root):
            for name in files:
                path = os.path.join(folder, name)
                with open(path, "rb") as handle:
                    after[path] = handle.read()
        self.assertEqual(before, after)


if __name__ == "__main__":
    unittest.main()
