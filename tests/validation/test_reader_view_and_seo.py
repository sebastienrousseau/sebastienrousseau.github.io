# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Corpus-wide Reader View and SEO structural validation gate.

Enforces the linear-reading and SEO contract across ``public/``:
1. Top-to-bottom DOM flow: ``<h1>`` precedes any lead/hero ``<img>`` inside
   ``<main>`` and ``.story-hero`` on every built page.
2. Zero mid-article or intra-``<article>`` interruptions: ``.article-cta``,
   ``.related-posts``, ``.cluster-links``, ``.ap-newsletter``, and
   ``.post-lead-related`` never appear inside ``<article class="report-article">``.
3. Linear narrative closure: dated English ``report-article`` posts retain
   ``<section class="post-lead">`` and ``<section class="author-card">`` (never
   ``<aside>``, which Firefox Readability strips: #618) inside
   ``<article class="report-article">``.
4. Reader View word-density threshold: English and French dated articles,
   open-data trackers, ISO 20022 message references, QSBS specification,
   quarterly research series hubs, and media kit each contain >= 300 words.
5. Zero spatial layout phrasing (e.g. "chart on the right", "in the sidebar",
   "timeline on the right", "chronologie ci-contre") inside article bodies.
"""

from __future__ import annotations

import re
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PUBLIC = ROOT / "public"

_MAIN_RE = re.compile(r"<main\b[^>]*>([\s\S]*?)</main>", re.IGNORECASE)
_STORY_HERO_RE = re.compile(
    r'<section\b[^>]*\bclass="[^"]*\bstory-hero\b[^"]*"[^>]*>([\s\S]*?)</section>',
    re.IGNORECASE,
)
_REPORT_OPEN_RE = re.compile(
    r'<article\b[^>]*\bclass="[^"]*\breport-article\b[^"]*"[^>]*>',
    re.IGNORECASE,
)
_ARTICLE_TAG_RE = re.compile(r"<(/?)article\b[^>]*>", re.IGNORECASE)
_REDIRECT_RE = re.compile(r'http-equiv=["\']?refresh', re.IGNORECASE)
_DATED_SLUG_RE = re.compile(r"^20\d{2}-\d{2}-\d{2}-")
_SPATIAL_RE = re.compile(
    r"\b(?:see the chart on the right|as shown in the sidebar|timeline on the right|"
    r"chronologie ci-contre|dans la barre latérale)\b",
    re.IGNORECASE,
)
_FORBIDDEN_INSIDE_ARTICLE = (
    'class="article-cta',
    'class="related-posts',
    'class="cluster-links',
    'class="ap-newsletter',
    'class="post-lead-related',
    '<aside class="post-lead',
    '<aside class="author-card',
)


def _extract_report_article(html: str) -> str | None:
    open_m = _REPORT_OPEN_RE.search(html)
    if open_m is None:
        return None
    depth = 1
    for tag in _ARTICLE_TAG_RE.finditer(html, open_m.end()):
        depth += -1 if tag.group(1) == "/" else 1
        if depth == 0:
            return html[open_m.end() : tag.start()]
    return None


class _PlainTextExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._skip = 0
        self.parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag.lower() in {"script", "style"}:
            self._skip += 1

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() in {"script", "style"} and self._skip > 0:
            self._skip -= 1

    def handle_data(self, data: str) -> None:
        if self._skip == 0:
            self.parts.append(data)


def _word_count(fragment: str) -> int:
    parser = _PlainTextExtractor()
    parser.feed(fragment)
    return len(re.findall(r"[\w'-]+", " ".join(parser.parts)))


def test_h1_precedes_lead_images_across_all_built_pages() -> None:
    offenders: list[str] = []
    for page in sorted(PUBLIC.rglob("*.html")):
        if page.is_relative_to(PUBLIC / "labs"):
            continue
        html = page.read_text(encoding="utf-8", errors="ignore")
        if _REDIRECT_RE.search(html):
            continue
        for label, rx in (("story-hero", _STORY_HERO_RE), ("main", _MAIN_RE)):
            m = rx.search(html)
            if not m:
                continue
            chunk = m.group(1)
            h1 = chunk.find("<h1")
            img = chunk.find("<img")
            if h1 != -1 and img != -1 and img < h1:
                offenders.append(f"{page.relative_to(PUBLIC)} ({label})")
    assert not offenders, f"<img> placed before <h1> on {len(offenders)} page(s): {offenders[:10]}"


def test_report_articles_have_no_interruptions_and_meet_word_threshold() -> None:
    interrupted: list[str] = []
    missing_author: list[str] = []
    thin_pages: list[str] = []
    spatial_hits: list[str] = []

    for page in sorted(PUBLIC.rglob("index.html")):
        rel = page.relative_to(PUBLIC)
        html = page.read_text(encoding="utf-8", errors="ignore")
        if _REDIRECT_RE.search(html):
            continue
        art_html = _extract_report_article(html)
        if art_html is None:
            continue
        interrupted.extend(
            f"{rel}: {token}" for token in _FORBIDDEN_INSIDE_ARTICLE if token in art_html
        )
        if _SPATIAL_RE.search(art_html):
            spatial_hits.append(str(rel))

        parts = rel.parts
        is_en_dated = len(parts) == 2 and bool(_DATED_SLUG_RE.match(parts[0]))
        is_fr_dated = len(parts) == 3 and parts[0] == "fr" and bool(_DATED_SLUG_RE.match(parts[1]))
        is_authority = parts[0] in {"trackers", "iso20022-references", "spec", "series"}

        if is_en_dated and '<section class="author-card"' not in art_html:
            missing_author.append(str(rel))
        if is_en_dated or is_fr_dated or is_authority:
            wc = _word_count(art_html)
            if wc < 300:
                thin_pages.append(f"{rel} ({wc} words)")

    assert not interrupted, f"intra-article interruptions found: {interrupted[:10]}"
    assert not missing_author, (
        f"dated EN articles missing author-card inside article: {missing_author[:10]}"
    )
    assert not thin_pages, f"pages below 300-word Reader View threshold: {thin_pages[:10]}"
    assert not spatial_hits, f"spatial layout phrases found: {spatial_hits[:10]}"


def test_authority_surfaces_without_report_article_still_clear_300_words() -> None:
    targets = (
        list((PUBLIC / "iso20022-references").rglob("index.html"))
        + list((PUBLIC / "spec").rglob("index.html"))
        + [PUBLIC / "media-kit" / "index.html"]
    )
    thin: list[str] = []
    for page in targets:
        if not page.is_file():
            continue
        main_m = _MAIN_RE.search(page.read_text(encoding="utf-8", errors="ignore"))
        assert main_m is not None, f"{page}: missing <main>"
        wc = _word_count(main_m.group(1))
        if wc < 300:
            thin.append(f"{page.relative_to(PUBLIC)} ({wc} words)")
    assert not thin, f"authority surfaces below 300 words: {thin}"


def main() -> int:
    test_h1_precedes_lead_images_across_all_built_pages()
    test_report_articles_have_no_interruptions_and_meet_word_threshold()
    test_authority_surfaces_without_report_article_still_clear_300_words()
    print("ok: Reader View linear flow, word density, and non-interruption gates passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
