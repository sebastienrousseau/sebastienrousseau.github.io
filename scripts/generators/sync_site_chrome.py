#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Write the primary menu, the announcement bar and the footer columns
into every layout, from ``scripts/lib/_site_nav.py``.

The twelve ``_layouts/*.html`` shells each carry their own copy of the
header and footer (ADR-0014: theme sync is guarded, so the site edits its
layouts directly). Hand-editing twelve copies is how they drift, so this
script owns four regions of each shell and rewrites them from the nav
table:

* the ``<aside class="ap-announce">`` line above the header;
* the ``<nav aria-label="Primary navigation">`` menu;
* the footer's ``<div class="cols">`` (the same four menus);
* the footer's social row, above the legal row.

Everything else in a layout is left alone. Idempotent. ``--check`` exits
1 when a layout is out of date; ``tests/unit/test_site_chrome.py`` runs
the same check, so a hand edit to one copy fails the suite.

Usage: ``python3 scripts/generators/sync_site_chrome.py [--check]``
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "lib"))

import _site_nav as nav

LAYOUTS = ROOT / "_layouts"

_NAV_RE = re.compile(
    r'^        <nav aria-label="Primary navigation">\n.*?^        </nav>\n', re.M | re.S
)
_ANNOUNCE_RE = re.compile(r'^    <aside class="ap-announce".*\n', re.M)
_HEADER = '    <header class="ap-nav"'
_FOOTER = '<footer class="ap-foot">'
_COLS_RE = re.compile(r'^        <div class="cols">\n.*?^        </div>\n', re.M | re.S)
_SOCIAL_RE = re.compile(
    r'^        <div class="ap-foot-social">\n.*?^        </div>\n'
    r'|^          <nav class="social" aria-label="Social links">\n.*?^          </nav>\n',
    re.M | re.S,
)
_LEGAL = '        <div class="legal">\n'

_ICON = '<img src="{{cdn}}/common/images/buttons/%s-black.svg" alt="%s" width="18" height="18" />'
_SOCIAL = (
    ("https://x.com/wwdseb", "Twitter / X", "x", "Twitter X"),
    ("https://www.linkedin.com/in/sebastienrousseau/", "LinkedIn", "linkedin", "LinkedIn"),
    ("https://medium.com/@BankingOnQuantum", "Medium", "medium", "Medium"),
    ("https://www.youtube.com/@BankingOnQuantum", "YouTube", "youtube", "YouTube"),
)
_RSS_SVG = (
    '<svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true" focusable="false" '
    'fill="currentColor"><circle cx="6.18" cy="17.82" r="2.18"/><path d="M4 4.44v2.83c7.03 '
    "0 12.73 5.7 12.73 12.73h2.83c0-8.59-6.97-15.56-15.56-15.56zm0 5.66v2.83c3.9 0 7.07 3.17 "
    '7.07 7.07h2.83c0-5.47-4.43-9.9-9.9-9.9z"/></svg>'
)


def render_social(lb: dict[str, str]) -> str:
    """The footer's social row: X, LinkedIn, Medium, YouTube and RSS."""
    out = [
        '        <div class="ap-foot-social">',
        '          <nav class="social" aria-label="Social links">',
    ]
    for url, name, icon, alt in _SOCIAL:
        img = _ICON % (icon, f"Sebastien Rousseau on {alt}")
        out.append(
            f'            <a href="{url}" target="_blank" rel="noopener noreferrer" '
            f'aria-label="Sebastien Rousseau on {name}">{img}</a>'
        )
    out.append(f'            <a href="/rss.xml" aria-label="{lb["rss"]}">{_RSS_SVG}</a>')
    out += ["          </nav>", "        </div>"]
    return "\n".join(out) + "\n"


def _replace_once(pattern: re.Pattern[str], text: str, new: str) -> str:
    out, n = pattern.subn(lambda _m: new, text, count=1)
    if n != 1:
        raise ValueError(f"region not found: {pattern.pattern[:40]!r}")
    return out


def sync(html: str) -> str:
    """Rewrite the four owned regions of one layout from the nav table."""
    lb = nav.labels("en")
    html = _replace_once(_NAV_RE, html, nav.render_menu(lb) + "\n")
    html = _ANNOUNCE_RE.sub("", html)
    if _HEADER not in html:
        raise ValueError("layout has no <header class=ap-nav>")
    html = html.replace(_HEADER, nav.render_announce(lb) + "\n" + _HEADER, 1)
    head, sep, foot = html.partition(_FOOTER)
    if not sep:
        raise ValueError("layout has no <footer class=ap-foot>")
    foot = _replace_once(_COLS_RE, foot, nav.render_footer_columns(lb) + "\n")
    foot = _SOCIAL_RE.sub("", foot)
    if _LEGAL not in foot:
        raise ValueError("layout footer has no legal row")
    foot = foot.replace(_LEGAL, render_social(lb) + _LEGAL, 1)
    return head + sep + foot


def layouts() -> list[Path]:
    """Every layout that carries the site header."""
    return sorted(p for p in LAYOUTS.glob("*.html") if _HEADER in p.read_text(encoding="utf-8"))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--check", action="store_true", help="fail if a layout is out of date")
    args = ap.parse_args(argv)
    stale = []
    for path in layouts():
        text = path.read_text(encoding="utf-8")
        new = sync(text)
        if new == text:
            continue
        stale.append(path.name)
        if not args.check:
            path.write_text(new, encoding="utf-8")
    verb = "out of date" if args.check else "rewritten"
    print(f"sync_site_chrome: {len(stale)} layout(s) {verb}: {', '.join(stale) or 'none'}")
    return 1 if args.check and stale else 0


if __name__ == "__main__":
    sys.exit(main())
