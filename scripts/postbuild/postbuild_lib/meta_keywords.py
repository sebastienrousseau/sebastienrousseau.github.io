# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Remove ``<meta name="keywords">`` from every built page.

Google ignores the tag, and ours advertised stale terms ("blockchain
technology" on the home page). ssg writes it from front matter inside the
layouts' ``{{primary}}`` block, which the site cannot template, so the
build removes it here, after every generator and postbuild pass has run.

Front-matter ``keywords:`` stays: the tag badges, topic matching, feeds,
the news sitemap and JSON-LD ``keywords`` all read it from the source or
from the BlogPosting node, never from this tag.
"""

from __future__ import annotations

import re
from pathlib import Path

_TAG_RE = re.compile(
    r"<meta\b(?=[^>]*\bname\s*=\s*[\"']?keywords[\"'\s/>])[^>]*>[ \t]*\n?",
    re.IGNORECASE,
)


def has_meta_keywords(html: str) -> bool:
    """True when the page carries a keywords meta tag."""
    return _TAG_RE.search(html) is not None


def strip_meta_keywords(html: str) -> str:
    """The page without its keywords meta tag(s)."""
    return _TAG_RE.sub("", html)


def _pages(public: Path) -> list[Path]:
    return sorted(public.rglob("*.html"))


def strip_tree(public: Path) -> int:
    """Strip the tag from every ``*.html`` under ``public``; pages rewritten."""
    written = 0
    for page in _pages(public):
        text = page.read_text(encoding="utf-8")
        out = strip_meta_keywords(text)
        if out != text:
            page.write_text(out, encoding="utf-8")
            written += 1
    return written


def offenders(public: Path) -> list[str]:
    """Paths, relative to ``public``, of the pages that still carry the tag."""
    return [
        page.relative_to(public).as_posix()
        for page in _pages(public)
        if has_meta_keywords(page.read_text(encoding="utf-8", errors="ignore"))
    ]
