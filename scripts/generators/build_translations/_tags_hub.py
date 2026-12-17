# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Localise the /tags/ hub body.

``scripts/generators/build_tags.py`` writes the hub from
``_data/taxonomy.yml``: an intro deck, seven pillar cards, twelve featured
tag cards and, per pillar, a section listing every tag with its
description and a disclosure of its articles. All of that is generated
English copy, and the static-page pass only swapped the chrome around it,
so ``/fr/etiquettes/`` shipped 51 English tag descriptions under a French
title.

The tag names and descriptions are already translated for the tag
landings (``_data/i18n/<lang>/tags.json``); the pillar names are the nav
labels (``_data/i18n/<lang>/nav.json``). This pass reuses both and takes
the few remaining strings (intro, counts, headings) from the ``_hub`` key
of ``tags.json``. The markup is matched by structure, not by English
text, so a copy change on the English page cannot silently stop a swap.
A locale without a ``_hub`` key keeps the English body.
"""

from __future__ import annotations

import html
import json
import re
from pathlib import Path

import _site_nav

I18N_DIR = Path(__file__).resolve().parents[3] / "_data" / "i18n"

_DECK_RE = re.compile(r'(<p class="deck">)[^<]*(</p>\s*<nav aria-label=")[^"]*(")')
_PILLAR_CARD_RE = re.compile(
    r'<a href="#pillar-([a-z-]+)" class="tag-pillar-card" aria-label="[^"]*">'
    r'<p class="eyebrow">[^<]*</p><p class="tag-pillar-count"><strong>(\d+) tags</strong> · '
    r"(\d+) articles</p><p>[^<]*</p></a>"
)
_FEATURED_HEAD_RE = re.compile(
    r'(<h2 id="featured-heading">)[^<]*(</h2><nav class="tag-featured-grid" aria-label=")[^"]*(")'
)
_FEATURED_CARD_RE = re.compile(
    r'<a href="#tag-([a-z0-9-]+)" class="tag-featured-card" aria-label="[^"]*">'
    r'<strong>([^<]*)</strong><span class="meta">(\d+) articles</span></a>'
)
_SECTION_RE = re.compile(
    r'(<section id="pillar-([a-z-]+)" class="tag-pillar-section">)<h2>[^<]*</h2>'
    r'<p class="deck">[^<]*</p>'
)
_TAG_ITEM_RE = re.compile(
    r'<li id="tag-([a-z0-9-]+)"><strong>[^<]*</strong> <span class="meta">[^\d<]*(\d+) '
    r"articles?</span><p>[^<]*</p>"
)
_SUMMARY_RE = re.compile(r'(<details class="tag-posts"><summary>)View (\d+) articles?(</summary>)')


def load_hub(lang: str) -> tuple[dict, dict[str, dict]]:
    """``(hub strings, {slug: tag entry})`` from the locale's ``tags.json``;
    ``({}, {})`` when the locale has no such file."""
    path = I18N_DIR / lang / "tags.json"
    if not path.is_file():
        return {}, {}
    data = json.loads(path.read_text(encoding="utf-8"))
    tags = {k: v for k, v in data.items() if not k.startswith("_")}
    return data.get("_hub", {}), tags


def _count(forms: dict[str, str], n: int) -> str:
    """``forms["one"]`` for 0 and 1 (French usage), else ``forms["other"]``."""
    return (forms["one"] if n < 2 else forms["other"]).format(n=n)


def _esc(text: str) -> str:
    return html.escape(text, quote=True)


def localise_tags_hub(shell: str, lang: str) -> str:
    """Translate the generated /tags/ hub body for ``lang``."""
    hub, tags = load_hub(lang)
    if not hub:
        return shell
    nav = _site_nav.labels(lang)
    decks: dict[str, str] = hub["pillar_decks"]

    def name(slug: str, fallback: str) -> str:
        return (tags.get(slug) or {}).get("name") or fallback

    def pillar_card(m: re.Match[str]) -> str:
        pillar, n_tags, n_articles = m.group(1), int(m.group(2)), int(m.group(3))
        label = _esc(nav[f"pillar-{pillar}"])
        tags_text, articles_text = (
            _count(hub["tags"], n_tags),
            _count(hub["articles"], n_articles),
        )
        return (
            f'<a href="#pillar-{pillar}" class="tag-pillar-card" '
            f'aria-label="{label}, {tags_text}, {articles_text}">'
            f'<p class="eyebrow">{label}</p><p class="tag-pillar-count">'
            f"<strong>{tags_text}</strong> · {articles_text}</p>"
            f"<p>{_esc(decks[pillar])}</p></a>"
        )

    def featured_card(m: re.Match[str]) -> str:
        slug, n = m.group(1), int(m.group(3))
        label = _esc(name(slug, html.unescape(m.group(2))))
        count = _count(hub["articles"], n)
        return (
            f'<a href="#tag-{slug}" class="tag-featured-card" aria-label="{label}, {count}">'
            f'<strong>{label}</strong><span class="meta">{count}</span></a>'
        )

    def section(m: re.Match[str]) -> str:
        pillar = m.group(2)
        return (
            f"{m.group(1)}<h2>{_esc(nav[f'pillar-{pillar}'])}</h2>"
            f'<p class="deck">{_esc(decks[pillar])}</p>'
        )

    def tag_item(m: re.Match[str]) -> str:
        slug, n = m.group(1), int(m.group(2))
        entry = tags.get(slug) or {}
        if not entry.get("name") or not entry.get("description"):
            return m.group(0)
        return (
            f'<li id="tag-{slug}"><strong>{_esc(entry["name"])}</strong> '
            f'<span class="meta">· {_count(hub["articles"], n)}</span>'
            f"<p>{_esc(entry['description'])}</p>"
        )

    def summary(m: re.Match[str]) -> str:
        return m.group(1) + _esc(_count(hub["view"], int(m.group(2)))) + m.group(3)

    shell = _DECK_RE.sub(
        lambda m: (
            m.group(1) + _esc(hub["deck"]) + m.group(2) + _esc(hub["pillars_aria"]) + m.group(3)
        ),
        shell,
        count=1,
    )
    shell = _PILLAR_CARD_RE.sub(pillar_card, shell)
    shell = _FEATURED_HEAD_RE.sub(
        lambda m: (
            m.group(1)
            + _esc(hub["featured_heading"])
            + m.group(2)
            + _esc(hub["featured_aria"])
            + m.group(3)
        ),
        shell,
        count=1,
    )
    shell = _FEATURED_CARD_RE.sub(featured_card, shell)
    shell = _SECTION_RE.sub(section, shell)
    shell = _TAG_ITEM_RE.sub(tag_item, shell)
    return _SUMMARY_RE.sub(summary, shell)
