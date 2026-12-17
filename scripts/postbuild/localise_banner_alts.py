#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Give article-card images on translated pages their translated alt text.

Why this exists
---------------

Every translated article carries its own ``banner_alt`` in front matter,
but the cards that show its banner elsewhere (the home page, the article
listings and year archives, topic pages, tag landings, related-article
rails) are built from the English article, so a French card read
"Glass office towers in a financial district..." to a screen reader on
``/fr/``. Seven generators render those cards; fixing each one would
spread the same lookup over seven places.

The rule
--------

On every page under ``public/<lang>/``, an ``alt`` attribute whose value
is the English ``banner_alt`` of an article translated into ``<lang>``
becomes that translation's ``banner_alt``. A value no translated article
owns is left alone, so a second run changes nothing.
"""

from __future__ import annotations

import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "lib"))

import _lang_registry

PUBLIC = ROOT / "public"
POSTS = ROOT / "_posts"
I18N = ROOT / "_data" / "i18n"

_BANNER_ALT_RE = re.compile(r'^banner_alt:\s*"((?:[^"\\]|\\.)*)"\s*$', re.MULTILINE)
_ALT_RE = re.compile(r'(\balt=")([^"]*)(")')


def banner_alt(path: Path) -> str | None:
    """The quoted ``banner_alt`` of a post, or None when it has none."""
    if not path.is_file():
        return None
    m = _BANNER_ALT_RE.search(path.read_text(encoding="utf-8"))
    return json.loads(f'"{m.group(1)}"') if m else None


def alt_map(lang: str, posts: Path = POSTS, i18n: Path = I18N) -> dict[str, str]:
    """``{English banner_alt: translated banner_alt}`` for ``lang``."""
    slugs = json.loads((i18n / lang / "slugs.json").read_text(encoding="utf-8"))
    out: dict[str, str] = {}
    for en_slug, local_slug in slugs.get("articles", {}).items():
        en = banner_alt(posts / f"{en_slug}.md")
        local = banner_alt(posts / lang / f"{local_slug}.md")
        if en and local and en != local:
            out[en] = local
    return out


def localise(source: str, mapping: dict[str, str]) -> tuple[str, int]:
    """Rewrite the mapped alt values in ``source``; return it and the count."""
    count = 0

    def repl(m: re.Match[str]) -> str:
        nonlocal count
        local = mapping.get(html.unescape(m.group(2)))
        if local is None:
            return m.group(0)
        count += 1
        return m.group(1) + html.escape(local, quote=True) + m.group(3)

    return _ALT_RE.sub(repl, source), count


def process(public: Path = PUBLIC, langs: tuple[str, ...] | None = None) -> tuple[int, int]:
    """Localise every page of every translated language; ``(pages, alts)``."""
    if langs is None:
        langs = tuple(lg.code for lg in _lang_registry.active() if lg.code != "en")
    pages = alts = 0
    for lang in langs:
        mapping = alt_map(lang)
        for page in sorted((public / lang).rglob("*.html")):
            out, count = localise(page.read_text(encoding="utf-8"), mapping)
            if count:
                page.write_text(out, encoding="utf-8")
                pages += 1
                alts += count
    return pages, alts


def main() -> int:
    if not PUBLIC.is_dir():
        print(f"localise_banner_alts: {PUBLIC} not found", file=sys.stderr)
        return 1
    pages, alts = process()
    print(f"localise_banner_alts: translated {alts} card alt texts on {pages} pages")
    return 0


if __name__ == "__main__":
    sys.exit(main())
