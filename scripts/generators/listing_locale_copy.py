# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Localise the listing copy ``build_listings`` writes from templates.

``build_listings._translate_listing_body`` swaps the fixed labels of a
locale listing (filters, pagination). Three things it never reached: the
meta description of the paged listing, the year archives (heading, back
link, count, landmark label and description, all English on
``/fr/articles/2026/``), and the pillar eyebrow on each card. Every one of
them is rendered from a template in ``scripts/lib/_listing_copy.py``, so
this module turns the English template into a pattern and the locale
template into its replacement: the English copy has one home, and a
change to it cannot silently stop a swap without a test noticing.
"""

from __future__ import annotations

import html
import re
from collections.abc import Callable
from functools import cache

import _lang_registry

_NUM = r"\d+"


def _pattern(template: str, prefix: str = "", suffix: str = "") -> re.Pattern[str]:
    """``template`` as emitted (HTML-escaped) with each ``{name}`` captured."""
    out = re.escape(html.escape(template, quote=True))
    for name in ("page", "total", "year", "count"):
        out = out.replace(re.escape("{" + name + "}"), f"(?P<{name}>{_NUM})")
    return re.compile(re.escape(prefix) + out + re.escape(suffix))


def _filler(template: str, prefix: str = "", suffix: str = "") -> Callable[[re.Match[str]], str]:
    """Replacement: the locale ``template`` filled from the match's groups."""

    def fill(m: re.Match[str]) -> str:
        return prefix + html.escape(template.format(**m.groupdict()), quote=True) + suffix

    return fill


def localise(page: str, ui: dict[str, str], ref: dict[str, str]) -> str:
    """Swap every templated listing string on ``page`` from the English
    ``ref`` catalogue to the locale ``ui`` catalogue."""
    swaps = (
        (
            ref["description"] + " " + ref["pageLabel"] + ".",
            ui["description"] + " " + ui["pageLabel"] + ".",
            "",
            "",
        ),
        (ref["yearDescription"], ui["yearDescription"], "", ""),
        (ref["yearHeading"], ui["yearHeading"], "", ""),
        (ref["allArticles"], ui["allArticles"], "&larr; ", "</a>"),
        (ref["yearCount"], ui["yearCount"], '<p class="tag-landing-meta">', "</p>"),
        (ref["yearAria"], ui["yearAria"], 'aria-label="', '"'),
    )
    for en, local, prefix, suffix in swaps:
        page = _pattern(en, prefix, suffix).sub(_filler(local, prefix, suffix), page)
    return page


@cache
def _pillars(lang: str) -> dict[str, str]:
    try:
        return dict(_lang_registry.load_listings(lang).get("pillars", {}))
    except _lang_registry.LanguageError:
        return {}


def pillar_label(lang: str, pillar: str, fallback: str) -> str:
    """The locale's name for a pillar, ``fallback`` when it has none."""
    return _pillars(lang).get(pillar, fallback)
