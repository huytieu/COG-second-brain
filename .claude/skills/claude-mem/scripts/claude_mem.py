#!/usr/bin/env python3
"""Local-first Claude-Mem HTTP worker client for COG Second Brain.

Standard library only (Python 3.8+). Communicates exclusively with the
loopback Claude-Mem worker (default http://127.0.0.1:37777) using 3-step
progressive disclosure (search -> timeline -> get_observations) and opt-in
durable saves with pre-save private-tag and secret redaction.
"""
from __future__ import annotations

import argparse
import http.client
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

DEFAULT_WORKER_URL = "http://127.0.0.1:37777"
USER_AGENT = "claude-mem-cog-second-brain/0.1.0"
LOOPBACK_HOSTS = {"127.0.0.1", "localhost", "::1"}
DEFAULT_TIMEOUT_SECONDS = 5.0
MAX_PRIVATE_PASSES = 64
MAX_RESPONSE_BYTES = 4 * 1024 * 1024

# Bound attribute scanning per <private opener to O(1) while allowing quoted "<" / ">".
_PRIVATE_OPEN_CANDIDATE_RE = re.compile(r"<private(?=\s|>)", re.IGNORECASE)
_PRIVATE_CLOSE_RE = re.compile(r"</private(?:\s[^<>]*)?>", re.IGNORECASE)
_MAX_PRIVATE_ATTR_SCAN = 4096
_OPENER_SCAN_LIMIT_REACHED = -2
_OPENER_UNCLOSED_EOF = -3

_BEARER_RE = re.compile(r"(?i)(?<![A-Za-z0-9])Bearer\s+[A-Za-z0-9._~+/=-]+")
_PEM_BLOCK_RE = re.compile(
    r"-----BEGIN (?:[A-Z0-9 ]+ )?PRIVATE KEY-----[\s\S]*?-----END (?:[A-Z0-9 ]+ )?PRIVATE KEY-----",
    re.IGNORECASE,
)
_SECRET_PATTERNS: tuple[tuple[re.Pattern[str], str], ...] = (
    (_PEM_BLOCK_RE, "[REDACTED_PRIVATE_KEY]"),
    (_BEARER_RE, "Bearer [REDACTED]"),
    (re.compile(r"(?<![A-Za-z0-9])sk-(?:proj-|ant-|live-|test-)?[A-Za-z0-9_-]{16,}(?![A-Za-z0-9])"), "[REDACTED_API_KEY]"),
    (re.compile(r"(?<![A-Za-z0-9])gh[pousr]_[A-Za-z0-9_]{16,}(?![A-Za-z0-9])"), "[REDACTED_GITHUB_TOKEN]"),
    (re.compile(r"(?<![A-Za-z0-9])github_pat_[A-Za-z0-9_]{20,}(?![A-Za-z0-9])"), "[REDACTED_GITHUB_TOKEN]"),
    (re.compile(r"(?<![A-Za-z0-9])AIza[0-9A-Za-z_-]{20,}(?![A-Za-z0-9])"), "[REDACTED_API_KEY]"),
    (re.compile(r"(?<![A-Za-z0-9])AKIA[0-9A-Z]{16}(?![A-Za-z0-9])"), "[REDACTED_AWS_KEY]"),
    (re.compile(r"(?<![A-Za-z0-9])xox[bpas]-[0-9A-Za-z-]{10,}(?![A-Za-z0-9])"), "[REDACTED_SLACK_TOKEN]"),
)
_CLOSING_CONTEXT_RE = re.compile(r"</claude-mem-context>", re.IGNORECASE)
_USER_PROMPT_HEADING_RE = re.compile(r"\bUser Prompt\s+#\d+\b", re.IGNORECASE)
_OBS_ID_RE = re.compile(r"#(\d+)\b")


def validate_worker_url(worker_url: str) -> str:
    raw = (worker_url or DEFAULT_WORKER_URL).strip().rstrip("/")
    parsed = urllib.parse.urlsplit(raw)
    if parsed.scheme not in ("http", "https"):
        raise ValueError("worker_url must use http or https scheme")
    host = (parsed.hostname or "").lower()
    if host not in LOOPBACK_HOSTS:
        raise ValueError(
            f"worker_url host must be loopback (127.0.0.1, localhost, or ::1), got {host!r}"
        )
    if parsed.username or parsed.password:
        raise ValueError("worker_url must not contain embedded credentials")
    if parsed.query or parsed.fragment:
        raise ValueError("worker_url must not contain query or fragment components")
    return raw


