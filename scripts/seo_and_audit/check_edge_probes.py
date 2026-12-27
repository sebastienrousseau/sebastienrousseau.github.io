#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Live Cloudflare edge probes for deploy-drift.yml.

Verifies three edge invariants on production:
1. Deployed ``X-Worker-Version`` matches the expected ``main`` SHA (when given).
2. ``POST /mcp`` answers a valid MCP JSON-RPC 2.0 ``initialize`` response (P2.4).
3. ``GET /about/`` with ``Cookie: pref-lang=fr`` answers a single 302 redirect
   to ``/fr/a-propos/`` (P0.6).
"""

from __future__ import annotations

import argparse
import http.client
import json
import sys
import urllib.error
import urllib.request

DEFAULT_BASE = "https://sebastienrousseau.com"
TIMEOUT = 30
_UA = "sebastienrousseau.com-edge-probe/1.0"
_MCP_INIT = json.dumps(
    {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "initialize",
        "params": {
            "protocolVersion": "2025-06-18",
            "capabilities": {},
            "clientInfo": {"name": "deploy-drift", "version": "1.0"},
        },
    }
).encode("utf-8")


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _open(req: urllib.request.Request, follow: bool = True) -> tuple[int, str, dict[str, str]]:
    opener = urllib.request.build_opener() if follow else urllib.request.build_opener(_NoRedirect())
    try:
        with opener.open(req, timeout=TIMEOUT) as resp:
            body = resp.read().decode("utf-8", errors="replace")
            return resp.status, body, {k.lower(): v for k, v in resp.headers.items()}
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace") if exc.fp else ""
        return exc.code, body, {k.lower(): v for k, v in (exc.headers or {}).items()}
    except (OSError, http.client.HTTPException) as exc:
        return 0, str(exc), {}


def probe_worker_sha(base: str, expect_sha: str) -> list[str]:
    req = urllib.request.Request(f"{base}/", headers={"User-Agent": _UA})
    status, body, headers = _open(req)
    if status != 200:
        return [f"worker-sha probe {base}/ -> HTTP {status} ({body[:80]})"]
    got = headers.get("x-worker-version")
    if got != expect_sha:
        return [f"x-worker-version: got {got!r}, expected {expect_sha!r}"]
    return []


def probe_mcp_initialize(base: str) -> list[str]:
    req = urllib.request.Request(
        f"{base}/mcp",
        data=_MCP_INIT,
        headers={
            "User-Agent": _UA,
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
        method="POST",
    )
    status, body, _ = _open(req)
    if status != 200:
        return [f"POST {base}/mcp initialize -> HTTP {status}"]
    try:
        doc = json.loads(body)
    except json.JSONDecodeError as exc:
        return [f"POST {base}/mcp invalid JSON: {exc}"]
    result = doc.get("result") if isinstance(doc, dict) else None
    if not isinstance(result, dict) or not result.get("protocolVersion"):
        return ["POST /mcp initialize missing result.protocolVersion"]
    return []


def probe_pref_lang_redirect(
    base: str,
    source: str = "/about/",
    lang: str = "fr",
    expected_path: str = "/fr/a-propos/",
) -> list[str]:
    req = urllib.request.Request(
        f"{base}{source}",
        headers={"User-Agent": _UA, "Cookie": f"pref-lang={lang}"},
    )
    status, _, headers = _open(req, follow=False)
    location = headers.get("location", "")
    if status != 302:
        return [f"pref-lang={lang} on {source} -> HTTP {status} (expected 302)"]
    if not (location == expected_path or location.endswith(expected_path)):
        return [
            f"pref-lang={lang} on {source} -> Location {location!r}, expected {expected_path!r}"
        ]
    return []


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--base", default=DEFAULT_BASE)
    ap.add_argument("--expect-worker-sha", default=None)
    return ap


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    base = args.base.rstrip("/")
    problems: list[str] = []
    if args.expect_worker_sha:
        problems.extend(probe_worker_sha(base, args.expect_worker_sha))
    problems.extend(probe_mcp_initialize(base))
    problems.extend(probe_pref_lang_redirect(base))
    if problems:
        for p in problems:
            print(f"check_edge_probes: {p}", file=sys.stderr)
        return 1
    print(f"check_edge_probes: OK (MCP initialize + pref-lang redirect verified on {base})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
