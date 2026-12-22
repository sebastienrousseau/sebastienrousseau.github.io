# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Unit coverage for postbuild_lib.sitemap_index: the flat sitemap becomes
a sitemap index with one child per language and content type, and every
pass that rewrites ``<url>`` blocks reaches the children."""

from __future__ import annotations

import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "postbuild"))
sys.path.insert(0, str(ROOT / "scripts" / "lib"))

from postbuild_lib import indexability as ix
from postbuild_lib import redirects as rd
from postbuild_lib import sitemap_index as si
from postbuild_lib import sitemap_lastmod as sl

SITE = "https://sebastienrousseau.com"
CODES = frozenset({"en", "fr", "de"})
OPEN = (
    '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"\n'
    '        xmlns:xhtml="http://www.w3.org/1999/xhtml">'
)
_NS = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}


def _block(path: str, lastmod: str = "", extra: str = "") -> str:
    date = f"\n  <lastmod>{lastmod}</lastmod>" if lastmod else ""
    return f"<url>\n  <loc>{SITE}{path}</loc>{date}{extra}\n</url>"


BLOCKS = [
    _block("/", "2026-12-09"),
    _block("/2026-01-02-a/", "2026-02-01"),
    _block("/fr/2026-01-02-a-fr/", "2026-02-03"),
    _block("/topics/rust/", "2026-03-01"),
    _block(
        "/fr/a-propos/",
        "2026-04-01",
        f'\n  <xhtml:link rel="alternate" hreflang="en" href="{SITE}/about/"/>',
    ),
    _block("/fr/", ""),
]


def _flat(public: Path, blocks: list[str] = BLOCKS) -> None:
    public.mkdir(parents=True, exist_ok=True)
    body = "\n".join(blocks)
    text = f'<?xml version="1.0" encoding="UTF-8"?>\n{OPEN}\n    \n{body}\n</urlset>\n'
    (public / "sitemap.xml").write_text(text, encoding="utf-8")


def _blocks_in(path: Path) -> list[str]:
    return re.findall(r"<url>[\s\S]*?</url>", path.read_text(encoding="utf-8"))


def test_child_name_splits_by_locale_and_kind() -> None:
    assert si.child_name(f"{SITE}/", CODES) == "en-pages"
    assert si.child_name(f"{SITE}/2026-01-02-a/", CODES) == "en-articles"
    assert si.child_name(f"{SITE}/fr/2026-01-02-a-fr/", CODES) == "fr-articles"
    assert si.child_name(f"{SITE}/fr/", CODES) == "fr-pages"
    assert si.child_name(f"{SITE}/tags/2026-01-02-x/y/", CODES) == "en-pages"
    assert si.child_name(f"{SITE}/xx/2026-01-02-a/", CODES) == "en-pages"
    assert si.child_name("https://example.com/2026-01-02-a/", CODES) == "en-pages"


def test_newest_date_reads_lastmod_and_news_dates() -> None:
    assert si.newest_date("<lastmod>2026-01-01</lastmod><lastmod>2026-03-01</lastmod>") == (
        "2026-03-01"
    )
    news = "<news:publication_date>2026-12-01T09:00:00+00:00</news:publication_date>"
    assert si.newest_date(news) == "2026-12-01T09:00:00+00:00"
    assert si.newest_date("<urlset></urlset>") == ""


def test_write_index_splits_flat_sitemap(tmp_path: Path) -> None:
    public = tmp_path / "public"
    _flat(public)
    (public / "news-sitemap.xml").write_text(
        "<urlset><url><loc>https://sebastienrousseau.com/x/</loc></url></urlset>",
        encoding="utf-8",
    )
    assert si.write_sitemap_index(public, CODES) == 4
    names = [p.name for p in si.child_paths(public)]
    assert names == ["en-articles.xml", "en-pages.xml", "fr-articles.xml", "fr-pages.xml"]
    children = [b for p in si.child_paths(public) for b in _blocks_in(p)]
    assert sorted(children) == sorted(BLOCKS), "every <url> block moves verbatim"
    en_pages = (public / "sitemaps" / "en-pages.xml").read_text(encoding="utf-8")
    assert en_pages.startswith(f'<?xml version="1.0" encoding="UTF-8"?>\n{OPEN}\n<url>')
    assert _blocks_in(public / "sitemaps" / "en-pages.xml") == [BLOCKS[0], BLOCKS[3]]

    root = ET.parse(public / "sitemap.xml").getroot()
    assert root.tag == "{http://www.sitemaps.org/schemas/sitemap/0.9}sitemapindex"
    entries = [
        (e.findtext("sm:loc", namespaces=_NS), e.findtext("sm:lastmod", namespaces=_NS))
        for e in root.findall("sm:sitemap", _NS)
    ]
    assert entries == [
        (f"{SITE}/sitemaps/en-articles.xml", "2026-02-01"),
        (f"{SITE}/sitemaps/en-pages.xml", "2026-12-09"),
        (f"{SITE}/sitemaps/fr-articles.xml", "2026-02-03"),
        (f"{SITE}/sitemaps/fr-pages.xml", "2026-04-01"),
        (f"{SITE}/news-sitemap.xml", None),
    ]


def test_write_index_is_idempotent_and_drops_stale_children(tmp_path: Path) -> None:
    public = tmp_path / "public"
    _flat(public)
    (public / "sitemaps").mkdir()
    (public / "sitemaps" / "de-pages.xml").write_text("<urlset></urlset>", encoding="utf-8")
    si.write_sitemap_index(public, CODES)
    assert not (public / "sitemaps" / "de-pages.xml").exists()
    first = {p.name: p.read_text(encoding="utf-8") for p in si.child_paths(public)}
    index = (public / "sitemap.xml").read_text(encoding="utf-8")
    assert si.write_sitemap_index(public, CODES) == 4
    assert {p.name: p.read_text(encoding="utf-8") for p in si.child_paths(public)} == first
    assert (public / "sitemap.xml").read_text(encoding="utf-8") == index


def test_write_index_without_urls_changes_nothing(tmp_path: Path) -> None:
    public = tmp_path / "public"
    _flat(public, [])
    before = (public / "sitemap.xml").read_text(encoding="utf-8")
    assert si.write_sitemap_index(public, CODES) == 0
    assert (public / "sitemap.xml").read_text(encoding="utf-8") == before
    assert not (public / "sitemaps").exists()
    assert si.write_sitemap_index(tmp_path / "missing", CODES) == 0


def test_write_index_defaults_the_urlset_tag(tmp_path: Path) -> None:
    public = tmp_path / "public"
    public.mkdir()
    (public / "sitemap.xml").write_text(_block("/about/"), encoding="utf-8")
    si.write_sitemap_index(public, CODES)
    child = (public / "sitemaps" / "en-pages.xml").read_text(encoding="utf-8")
    assert child.startswith(f'{si.XML_DECL}<urlset xmlns="http://www.sitemaps.org/')
    block = "<url><lastmod>2026-01-01</lastmod></url>"
    assert si.group_blocks([block], CODES) == {"en-pages": [block]}


def test_news_sitemaps_lists_advertised_existing_files(tmp_path: Path) -> None:
    assert si.news_sitemaps(tmp_path) == []
    (tmp_path / "fr").mkdir()
    (tmp_path / "fr" / "news-sitemap.xml").write_text(
        "<urlset><url><loc>https://sebastienrousseau.com/fr/x/</loc></url></urlset>",
        encoding="utf-8",
    )
    (tmp_path / "news-sitemap.xml").write_text("<urlset></urlset>", encoding="utf-8")
    assert si.news_sitemaps(tmp_path) == ["fr/news-sitemap.xml"]
    (tmp_path / "news-sitemap.xml").write_text(
        "<urlset><url><loc>https://sebastienrousseau.com/x/</loc></url></urlset>",
        encoding="utf-8",
    )
    assert si.news_sitemaps(tmp_path) == ["news-sitemap.xml", "fr/news-sitemap.xml"]


def test_urlset_text_reads_flat_or_split(tmp_path: Path) -> None:
    public = tmp_path / "public"
    _flat(public)
    flat_locs = re.findall(r"<loc>([^<]+)</loc>", si.urlset_text(public))
    si.write_sitemap_index(public, CODES)
    split_locs = re.findall(r"<loc>([^<]+)</loc>", si.urlset_text(public))
    assert sorted(split_locs) == sorted(flat_locs)
    assert len(flat_locs) == len(BLOCKS)
    assert si.urlset_text(tmp_path / "missing") == ""


def test_refresh_lastmod_rewrites_the_children(tmp_path: Path) -> None:
    public = tmp_path / "public"
    _flat(public, [_block("/2026-01-02-a/", "2026-05-11"), _block("/fr/2026-01-02-a/", "x")])
    si.write_sitemap_index(public, CODES)
    assert sl.refresh_lastmod(public, {"2026-01-02-a": "2026-02-01"}) == (2, 0)
    for child in ("en-articles", "fr-articles"):
        text = (public / "sitemaps" / f"{child}.xml").read_text(encoding="utf-8")
        assert "<lastmod>2026-02-01</lastmod>" in text
    assert "<sitemapindex" in (public / "sitemap.xml").read_text(encoding="utf-8")


def test_prune_sitemaps_reaches_the_children(tmp_path: Path) -> None:
    public = tmp_path / "public"
    _flat(public, [_block("/"), _block("/gone/")])
    (public / "index.html").write_text("<html><head></head></html>", encoding="utf-8")
    si.write_sitemap_index(public, CODES)
    assert ix.prune_sitemaps(public) == 1
    assert "/gone/" not in si.urlset_text(public)
    assert f"<loc>{SITE}/</loc>" in si.urlset_text(public)


def test_redirect_purge_reaches_the_children(tmp_path: Path) -> None:
    public = tmp_path / "public"
    _flat(public, [_block("/papers/"), _block("/research/")])
    si.write_sitemap_index(public, CODES)
    assert rd._purge_from_sitemaps(public, {f"{SITE}/papers/"}) == 1
    assert "/papers/" not in si.urlset_text(public)
    assert "/research/" in si.urlset_text(public)
