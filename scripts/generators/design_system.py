# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT
"""Apply design system v2 to a layout's shared stylesheet.

Every layout carries one large inline ``<style>`` block (the shell's),
which ssg extracts to a fingerprinted file. Over time that block grew 45
distinct ``max-width`` values and ~70 one-off ``clamp()`` font sizes, so
pages stopped sharing a column or a type scale.

Rather than rewrite 2,000+ lines per layout in one go, this module:

1. wraps the existing block in ``@layer legacy { ... }``, and
2. appends ``assets/css/design-system.css`` *unlayered* after it.

Unlayered rules beat every layered rule regardless of selector
specificity, so the design system's tokens win wherever it names an
element, and the legacy rules still style everything it does not name.
Legacy ``!important`` declarations keep winning (layered important beats
unlayered normal), which preserves the print and reduced-motion overrides.

``apply`` is idempotent: it strips any previous wrapper before re-applying,
so page-specific CSS that generators append to the block (speaking, hub,
playlists) always ends up inside the legacy layer, never after the design
system. ``tests/unit/test_design_system.py`` asserts every layout carries
the current file verbatim.
"""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DS_PATH = ROOT / "assets" / "css" / "design-system.css"
CORE_PATH = ROOT / "assets" / "css" / "skeletonic-core.min.css"

STYLE_OPEN = "    <style>\n"
STYLE_CLOSE = "    </style>"

LAYER_OPEN = "      @layer legacy { /* ds:legacy-start */\n"
LAYER_CLOSE = "\n      } /* ds:legacy-end */\n"
DS_START = "/* ds:start */\n"
DS_END = "\n/* ds:end */\n"

_DS_BLOCK_RE = re.compile(re.escape(LAYER_CLOSE) + r".*?" + re.escape(DS_END), re.DOTALL)
CORE_LAYER_ORDER = (
    "@layer skeletonic.reset,skeletonic.tokens,skeletonic.layout,skeletonic.elements,"
    "skeletonic.components,skeletonic.utilities;"
)
_CORE_OLD_RE = re.compile(r'^      @charset "UTF-8";/\* rtl-safe-ignore[^\n]*$', re.MULTILINE)
# Older shells may hold a core block that spans lines: match lazily up to
# the end marker.
_CORE_MARKED_RE = re.compile(
    r"^      /\* skeletonic:core-start; rtl-safe-ignore \*/.*?/\* skeletonic:core-end \*/$",
    re.MULTILINE | re.DOTALL,
)


def core_css() -> str:
    """The vendored Skeletonic core as inlined: one line, no ``@charset``.

    The vendored file is ``css/core/skeletonic.min.css`` from a Skeletonic
    release, which already declares the layer order and wraps its rules in
    ``@layer skeletonic``. csso keeps line breaks inside custom-property
    values; joining them keeps the block on the line its rtl-safe-ignore
    annotation covers."""
    core = CORE_PATH.read_text(encoding="utf-8").strip().removeprefix('@charset "UTF-8";')
    if not core.startswith(f"{CORE_LAYER_ORDER}@layer skeletonic{{"):
        raise RuntimeError(f"{CORE_PATH.name} is not a released Skeletonic Core build")
    return " ".join(line.strip() for line in core.splitlines())


def sync_skeletonic(html: str) -> str:
    """Keep each shell's bundled Skeletonic core in sync with the vendored file."""
    block = (
        f"      /* skeletonic:core-start; rtl-safe-ignore */{core_css()}/* skeletonic:core-end */"
    )
    if _CORE_MARKED_RE.search(html):
        return _CORE_MARKED_RE.sub(lambda _: block, html, count=1)
    return _CORE_OLD_RE.sub(lambda _: block, html, count=1)


def design_system_css() -> str:
    """The canonical design-system stylesheet, verbatim."""
    return DS_PATH.read_text(encoding="utf-8").rstrip("\n")


def strip(html: str) -> str:
    """Remove a previously applied wrapper and design-system block."""
    html = html.replace(LAYER_OPEN, "", 1)
    return _DS_BLOCK_RE.sub("\n", html, count=1)


def apply(html: str, css: str | None = None) -> str:
    """Wrap the first shell ``<style>`` block in ``@layer legacy`` and
    append the design system after it. Idempotent."""
    css = design_system_css() if css is None else css
    html = sync_skeletonic(strip(html))
    start = html.find(STYLE_OPEN)
    if start == -1:
        raise RuntimeError("design_system.apply: shell <style> block not found")
    body_start = start + len(STYLE_OPEN)
    end = html.find(STYLE_CLOSE, body_start)
    if end == -1:
        raise RuntimeError("design_system.apply: shell </style> not found")
    legacy = html[body_start:end].rstrip("\n")
    return (
        html[:body_start] + LAYER_OPEN + legacy + LAYER_CLOSE + DS_START + css + DS_END + html[end:]
    )


def applied_css(html: str) -> str | None:
    """The design-system CSS embedded in ``html``, or None."""
    i = html.find(DS_START)
    if i == -1:
        return None
    j = html.find(DS_END, i)
    if j == -1:
        return None
    return html[i + len(DS_START) : j]
