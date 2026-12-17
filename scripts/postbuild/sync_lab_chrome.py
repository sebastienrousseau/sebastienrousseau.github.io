#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT
"""Give standalone labs the same generated site navigation and styles.

The homepage is the canonical rendered source, so lab navigation cannot drift
from the rest of the site. Preserve each lab's restrictive CSP and own script.
"""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PUBLIC = ROOT / "public"
LABS = ("labs/hsh-demo/index.html", "labs/pqc-key-sizes/index.html")
_HEADER = re.compile(r'<header\b[^>]*class="[^"]*\bap-nav\b[^"]*"[^>]*>.*?</header>', re.S)
_FOOTER = re.compile(r'<footer\b[^>]*class="[^"]*\bap-foot\b[^"]*"[^>]*>.*?</footer>', re.S)
_LINK = re.compile(r'<link\b[^>]*rel="stylesheet"[^>]*>', re.I)
_SCRIPT = re.compile(r'<script\b[^>]*\bsrc="[^"]+"[^>]*>\s*</script>', re.I)


def _required(match: re.Match[str] | None) -> str:
    if match is None:
        raise ValueError("homepage does not contain the expected rendered site chrome")
    return match.group()


def _one_script(scripts: list[str], marker: str) -> str:
    found = [tag for tag in scripts if marker in tag]
    if len(found) != 1:
        raise ValueError("homepage does not contain the expected rendered site chrome")
    return found[0]


def _shared_styles(home: str) -> str:
    styles = [tag for tag in _LINK.findall(home) if "/fonts/" in tag or "/_csp/" in tag]
    if not styles:
        raise ValueError("homepage does not contain the expected rendered site chrome")
    return "".join(styles)


def rendered_chrome(home: str) -> tuple[str, str, str, str]:
    """Extract the shared stylesheet, navigation and fingerprinted scripts."""
    header = _required(_HEADER.search(home))
    footer = _required(_FOOTER.search(home))
    styles = _shared_styles(home)
    scripts = _SCRIPT.findall(home)
    theme = _one_script(scripts, "/theme-init.")
    main = _one_script(scripts, "/main.")
    skip = '<a class="skip" href="#main">Skip to content</a>'
    return theme + styles, skip + header, footer, main


def replace_region(html: str, name: str, value: str) -> str:
    """Replace a placeholder or the region previously emitted for it."""
    start = f"<!-- site-chrome:{name}:start -->"
    end = f"<!-- site-chrome:{name}:end -->"
    replacement = start + value + end
    if start in html and end in html:
        before, rest = html.split(start, 1)
        _, after = rest.split(end, 1)
        return before + replacement + after
    placeholder = f"<!-- site-chrome:{name} -->"
    if html.count(placeholder) != 1:
        raise ValueError(f"missing or duplicate {name} placeholder")
    return html.replace(placeholder, replacement, 1)


def sync_lab(html: str, chrome: tuple[str, str, str, str]) -> str:
    for name, value in zip(("head", "header", "footer", "scripts"), chrome, strict=True):
        html = replace_region(html, name, value)
    return html


def main() -> None:
    chrome = rendered_chrome((PUBLIC / "index.html").read_text(encoding="utf-8"))
    for name in LABS:
        path = PUBLIC / name
        if not path.is_file():
            raise FileNotFoundError(f"lab output missing: {name}")
        path.write_text(sync_lab(path.read_text(encoding="utf-8"), chrome), encoding="utf-8")
    print(f"sync_lab_chrome: shared navigation and CSS on {len(LABS)} labs")


if __name__ == "__main__":
    main()
