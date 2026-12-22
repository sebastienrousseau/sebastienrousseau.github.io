#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Last SEO pass over ``public/``: locale indexing, unique head metadata,
sitemap pruning and real ``<lastmod>`` dates.

Runs in build.sh after ``fix_lang_switcher.py`` (which reads the hreflang
links this pass strips from the noindex locales) and after every sitemap
writer, so nothing later re-adds what it removes. Order inside the pass:

1. ``unique_meta``: titles and descriptions, unique among the pages that
   are indexable before this pass applies the indexing policy. Running it
   first keeps a noindexed locale's titles in its own language: a title
   such as French ``Articles`` still gets its locale suffix instead of
   matching the English page byte for byte.
2. ``locale_indexing``: noindex + hreflang removal for the locales outside
   ``_data/seo/locale-indexing.json``.
3. ``thin_listings``: noindex on tag and category term pages and on
   page 2+ of every listing.
4. ``indexability.prune_sitemaps``: drops every ``<loc>`` that is now
   noindex (the whole of each of those locales, and the thin listings).
5. ``sitemap_lastmod``: the real modification date of each remaining URL.
6. ``meta_keywords``: removes ``<meta name="keywords">`` from every page
   (ssg writes it from front matter; search engines ignore it).
7. ``sitemap_index``: splits ``sitemap.xml`` into one child per language
   and content type under ``sitemaps/`` and rewrites ``sitemap.xml`` as
   the index that lists them and the news sitemaps.

Idempotent: a second run changes nothing.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "lib"))
sys.path.insert(0, str(ROOT / "scripts" / "postbuild"))

import _lang_registry as _lr
import _locale_indexing as _li
from postbuild_lib.hreflang_hygiene import clean_hreflang
from postbuild_lib.indexability import is_indexable, prune_sitemaps
from postbuild_lib.locale_indexing import apply_locale_indexing, page_locale
from postbuild_lib.meta_keywords import strip_tree
from postbuild_lib.sitemap_index import write_sitemap_index
from postbuild_lib.sitemap_lastmod import refresh_lastmod
from postbuild_lib.thin_listings import apply_thin_noindex
from postbuild_lib.unique_meta import make_unique
from postbuild_transforms import build_comprehensive_lastmod_index

PUBLIC = Path("public")
SITE = "https://sebastienrousseau.com"


def _entries(public: Path) -> list[tuple[Path, str, str, bool]]:
    """``(path, rel, locale, indexable)`` for every ``index.html`` page."""
    codes = frozenset(lang.code for lang in _lr.active())
    out = []
    for page in sorted(public.rglob("index.html")):
        rel = page.relative_to(public).as_posix()
        loc = f"{SITE}/{rel.removesuffix('index.html')}"
        out.append((page, rel, page_locale(rel, codes), is_indexable(loc, public)))
    return out


def main(public: Path = PUBLIC) -> int:
    if not (public / "index.html").is_file():
        print("finalize_seo: public/ not built", file=sys.stderr)
        return 1
    rewritten = make_unique(_entries(public))
    noindexed, hreflang_removed = apply_locale_indexing(public)
    codes = frozenset(lang.code for lang in _lr.active())
    thin = apply_thin_noindex(public, codes)
    hreflang_removed += clean_hreflang(public)
    pruned = prune_sitemaps(public)
    for code in _li.noindex_codes():
        stale_news = public / code / "news-sitemap.xml"
        if stale_news.is_file():
            stale_news.unlink()
    dated, undated = refresh_lastmod(public, build_comprehensive_lastmod_index())
    keywords = strip_tree(public)
    children = write_sitemap_index(public, codes)
    print(
        f"finalize_seo: {noindexed} page(s) set noindex, {hreflang_removed} hreflang link(s) "
        f"removed, {thin} thin listing page(s) set noindex, {pruned} sitemap entrie(s) pruned, {rewritten} page(s) given unique "
        f"title/description, lastmod on {dated} URL(s) ({undated} without a real date), "
        f"meta keywords removed from {keywords} page(s), "
        f"{children} child sitemap(s) in the sitemap index"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