def require_project(project: str | None) -> str:
    if not isinstance(project, str) or not project.strip():
        raise ValueError("project must be a non-empty string")
    cleaned = project.strip()
    if "\r" in cleaned or "\n" in cleaned:
        raise ValueError("project must not contain CR or LF characters")
    return cleaned


def _find_private_opener_end(text: str, start: int) -> int:
    n = len(text)
    pos = start + 8  # len("<private")
    if pos >= n:
        return -1
    if text[pos] == ">":
        return pos + 1
    if not text[pos].isspace():
        return -1
    scan_cap = pos + _MAX_PRIVATE_ATTR_SCAN
    limit = min(n, scan_cap)
    quote: str | None = None
    saw_gt_in_quote = False
    j = pos + 1
    while j < limit:
        ch = text[j]
        if quote is None:
            if ch == ">":
                return j + 1
            if ch == "<":
                return -1
            if ch in ('"', "'"):
                quote = ch
        else:
            if ch == ">":
                saw_gt_in_quote = True
            elif ch == quote:
                quote = None
        j += 1
    if j >= scan_cap:
        return _OPENER_SCAN_LIMIT_REACHED
    if quote is not None and saw_gt_in_quote:
        return _OPENER_UNCLOSED_EOF
    return -1


def _strip_private_tags_with_status(text: str) -> tuple[str, bool]:
    cleaned = text
    scan_cap_truncated = False
    for _ in range(MAX_PRIVATE_PASSES):
        ranges: list[tuple[int, int]] = []
        stack: list[int] = []
        pos = 0
        n = len(cleaned)
        while pos < n:
            idx = cleaned.find("<", pos)
            if idx == -1:
                break
            low_slice = cleaned[idx : idx + 10].lower()
            if low_slice.startswith("</private"):
                close_m = _PRIVATE_CLOSE_RE.match(cleaned, idx)
                if close_m is not None:
                    if stack:
                        open_start = stack.pop()
                        if not stack:
                            ranges.append((open_start, close_m.end()))
                    pos = close_m.end()
                    continue
            if low_slice.startswith("<private") and _PRIVATE_OPEN_CANDIDATE_RE.match(cleaned, idx):
                end_pos = _find_private_opener_end(cleaned, idx)
                if end_pos == _OPENER_SCAN_LIMIT_REACHED:
                    scan_cap_truncated = True
                    stack.append(idx)
                    break
                if end_pos == _OPENER_UNCLOSED_EOF:
                    stack.append(idx)
                    break
                if end_pos != -1:
                    stack.append(idx)
                    pos = end_pos
                    continue
            pos = idx + 1

        if stack:
            ranges.append((stack[0], n))

        if ranges:
            parts: list[str] = []
            prev = 0
            for start_i, end_i in ranges:
                if start_i > prev:
                    parts.append(cleaned[prev:start_i])
                prev = max(prev, end_i)
            if prev < n:
                parts.append(cleaned[prev:])
            cleaned = "".join(parts)
            continue

        # Remove one stray closing tag at a time inside the loop so reconstructed
        # openers like <pri</private>vate>SECRET</private> match before EOF.
        updated, count = _PRIVATE_CLOSE_RE.subn("", cleaned, count=1)
        if count == 0:
            break
        cleaned = updated
    else:
        raise ValueError("Private-tag redaction exceeded maximum normalization passes")
    return cleaned, scan_cap_truncated


def _strip_private_tags(text: str) -> str:
    cleaned, _ = _strip_private_tags_with_status(text)
    return cleaned


def _sanitize_text_checked(text: str) -> tuple[str, bool]:
    if not isinstance(text, str):
        text = str(text)
    cleaned, scan_cap_truncated = _strip_private_tags_with_status(text)
    for pattern, replacement in _SECRET_PATTERNS:
        cleaned = pattern.sub(replacement, cleaned)
    return cleaned, scan_cap_truncated


def sanitize_text(text: str) -> str:
    cleaned, _ = _sanitize_text_checked(text)
    return cleaned


