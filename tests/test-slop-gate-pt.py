#!/usr/bin/env python3
"""Hermetic tests for slop-gate's optional Portuguese (pt-BR) patterns.

The gate stays English-only by default; these tests assert that both the
opt-in `--lang pt` path and the untouched English path behave as documented.

Run: python3 tests/test-slop-gate-pt.py
"""

import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCAN = os.path.join(
    os.path.dirname(HERE), ".claude", "skills", "slop-gate", "scripts", "scan.py"
)

_spec = importlib.util.spec_from_file_location("slop_scan", SCAN)
assert _spec is not None and _spec.loader is not None
scan_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(scan_mod)


def run(args, stdin_text=None, env_extra=None):
    env = os.environ.copy()
    if env_extra:
        env.update(env_extra)
    proc = subprocess.run(
        [sys.executable, SCAN] + args,
        input=stdin_text,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        universal_newlines=True,
        env=env,
    )
    return proc.returncode, proc.stdout, proc.stderr


def write_temp(text):
    handle = tempfile.NamedTemporaryFile(
        "w", suffix=".md", delete=False, encoding="utf-8"
    )
    handle.write(text)
    handle.close()
    return handle.name


class ScanLevelTests(unittest.TestCase):
    def test_default_is_english_only(self):
        text = "Sinceramente, isso é ótimo. Não é só velocidade, é confiança."
        self.assertEqual(scan_mod.scan(text, lang="en"), [])

    def test_pt_honesty_framing(self):
        hits = scan_mod.scan("Sinceramente, isso é ótimo.", lang="pt")
        self.assertTrue(any("honesty" in hit for hit in hits))

    def test_pt_not_x_it_s_y_contrast(self):
        hits = scan_mod.scan("Não é só velocidade, é confiança.", lang="pt")
        self.assertTrue(any("contrast" in hit for hit in hits))
        hits = scan_mod.scan("Não apenas velocidade, mas também confiança.", lang="pt")
        self.assertTrue(any("contrast" in hit for hit in hits))

    def test_pt_throat_clearing_sycophancy_and_summary(self):
        hits = scan_mod.scan(
            "Vale ressaltar que isso é importante. Ótima pergunta!", lang="pt"
        )
        self.assertTrue(any("throat" in hit for hit in hits))
        self.assertTrue(any("sycophanc" in hit for hit in hits))
        hits = scan_mod.scan("Concluindo, vale reter a ideia.", lang="pt")
        self.assertTrue(any("summary" in hit for hit in hits))

    def test_pt_filler_counts_at_three(self):
        two = "jornada ecossistema"
        self.assertEqual(
            [h for h in scan_mod.scan(two, lang="pt") if "filler" in h], []
        )
        three = "jornada ecossistema robusto"
        self.assertTrue(
            any("filler" in hit for hit in scan_mod.scan(three, lang="pt"))
        )

    def test_pt_em_dash_needs_five(self):
        four = "um — dois — três — quatro — cinco"
        self.assertEqual(scan_mod.scan(four, lang="pt"), [])
        five = "um — dois — três — quatro — cinco — seis"
        hits = scan_mod.scan(five, lang="pt")
        self.assertTrue(any("em dash" in hit for hit in hits))

    def test_quoted_pt_tell_is_ignored(self):
        text = 'Ele escreveu: "Sinceramente, isso é ótimo" e seguiu.'
        self.assertEqual(scan_mod.scan(text, lang="pt"), [])

    def test_english_em_dash_still_fails(self):
        hits = scan_mod.scan("Hello — world", lang="en")
        self.assertTrue(any("em dash" in hit for hit in hits))


class CliTests(unittest.TestCase):
    def test_cli_pt_space_and_equals(self):
        path = write_temp("Sinceramente, isso é ótimo.\n")
        self.addCleanup(os.unlink, path)
        for args in (["--lang", "pt", path], ["--lang=pt", path]):
            code, out, _ = run(args)
            self.assertEqual(code, 1, msg=args)
            self.assertIn("honesty", out)

    def test_cli_default_ignores_portuguese(self):
        path = write_temp("Sinceramente, isso é ótimo.\n")
        self.addCleanup(os.unlink, path)
        code, out, _ = run([path])
        self.assertEqual(code, 0)
        self.assertIn("clear", out)

    def test_cli_invalid_language(self):
        path = write_temp("Sinceramente, isso é ótimo.\n")
        self.addCleanup(os.unlink, path)
        code, _, err = run(["--lang", "es", path])
        self.assertEqual(code, 2)
        self.assertIn("--lang", err)

    def test_cli_slop_ok_exempts(self):
        path = write_temp("slop-ok: fixture\nSinceramente, isso é ótimo.\n")
        self.addCleanup(os.unlink, path)
        code, out, _ = run(["--lang", "pt", path])
        self.assertEqual(code, 0)
        self.assertIn("exempt", out)

    def test_hook_honours_language_env(self):
        transcript = write_temp(
            json.dumps(
                {
                    "type": "assistant",
                    "message": {
                        "content": [{"type": "text", "text": "Sinceramente, isso é ótimo."}]
                    },
                }
            )
            + "\n"
        )
        self.addCleanup(os.unlink, transcript)
        payload = json.dumps(
            {"hook_event_name": "Stop", "transcript_path": transcript}
        )
        code, out, _ = run(
            ["--hook"], stdin_text=payload, env_extra={"SLOP_GATE_LANG": "pt"}
        )
        self.assertEqual(code, 0)
        self.assertIn("block", out)


if __name__ == "__main__":
    unittest.main()