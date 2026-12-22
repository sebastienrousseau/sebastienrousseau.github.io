# SPDX-FileCopyrightText: 2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Tests for extended verify_deploy checks: edge headers, worker SHA, manifest, CrUX, attestation."""

from __future__ import annotations

import io
import json
import sys
import urllib.error
from email.message import Message
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "seo_and_audit"))

import verify_deploy as vd

GOOD_HEADERS = {
    "strict-transport-security": "max-age=63072000; includeSubDomains; preload",
    "x-content-type-options": "nosniff",
    "referrer-policy": "strict-origin-when-cross-origin",
    "permissions-policy": "browsing-topics=(), interest-cohort=(), camera=(), microphone=(), geolocation=()",
    "cross-origin-opener-policy": "same-origin",
    "content-security-policy": "default-src 'self'; script-src 'self' 'inline-speculation-rules'",
    "x-worker-version": "sha-123",
}


def test_check_edge_headers_and_worker_sha(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(vd, "fetch", lambda url: (200, "<html></html>", dict(GOOD_HEADERS)))
    assert vd.check_edge_headers("https://example.com", expect_worker_sha="sha-123") == []
    assert vd.check_edge_headers("https://example.com", expect_worker_sha="wrong") != []

    bad = dict(GOOD_HEADERS, **{"strict-transport-security": "max-age=31536000"})
    monkeypatch.setattr(vd, "fetch", lambda url: (200, "<html></html>", bad))
    problems = vd.check_edge_headers("https://example.com")
    assert any("strict-transport-security" in p.lower() for p in problems)

    bad_csp = dict(GOOD_HEADERS, **{"content-security-policy": "script-src 'self' 'unsafe-inline'"})
    monkeypatch.setattr(vd, "fetch", lambda url: (200, "<html></html>", bad_csp))
    assert any("unsafe-inline" in p for p in vd.check_edge_headers("https://example.com"))

    monkeypatch.setattr(vd, "fetch", lambda url: (503, "", {}))
    assert vd.check_edge_headers("https://example.com") == ["edge headers probe -> HTTP 503"]


def test_check_manifest_and_attestation(monkeypatch: pytest.MonkeyPatch) -> None:
    routes = {
        "https://example.com/build-manifest.json": (
            200,
            json.dumps({"commit": "abc123", "schema_version": "1.0.0"}),
            {},
        ),
        "https://example.com/status.json": (
            200,
            json.dumps(
                {"commit": "abc123", "attestation": "https://github.com/org/repo/attestations/1"}
            ),
            {},
        ),
    }
    monkeypatch.setattr(vd, "fetch", lambda url: routes.get(url, (404, "", {})))
    assert vd.check_build_manifest("https://example.com", "abc123") == []
    assert vd.check_build_manifest("https://example.com", "mismatch") != []
    assert vd.check_attestation("https://example.com") == []

    routes["https://example.com/status.json"] = (
        200,
        json.dumps({"commit": "other", "attestation": "ok"}),
        {},
    )
    assert any("mismatch" in p for p in vd.check_attestation("https://example.com"))

    routes["https://example.com/status.json"] = (200, json.dumps({"commit": "abc123"}), {})
    assert vd.check_attestation("https://example.com") != []

    routes["https://example.com/status.json"] = (200, "[1, 2]", {})
    assert vd.check_attestation("https://example.com") != []

    assert vd._extract_p75({}, "missing") is None
    assert vd._extract_p75({"m": {"percentiles": "bad"}}, "m") is None

    routes["https://example.com/status.json"] = (200, "not-json", {})
    assert vd.check_attestation("https://example.com") != []
    routes["https://example.com/status.json"] = (404, "", {})
    assert vd.check_attestation("https://example.com") != []

    routes["https://example.com/build-manifest.json"] = (200, "not-json", {})
    assert vd.check_build_manifest("https://example.com", "abc123") != []
    assert vd.check_attestation("https://example.com") != []

    routes["https://example.com/build-manifest.json"] = (404, "", {})
    assert vd.check_build_manifest("https://example.com", "abc123") != []
    assert vd.check_attestation("https://example.com") != []


def test_check_crux_passes_fails_and_skips_404(monkeypatch: pytest.MonkeyPatch) -> None:
    # No API key -> skips cleanly with empty problems
    monkeypatch.delenv("CRUX_API_KEY", raising=False)
    assert vd.check_crux("https://example.com", api_key="") == []

    class _Resp:
        def __init__(self, payload: dict[str, object]) -> None:
            self._raw = json.dumps(payload).encode("utf-8")

        def read(self) -> bytes:
            return self._raw

        def __enter__(self) -> _Resp:
            return self

        def __exit__(self, *_a: object) -> None:
            return None

    good_crux = {
        "record": {
            "metrics": {
                "largest_contentful_paint": {"percentiles": {"p75": 1800}},
                "interaction_to_next_paint": {"percentiles": {"p75": 120}},
            }
        }
    }
    monkeypatch.setattr(vd.urllib.request, "urlopen", lambda req, timeout: _Resp(good_crux))
    assert vd.check_crux("https://example.com", api_key="k") == []

    slow_crux = {
        "record": {
            "metrics": {
                "largest_contentful_paint": {"percentiles": {"p75": 3100}},
                "interaction_to_next_paint": {"percentiles": {"p75": 260}},
            }
        }
    }
    monkeypatch.setattr(vd.urllib.request, "urlopen", lambda req, timeout: _Resp(slow_crux))
    probs = vd.check_crux("https://example.com", api_key="k")
    assert len(probs) == 2

    def _404(req: object, timeout: int) -> object:
        raise urllib.error.HTTPError("https://crux", 404, "Not Found", Message(), io.BytesIO(b""))

    monkeypatch.setattr(vd.urllib.request, "urlopen", _404)
    assert vd.check_crux("https://example.com", api_key="k") == []

    def _500(req: object, timeout: int) -> object:
        raise urllib.error.HTTPError(
            "https://crux", 500, "Server Error", Message(), io.BytesIO(b"")
        )

    monkeypatch.setattr(vd.urllib.request, "urlopen", _500)
    assert vd.check_crux("https://example.com", api_key="k") != []

    def _net_err(req: object, timeout: int) -> object:
        raise OSError("offline")

    monkeypatch.setattr(vd.urllib.request, "urlopen", _net_err)
    with pytest.raises(vd.Failure):
        vd.check_crux("https://example.com", api_key="k")


def test_main_wires_extended_flags(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(vd, "advertised_paths", lambda base: set())
    monkeypatch.setattr(vd, "check_paths", lambda base, paths: [])
    monkeypatch.setattr(vd, "check_home_description", lambda base: [])
    monkeypatch.setattr(vd, "check_csp", lambda base: [])
    monkeypatch.setattr(vd, "check_edge_headers", lambda base, sha: [])
    monkeypatch.setattr(vd, "check_build_manifest", lambda base, sha: [])
    monkeypatch.setattr(vd, "check_crux", lambda base, key: [])
    monkeypatch.setattr(vd, "check_attestation", lambda base: [])

    rc = vd.main(
        [
            "--base",
            "https://example.com",
            "--edge-headers",
            "--expect-worker-sha",
            "wsha",
            "--expect-commit",
            "csha",
            "--crux",
            "--attestation",
            "--retries",
            "1",
        ]
    )
    assert rc == 0
