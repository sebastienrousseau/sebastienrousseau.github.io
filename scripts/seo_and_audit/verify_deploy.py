#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Assert the deployed site actually serves what the build produced.

Checks origin availability of advertised paths, home meta description,
strict CSP without 'unsafe-inline' in script-src, and optional post-deploy
assertions for edge headers (--edge-headers / --expect-worker-sha),
build-manifest.json commit parity (--expect-commit), field Core Web Vitals
from the Chrome UX Report API (--crux), and provenance attestation metadata
(--attestation).

Usage: python3 scripts/seo_and_audit/verify_deploy.py [--base URL]
"""

from __future__ import annotations

import argparse
import http.client
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import urljoin

DEFAULT_BASE = "https://sebastienrousseau.com"
TIMEOUT = 30
RETRIES = 5
RETRY_DELAY = 20
# The site refuses a client that asks too fast. A pause between pages keeps
# the probe under that limit; a refusal is waited out, within a budget that
# ends well inside the job's 10-minute timeout.
PAGE_PAUSE = 0.25
RATE_LIMIT_WAIT = 15
RATE_LIMIT_WAIT_MAX = 30
RATE_LIMIT_BUDGET = 120
_UA = "sebastienrousseau.com-deploy-verifier/1.0"
CRUX_ENDPOINT = "https://chromeuxreport.googleapis.com/v1/records:queryRecord?key="
CRUX_LCP_MAX_MS = 2500
CRUX_INP_MAX_MS = 200

REQUIRED_PATHS = (
    "/",
    "/robots.txt",
    "/sitemap.xml",
    "/llms.txt",
    "/.well-known/security.txt",
    "/.well-known/ai.txt",
)

EXPECTED_EDGE_HEADERS = {
    "strict-transport-security": "max-age=63072000; includeSubDomains; preload",
    "x-content-type-options": "nosniff",
    "referrer-policy": "strict-origin-when-cross-origin",
    "permissions-policy": "browsing-topics=(), interest-cohort=(), camera=(), microphone=(), geolocation=()",
    "cross-origin-opener-policy": "same-origin",
}

DATASETS_MANIFEST = Path(__file__).resolve().parents[2] / "_data" / "datasets.json"
_SITEMAP_LINE_RE = re.compile(r"^Sitemap:\s*(\S+)", re.MULTILINE | re.IGNORECASE)
_ADVERTISED_URL_RE = re.compile(r"https://[^\s\)\]<>\"]+")
_META_DESC_RE = re.compile(
    r'<meta\b[^>]*\bname="description"[^>]*\bcontent="([^"]*)"', re.IGNORECASE
)
_SCRIPT_SRC_RE = re.compile(r"script-src[^;]*", re.IGNORECASE)


class Failure(Exception):
    """A deployed-site assertion that did not hold."""


class _Patience:
    """Seconds one run may still spend waiting out HTTP 429 replies."""

    def __init__(self, seconds: float) -> None:
        self.left = seconds

    def wait(self, retry_after: str) -> bool:
        """Sleep as long as the server asks; False once the budget is spent."""
        asked = int(retry_after) if retry_after.isdecimal() else RATE_LIMIT_WAIT
        seconds = min(max(asked, 1), RATE_LIMIT_WAIT_MAX)
        if seconds > self.left:
            return False
        self.left -= seconds
        print(f"verify_deploy: HTTP 429; waiting {seconds}s", file=sys.stderr)
        time.sleep(seconds)
        return True


_patience = _Patience(RATE_LIMIT_BUDGET)


def dataset_paths() -> set[str]:
    """The JSON and CSV distribution path of every declared dataset."""
    if not DATASETS_MANIFEST.is_file():
        return set()
    manifest = json.loads(DATASETS_MANIFEST.read_text(encoding="utf-8"))
    return {
        f"/data/{entry['slug']}.{ext}"
        for entry in manifest.get("datasets", [])
        for ext in ("json", "csv")
    }


def fetch(url: str) -> tuple[int, str, dict[str, str]]:
    """GET url, asking again after a pause while the site answers 429."""
    while True:
        status, body, headers = _fetch_once(url)
        if status != 429 or not _patience.wait(headers.get("retry-after", "")):
            return status, body, headers


def _fetch_once(url: str) -> tuple[int, str, dict[str, str]]:
    req = urllib.request.Request(url, headers={"User-Agent": _UA})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            body = resp.read().decode("utf-8", errors="replace")
            return resp.status, body, {k.lower(): v for k, v in resp.headers.items()}
    except urllib.error.HTTPError as exc:
        return exc.code, "", {k.lower(): v for k, v in (exc.headers or {}).items()}
    except (OSError, http.client.HTTPException) as exc:
        raise Failure(f"{url}: unreachable ({exc})") from exc


def advertised_paths(base: str) -> set[str]:
    """Every URL robots.txt and llms.txt point at, as absolute URLs."""
    found: set[str] = set()
    for source in ("/robots.txt", "/llms.txt"):
        status, body, _ = fetch(urljoin(base, source))
        if status != 200:
            raise Failure(f"{source}: HTTP {status}")
        if source.endswith("robots.txt"):
            found.update(_SITEMAP_LINE_RE.findall(body))
            found.update(
                m
                for line in body.splitlines()
                if line.lstrip().startswith("#")
                for m in _ADVERTISED_URL_RE.findall(line)
            )
        else:
            found.update(_ADVERTISED_URL_RE.findall(body))
    return {u for u in found if u.startswith(base)}


def check_paths(base: str, paths: set[str]) -> list[str]:
    problems = []
    for url in sorted(paths):
        time.sleep(PAGE_PAUSE)
        status, _, _ = fetch(url)
        if status != 200:
            problems.append(f"{url} -> HTTP {status}")
    return problems


def check_home_description(base: str) -> list[str]:
    status, body, _ = fetch(base if base.endswith("/") else base + "/")
    if status != 200:
        return [f"home page -> HTTP {status}"]
    m = _META_DESC_RE.search(body)
    if not m:
        return ['home page has no <meta name="description">']
    desc = m.group(1).strip()
    problems = []
    if len(desc) < 50:
        problems.append(f"home meta description is only {len(desc)} chars: {desc!r}")
    if desc.rstrip().endswith((",", ";", ":")):
        problems.append(f"home meta description ends mid-sentence: {desc[-60:]!r}")
    return problems


def check_csp(base: str) -> list[str]:
    status, body, headers = fetch(base if base.endswith("/") else base + "/")
    if status != 200:
        return [f"home page -> HTTP {status}"]
    problems = []
    header_csp = headers.get("content-security-policy", "")
    if header_csp:
        script_src = _SCRIPT_SRC_RE.search(header_csp)
        if script_src and "'unsafe-inline'" in script_src.group(0):
            problems.append("edge CSP header allows 'unsafe-inline' in script-src")
    meta = re.search(
        r'<meta\b[^>]*http-equiv="Content-Security-Policy"[^>]*content="([^"]*)"',
        body,
        re.IGNORECASE | re.DOTALL,
    )
    if meta:
        script_src = _SCRIPT_SRC_RE.search(meta.group(1))
        if script_src and "'unsafe-inline'" in script_src.group(0):
            problems.append("meta CSP allows 'unsafe-inline' in script-src")
    elif not header_csp:
        problems.append("no Content-Security-Policy delivered by header or meta")
    return problems


def check_edge_headers(base: str, expect_worker_sha: str | None = None) -> list[str]:
    """Compare live response security headers against lang-router.js values."""
    status, _, headers = fetch(base if base.endswith("/") else base + "/")
    if status != 200:
        return [f"edge headers probe -> HTTP {status}"]
    problems = [
        f"header {name}: got {headers.get(name)!r}, expected {want!r}"
        for name, want in EXPECTED_EDGE_HEADERS.items()
        if headers.get(name) != want
    ]
    csp = headers.get("content-security-policy", "")
    script_src = _SCRIPT_SRC_RE.search(csp)
    if not csp or (script_src and "'unsafe-inline'" in script_src.group(0)):
        problems.append("edge Content-Security-Policy missing or allows 'unsafe-inline'")
    if expect_worker_sha and headers.get("x-worker-version") != expect_worker_sha:
        problems.append(
            f"x-worker-version: got {headers.get('x-worker-version')!r}, expected {expect_worker_sha!r}"
        )
    return problems


def _fetch_json(url: str) -> tuple[dict[str, object] | None, str | None]:
    status, body, _ = fetch(url)
    if status != 200:
        return None, f"{url} -> HTTP {status}"
    try:
        parsed = json.loads(body)
    except json.JSONDecodeError as exc:
        return None, f"{url} invalid JSON: {exc}"
    return (parsed if isinstance(parsed, dict) else None), (
        None if isinstance(parsed, dict) else f"{url} is not a JSON object"
    )


def check_build_manifest(base: str, expect_commit: str) -> list[str]:
    data, err = _fetch_json(urljoin(base + "/", "build-manifest.json"))
    if err or data is None:
        return [err or "build-manifest.json missing"]
    if data.get("commit") != expect_commit:
        return [f"build-manifest.json commit {data.get('commit')!r} != {expect_commit!r}"]
    return []


def check_attestation(base: str) -> list[str]:
    manifest, m_err = _fetch_json(urljoin(base + "/", "build-manifest.json"))
    if m_err or manifest is None:
        return [m_err or "build-manifest.json missing"]
    status_doc, s_err = _fetch_json(urljoin(base + "/", "status.json"))
    if s_err or status_doc is None:
        return [s_err or "status.json missing"]
    problems = []
    if not status_doc.get("attestation"):
        problems.append("status.json lacks non-empty 'attestation' field")
    if status_doc.get("commit") and status_doc.get("commit") != manifest.get("commit"):
        problems.append("status.json and build-manifest.json commit mismatch")
    return problems


def _extract_p75(metrics: dict[str, object], key: str) -> float | None:
    entry = metrics.get(key)
    if not isinstance(entry, dict):
        return None
    pct = entry.get("percentiles")
    if not isinstance(pct, dict):
        return None
    raw = pct.get("p75")
    return float(raw) if isinstance(raw, int | float | str) else None


def check_crux(base: str, api_key: str | None = None) -> list[str]:
    """Query Chrome UX Report API; skip with notice when no key or 404 (insufficient traffic)."""
    key = api_key if api_key is not None else os.environ.get("CRUX_API_KEY", "")
    if not key:
        print("verify_deploy: CRUX_API_KEY not set; skipping CrUX check")
        return []
    payload = json.dumps({"origin": base}).encode("utf-8")
    req = urllib.request.Request(
        f"{CRUX_ENDPOINT}{key}",
        data=payload,
        headers={"Content-Type": "application/json", "User-Agent": _UA},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            doc = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            print(f"verify_deploy: CrUX has no field data yet for {base} (HTTP 404); skipping")
            return []
        return [f"CrUX API HTTP {exc.code}"]
    except (OSError, http.client.HTTPException) as exc:
        raise Failure(f"CrUX API unreachable ({exc})") from exc
    metrics = doc.get("record", {}).get("metrics", {})
    lcp = _extract_p75(metrics, "largest_contentful_paint")
    inp = _extract_p75(metrics, "interaction_to_next_paint")
    problems = []
    if lcp is not None and lcp > CRUX_LCP_MAX_MS:
        problems.append(f"CrUX p75 LCP {lcp} ms exceeds {CRUX_LCP_MAX_MS} ms")
    if inp is not None and inp > CRUX_INP_MAX_MS:
        problems.append(f"CrUX p75 INP {inp} ms exceeds {CRUX_INP_MAX_MS} ms")
    return problems


def _run_once(base: str, args: argparse.Namespace) -> tuple[set[str], list[str]]:
    required = set(REQUIRED_PATHS) | dataset_paths()
    paths = {urljoin(base + "/", p) for p in required} | advertised_paths(base)
    problems = check_paths(base, paths) + check_home_description(base)
    if not args.skip_csp:
        problems += check_csp(base)
    if args.edge_headers or args.expect_worker_sha:
        problems += check_edge_headers(base, args.expect_worker_sha)
    if args.expect_commit:
        problems += check_build_manifest(base, args.expect_commit)
    if args.crux:
        problems += check_crux(base, args.crux_api_key)
    if args.attestation:
        problems += check_attestation(base)
    return paths, problems


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", default=DEFAULT_BASE, help="origin to verify")
    parser.add_argument("--skip-csp", action="store_true", help="skip CSP assertions")
    parser.add_argument("--edge-headers", action="store_true", help="assert edge security headers")
    parser.add_argument("--expect-worker-sha", default=None, help="expected X-Worker-Version SHA")
    parser.add_argument("--expect-commit", default=None, help="expected build-manifest.json commit")
    parser.add_argument("--crux", action="store_true", help="query CrUX field vitals")
    parser.add_argument("--crux-api-key", default=None, help="CrUX API key override")
    parser.add_argument("--attestation", action="store_true", help="verify status.json attestation")
    parser.add_argument("--retries", type=int, default=RETRIES)
    parser.add_argument("--retry-delay", type=int, default=RETRY_DELAY)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    base = args.base.rstrip("/")
    _patience.left = RATE_LIMIT_BUDGET
    attempts = max(1, args.retries)
    problems: list[str] = []
    paths: set[str] = set()
    for attempt in range(1, attempts + 1):
        try:
            paths, problems = _run_once(base, args)
        except Failure as exc:
            problems = [str(exc)]
        if not problems:
            break
        if attempt < attempts:
            print(
                f"verify_deploy: {len(problems)} problem(s) on attempt "
                f"{attempt}/{attempts}; retrying in {args.retry_delay}s",
                file=sys.stderr,
            )
            time.sleep(args.retry_delay)

    if problems:
        print(
            f"verify_deploy: {len(problems)} problem(s) against {base} after {attempts} attempt(s)",
            file=sys.stderr,
        )
        for p in problems:
            print(f"  ::error::{p}", file=sys.stderr)
        return 1
    print(f"verify_deploy: OK, {len(paths)} advertised paths resolve against {base}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
