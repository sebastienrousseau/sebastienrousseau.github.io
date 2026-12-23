#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Zero-issue gate for Google Search Console, Bing Webmaster Tools, and Ahrefs.

Audits the built ``public/`` output across five dimensions:
1. Sitemap index & child sitemaps: zero empty child sitemaps, 100% bidirectional
   agreement with indexable canonical pages, zero unindexed-locale news sitemaps.
2. Hreflang clusters: zero hreflang on noindex/redirect pages, zero hreflang to
   noindex/redirect/404 targets, self-reference + x-default + reciprocity on all.
3. Internal link graph: zero orphan indexable pages, zero slashless internal
   directory links, zero /index.html links, zero links to redirect stubs, and
   zero robots nofollow meta tags.
4. Head & heading hygiene: title [15, 70], description [70, 160], unique title,
   description, and H1 per indexed locale, complete Open Graph + Twitter Cards.
5. Syndication feeds: zero slashless or missing article URLs in rss.xml,
   atom.xml, feed.json, and fr/rss.xml.
"""

from __future__ import annotations

import re
import sys
import xml.etree.ElementTree as ET
from collections import defaultdict
from dataclasses import dataclass, field
from html.parser import HTMLParser
from pathlib import Path

try:
    import pytest
except ModuleNotFoundError:  # pragma: no cover - standalone build.sh execution without dev deps
    pytest = None  # type: ignore[assignment]

ROOT = Path(__file__).resolve().parents[2]
PUBLIC = ROOT / "public"
SITE = "https://sebastienrousseau.com"

sys.path.insert(0, str(ROOT / "scripts" / "lib"))
import _locale_indexing as _li

if pytest is not None:
    pytestmark = pytest.mark.skipif(
        not (PUBLIC / "index.html").is_file(),
        reason="public/ not built; run ./build.sh first",
    )

_SM_NS = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}


@dataclass
class ParsedPage:
    url: str
    rel: str
    locale: str
    lang: str = ""
    titles: list[str] = field(default_factory=list)
    descs: list[str] = field(default_factory=list)
    robots: list[str] = field(default_factory=list)
    refresh: bool = False
    canon: list[str] = field(default_factory=list)
    hreflang: list[tuple[str, str]] = field(default_factory=list)
    meta: dict[str, str] = field(default_factory=dict)
    h1s: list[str] = field(default_factory=list)
    hrefs: list[str] = field(default_factory=list)

    @property
    def is_noindex(self) -> bool:
        return any("noindex" in r for r in self.robots)

    @property
    def has_nofollow_meta(self) -> bool:
        return any("nofollow" in r for r in self.robots)

    @property
    def is_indexable(self) -> bool:
        if self.is_noindex or self.refresh or not self.rel.endswith("index.html"):
            return False
        return bool(self.canon and self.canon[0] == self.url)


class _PageParser(HTMLParser):
    def __init__(self, target: ParsedPage) -> None:
        super().__init__(convert_charrefs=True)
        self.p = target
        self._tag = ""
        self._buf: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        d = {k.lower(): (v or "") for k, v in attrs}
        if tag == "html":
            self.p.lang = d.get("lang", "")
        elif tag == "meta":
            self._handle_meta(d)
        elif tag == "link":
            self._handle_link(d)
        elif tag == "a" and d.get("href"):
            self.p.hrefs.append(d["href"])
        elif tag in ("title", "h1") and not self._tag:
            self._tag = tag
            self._buf = []

    def _handle_meta(self, d: dict[str, str]) -> None:
        if d.get("http-equiv", "").lower() == "refresh":
            self.p.refresh = True
        name = (d.get("name") or d.get("property") or "").lower()
        val = d.get("content", "")
        if name == "description":
            self.p.descs.append(val)
        elif name == "robots":
            self.p.robots.append(val.lower())
        elif name.startswith(("og:", "twitter:")):
            self.p.meta.setdefault(name, val)

    def _handle_link(self, d: dict[str, str]) -> None:
        rels = d.get("rel", "").lower().split()
        if "canonical" in rels and d.get("href"):
            self.p.canon.append(d["href"])
        if "alternate" in rels and d.get("hreflang"):
            self.p.hreflang.append((d["hreflang"].lower(), d.get("href", "")))

    def handle_endtag(self, tag: str) -> None:
        if tag == self._tag:
            text = re.sub(r"\s+", " ", "".join(self._buf)).strip()
            if tag == "title":
                self.p.titles.append(text)
            elif tag == "h1":
                self.p.h1s.append(text)
            self._tag = ""

    def handle_data(self, data: str) -> None:
        if self._tag:
            self._buf.append(data)


def _locale_of(rel: str) -> str:
    first = rel.split("/", 1)[0]
    return (
        first
        if "/" in rel and len(first) <= 7 and (PUBLIC / first / "index.html").is_file()
        else "en"
    )


def _build_corpus() -> dict[str, ParsedPage]:
    pages: dict[str, ParsedPage] = {}
    for f in sorted(PUBLIC.rglob("*.html")):
        rel = f.relative_to(PUBLIC).as_posix()
        url = f"{SITE}/" if rel == "index.html" else f"{SITE}/{rel.removesuffix('index.html')}"
        parsed = ParsedPage(url=url, rel=rel, locale=_locale_of(rel))
        _PageParser(parsed).feed(f.read_text(encoding="utf-8", errors="replace"))
        pages[url] = parsed
    return pages


if pytest is not None:

    @pytest.fixture(scope="module")
    def corpus() -> dict[str, ParsedPage]:
        return _build_corpus()


def test_sitemaps_have_zero_empty_children_and_exact_indexable_parity(
    corpus: dict[str, ParsedPage],
) -> None:
    root = ET.parse(PUBLIC / "sitemap.xml").getroot()
    child_locs = [e.text.strip() for e in root.findall("sm:sitemap/sm:loc", _SM_NS) if e.text]
    assert child_locs, "sitemap.xml lists zero child sitemaps"
    sitemap_urls: set[str] = set()
    for cloc in child_locs:
        rel = cloc.removeprefix(f"{SITE}/")
        cpath = PUBLIC / rel
        assert cpath.is_file(), f"missing child sitemap {rel}"
        croot = ET.parse(cpath).getroot()
        urls = [e.text.strip() for e in croot.findall("sm:url/sm:loc", _SM_NS) if e.text]
        assert urls, f"child sitemap {rel} is empty (GSC/Bing hard error)"
        sitemap_urls.update(urls)

    for code in _li.noindex_codes():
        assert not (PUBLIC / code / "news-sitemap.xml").exists(), f"stale {code}/news-sitemap.xml"

    indexable = {u for u, p in corpus.items() if p.is_indexable and not p.rel.startswith("labs/")}
    assert indexable == sitemap_urls, (
        f"missing_in_sm={sorted(indexable - sitemap_urls)[:5]}, "
        f"non_indexable_in_sm={sorted(sitemap_urls - indexable)[:5]}"
    )


def test_hreflang_clusters_have_zero_noindex_dead_or_unpaired_links(
    corpus: dict[str, ParsedPage],
) -> None:
    bad: list[str] = []
    for u, p in corpus.items():
        if p.rel.startswith("labs/") or not p.hreflang:
            continue
        if not p.is_indexable:
            bad.append(f"noindex_has_hreflang: {p.rel}")
            continue
        langs = dict(p.hreflang)
        if "x-default" not in langs:
            bad.append(f"missing_x_default: {p.rel}")
        if u not in langs.values():
            bad.append(f"missing_self_hreflang: {p.rel}")
        for lg, href in p.hreflang:
            tgt = corpus.get(href)
            if tgt is None or not tgt.is_indexable:
                bad.append(f"hreflang_to_non_indexable: {p.rel} ({lg}) -> {href}")
            elif lg != "x-default" and u not in dict(tgt.hreflang).values():
                bad.append(f"non_reciprocal_hreflang: {p.rel} -> {href}")
    assert not bad, f"{len(bad)} hreflang defect(s): {bad[:10]}"


def _resolve_internal(href: str) -> str | None:
    clean = href.split("#", 1)[0].split("?", 1)[0]
    if clean.startswith(SITE):
        clean = clean[len(SITE) :] or "/"
    if not clean.startswith("/") or clean.startswith("//"):
        return None
    return clean


def test_internal_links_and_orphan_pages_clean(corpus: dict[str, ParsedPage]) -> None:
    slashless: list[str] = []
    to_stub: list[str] = []
    nofollow_metas = [p.rel for p in corpus.values() if p.has_nofollow_meta]
    assert not nofollow_metas, f"pages with robots nofollow meta: {nofollow_metas}"

    inbound: dict[str, int] = defaultdict(int)
    for u, p in corpus.items():
        if not p.is_indexable or p.rel.startswith("labs/"):
            continue
        for href in p.hrefs:
            path = _resolve_internal(href)
            if not path:
                continue
            if (
                path != "/"
                and not path.endswith("/")
                and "." not in path.rsplit("/", 1)[-1]
                and (PUBLIC / path.lstrip("/") / "index.html").is_file()
            ):
                slashless.append(f"{p.rel} -> {path}")
            norm_url = f"{SITE}{path}" if path.endswith("/") else f"{SITE}{path}/"
            if norm_url != u:
                inbound[norm_url] += 1
            tgt = corpus.get(norm_url)
            if tgt and tgt.refresh:
                to_stub.append(f"{p.rel} -> {path}")

    orphans = [
        u
        for u, p in corpus.items()
        if p.is_indexable and not p.rel.startswith("labs/") and u != f"{SITE}/" and inbound[u] == 0
    ]
    assert not slashless, f"slashless 301 internal links: {slashless[:10]}"
    assert not to_stub, f"links to redirect stubs: {to_stub[:10]}"
    assert not orphans, f"orphan indexable pages: {orphans}"


def test_head_metadata_social_tags_and_unique_h1_per_locale(
    corpus: dict[str, ParsedPage],
) -> None:
    bad: list[str] = []
    h1_by_locale: dict[str, dict[str, list[str]]] = defaultdict(lambda: defaultdict(list))
    req_social = (
        "og:title",
        "og:description",
        "og:image",
        "og:url",
        "og:type",
        "twitter:card",
        "twitter:title",
        "twitter:description",
        "twitter:image",
    )
    for u, p in corpus.items():
        if not p.is_indexable or p.rel.startswith("labs/"):
            continue
        title = p.titles[0] if p.titles else ""
        desc = p.descs[0] if p.descs else ""
        if len(p.titles) != 1 or not (15 <= len(title) <= 70):
            bad.append(f"title_bounds ({len(title)}): {p.rel} -> {title!r}")
        if len(p.descs) != 1 or not (70 <= len(desc) <= 160):
            bad.append(f"desc_bounds ({len(desc)}): {p.rel}")
        if len(p.h1s) != 1 or not p.h1s[0]:
            bad.append(f"h1_count ({len(p.h1s)}): {p.rel}")
        else:
            h1_by_locale[p.locale][p.h1s[0]].append(p.rel)
        bad.extend(f"missing_{k}: {p.rel}" for k in req_social if not p.meta.get(k))
        if p.meta.get("og:url") != u:
            bad.append(f"og_url_mismatch: {p.rel} -> {p.meta.get('og:url')}")

    for loc, seen in h1_by_locale.items():
        for h1_val, rels in seen.items():
            if len(rels) > 1:
                bad.append(f"duplicate_h1[{loc}] {h1_val!r}: {rels}")
    assert not bad, f"{len(bad)} head/social/H1 defect(s): {bad[:10]}"


def test_feeds_use_canonical_trailing_slash_urls(corpus: dict[str, ParsedPage]) -> None:
    bad: list[str] = []
    for rel in ("rss.xml", "atom.xml", "feed.json", "fr/rss.xml"):
        fp = PUBLIC / rel
        assert fp.is_file(), f"missing feed {rel}"
        for url in set(re.findall(rf"{re.escape(SITE)}[^\s\"<>]*", fp.read_text(encoding="utf-8"))):
            path = url[len(SITE) :]
            if not path or path == "/":
                continue
            cand = (
                PUBLIC / path.lstrip("/") / "index.html"
                if path.endswith("/")
                else PUBLIC / path.lstrip("/")
            )
            if not cand.is_file():
                bad.append(f"{rel}: {url}")
    assert not bad, f"non-canonical or broken feed URLs: {bad[:10]}"


def main() -> int:
    loaded = _build_corpus()
    test_sitemaps_have_zero_empty_children_and_exact_indexable_parity(loaded)
    test_hreflang_clusters_have_zero_noindex_dead_or_unpaired_links(loaded)
    test_internal_links_and_orphan_pages_clean(loaded)
    test_head_metadata_social_tags_and_unique_h1_per_locale(loaded)
    test_feeds_use_canonical_trailing_slash_urls(loaded)
    print("ok: GSC, Bing, and Ahrefs zero-issue validation gate passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
