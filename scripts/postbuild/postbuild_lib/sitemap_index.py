# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Turn the flat ``public/sitemap.xml`` into a sitemap index.

Every earlier pass writes one flat ``<urlset>``. This pass, the last
sitemap writer in ``finalize_seo``, moves its ``<url>`` blocks verbatim
into child sitemaps under ``public/sitemaps/``, one per language and
content type, and rewrites ``public/sitemap.xml`` as a ``<sitemapindex>``
that lists them. The public URL ``/sitemap.xml`` does not change
(ADR-0015), so Search Console and robots.txt keep pointing at it.

Children are named ``<locale>-<kind>.xml``:

* ``articles``: dated posts, ``/<locale>/YYYY-MM-DD-slug/``.
* ``pages``: everything else (home, hubs, static pages, topics, tags).

Only indexed locales reach a child: ``indexability.prune_sitemaps`` has
already dropped every noindex page, so a locale outside
``_data/seo/locale-indexing.json`` has no ``<url>`` left to place. The
advertised news sitemaps (``output.NEWS_SITEMAP_LOCALES``, the same list
robots.txt uses) are listed in the index too, at their existing URLs.

Each index entry carries the newest ``<lastmod>`` in its child (for a
news sitemap, the newest ``<news:publication_date>``), and none when the
child has no date.

Idempotent: a second run reads the blocks back out of the children and
writes the same files.
"""

from __future__ import annotations

import re
from pathlib import Path
from urllib.parse import unquote

from postbuild_lib.output import NEWS_SITEMAP_LOCALES

SITE = "https://sebastienrousseau.com"
CHILD_DIR = "sitemaps"
XML_DECL = '<?xml version="1.0" encoding="UTF-8"?>\n'
_SM_NS = "http://www.sitemaps.org/schemas/sitemap/0.9"
_DEFAULT_OPEN = f'<urlset xmlns="{_SM_NS}">'
_URL_BLOCK_RE = re.compile(r"<url>[\s\S]*?</url>")
_LOC_RE = re.compile(r"<loc>\s*([^<\s]+)\s*</loc>")
_URLSET_OPEN_RE = re.compile(r"<urlset\b[^>]*>")
_DATE_RE = re.compile(r"<(?:lastmod|news:publication_date)>\s*([^<\s]+)\s*</")
_DATED_SLUG_RE = re.compile(r"^\d{4}-\d{2}-\d{2}-")


def child_paths(public: Path) -> list[Path]:
    """The child sitemaps under ``public/sitemaps/``, sorted."""
    return sorted((public / CHILD_DIR).glob("*.xml"))


def urlset_files(public: Path) -> list[Path]:
    """Every file that may hold ``<url>`` blocks of the main sitemap: the
    root ``sitemap.xml`` (flat before this pass, an index after it) and
    the children. Passes that rewrite ``<url>`` blocks walk this list so
    they work on either shape."""
    root = public / "sitemap.xml"
    return ([root] if root.is_file() else []) + child_paths(public)


def urlset_text(public: Path) -> str:
    """The concatenated ``<urlset>`` text of :func:`urlset_files`, the index
    left out, for readers that need every ``<url>`` of the main sitemap
    whichever shape it has."""
    texts = (p.read_text(encoding="utf-8") for p in urlset_files(public))
    return "\n".join(t for t in texts if "<sitemapindex" not in t)


def child_name(loc: str, codes: frozenset[str]) -> str:
    """``<locale>-articles`` for a dated post, else ``<locale>-pages``."""
    path = unquote(loc[len(SITE) :]) if loc.startswith(SITE + "/") else ""
    parts = [p for p in path.split("/") if p]
    locale = parts.pop(0) if parts and parts[0] in codes else "en"
    kind = "articles" if len(parts) == 1 and _DATED_SLUG_RE.match(parts[0]) else "pages"
    return f"{locale}-{kind}"


def newest_date(text: str) -> str:
    """The newest ``<lastmod>`` / ``<news:publication_date>`` in ``text``."""
    return max(_DATE_RE.findall(text), default="")


def _collect(public: Path) -> tuple[str, str, list[str]]:
    """``(prolog, urlset opening tag, url blocks)`` across every urlset
    file, in file order."""
    prolog, opener, blocks = XML_DECL, "", []
    for path in urlset_files(public):
        text = path.read_text(encoding="utf-8")
        m = _URLSET_OPEN_RE.search(text)
        if m and not opener:
            prolog, opener = text[: m.start()], m.group(0)
        blocks.extend(_URL_BLOCK_RE.findall(text))
    return prolog, opener or _DEFAULT_OPEN, blocks


def group_blocks(blocks: list[str], codes: frozenset[str]) -> dict[str, list[str]]:
    """``{child name: blocks}``, keeping each block's relative order."""
    groups: dict[str, list[str]] = {}
    for block in blocks:
        loc = _LOC_RE.search(block)
        groups.setdefault(child_name(loc.group(1) if loc else SITE, codes), []).append(block)
    return groups


def _child_order(name: str) -> tuple[bool, str]:
    """English first, then the other locales alphabetically."""
    return (not name.startswith("en-"), name)


def news_sitemaps(public: Path) -> list[str]:
    """Relative paths of the advertised news sitemaps that exist and carry entries."""
    rels = [
        f"{loc}/news-sitemap.xml" if loc else "news-sitemap.xml"
        for loc in sorted(NEWS_SITEMAP_LOCALES)
    ]
    return [
        rel
        for rel in rels
        if (public / rel).is_file() and "<url>" in (public / rel).read_text(encoding="utf-8")
    ]


def index_entry(public: Path, rel: str) -> str:
    """One ``<sitemap>`` element for the child at ``public/<rel>``."""
    date = newest_date((public / rel).read_text(encoding="utf-8"))
    lastmod = f"\n    <lastmod>{date}</lastmod>" if date else ""
    return f"  <sitemap>\n    <loc>{SITE}/{rel}</loc>{lastmod}\n  </sitemap>"


def render_index(public: Path, rels: list[str]) -> str:
    """The ``<sitemapindex>`` document listing ``rels``."""
    entries = "\n".join(index_entry(public, rel) for rel in rels)
    return f'{XML_DECL}<sitemapindex xmlns="{_SM_NS}">\n{entries}\n</sitemapindex>\n'


def _write_children(public: Path, prolog: str, opener: str, groups: dict[str, list[str]]) -> None:
    for stale in child_paths(public):
        if stale.stem not in groups:
            stale.unlink()
    (public / CHILD_DIR).mkdir(exist_ok=True)
    for name, blocks in groups.items():
        body = "\n".join(blocks)
        text = f"{prolog}{opener}\n{body}\n</urlset>\n"
        (public / CHILD_DIR / f"{name}.xml").write_text(text, encoding="utf-8")


def write_sitemap_index(public: Path, codes: frozenset[str]) -> int:
    """Split the main sitemap into children and write the index. Returns
    the number of child sitemaps written; 0 (nothing changed) when there
    is no ``<url>`` to place."""
    prolog, opener, blocks = _collect(public)
    if not blocks:
        return 0
    groups = group_blocks(blocks, codes)
    _write_children(public, prolog, opener, groups)
    rels = [f"{CHILD_DIR}/{name}.xml" for name in sorted(groups, key=_child_order)]
    index = render_index(public, rels + news_sitemaps(public))
    (public / "sitemap.xml").write_text(index, encoding="utf-8")
    return len(groups)