def _sanitize_value_checked(value: Any) -> tuple[Any, bool]:
    if isinstance(value, str):
        return _sanitize_text_checked(value)
    if isinstance(value, dict):
        out: dict[Any, Any] = {}
        any_trunc = False
        for k, v in value.items():
            if isinstance(k, str):
                clean_k, k_trunc = _sanitize_text_checked(k)
            else:
                clean_k, k_trunc = k, False
            clean_v, v_trunc = _sanitize_value_checked(v)
            any_trunc = any_trunc or k_trunc or v_trunc
            out[clean_k] = clean_v
        return out, any_trunc
    if isinstance(value, (list, tuple)):
        items: list[Any] = []
        any_trunc = False
        for item in value:
            clean_item, item_trunc = _sanitize_value_checked(item)
            any_trunc = any_trunc or item_trunc
            items.append(clean_item)
        return items, any_trunc
    return value, False


def sanitize_value(value: Any) -> Any:
    cleaned, _ = _sanitize_value_checked(value)
    return cleaned


def build_headers(token: str | None = None, *, has_body: bool = False) -> dict[str, str]:
    headers: dict[str, str] = {
        "User-Agent": USER_AGENT,
        "Accept": "application/json",
    }
    if has_body:
        headers["Content-Type"] = "application/json; charset=utf-8"
    cleaned_token = (token or "").strip()
    if cleaned_token:
        headers["X-Claude-Mem-Token"] = cleaned_token
        headers["Authorization"] = f"Bearer {cleaned_token}"
    for forbidden in list(headers):
        low = forbidden.lower()
        if low in ("origin", "referer") or low.startswith("sec-fetch-"):
            del headers[forbidden]
    return headers


def _filter_rows_by_project(rows: Any, project: str) -> list[dict[str, Any]]:
    if not isinstance(rows, list):
        return []
    kept: list[dict[str, Any]] = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        row_project = row.get("project")
        if row_project is not None and str(row_project).strip() != project:
            continue
        kept.append(row)
    return kept


def parse_observation_ids(text: str) -> list[int]:
    ids: list[int] = []
    seen: set[int] = set()
    cleaned = _USER_PROMPT_HEADING_RE.sub("", text or "")
    for match in _OBS_ID_RE.finditer(cleaned):
        oid = int(match.group(1))
        if oid > 0 and oid not in seen:
            seen.add(oid)
            ids.append(oid)
    return ids


def format_context_block(project: str, observations: list[dict[str, Any]]) -> str:
    safe_project = project.replace('"', "")
    lines = [f'<claude-mem-context project="{safe_project}">']
    for obs in observations:
        oid = obs.get("id", "?")
        title = _CLOSING_CONTEXT_RE.sub("", str(obs.get("title") or obs.get("type") or "observation"))
        body = _CLOSING_CONTEXT_RE.sub(
            "", str(obs.get("text") or obs.get("narrative") or obs.get("facts") or "")
        )
        lines.append(f"## #{oid}: {title}".strip())
        if body:
            lines.append(body)
    lines.append("</claude-mem-context>")
    return "\n".join(lines)


class _NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(
        self,
        req: urllib.request.Request,
        fp: Any,
        code: int,
        msg: str,
        headers: Any,
        newurl: str,
    ) -> urllib.request.Request | None:
        if fp is not None:
            fp.close()
        raise urllib.error.HTTPError(
            req.full_url,
            code,
            f"Redirects are disabled for loopback worker requests ({code} -> {newurl})",
            headers,
            None,
        )


