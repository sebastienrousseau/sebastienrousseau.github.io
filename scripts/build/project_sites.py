#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT
"""Move project documentation sites from GitHub Pages to Cloudflare Workers.

Each project in ``workers/project-sites.json`` keeps building its site in its
own repository. This script takes that build (the ``github-pages`` artifact)
and packages it for the project's own Worker (``workers/project-site.js``):

    plan     which projects have a build that is not live yet
    collect  one build, unpacked, with its two Wrangler configurations
    check    every file of a build answers at an address, with its content

Only a successful run of the project's own default branch, or of one of its
version tags, counts. A pull request uploads an artifact of the same name,
also from a fork whose branch is called ``main`` or ``v1.2.3``, and that must
never reach this domain.

GitHub deletes these artifacts after a day, so ``plan`` runs several times a
day. A project whose build is gone needs its docs run started again.
"""

from __future__ import annotations

import argparse
import base64
import gzip
import hashlib
import io
import json
import mimetypes
import re
import subprocess
import sys
import tarfile
import time
import urllib.error
import urllib.request
import zipfile
from collections.abc import Iterable, Sequence
from concurrent.futures import ThreadPoolExecutor
from email.message import Message
from html.parser import HTMLParser
from http.client import HTTPException
from pathlib import Path
from typing import Any
from urllib.parse import quote

__all__ = ["check", "collect", "find_build", "main", "plan", "worker_name"]

OWNER = "sebastienrousseau"
BASE = "https://sebastienrousseau.com"
ZONE = "sebastienrousseau.com"
SITES = Path("workers/project-sites.json")
WORKER = Path("workers/project-site.js")
BUILD_HEADER = "x-project-build"
ATTEMPTS = 6
# A new address takes a minute or two to exist at every Cloudflare location.
RETRY_WAITS = (15, 30, 60)
# Cloudflare refuses a larger static file.
FILE_LIMIT = 25 * 1024 * 1024
TRUSTED_EVENTS = frozenset({"push", "schedule", "workflow_dispatch"})
RELEASE_EVENTS = frozenset({"push", "release"})
_RELEASE = re.compile(r"v\d+\.\d+\.\d+")
# Script types a browser runs; anything else (JSON data, a template) is inert.
_RUNS = frozenset({"", "module", "text/javascript", "application/javascript"})
_UA = "sebastienrousseau.com-project-sites/1.0"
_TITLE = re.compile(rb"<title[^>]*>(.*?)</title>", re.S | re.I)


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """A moved address is a finding, not something to follow."""

    def redirect_request(self, *_args: Any, **_kwargs: Any) -> None:
        return None


_OPENER = urllib.request.build_opener(_NoRedirect)


def _lower(headers: Message) -> dict[str, str]:
    return {name.lower(): value for name, value in headers.items()}


def _gh(path: str) -> bytes:
    """GET a GitHub API path with the ``gh`` command line."""
    return subprocess.run(["gh", "api", path], check=True, capture_output=True).stdout


def _fetch(url: str) -> tuple[int, dict[str, str], bytes]:
    """GET ``url``, waiting as asked while the zone's rate limit answers 429."""
    for _ in range(ATTEMPTS):
        status, headers, body = _fetch_once(url)
        if status != 429:
            break
        delay = headers.get("retry-after", "")
        time.sleep(min(int(delay) if delay.isdigit() else 10, 60))
    return status, headers, body


def _fetch_once(url: str) -> tuple[int, dict[str, str], bytes]:
    """Status, lower-cased headers and body of ``url``, redirects not followed."""
    request = urllib.request.Request(url, headers={"User-Agent": _UA})
    try:
        with _OPENER.open(request, timeout=30) as res:
            headers, body = _lower(res.headers), res.read()
            packed = headers.get("content-encoding") == "gzip"
            return res.status, headers, gzip.decompress(body) if packed else body
    except urllib.error.HTTPError as err:
        return err.code, _lower(err.headers), err.read()


def _live_build(site: str) -> str | None:
    """The commit the project's Worker serves, or None before it has a route."""
    return _fetch(f"{BASE}/{site}/")[1].get(BUILD_HEADER)


def _published_ref(ref: str, branch: str) -> bool:
    """Whether projects publish from ``ref``: the default branch or a version tag."""
    return ref == branch or _RELEASE.fullmatch(ref) is not None


def _trusted(run: dict[str, Any], branch: str) -> bool:
    """Whether the project itself built its default branch or a version tag."""
    ref = run["head_branch"]
    events = TRUSTED_EVENTS if ref == branch else RELEASE_EVENTS
    return (
        _published_ref(ref, branch)
        and run["event"] in events
        and run["conclusion"] == "success"
        and run["head_repository"]["id"] == run["repository"]["id"]
    )


