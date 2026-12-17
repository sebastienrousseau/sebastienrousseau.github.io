#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Give every post a ``seo_title:`` at build time, inside the build copy.

The layouts' ``<title>`` reads ``{{seo_title}}`` (plan F36, WP-SEO1).
Until then it read ``{{title}}``, the headline, so the shorter search
title a post declares in ``seo_title`` reached ``og:title`` (ssg prefers
it there) but never the ``<title>`` element: 202 indexable pages had a
``<title>`` over 70 characters.

A post without ``seo_title`` gets a copy of its ``title:`` line, so its
``<title>`` is unchanged. The line is copied verbatim, quoting included,
right after the title. Runs on ``_posts_build`` beside
``backfill_permalink``; committed sources stay untouched. Idempotent.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

_TITLE_RE = re.compile(r"^title:")
_SEO_RE = re.compile(r"^seo_title:")


def _front_matter_end(lines: list[str]) -> int | None:
    """Index of the closing ``---`` line, or None without a front-matter block."""
    if not lines or lines[0].strip() != "---":
        return None
    return next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), None)


def with_seo_title(text: str) -> str:
    """``text`` with a ``seo_title`` copied from ``title`` when it has none."""
    lines = text.splitlines(keepends=True)
    end = _front_matter_end(lines)
    if end is None:
        return text
    block = lines[1:end]
    title = next((i for i, ln in enumerate(block, 1) if _TITLE_RE.match(ln)), None)
    if title is None or any(_SEO_RE.match(ln) for ln in block):
        return text
    lines.insert(title + 1, "seo_" + lines[title])
    return "".join(lines)


def backfill(root: Path) -> int:
    """Add ``seo_title`` to every post under ``root`` that lacks one."""
    count = 0
    for md in sorted(root.rglob("*.md")):
        text = md.read_text(encoding="utf-8")
        out = with_seo_title(text)
        if out != text:
            md.write_text(out, encoding="utf-8")
            count += 1
    return count


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--dir",
        default="_posts_build",
        help="Build directory to process (default: _posts_build).",
    )
    root = Path(parser.parse_args().dir)
    if not root.is_dir():
        print(f"backfill_seo_title: {root} is not a directory", file=sys.stderr)
        return 1
    print(f"backfill_seo_title: added seo_title to {backfill(root)} post(s) in {root}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
