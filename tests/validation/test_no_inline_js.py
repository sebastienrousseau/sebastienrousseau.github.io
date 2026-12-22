#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Build gate: enforce zero inline executable JavaScript across rendered HTML.

Under ADR-0017 the edge Content-Security-Policy header omits ``'unsafe-inline'``
from ``script-src``. Because browsers enforce the intersection of HTTP header
and ``<meta>`` policies, and per-page ``sha256-...`` hashes exist only in the
``<meta>`` tag, any inline executable ``<script>`` or inline ``on*`` event
handler attribute in rendered HTML would be blocked by the browser.

Allowed ``<script>`` forms:
  1. External scripts carrying a non-empty ``src`` attribute that does not use
     the ``javascript:`` or ``data:`` scheme.
  2. Non-executable data blocks whose ``type`` is ``application/ld+json`` or
     ``speculationrules``.

Also supports ``--report-inline-styles`` to inventory ``<style>`` blocks and
``style=`` attributes for the phase-2 ``style-src`` tightening sweep without
failing on style usage.

Run from repo root: ``python3 tests/validation/test_no_inline_js.py``.
"""

from __future__ import annotations

import argparse
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_PUBLIC = ROOT / "public"
ALLOWED_INLINE_SCRIPT_TYPES = frozenset({"application/ld+json", "speculationrules"})
FORBIDDEN_SRC_SCHEMES = ("javascript:", "data:")

_COMMENT_RE = re.compile(r"<!--[\s\S]*?-->")
_SCRIPT_TAG_RE = re.compile(r"<script\b([^>]*)>", re.IGNORECASE)
_SRC_ATTR_HINT_RE = re.compile(r"\bsrc\b", re.IGNORECASE)
_SAFE_EXTERNAL_SRC_RE = re.compile(
    r"""\bsrc=(["'])(?!(?:javascript|data):)\S+\1""",
    re.IGNORECASE,
)
_SAFE_DATA_TYPE_RE = re.compile(
    r"""\btype=(["'])(?:application/ld\+json|speculationrules)\1""",
    re.IGNORECASE,
)
_EVENT_OR_STYLE_HINT_RE = re.compile(
    r"""(?:[\s"'/]on[a-z]{2,}\s*=|<style\b|\sstyle\s*=)""",
    re.IGNORECASE,
)


def _needs_full_parse(html: str) -> bool:
    """Fast C-regex pre-filter: returns False only when ``html`` provably has
    zero inline executable scripts, zero event handlers, and zero inline styles."""
    cleaned = _COMMENT_RE.sub("", html)
    if _EVENT_OR_STYLE_HINT_RE.search(cleaned):
        return True
    matches = list(_SCRIPT_TAG_RE.finditer(cleaned))
    if cleaned.lower().count("<script") != len(matches):
        return True
    for match in matches:
        attrs = match.group(1)
        has_src = _SRC_ATTR_HINT_RE.search(attrs) is not None
        ok = _SAFE_EXTERNAL_SRC_RE.search(attrs) if has_src else _SAFE_DATA_TYPE_RE.search(attrs)
        if not ok:
            return True
    return False


def _is_event_handler_attr(name: str) -> bool:
    low = name.lower()
    return len(low) >= 4 and low.startswith("on") and low[2:].isalpha()


def _check_script_attrs(attrs_map: dict[str, str], rel: str, line: int) -> str | None:
    src = attrs_map.get("src", "").strip()
    if src:
        low_src = src.lower()
        if any(low_src.startswith(scheme) for scheme in FORBIDDEN_SRC_SCHEMES):
            return f"{rel}:{line}: <script> uses forbidden scheme in src={src!r}"
        return None
    raw_type = attrs_map.get("type", "").strip().lower()
    mime_type = raw_type.split(";", 1)[0].strip()
    if mime_type in ALLOWED_INLINE_SCRIPT_TYPES:
        return None
    label = f"type={raw_type!r}" if raw_type else "no src or allowed type"
    return f"{rel}:{line}: inline executable <script> ({label})"


class _InlineJsScanner(HTMLParser):
    """Stream-scan HTML start tags for inline executable JS and style counts."""

    def __init__(self, rel: str) -> None:
        super().__init__(convert_charrefs=False)
        self.rel = rel
        self.defects: list[str] = []
        self.style_tags = 0
        self.style_attrs = 0

    def _inspect_tag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        low_tag = tag.lower()
        line, _ = self.getpos()
        if low_tag == "style":
            self.style_tags += 1
        attrs_map: dict[str, str] = {}
        for attr_name, attr_val in attrs:
            low_attr = attr_name.lower()
            attrs_map[low_attr] = attr_val if attr_val is not None else ""
            if low_attr == "style":
                self.style_attrs += 1
            elif _is_event_handler_attr(low_attr):
                self.defects.append(
                    f"{self.rel}:{line}: inline event handler {low_attr}= on <{low_tag}>"
                )
        if low_tag == "script":
            defect = _check_script_attrs(attrs_map, self.rel, line)
            if defect is not None:
                self.defects.append(defect)

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self._inspect_tag(tag, attrs)

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self._inspect_tag(tag, attrs)


def scan_html(html: str, rel: str) -> tuple[list[str], tuple[int, int]]:
    """Scan one HTML document and return ``(defects, (style_tags, style_attrs))``."""
    if not _needs_full_parse(html):
        return [], (0, 0)
    scanner = _InlineJsScanner(rel)
    scanner.feed(html)
    scanner.close()
    return scanner.defects, (scanner.style_tags, scanner.style_attrs)


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root",
        type=Path,
        default=DEFAULT_PUBLIC,
        help="directory of rendered HTML files to scan (default: public/)",
    )
    parser.add_argument(
        "--report-inline-styles",
        action="store_true",
        help="report <style> block and style= attribute counts for phase-2 style-src sweep",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    root: Path = args.root
    if not root.is_dir():
        print(f"error: {root} not built, run ./build.sh first", file=sys.stderr)
        return 1
    pages = sorted(root.rglob("*.html"))
    if not pages:
        print(f"warn: no HTML pages found under {root}, skipping check", file=sys.stderr)
        return 0

    problems: list[str] = []
    total_style_tags = 0
    total_style_attrs = 0
    styled_pages = 0
    for page in pages:
        html = page.read_text(encoding="utf-8", errors="ignore")
        rel = page.relative_to(root).as_posix()
        defects, (style_tags, style_attrs) = scan_html(html, rel)
        problems.extend(defects)
        if style_tags or style_attrs:
            styled_pages += 1
            total_style_tags += style_tags
            total_style_attrs += style_attrs

    if args.report_inline_styles:
        print(
            f"inline-styles: {total_style_tags} <style> tag(s) and "
            f"{total_style_attrs} style= attribute(s) across "
            f"{styled_pages}/{len(pages)} page(s)"
        )

    if problems:
        print(f"no-inline-js: {len(problems)} defect(s):", file=sys.stderr)
        for line in problems[:30]:
            print(f"  - {line}", file=sys.stderr)
        if len(problems) > 30:
            print(f"  ...and {len(problems) - 30} more", file=sys.stderr)
        return 1

    print(f"ok: no inline executable JS or event handlers across {len(pages)} HTML page(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