class ClaudeMemClient:
    def __init__(
        self,
        worker_url: str | None = None,
        token: str | None = None,
        timeout: float = DEFAULT_TIMEOUT_SECONDS,
    ) -> None:
        env_url = os.environ.get("CLAUDE_MEM_WORKER_URL", DEFAULT_WORKER_URL)
        self.worker_url = validate_worker_url(worker_url or env_url)
        self.token = (token if token is not None else os.environ.get("CLAUDE_MEM_TOKEN", "")).strip() or None
        if self.token and ("\r" in self.token or "\n" in self.token):
            raise ValueError("token must not contain CR or LF characters")
        self.timeout = float(timeout)
        self._opener = urllib.request.build_opener(
            urllib.request.ProxyHandler({}),
            _NoRedirectHandler(),
        )

    def _request_json(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        payload: dict[str, Any] | None = None,
        send_auth: bool = True,
    ) -> tuple[bool, dict[str, Any] | list[Any], int | None, str | None]:
        url = f"{self.worker_url}{path}"
        if params:
            filtered_params = {k: v for k, v in params.items() if v is not None}
            if filtered_params:
                url = f"{url}?{urllib.parse.urlencode(filtered_params)}"

        data = None
        has_body = payload is not None
        if payload is not None:
            data = json.dumps(payload, ensure_ascii=False).encode("utf-8")

        headers = build_headers(self.token if send_auth else None, has_body=has_body)
        req = urllib.request.Request(url, data=data, headers=headers, method=method)
        for key in list(req.headers):
            low = key.lower()
            if low in ("origin", "referer") or low.startswith("sec-fetch-"):
                req.remove_header(key)

        try:
            with self._opener.open(req, timeout=self.timeout) as resp:
                status = getattr(resp, "status", 200)
                expected_length: int | None = None
                content_length_raw = resp.headers.get("Content-Length") if getattr(resp, "headers", None) else None
                if content_length_raw is not None:
                    try:
                        expected_length = int(content_length_raw.strip())
                    except ValueError:
                        expected_length = None
                    if expected_length is not None and expected_length > MAX_RESPONSE_BYTES:
                        return False, {}, status, "Worker response exceeded maximum size"
                raw_bytes = resp.read(MAX_RESPONSE_BYTES + 1)
                if len(raw_bytes) > MAX_RESPONSE_BYTES:
                    return False, {}, status, "Worker response exceeded maximum size"
                if expected_length is not None and len(raw_bytes) < expected_length:
                    return (
                        False,
                        {},
                        status,
                        f"Incomplete response: expected {expected_length} bytes, got {len(raw_bytes)}",
                    )
                raw = raw_bytes.decode("utf-8", errors="replace")
                if not (200 <= status < 300):
                    return False, {}, status, f"HTTP {status}"
                if not raw.strip():
                    return True, {}, status, None
                return True, json.loads(raw), status, None
        except urllib.error.HTTPError as exc:
            code, reason = exc.code, exc.reason
            exc.close()
            return False, {}, code, f"HTTP {code}: {reason}"
        except (
            http.client.IncompleteRead,
            urllib.error.URLError,
            TimeoutError,
            OSError,
            json.JSONDecodeError,
            ValueError,
            RecursionError,
        ) as exc:
            return False, {}, None, str(exc)

    def health(self) -> dict[str, Any]:
        ok, data, status, err = self._request_json("GET", "/api/health", send_auth=False)
        if not ok:
            return {"ok": False, "offline": True, "status": status, "error": err}
        if isinstance(data, dict):
            return {"ok": True, "offline": False, **data}
        return {"ok": True, "offline": False, "data": data}

    def search(
        self,
        *,
        project: str,
        query: str = "",
        obs_type: str | None = None,
        limit: int = 10,
        use_semantic_fallback: bool = True,
    ) -> dict[str, Any]:
        proj = require_project(project)
        clean_query = query.strip()
        params: dict[str, Any] = {
            "format": "json",
            "project": proj,
            "limit": max(1, int(limit)),
        }
        if clean_query:
            params["query"] = clean_query
        if obs_type:
            cleaned_type = obs_type.strip()
            if cleaned_type in {"observations", "sessions", "prompts", "all"}:
                params["type"] = cleaned_type
            else:
                params["obs_type"] = cleaned_type

        ok, data, status, err = self._request_json("GET", "/api/search", params=params)
        if not ok:
            return {
                "ok": False,
                "offline": True,
                "project": proj,
                "query": clean_query,
                "observations": [],
                "sessions": [],
                "prompts": [],
                "semanticIds": [],
                "totalResults": 0,
                "status": status,
                "error": err,
            }

        body = data if isinstance(data, dict) else {}
        observations = _filter_rows_by_project(body.get("observations"), proj)
        sessions = _filter_rows_by_project(body.get("sessions"), proj)
        prompts = _filter_rows_by_project(body.get("prompts"), proj)

        semantic_ids: list[int] = []
        semantic_context = ""
        semantic_error: str | None = None
        semantic_status: int | None = None
        if use_semantic_fallback and not observations and len(clean_query) >= 3:
            sem_ok, sem_data, sem_status, sem_err = self._request_json(
                "POST",
                "/api/context/semantic",
                payload={
                    "q": clean_query,
                    "project": proj,
                    "limit": max(1, int(limit)),
                    "format": "index",
                },
            )
            if sem_ok and isinstance(sem_data, dict):
                semantic_context = str(sem_data.get("context") or "")
                semantic_ids = parse_observation_ids(semantic_context)
            elif not sem_ok:
                semantic_error = sem_err or "Semantic fallback failed"
                semantic_status = sem_status

        total_results = len(observations) + len(sessions) + len(prompts)
        if semantic_error is not None and total_results == 0:
            return {
                "ok": False,
                "offline": True,
                "project": proj,
                "query": clean_query,
                "observations": observations,
                "sessions": sessions,
                "prompts": prompts,
                "semanticIds": [],
                "semanticContext": "",
                "totalResults": 0,
                "status": semantic_status,
                "semanticError": semantic_error,
                "error": f"semantic: {semantic_error}",
            }

        result: dict[str, Any] = {
            "ok": True,
            "offline": False,
            "project": proj,
            "query": clean_query,
            "observations": observations,
            "sessions": sessions,
            "prompts": prompts,
            "semanticIds": semantic_ids,
            "semanticContext": semantic_context,
            "totalResults": total_results,
        }
        if semantic_error is not None:
            result["semanticError"] = semantic_error
            result["semanticOffline"] = True
        return result

    def timeline(
        self,
        *,
        project: str,
        anchor: int | None = None,
        query: str | None = None,
        depth_before: int = 3,
        depth_after: int = 3,
    ) -> dict[str, Any]:
        proj = require_project(project)
        has_anchor = anchor is not None
        has_query = isinstance(query, str) and bool(query.strip())
        if has_anchor == has_query:
            raise ValueError("Provide exactly one of anchor or query (mutually exclusive)")

        params: dict[str, Any] = {
            "project": proj,
            "depth_before": max(0, int(depth_before)),
            "depth_after": max(0, int(depth_after)),
        }
        if has_anchor:
            params["anchor"] = int(anchor)  # type: ignore[arg-type]
        else:
            params["query"] = query.strip()  # type: ignore[union-attr]

        ok, data, status, err = self._request_json("GET", "/api/timeline", params=params)
        if not ok:
            return {
                "ok": False,
                "offline": True,
                "project": proj,
                "text": "",
                "ids": [],
                "status": status,
                "error": err,
            }

        text = ""
        is_error = False
        if isinstance(data, dict):
            is_error = bool(data.get("isError"))
            content = data.get("content")
            if isinstance(content, list) and content and isinstance(content[0], dict):
                text = str(content[0].get("text") or "")
        if is_error:
            return {
                "ok": False,
                "offline": False,
                "project": proj,
                "text": text,
                "ids": [],
                "status": status,
                "error": text or "Worker timeline returned an error",
            }
        return {
            "ok": True,
            "offline": False,
            "project": proj,
            "text": text,
            "ids": parse_observation_ids(text),
        }

    def get_observations(
        self,
        *,
        project: str,
        ids: list[int],
        limit: int | None = None,
    ) -> dict[str, Any]:
        proj = require_project(project)
        clean_ids = [int(i) for i in ids]
        if not clean_ids:
            return {"ok": True, "offline": False, "project": proj, "observations": []}

        payload: dict[str, Any] = {
            "ids": clean_ids,
            "project": proj,
            "countAccess": False,
            "limit": int(limit) if limit is not None else len(clean_ids),
        }
        ok, data, status, err = self._request_json("POST", "/api/observations/batch", payload=payload)
        if not ok:
            return {
                "ok": False,
                "offline": True,
                "project": proj,
                "observations": [],
                "status": status,
                "error": err,
            }

        raw_rows = data.get("observations") if isinstance(data, dict) else data
        observations = _filter_rows_by_project(raw_rows, proj)
        return {
            "ok": True,
            "offline": False,
            "project": proj,
            "observations": observations,
        }

    def recall(
        self,
        *,
        project: str,
        query: str,
        limit: int = 5,
        depth_before: int = 2,
        depth_after: int = 2,
    ) -> dict[str, Any]:
        proj = require_project(project)
        search_res = self.search(
            project=proj,
            query=query,
            limit=limit,
            use_semantic_fallback=True,
        )
        if not search_res.get("ok") or search_res.get("offline"):
            return {
                "ok": False,
                "offline": True,
                "project": proj,
                "query": query.strip(),
                "observations": [],
                "timeline": "",
                "contextBlock": format_context_block(proj, []),
                "error": search_res.get("error"),
            }

        ids: list[int] = []
        for obs in search_res["observations"]:
            if isinstance(obs.get("id"), int):
                ids.append(obs["id"])
        for oid in search_res.get("semanticIds", []):
            if oid not in ids:
                ids.append(oid)

        timeline_text = ""
        errors: list[str] = []
        any_offline = False
        if search_res.get("semanticError"):
            any_offline = True
            errors.append(f"semantic: {search_res['semanticError']}")
        if ids:
            tl = self.timeline(
                project=proj,
                anchor=ids[0],
                depth_before=depth_before,
                depth_after=depth_after,
            )
            if tl.get("ok"):
                timeline_text = tl.get("text", "")
                for oid in tl.get("ids", []):
                    if oid not in ids and len(ids) < max(1, int(limit)):
                        ids.append(oid)
            else:
                any_offline = any_offline or bool(tl.get("offline"))
                errors.append(f"timeline: {tl.get('error') or 'failed'}")

        batch = self.get_observations(
            project=proj,
            ids=ids[: max(1, int(limit))],
            limit=max(1, int(limit)),
        )
        observations = batch.get("observations", [])
        if not batch.get("ok"):
            any_offline = any_offline or bool(batch.get("offline"))
            errors.append(f"observations: {batch.get('error') or 'failed'}")

        result: dict[str, Any] = {
            "ok": len(errors) == 0,
            "partial": bool(errors) and bool(observations),
            "offline": any_offline,
            "project": proj,
            "query": query.strip(),
            "observations": observations,
            "timeline": timeline_text,
            "contextBlock": format_context_block(proj, observations),
        }
        if errors:
            result["error"] = "; ".join(errors)
        return result

    def save_memory(
        self,
        *,
        project: str,
        text: str,
        title: str | None = None,
        metadata: dict[str, Any] | None = None,
        cwd: str | None = None,
    ) -> dict[str, Any]:
        proj = require_project(project)
        if not isinstance(text, str) or not text.strip():
            raise ValueError("text must be a non-empty string")

        raw_clean_text, text_trunc = _sanitize_text_checked(text)
        clean_text = raw_clean_text.strip()
        if not clean_text:
            raise ValueError("text is empty after private/secret redaction")

        any_trunc = text_trunc
        payload: dict[str, Any] = {
            "project": proj,
            "text": clean_text,
        }
        if title is not None and title.strip():
            raw_clean_title, title_trunc = _sanitize_text_checked(title)
            any_trunc = any_trunc or title_trunc
            clean_title = raw_clean_title.strip()
            if clean_title:
                payload["title"] = clean_title
        if metadata is not None:
            if not isinstance(metadata, dict):
                raise ValueError("metadata must be a JSON object")
            clean_meta, meta_trunc = _sanitize_value_checked(metadata)
            any_trunc = any_trunc or meta_trunc
            payload["metadata"] = clean_meta
        if any_trunc:
            return {
                "ok": False,
                "offline": False,
                "saved": False,
                "truncated": True,
                "project": proj,
                "error": (
                    "Refusing ambiguous save: oversized <private> opener exceeded scan limit "
                    "and truncated trailing content; review and confirm reduced text before saving."
                ),
            }
        if cwd is not None and cwd.strip():
            payload["cwd"] = cwd.strip()

        ok, data, status, err = self._request_json("POST", "/api/memory/save", payload=payload)
        if not ok:
            return {
                "ok": False,
                "offline": True,
                "saved": False,
                "project": proj,
                "status": status,
                "error": err,
            }
        if isinstance(data, dict) and (data.get("success") is False or data.get("saved") is False):
            return {
                "ok": False,
                "offline": False,
                "saved": False,
                "project": proj,
                "status": status,
                "response": data,
                "error": str(data.get("reason") or data.get("error") or "Worker refused save"),
            }
        return {
            "ok": True,
            "offline": False,
            "saved": True,
            "project": proj,
            "response": data,
        }


