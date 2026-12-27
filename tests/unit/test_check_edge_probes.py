# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Unit tests for scripts/seo_and_audit/check_edge_probes.py."""

from __future__ import annotations

import io
import json
import sys
import urllib.error
from email.message import Message
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "seo_and_audit"))

import check_edge_probes as cep


class _Resp(io.BytesIO):
    def __init__(self, status: int, body: bytes, headers: dict[str, str]) -> None:
        super().__init__(body)
        self.status = status
        msg = Message()
        for k, v in headers.items():
            msg[k] = v
        self.headers = msg


def test_open_handles_ok_http_error_and_os_error(monkeypatch) -> None:
    class _Opener:
        def __init__(self, mode: str) -> None:
            self.mode = mode

        def open(self, req, timeout):
            if self.mode == "ok":
                return _Resp(200, b"hi", {"X-Worker-Version": "abc"})
            if self.mode == "http":
                msg = Message()
                msg["Location"] = "/fr/a-propos/"
                raise urllib.error.HTTPError(
                    req.full_url, 302, "Found", msg, io.BytesIO(b"redirect")
                )
            raise OSError("boom")

    req = cep.urllib.request.Request("https://example.com/")
    monkeypatch.setattr(cep.urllib.request, "build_opener", lambda *a: _Opener("ok"))
    assert cep._open(req) == (200, "hi", {"x-worker-version": "abc"})

    monkeypatch.setattr(cep.urllib.request, "build_opener", lambda *a: _Opener("http"))
    assert cep._open(req, follow=False) == (302, "redirect", {"location": "/fr/a-propos/"})

    monkeypatch.setattr(cep.urllib.request, "build_opener", lambda *a: _Opener("err"))
    status, body, headers = cep._open(req)
    assert status == 0 and "boom" in body and headers == {}

    assert cep._NoRedirect().redirect_request(req, None, 302, "Found", Message(), "/") is None


def test_probes_and_main(monkeypatch) -> None:
    def ok_open(req, follow=True):
        if req.full_url.endswith("/mcp"):
            return 200, json.dumps({"jsonrpc": "2.0", "result": {"protocolVersion": "2025"}}), {}
        if req.full_url.endswith("/about/"):
            return 302, "", {"location": "/fr/a-propos/"}
        return 200, "ok", {"x-worker-version": "deadbeef"}

    monkeypatch.setattr(cep, "_open", ok_open)
    assert cep.main(["--base", "https://example.com", "--expect-worker-sha", "deadbeef"]) == 0
    assert cep.main(["--base", "https://example.com"]) == 0

    def bad_open(req, follow=True):
        if req.full_url.endswith("/mcp"):
            return 500, "", {}
        if req.full_url.endswith("/about/"):
            return 200, "", {}
        return 200, "ok", {"x-worker-version": "wrong"}

    monkeypatch.setattr(cep, "_open", bad_open)
    assert cep.main(["--base", "https://example.com", "--expect-worker-sha", "deadbeef"]) == 1

    monkeypatch.setattr(cep, "_open", lambda req, follow=True: (503, "down", {}))
    assert cep.probe_worker_sha("https://example.com", "abc") != []

    monkeypatch.setattr(cep, "_open", lambda req, follow=True: (200, "not-json", {}))
    assert cep.probe_mcp_initialize("https://example.com") != []

    monkeypatch.setattr(
        cep, "_open", lambda req, follow=True: (200, json.dumps({"result": {}}), {})
    )
    assert cep.probe_mcp_initialize("https://example.com") != []

    monkeypatch.setattr(
        cep, "_open", lambda req, follow=True: (302, "", {"location": "/fr/about/"})
    )
    assert cep.probe_pref_lang_redirect("https://example.com") != []
