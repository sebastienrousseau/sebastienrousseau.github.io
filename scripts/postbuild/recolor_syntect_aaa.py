#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Rewrite syntect Base16 Ocean Dark inline styles to WCAG 2.2 AAA values.

Swaps the inner ``<pre>`` background from ``#2b303b`` to pure black ``#000000``
and brightens the two Base16 tokens (comments and red errors) that fall below
the 7:1 AAA contrast ratio on black.
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path

DEFAULT_PUBLIC = Path("public")
REMAP: dict[str, str] = {
    "background-color:#2b303b": "background-color:#000000",
    "color:#65737e": "color:#aab8cc",
    "color:#bf616a": "color:#ff8a93",
}
SENTINEL = re.compile(r'style="background-color:#2b303b')


def recolor_html(text: str) -> tuple[str, int]:
    """Remap syntect inline styles in one HTML document."""
    if not SENTINEL.search(text):
        return text, 0
    new = text
    subs = 0
    for src, dst in REMAP.items():
        count = new.count(src)
        if count:
            new = new.replace(src, dst)
            subs += count
    return new, subs


def recolor_tree(public_dir: Path = DEFAULT_PUBLIC) -> tuple[int, int]:
    """Walk ``public_dir`` and rewrite syntect inline styles in place."""
    touched = 0
    total_subs = 0
    for html in sorted(public_dir.rglob("*.html")):
        text = html.read_text(encoding="utf-8")
        new, subs = recolor_html(text)
        if subs:
            html.write_text(new, encoding="utf-8")
            touched += 1
            total_subs += subs
    return touched, total_subs


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--public-dir", type=Path, default=DEFAULT_PUBLIC)
    args = ap.parse_args(argv)
    touched, total_subs = recolor_tree(args.public_dir)
    print(f"syntect-aaa-recolor: {touched} html files, {total_subs} inline-style substitutions")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
