#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Gate: entries with `decision: "noindex"` in editorial audit are absent from sitemaps."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from urllib.parse import unquote

import yaml

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_AUDIT = ROOT / "_data" / "editorial" / "audit-2026-12.yml"
DEFAULT_PUBLIC = ROOT / "public"
BASE_URL = "https://sebastienrousseau.com"

_LOC_RE = re.compile(r"<loc>([^<]+)</loc>")


def _norm_url(url: str) -> str:
    cleaned = unquote(url.strip()).removesuffix("/index.html").rstrip("/")
    return cleaned


def _extract_entries(raw: object) -> list[dict[str, object]]:
    if isinstance(raw, list):
        return [e for e in raw if isinstance(e, dict)]
    if isinstance(raw, dict):
        items = raw.get("entries")
        if isinstance(items, list):
            return [e for e in items if isinstance(e, dict)]
    return []


def _load_noindex_urls(audit_path: Path) -> set[str]:
    if not audit_path.is_file():
        return set()
    entries = _extract_entries(yaml.safe_load(audit_path.read_text(encoding="utf-8")))
    banned: set[str] = set()
    for entry in entries:
        if entry.get("decision") != "noindex":
            continue
        url = str(entry.get("url") or "").strip()
        slug = str(entry.get("slug") or "").strip()
        if url:
            banned.add(_norm_url(url))
        if slug:
            banned.add(_norm_url(f"{BASE_URL}/{slug}/"))
    return banned


def _collect_sitemaps(public_dir: Path) -> list[Path]:
    found = [
        *sorted(public_dir.glob("*sitemap*.xml")),
        *sorted(public_dir.glob("*/news-sitemap.xml")),
        *sorted(public_dir.glob("sitemaps/*.xml")),
    ]
    seen: set[Path] = set()
    unique: list[Path] = []
    for path in found:
        if path not in seen and path.is_file():
            seen.add(path)
            unique.append(path)
    return unique


def sitemap_noindex_offenders(audit_path: Path, public_dir: Path) -> list[str]:
    """Return `<sitemap>: <loc>` strings for any audit `noindex` URL still in sitemaps."""
    banned = _load_noindex_urls(audit_path)
    if not banned:
        return []
    offenders: list[str] = []
    for sm in _collect_sitemaps(public_dir):
        text = sm.read_text(encoding="utf-8", errors="ignore")
        rel = sm.relative_to(public_dir).as_posix()
        offenders.extend(
            f"{rel}: {loc.strip()}" for loc in _LOC_RE.findall(text) if _norm_url(loc) in banned
        )
    return offenders


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Verify editorial audit noindex sitemap exclusion."
    )
    parser.add_argument("--audit", type=Path, default=DEFAULT_AUDIT)
    parser.add_argument("--public", type=Path, default=DEFAULT_PUBLIC)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    if not args.audit.is_file():
        print(f"error: audit file not found: {args.audit}", file=sys.stderr)
        return 1
    if not args.public.is_dir():
        print(f"error: {args.public} not built, run ./build.sh first", file=sys.stderr)
        return 1
    bad = sitemap_noindex_offenders(args.audit, args.public)
    if bad:
        print(
            f"editorial-audit-sitemap: {len(bad)} noindex audit entry/entries still in sitemap:",
            file=sys.stderr,
        )
        for line in bad[:30]:
            print(f"  - {line}", file=sys.stderr)
        return 1
    print("ok: no editorial audit noindex entries appear in sitemaps")
    return 0


if __name__ == "__main__":
    sys.exit(main())