def _parse_id_args(raw_ids: list[str]) -> list[int]:
    result: list[int] = []
    for item in raw_ids:
        for part in item.split(","):
            stripped = part.strip()
            if stripped:
                result.append(int(stripped))
    return result


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="claude_mem.py",
        description=(
            "Local-first progressive-disclosure client for the Claude-Mem worker "
            "(http://127.0.0.1:37777)."
        ),
    )
    parser.add_argument(
        "--worker-url",
        default=None,
        help="Loopback worker URL (default: $CLAUDE_MEM_WORKER_URL or http://127.0.0.1:37777)",
    )
    parser.add_argument(
        "--token",
        default=None,
        help="Optional local worker token (default: $CLAUDE_MEM_TOKEN)",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=DEFAULT_TIMEOUT_SECONDS,
        help=f"HTTP timeout in seconds (default: {DEFAULT_TIMEOUT_SECONDS})",
    )

    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("health", help="Probe local worker /api/health")

    p_search = sub.add_parser("search", help="Step 1: index search (+ semantic fallback if len >= 3)")
    p_search.add_argument("--project", required=True, help="Project name (required, non-empty)")
    p_search.add_argument("--query", default="", help="Search query")
    p_search.add_argument("--type", dest="obs_type", default=None, help="Optional observation type")
    p_search.add_argument("--limit", type=int, default=10, help="Max results (default: 10)")
    p_search.add_argument("--no-semantic", action="store_true", help="Disable /api/context/semantic fallback")

    p_tl = sub.add_parser("timeline", help="Step 2: chronological timeline around anchor XOR query")
    p_tl.add_argument("--project", required=True, help="Project name (required, non-empty)")
    p_tl.add_argument("--anchor", type=int, default=None, help="Anchor observation ID")
    p_tl.add_argument("--query", default=None, help="Anchor query (mutually exclusive with --anchor)")
    p_tl.add_argument("--depth-before", type=int, default=3, help="Entries before anchor (default: 3)")
    p_tl.add_argument("--depth-after", type=int, default=3, help="Entries after anchor (default: 3)")

    p_obs = sub.add_parser("observations", help="Step 3: fetch full observations with countAccess=false")
    p_obs.add_argument("--project", required=True, help="Project name (required, non-empty)")
    p_obs.add_argument("--ids", nargs="+", required=True, help="Observation IDs (space or comma separated)")
    p_obs.add_argument("--limit", type=int, default=None, help="Max observations")

    p_recall = sub.add_parser("recall", help="Run 3-step progressive disclosure pipeline")
    p_recall.add_argument("--project", required=True, help="Project name (required, non-empty)")
    p_recall.add_argument("--query", required=True, help="Recall query")
    p_recall.add_argument("--limit", type=int, default=5, help="Max observations (default: 5)")
    p_recall.add_argument("--depth-before", type=int, default=2, help="Timeline depth before (default: 2)")
    p_recall.add_argument("--depth-after", type=int, default=2, help="Timeline depth after (default: 2)")

    p_save = sub.add_parser("save", help="Opt-in local durable save (redacts <private> and secrets)")
    p_save.add_argument("--project", required=True, help="Project name (required, non-empty)")
    p_save.add_argument("--text", required=True, help="Memory text to store")
    p_save.add_argument("--title", default=None, help="Optional short title")
    p_save.add_argument("--metadata", default=None, help="Optional JSON object metadata")
    p_save.add_argument("--cwd", default=None, help="Optional working directory")
    p_save.add_argument(
        "--confirm",
        action="store_true",
        help="Explicit opt-in confirmation flag required for writes",
    )

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        client = ClaudeMemClient(
            worker_url=args.worker_url,
            token=args.token,
            timeout=args.timeout,
        )
        if args.command == "health":
            result = client.health()
        elif args.command == "search":
            result = client.search(
                project=args.project,
                query=args.query,
                obs_type=args.obs_type,
                limit=args.limit,
                use_semantic_fallback=not args.no_semantic,
            )
        elif args.command == "timeline":
            result = client.timeline(
                project=args.project,
                anchor=args.anchor,
                query=args.query,
                depth_before=args.depth_before,
                depth_after=args.depth_after,
            )
        elif args.command == "observations":
            result = client.get_observations(
                project=args.project,
                ids=_parse_id_args(args.ids),
                limit=args.limit,
            )
        elif args.command == "recall":
            result = client.recall(
                project=args.project,
                query=args.query,
                limit=args.limit,
                depth_before=args.depth_before,
                depth_after=args.depth_after,
            )
        elif args.command == "save":
            if not args.confirm:
                raise ValueError("save requires explicit --confirm flag (opt-in writes only)")
            meta = json.loads(args.metadata) if args.metadata else None
            result = client.save_memory(
                project=args.project,
                text=args.text,
                title=args.title,
                metadata=meta,
                cwd=args.cwd,
            )
        else:
            raise ValueError(f"Unknown command: {args.command}")
    except (ValueError, json.JSONDecodeError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}), file=sys.stderr)
        return 2

    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
