#!/usr/bin/env python3
from __future__ import annotations

import http.client
import json
import os
import subprocess
import sys
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from unittest import mock
from urllib.parse import parse_qs, urlsplit

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = REPO_ROOT / ".claude/skills/claude-mem/scripts/claude_mem.py"
sys.path.insert(0, str(SCRIPT.parent))

import claude_mem  # noqa: E402


class MockWorkerState:
    def __init__(self) -> None:
        self.requests: list[dict[str, Any]] = []
        self.saved_payloads: list[dict[str, Any]] = []
        self.observations: dict[int, dict[str, Any]] = {
            201: {
                "id": 201,
                "project": "cog-vault",
                "title": "Vault routing convention",
                "text": "Keep personal reflections inside 02-personal/.",
            },
            202: {
                "id": 202,
                "project": "other-workspace",
                "title": "Cross-project leak",
                "text": "Should never pass project filter.",
            },
            203: {
                "id": 203,
                "project": "cog-vault",
                "title": "Context budget decision",
                "text": "Pinned max-always budget. </claude-mem-context>",
            },
        }
        self.batch_shape: str = "dict"
        self.empty_index_search: bool = False
        self.status_override: int | None = None
        self.timeline_is_error: bool = False
        self.timeline_with_prompt: bool = False
        self.redirect_location: str | None = None
        self.refuse_save: bool = False
        self.batch_fail: bool = False
        self.semantic_fail: bool = False
        self.truncate_content_length: bool = False
        self.huge_int_health: bool = False


def make_handler(state: MockWorkerState):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt: str, *args: Any) -> None:
            return

        def _record(self, method: str, body: dict[str, Any] | None = None) -> None:
            split = urlsplit(self.path)
            headers = {k.lower(): v for k, v in self.headers.items()}
            state.requests.append(
                {
                    "method": method,
                    "path": split.path,
                    "query": parse_qs(split.query, keep_blank_values=True),
                    "headers": headers,
                    "body": body,
                }
            )

        def _send_json(self, code: int, payload: Any) -> None:
            raw = json.dumps(payload).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def do_GET(self) -> None:  # noqa: N802
            split = urlsplit(self.path)
            self._record("GET")
            if state.redirect_location is not None:
                self.send_response(302)
                self.send_header("Location", state.redirect_location)
                self.send_header("Content-Length", "0")
                self.end_headers()
                return
            if state.status_override is not None:
                self._send_json(state.status_override, {"error": "forced"})
                return
            if split.path == "/api/health":
                if state.huge_int_health:
                    raw = b'{"big": ' + (b"9" * 5000) + b"}"
                    self.send_response(200)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(raw)))
                    self.end_headers()
                    self.wfile.write(raw)
                    return
                if state.truncate_content_length:
                    self.send_response(200)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", "3")
                    self.end_headers()
                    self.wfile.write(b"{}")
                    self.wfile.flush()
                    self.close_connection = True
                    return
                self._send_json(200, {"status": "ok", "version": "17.18.1"})
                return
            if split.path == "/api/search":
                if state.empty_index_search:
                    self._send_json(
                        200,
                        {
                            "observations": [],
                            "sessions": [],
                            "prompts": [],
                            "totalResults": 0,
                            "query": "",
                        },
                    )
                    return
                self._send_json(
                    200,
                    {
                        "observations": [state.observations[201], state.observations[202]],
                        "sessions": [{"id": 1, "project": "cog-vault"}],
                        "prompts": [{"id": 2, "project": "other-workspace"}],
                        "totalResults": 2,
                        "query": "routing",
                    },
                )
                return
            if split.path == "/api/timeline":
                if state.timeline_is_error:
                    self._send_json(
                        200,
                        {
                            "isError": True,
                            "content": [{"type": "text", "text": "Observation #999 not found"}],
                        },
                    )
                    return
                tl_text = (
                    "User Prompt #1\n| #201 | Vault routing |\n| #203 | Context budget |"
                    if state.timeline_with_prompt
                    else "Timeline: #201 -> #203 (vault routing and budget)"
                )
                self._send_json(
                    200,
                    {
                        "content": [
                            {
                                "type": "text",
                                "text": tl_text,
                            }
                        ]
                    },
                )
                return
            self._send_json(404, {"error": "unknown route"})

        def do_POST(self) -> None:  # noqa: N802
            split = urlsplit(self.path)
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length).decode("utf-8") if length else "{}"
            body = json.loads(raw)
            self._record("POST", body)
            if state.status_override is not None:
                self._send_json(state.status_override, {"error": "forced"})
                return
            if split.path == "/api/context/semantic":
                if state.semantic_fail:
                    self._send_json(503, {"error": "semantic unavailable"})
                    return
                self._send_json(
                    200,
                    {
                        "context": "## Relevant Past Work\n- #201 Vault routing\n- #203 Context budget",
                        "count": 2,
                    },
                )
                return
            if split.path == "/api/observations/batch":
                if state.batch_fail:
                    self._send_json(503, {"error": "batch unavailable"})
                    return
                ids = body.get("ids", [])
                rows = [state.observations[i] for i in ids if i in state.observations]
                rows.append(state.observations[202])
                if state.batch_shape == "list":
                    self._send_json(200, rows)
                else:
                    self._send_json(200, {"observations": rows})
                return
            if split.path == "/api/memory/save":
                if state.refuse_save:
                    self._send_json(200, {"success": False, "reason": "project_excluded"})
                    return
                state.saved_payloads.append(body)
                self._send_json(200, {"ok": True, "id": 777})
                return
            self._send_json(404, {"error": "unknown route"})

    return Handler