def find_build(site: str) -> dict[str, Any] | None:
    """The newest downloadable build of the default branch or a version tag."""
    repo = f"repos/{OWNER}/{site}"
    branch = json.loads(_gh(repo))["default_branch"]
    listing = json.loads(_gh(f"{repo}/actions/artifacts?name=github-pages&per_page=100"))
    for artifact in listing["artifacts"]:
        source = artifact["workflow_run"]
        if artifact["expired"] or not _published_ref(source["head_branch"], branch):
            continue
        if _trusted(json.loads(_gh(f"{repo}/actions/runs/{source['id']}")), branch):
            return {"site": site, "artifact": artifact["id"], "commit": source["head_sha"]}
    return None


def plan(sites: Sequence[str]) -> list[dict[str, Any]]:
    """The builds to deploy; ``first`` marks a project still on Pages."""
    todo = []
    with ThreadPoolExecutor(max_workers=8) as pool:
        states = zip(sites, pool.map(_live_build, sites), pool.map(find_build, sites), strict=True)
    for site, live, build in states:
        if build is None:
            state = "live, no newer build" if live else "NEEDS A DOCS RUN: no build to download"
        elif build["commit"] == live:
            state = "up to date"
        else:
            state = f"deploy {build['commit'][:10]}"
            todo.append({**build, "worker": worker_name(site), "first": live is None})
        print(f"{site}: {state}", file=sys.stderr)
    return todo


def worker_name(site: str) -> str:
    """``<project>-docs``: Cloudflare takes lowercase names only."""
    return f"{site.lower()}-docs"


