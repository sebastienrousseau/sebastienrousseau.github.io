#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Gate: every dated English article in `public/` has `index.md` and
`<link rel="alternate" type="text/markdown" ...>` in `<head>`.
"""

from __future__ import annotations

import argparse
import html as _html
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_PUBLIC = ROOT / "public"
DEFAULT_POSTS = ROOT / "_posts"
BASE_URL = "https://sebastienrousseau.com"

DATED_SLUG_RE = re.compile(r"^\d{4}-\d{2}-\d{2}-.+$")
_HTML_LANG_RE = re.compile(r'<html\b[^>]*\blang=["\']?([A-Za-z0-9-]+)', re.IGNORECASE)
_LINK_TAG_RE = re.compile(r"<link\b[^>]*>", re.IGNORECASE)
_META_TAG_RE = re.compile(r"<meta\b[^>]*>", re.IGNORECASE)
_ATTR_RE = re.compile(r'([A-Za-z_:][-A-Za-z0-9_:.]*)\s*=\s*(?:"([^"]*)"|\'([^\']*)\'|([^\s>]+))')


def _parse_attrs(tag: str) -> dict[str, str]:
    return {
        m.group(1).lower(): _html.unescape(m.group(2) or m.group(3) or m.group(4) or "")
        for m in _ATTR_RE.finditer(tag)
    }


def _is_indexable_en_html(head: str) -> bool:
    lang_m = _HTML_LANG_RE.search(head)
    if lang_m and lang_m.group(1).lower().split("-", 1)[0] != "en":
        return False
    for tag in _META_TAG_RE.findall(head):
        attrs = _parse_attrs(tag)
        if attrs.get("http-equiv", "").lower() == "refresh":
            return False
        if (
            attrs.get("name", "").lower() == "robots"
            and "noindex" in attrs.get("content", "").lower()
        ):
            return False
    return True


def _markdown_alternate_href(head: str) -> str:
    for tag in _LINK_TAG_RE.findall(head):
        attrs = _parse_attrs(tag)
        if (
            attrs.get("rel", "").lower() == "alternate"
            and attrs.get("type", "").lower() == "text/markdown"
        ):
            return attrs.get("href", "").strip()
    return ""


def _candidate_slugs(public_dir: Path, posts_dir: Path | None) -> list[str]:
    if posts_dir is not None and posts_dir.is_dir():
        return sorted(
            p.stem
            for p in posts_dir.glob("*.md")
            if DATED_SLUG_RE.match(p.stem) and (public_dir / p.stem / "index.html").is_file()
        )
    return sorted(
        d.name
        for d in public_dir.iterdir()
        if d.is_dir() and DATED_SLUG_RE.match(d.name) and (d / "index.html").is_file()
    )


def offenders(
    public_dir: Path = DEFAULT_PUBLIC,
    posts_dir: Path | None = DEFAULT_POSTS,
    base_url: str = BASE_URL,
) -> list[str]:
    """Return defects for dated English articles lacking `index.md` or `<link>`."""
    base = base_url.rstrip("/")
    bad: list[str] = []

    for slug in _candidate_slugs(public_dir, posts_dir):
        html_path = public_dir / slug / "index.html"
        head = html_path.read_text(encoding="utf-8", errors="ignore")[:65536]
        if not _is_indexable_en_html(head):
            continue

        md_path = public_dir / slug / "index.md"
        if not md_path.is_file():
            bad.append(f"{slug}: missing {slug}/index.md")

        expected_href = f"{base}/{slug}/index.md"
        actual_href = _markdown_alternate_href(head)
        if actual_href != expected_href:
            bad.append(
                f"{slug}: expected markdown alternate link {expected_href!r}, got {actual_href!r}"
            )
    return bad


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Validate English Markdown twins.")
    parser.add_argument("--public", type=Path, default=DEFAULT_PUBLIC)
    parser.add_argument("--posts-dir", type=Path, default=DEFAULT_POSTS)
    parser.add_argument("--base-url", default=BASE_URL)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    if not args.public.is_dir():
        print(f"error: {args.public} not built, run ./build.sh first", file=sys.stderr)
        return 1
    bad = offenders(args.public, args.posts_dir, args.base_url)
    if bad:
        print(f"markdown-twins: {len(bad)} defect(s):", file=sys.stderr)
        for line in bad[:30]:
            print(f"  - {line}", file=sys.stderr)
        return 1
    print("ok: every dated English article has index.md and text/markdown alternate link")
    return 0


if __name__ == "__main__":
    sys.exit(main())