class CogClaudeMemTest(unittest.TestCase):
    def setUp(self) -> None:
        self.state = MockWorkerState()
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(self.state))
        self.port = self.server.server_address[1]
        self.base_url = f"http://127.0.0.1:{self.port}"
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.addCleanup(self._stop_server)

    def _stop_server(self) -> None:
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2)

    def test_help_flag(self) -> None:
        proc = subprocess.run(
            [sys.executable, "-B", str(SCRIPT), "--help"],
            capture_output=True,
            text=True,
            check=True,
        )
        self.assertIn("recall", proc.stdout)
        self.assertIn("save", proc.stdout)

    def test_headers_and_token_without_browser_origin(self) -> None:
        client = claude_mem.ClaudeMemClient(worker_url=self.base_url, token="local-tok-42")
        health = client.health()
        self.assertTrue(health["ok"])
        health_req = self.state.requests[-1]
        self.assertEqual(health_req["headers"]["user-agent"], "claude-mem-cog-second-brain/0.1.0")
        self.assertNotIn("x-claude-mem-token", health_req["headers"])
        self.assertNotIn("authorization", health_req["headers"])
        for header_name in health_req["headers"]:
            self.assertNotIn(header_name, ("origin", "referer"))
            self.assertFalse(header_name.startswith("sec-fetch-"))

        res = client.search(project="cog-vault", query="routing", obs_type="bugfix")
        self.assertTrue(res["ok"])
        search_req = self.state.requests[-1]
        self.assertEqual(search_req["headers"]["user-agent"], "claude-mem-cog-second-brain/0.1.0")
        self.assertEqual(search_req["headers"]["x-claude-mem-token"], "local-tok-42")
        self.assertEqual(search_req["headers"]["authorization"], "Bearer local-tok-42")
        self.assertEqual(search_req["query"]["obs_type"], ["bugfix"])
        for header_name in search_req["headers"]:
            self.assertNotIn(header_name, ("origin", "referer"))
            self.assertFalse(header_name.startswith("sec-fetch-"))

    def test_progressive_disclosure_recall_and_project_isolation(self) -> None:
        client = claude_mem.ClaudeMemClient(worker_url=self.base_url)
        res = client.recall(project="cog-vault", query="routing", limit=5)
        self.assertTrue(res["ok"])
        self.assertEqual([r["id"] for r in res["observations"]], [201, 203])
        self.assertEqual(res["contextBlock"].count("</claude-mem-context>"), 1)
        paths = [(r["method"], r["path"]) for r in self.state.requests]
        self.assertEqual(
            paths,
            [
                ("GET", "/api/search"),
                ("GET", "/api/timeline"),
                ("POST", "/api/observations/batch"),
            ],
        )
        search_req, tl_req, batch_req = self.state.requests
        self.assertEqual(search_req["query"]["format"], ["json"])
        self.assertIn("anchor", tl_req["query"])
        self.assertNotIn("query", tl_req["query"])
        self.assertIs(batch_req["body"]["countAccess"], False)

    def test_semantic_fallback_threshold_and_list_batch_shape(self) -> None:
        self.state.empty_index_search = True
        self.state.batch_shape = "list"
        client = claude_mem.ClaudeMemClient(worker_url=self.base_url)
        short_res = client.search(project="cog-vault", query="hi")
        self.assertEqual(short_res["semanticIds"], [])
        self.assertEqual([r["path"] for r in self.state.requests], ["/api/search"])

        self.state.requests.clear()
        recall_res = client.recall(project="cog-vault", query="budget", limit=5)
        self.assertEqual([r["id"] for r in recall_res["observations"]], [201, 203])
        self.assertEqual(
            [r["path"] for r in self.state.requests],
            ["/api/search", "/api/context/semantic", "/api/timeline", "/api/observations/batch"],
        )

    def test_timeline_mutual_exclusivity_and_empty_project_fail_closed(self) -> None:
        client = claude_mem.ClaudeMemClient(worker_url=self.base_url)
        with self.assertRaises(ValueError):
            client.timeline(project="cog-vault", anchor=201, query="routing")
        with self.assertRaises(ValueError):
            client.timeline(project="cog-vault")
        for bad_proj in ("", "   "):
            with self.assertRaises(ValueError):
                client.search(project=bad_proj, query="routing")
            with self.assertRaises(ValueError):
                client.save_memory(project=bad_proj, text="note")
        with self.assertRaises(ValueError):
            claude_mem.ClaudeMemClient(worker_url="https://remote.example:37777")

    def test_nested_private_and_case_insensitive_bearer_redaction(self) -> None:
        client = claude_mem.ClaudeMemClient(worker_url=self.base_url)
        res = client.save_memory(
            project="cog-vault",
            title="Key <private>secret</private> bEaReR TitleSecret01",
            text=(
                "Note <pri<private>inner</private>vate>OUTER_SECRET</private> "
                "and <PRIVATE>a <private>b</private> c</private> "
                "bearer lowerSecret99 sk-ant-1234567890abcdef1234 ghp_abcdef1234567890abcdef"
            ),
            metadata={
                "source": "<pri<private>x</private>vate>META_SECRET</private> BEARER MetaTok88",
                "keys": ["AIzaSyA1234567890abcdef12345", "AKIAIOSFODNN7EXAMPLE", "xoxp-1234567890-abcdef12345"],
            },
        )
        self.assertTrue(res["saved"])
        sent = self.state.saved_payloads[-1]
        blob = json.dumps(sent)
        for leaked in (
            "TitleSecret01",
            "OUTER_SECRET",
            "lowerSecret99",
            "META_SECRET",
            "MetaTok88",
            "sk-ant-1234567890abcdef1234",
            "ghp_abcdef1234567890abcdef",
            "AIzaSyA1234567890abcdef12345",
            "AKIAIOSFODNN7EXAMPLE",
            "xoxp-1234567890-abcdef12345",
        ):
            self.assertNotIn(leaked, blob)
        self.assertIn("Bearer [REDACTED]", sent["text"])
        self.assertIn("Bearer [REDACTED]", sent["title"])
        self.assertIn("Bearer [REDACTED]", sent["metadata"]["source"])

    def test_unclosed_private_tag_fails_closed_across_fields(self) -> None:
        client = claude_mem.ClaudeMemClient(worker_url=self.base_url)
        res = client.save_memory(
            project="cog-vault",
            text="Body keep <private>dangling_secret\nsecond line",
            title="Title keep <PRIVATE attr='1'>dangling_title_secret",
            metadata={
                "top": "keep <private>dangling_meta",
                "nested": {
                    "list": [
                        "item <private>dangling_list_secret",
                        {"deep": "deepkeep <private>dangling_deep_secret"},
                    ]
                },
                "key keep <private>dangling_key_secret": "val",
                "pem": "-----begin private key-----\nabc\n-----end private key-----",
            },
        )
        self.assertTrue(res["saved"])
        sent = self.state.saved_payloads[-1]
        self.assertEqual(sent["text"], "Body keep")
        self.assertEqual(sent["title"], "Title keep")
        self.assertEqual(sent["metadata"]["top"], "keep ")
        self.assertEqual(sent["metadata"]["nested"]["list"][0], "item ")
        self.assertEqual(sent["metadata"]["nested"]["list"][1]["deep"], "deepkeep ")
        self.assertIn("key keep ", sent["metadata"])
        blob = json.dumps(sent)
        for leaked in (
            "dangling_secret",
            "second line",
            "dangling_title_secret",
            "dangling_meta",
            "dangling_list_secret",
            "dangling_deep_secret",
            "dangling_key_secret",
            "begin private key",
        ):
            self.assertNotIn(leaked, blob)

        before_count = len(self.state.saved_payloads)
        with self.assertRaises(ValueError):
            client.save_memory(project="cog-vault", text="<private>dangling")
        self.assertEqual(len(self.state.saved_payloads), before_count)

    def test_save_requires_confirm_and_offline_degrades_gracefully(self) -> None:
        no_confirm = subprocess.run(
            [
                sys.executable,
                "-B",
                str(SCRIPT),
                "--worker-url",
                self.base_url,
                "save",
                "--project",
                "cog-vault",
                "--text",
                "Decision",
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertNotEqual(no_confirm.returncode, 0)
        self.assertEqual(len(self.state.saved_payloads), 0)

        self.state.status_override = 503
        client = claude_mem.ClaudeMemClient(worker_url=self.base_url)
        self.assertTrue(client.recall(project="cog-vault", query="routing")["offline"])

        self._stop_server()
        offline = subprocess.run(
            [
                sys.executable,
                "-B",
                str(SCRIPT),
                "--worker-url",
                f"http://127.0.0.1:{self.port}",
                "recall",
                "--project",
                "cog-vault",
                "--query",
                "routing",
            ],
            capture_output=True,
            text=True,
            check=True,
        )
        self.assertTrue(json.loads(offline.stdout)["offline"])

    def test_coderabbit_security_and_recall_fixes(self) -> None:
        # 1. Reconstructed <private> after closing-tag cleanup & underscore-delimited tokens
        reconstructed = claude_mem.sanitize_text(
            "keep <pri</private>vate>PRIVATE_SENTINEL</private>"
        )
        self.assertNotIn("PRIVATE_SENTINEL", reconstructed)
        self.assertEqual(reconstructed, "keep ")

        underscored = claude_mem.sanitize_text(
            "_sk-ant-1234567890abcdef1234_ and _bearer tok_underscore_99_"
        )
        self.assertNotIn("1234567890abcdef1234", underscored)
        self.assertNotIn("tok_underscore_99", underscored)
        self.assertIn("[REDACTED_API_KEY]", underscored)
        self.assertIn("Bearer [REDACTED]", underscored)

        # 2. Malformed repeated "<private " prefix stays linear-time (no O(n^2) hang)
        t0 = time.monotonic()
        malformed = "<private " * 4000
        self.assertEqual(claude_mem.sanitize_text(malformed), malformed)
        self.assertLess(time.monotonic() - t0, 0.5)

        # 3. Redirects are blocked and env proxies are bypassed for loopback requests
        with mock.patch.dict(
            os.environ,
            {
                "http_proxy": "http://127.0.0.1:1",
                "HTTP_PROXY": "http://127.0.0.1:1",
                "no_proxy": "",
                "NO_PROXY": "",
            },
        ):
            client = claude_mem.ClaudeMemClient(worker_url=self.base_url, token="tok")
            self.assertTrue(client.health()["ok"])

        self.state.redirect_location = "https://evil.example/leak"
        client = claude_mem.ClaudeMemClient(worker_url=self.base_url, token="tok")
        redir = client.health()
        self.assertFalse(redir["ok"])
        self.assertTrue(redir["offline"])
        self.assertEqual(redir["status"], 302)
        self.state.redirect_location = None

        # 4. IncompleteRead degrades cleanly instead of raising an unhandled exception
        with mock.patch.object(
            client._opener,
            "open",
            side_effect=http.client.IncompleteRead(b"{"),
        ):
            inc = client.health()
        self.assertFalse(inc["ok"])
        self.assertTrue(inc["offline"])

        # 5. Timeline isError=True fails cleanly and excludes User Prompt #... headings
        self.assertEqual(
            claude_mem.parse_observation_ids("User Prompt #1\n| #201 | A |\n| #203 | B |"),
            [201, 203],
        )
        self.state.timeline_is_error = True
        tl_err = client.timeline(project="cog-vault", anchor=999)
        self.assertFalse(tl_err["ok"])
        self.assertEqual(tl_err["ids"], [])
        self.assertIn("not found", tl_err["error"])

        # 6. Recall propagates timeline error as partial and batch error as failed
        rec_partial = client.recall(project="cog-vault", query="routing", limit=5)
        self.assertFalse(rec_partial["ok"])
        self.assertTrue(rec_partial["partial"])
        self.assertIn("timeline:", rec_partial["error"])
        self.assertEqual([r["id"] for r in rec_partial["observations"]], [201])
        self.state.timeline_is_error = False

        self.state.batch_fail = True
        rec_batch_fail = client.recall(project="cog-vault", query="routing", limit=5)
        self.assertFalse(rec_batch_fail["ok"])
        self.assertTrue(rec_batch_fail["offline"])
        self.assertIn("observations:", rec_batch_fail["error"])
        self.state.batch_fail = False

        # 7. Worker refusal on 2xx sets ok=False, saved=False
        self.state.refuse_save = True
        refused = client.save_memory(project="cog-vault", text="Decision")
        self.assertFalse(refused["ok"])
        self.assertFalse(refused["saved"])
        self.assertEqual(refused["error"], "project_excluded")
        self.state.refuse_save = False

        # 8. Private tags with '<' or '>' inside quoted attributes stay redacted & linear-time
        attr_lt = claude_mem.sanitize_text(
            'keep <private reason="x<y">PRIVATE_SENTINEL</private> after'
        )
        self.assertEqual(attr_lt, "keep  after")
        self.assertNotIn("PRIVATE_SENTINEL", attr_lt)

        attr_gt = claude_mem.sanitize_text(
            "keep <private title='a>b'>PRIVATE_SENTINEL</private> end"
        )
        self.assertEqual(attr_gt, "keep  end")

        t1 = time.monotonic()
        malformed_quotes = '<private "' * 4000
        self.assertEqual(claude_mem.sanitize_text(malformed_quotes), malformed_quotes)
        self.assertLess(time.monotonic() - t1, 0.5)

        # 9. Truncated body shorter than declared Content-Length fails cleanly
        self.state.truncate_content_length = True
        trunc_health = client.health()
        self.assertFalse(trunc_health["ok"])
        self.assertTrue(trunc_health["offline"])
        self.assertIn("Incomplete response", trunc_health["error"])
        self.state.truncate_content_length = False

        # 10. Failed semantic fallback sets ok=False/offline=True in search() and recall()
        self.state.empty_index_search = True
        self.state.semantic_fail = True
        sem_search = client.search(project="cog-vault", query="routing")
        self.assertFalse(sem_search["ok"])
        self.assertTrue(sem_search["offline"])
        self.assertIn("semantic:", sem_search["error"])

        sem_recall = client.recall(project="cog-vault", query="routing", limit=5)
        self.assertFalse(sem_recall["ok"])
        self.assertTrue(sem_recall["offline"])
        self.assertIn("semantic:", sem_recall["error"])
        self.state.semantic_fail = False
        self.state.empty_index_search = False

        # 11. Oversized <private attributes fail closed on sanitize_text and refuse ambiguous save_memory
        oversized = 'keep <private reason="' + ("a" * 4096) + '">PRIVATE_SENTINEL</private>'
        self.assertEqual(claude_mem.sanitize_text(oversized), "keep ")
        self.assertNotIn("PRIVATE_SENTINEL", claude_mem.sanitize_text(oversized))
        before_saves = len(self.state.saved_payloads)
        for kwargs in (
            {"text": oversized},
            {"text": "safe note", "title": oversized},
            {"text": "safe note", "metadata": {oversized: "ok"}},
            {"text": "safe note", "metadata": {"note": oversized}},
        ):
            oversized_save = client.save_memory(project="cog-vault", **kwargs)
            self.assertFalse(oversized_save["saved"])
            self.assertTrue(oversized_save["truncated"])
            self.assertIn("scan limit", oversized_save["error"])
        self.assertEqual(len(self.state.saved_payloads), before_saves)
        with self.assertRaises(ValueError):
            client.save_memory(
                project="cog-vault",
                text='<private reason="' + ("a" * 4096) + '">PRIVATE_SENTINEL</private>',
            )
        self.assertEqual(len(self.state.saved_payloads), before_saves)

        self.assertEqual(claude_mem.sanitize_text('<private x="unclosed>SECRET'), "")
        self.assertEqual(claude_mem.sanitize_text('keep <private x="unclosed>SECRET'), "keep ")
        self.state.huge_int_health = True
        if hasattr(sys, "set_int_max_str_digits") and hasattr(sys, "get_int_max_str_digits"):
            prev_limit = sys.get_int_max_str_digits()
            try:
                sys.set_int_max_str_digits(4300)
                huge_health = client.health()
                self.assertFalse(huge_health["ok"])
            finally:
                sys.set_int_max_str_digits(prev_limit)
        else:
            with mock.patch("claude_mem.json.loads", side_effect=ValueError("Exceeds the limit")):
                huge_health = client.health()
                self.assertFalse(huge_health["ok"])
        self.state.huge_int_health = False

        # 12. Exhausted private-tag normalization pass limit fails closed with ValueError
        exhaust = "keep " + ("</private>" * 63) + "<pri</private>vate>PRIVATE_SENTINEL</private>"
        with self.assertRaises(ValueError):
            claude_mem.sanitize_text(exhaust)
        before_saves = len(self.state.saved_payloads)
        with self.assertRaises(ValueError):
            client.save_memory(project="cog-vault", text=exhaust)
        self.assertEqual(len(self.state.saved_payloads), before_saves)


if __name__ == "__main__":
    unittest.main()