class _InlineScripts(HTMLParser):
    """The text of every inline script a browser would run on a page."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=False)
        self.found: list[str] = []
        self._open = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "script":
            given = dict(attrs)
            kind = (given.get("type") or "").strip().lower()
            self._open = "src" not in given and kind in _RUNS
            self.found += [""] if self._open else []

    def handle_data(self, data: str) -> None:
        if self._open:
            self.found[-1] += data

    def handle_endtag(self, tag: str) -> None:
        self._open = self._open and tag != "script"


def _script_sources(page: str) -> list[str]:
    """The policy sources, one hash per inline script, that ``page`` needs."""
    parser = _InlineScripts()
    # A browser reads every line ending as a newline before it hashes.
    parser.feed(page.replace("\r\n", "\n").replace("\r", "\n"))
    parser.close()
    digests = {hashlib.sha256(text.encode()).digest() for text in parser.found if text}
    return sorted(f"'sha256-{base64.b64encode(d).decode()}'" for d in digests)


def _scripts(dist: Path, site: str) -> dict[str, list[str]]:
    """What each page of a build must be allowed to run, by file path.

    The site's policy refuses inline scripts and WebAssembly. A project may
    run exactly the scripts in its own trusted build, page by page, and
    WebAssembly only when the build ships some.
    """
    root = dist / site
    wasm = ["'wasm-unsafe-eval'"] if any(root.rglob("*.wasm")) else []
    pages = {
        f"/{file.relative_to(dist).as_posix()}": _script_sources(
            file.read_text(encoding="utf-8", errors="replace")
        )
        + wasm
        for file in sorted(root.rglob("*.html"))
    }
    return {path: sources for path, sources in pages.items() if sources}


def _pack(dist: Path, site: str) -> dict[str, str]:
    """Compress files too large to publish; their media types by file path.

    They move to ``dist/packed``, outside the project's own addresses, and
    the Worker passes them on compressed for the browser to unpack.
    """
    packed = {}
    for file in sorted(p for p in (dist / site).rglob("*") if p.is_file()):
        if file.stat().st_size <= FILE_LIMIT:
            continue
        path = file.relative_to(dist).as_posix()
        body = gzip.compress(file.read_bytes(), mtime=0)
        if len(body) > FILE_LIMIT:
            raise ValueError(f"/{path} is too large for Cloudflare, even compressed")
        target = dist / "packed" / f"{path}.gz"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(body)
        file.unlink()
        packed[f"/{path}"] = mimetypes.guess_type(path)[0] or "application/octet-stream"
    return packed


def _config(site: str, commit: str, routes: bool) -> dict[str, Any]:
    """Wrangler configuration for a project, with or without its routes."""
    config: dict[str, Any] = {
        "name": worker_name(site),
        "main": str(WORKER.resolve()),
        "compatibility_date": "2026-11-30",
        "assets": {
            "directory": "dist",
            "binding": "ASSETS",
            "html_handling": "none",
            "not_found_handling": "none",
            "run_worker_first": True,
        },
        "vars": {"SITE": site, "BUILD": commit},
        "send_metrics": False,
        "workers_dev": True,
        "preview_urls": False,
    }
    if routes:
        # Two patterns: "<site>*" would also take "<site>-other/".
        patterns = (f"{ZONE}/{site}", f"{ZONE}/{site}/*")
        config["routes"] = [{"pattern": p, "zone_name": ZONE} for p in patterns]
    return config


def collect(site: str, artifact: int, commit: str, out: Path) -> Path:
    """Unpack one build under ``out`` and write its Wrangler configurations."""
    dist = out / "dist"
    (dist / site).mkdir(parents=True)
    archive = _gh(f"repos/{OWNER}/{site}/actions/artifacts/{artifact}/zip")
    with (
        zipfile.ZipFile(io.BytesIO(archive)) as outer,
        outer.open("artifact.tar") as inner,
        tarfile.open(fileobj=inner) as tar,
    ):
        tar.extractall(dist / site, filter="data")
    if not (dist / site / "index.html").is_file():
        raise ValueError(f"the build of {site} has no index.html")
    # The site's own not-found page, which answers 404 as it should.
    status, _, page = _fetch(f"{BASE}/404/")
    if status != 404 or b"<title" not in page:
        raise ValueError(f"{BASE}/404/ answered {status} without its page")
    (dist / "404.html").write_bytes(page)
    # The scripts first: they look for the WebAssembly that packing may move.
    facts = {"scripts": _scripts(dist, site), "packed": _pack(dist, site)}
    (dist / "build.json").write_text(json.dumps(facts), encoding="utf-8")
    for name, routes in (("preview", False), ("production", True)):
        text = json.dumps(_config(site, commit, routes), indent=2) + "\n"
        (out / f"{name}.json").write_text(text, encoding="utf-8")
    return dist


def _public_path(file: Path) -> str:
    """The address a file is published at, relative to the domain."""
    path = file.as_posix()
    return quote(path.removesuffix("index.html") if file.name == "index.html" else path)


def _problem(file: Path, dist: Path, base: str, exact: bool) -> str | None:
    """What is wrong with one published file, or None."""
    packed = file.is_relative_to(dist / "packed")
    path = _public_path(
        file.relative_to(dist / "packed").with_suffix("") if packed else file.relative_to(dist)
    )
    try:
        status, _, live = _fetch(f"{base}/{path}")
    except (OSError, HTTPException) as err:
        return f"/{path} did not answer: {err}"
    if status != 200:
        return f"/{path} answered {status}"
    built = gzip.decompress(file.read_bytes()) if packed else file.read_bytes()
    if file.suffix == ".html":
        # Cloudflare may rewrite a page's markup, so its title is compared.
        same = _TITLE.findall(built)[:1] == _TITLE.findall(live)[:1]
        return None if same else f"/{path} has another title"
    return f"/{path} has other content" if exact and built != live else None


def _mismatches(files: Iterable[Path], dist: Path, base: str, exact: bool) -> dict[Path, str]:
    """The files ``base`` does not answer as built, each with what is wrong."""
    files = list(files)
    with ThreadPoolExecutor(max_workers=4) as pool:
        found = pool.map(lambda f: _problem(f, dist, base, exact), files)
        return {f: p for f, p in zip(files, found, strict=True) if p}


def check(dist: Path, site: str, base: str, exact: bool) -> list[str]:
    """Every file of the build that ``base`` does not answer as built.

    ``exact`` also compares the bytes of everything but the pages. Leave it
    off against GitHub Pages: a rebuild stamps new dates in its sitemap.
    A file that does not match is asked for again after each of
    ``RETRY_WAITS``; only one that never matches is a problem.
    """
    roots = (dist / site, dist / "packed" / site)
    files = sorted(p for root in roots for p in root.rglob("*") if p.is_file())
    problems = _mismatches(files, dist, base, exact)
    for wait in RETRY_WAITS:
        if problems:
            time.sleep(wait)
            problems = _mismatches(problems, dist, base, exact)
    print(f"{site}: {len(files)} files checked at {base}, {len(problems)} problem(s)")
    return list(problems.values())


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n", 1)[0])
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("plan")
    gather = commands.add_parser("collect")
    gather.add_argument("--artifact", type=int, required=True)
    gather.add_argument("--commit", required=True)
    verify = commands.add_parser("check")
    verify.add_argument("--base", default=BASE)
    verify.add_argument("--exact", action="store_true")
    for command in (gather, verify):
        command.add_argument("--site", required=True)
        command.add_argument("--out", type=Path, required=True)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run one command; ``plan`` prints JSON, ``check`` fails on a problem."""
    args = _parser().parse_args(argv)
    if args.command == "plan":
        print(json.dumps(plan(json.loads(SITES.read_text(encoding="utf-8"))["sites"])))
        return 0
    if args.command == "collect":
        print(collect(args.site, args.artifact, args.commit, args.out))
        return 0
    problems = check(args.out / "dist", args.site, args.base, args.exact)
    print("\n".join(problems[:50]))
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
