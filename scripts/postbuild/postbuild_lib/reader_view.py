# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Reader View DOM hygiene for ``<article class="report-article">``.

Safari Reader and Firefox Readability extract elements strictly in source-code
order and score blocks by text-to-link density. Promotional banners
(``.article-cta``), related-reading card grids (``.related-posts``, which
themselves contain nested ``<article class="related-card">`` elements), dense
topic-cluster link lists (``.cluster-links``), newsletter signup forms
(``.ap-newsletter``), and top-of-article inline link clusters
(``.post-lead-related``) interrupt linear reading or trigger parser pruning
when left inside ``<article class="report-article">``.

This pass runs late in ``postbuild.py`` after internal-link and furniture
injectors have completed:
1. Marks ``<article class="report-article">`` with ``itemprop="articleBody"``.
2. Strips ``<p class="post-lead-related">...</p>`` from the top summary box.
3. Hoists ``.article-cta``, ``.related-posts``, ``.cluster-links``, and any
   intra-article ``.ap-newsletter`` immediately after the matching outer
   ``</article>``.
4. Promotes narrative ``<aside class="post-lead">`` and
   ``<aside class="author-card">`` blocks inside ``<article class="report-article">``
   to ``<section>`` elements (preserving or defaulting ``aria-label``) so Mozilla
   Readability (Firefox Reader View, which strips every ``<aside>``) retains the
   TL;DR, Key takeaways, and author bio while keeping the Markdown source
   ``<aside class="post-lead"`` marker intact (#618).
"""

from __future__ import annotations

import re

_REPORT_OPEN_RE = re.compile(
    r'(<article\b)([^>]*\bclass="[^"]*\breport-article\b[^"]*"[^>]*)(>)',
    re.IGNORECASE,
)
_ARTICLE_TAG_RE = re.compile(r"<(/?)article\b[^>]*>", re.IGNORECASE)
_POST_LEAD_RELATED_RE = re.compile(
    r'\s*<p\b[^>]*\bclass="[^"]*\bpost-lead-related\b[^"]*"[^>]*>[\s\S]*?</p>',
    re.IGNORECASE,
)
_INTERRUPTIONS_RE = re.compile(
    r"\s*(?:"
    r'<aside\b[^>]*\bclass="[^"]*\b(?:article-cta|related-posts)\b[^"]*"[^>]*>[\s\S]*?</aside>'
    r'|<nav\b[^>]*\bclass="[^"]*\bcluster-links\b[^"]*"[^>]*>[\s\S]*?</nav>'
    r'|<form\b[^>]*\bclass="[^"]*\bap-newsletter\b[^"]*"[^>]*>[\s\S]*?</form>'
    r")",
    re.IGNORECASE,
)
_NARRATIVE_ASIDE_RE = re.compile(
    r'<aside\b([^>]*\bclass="[^"]*\b(?P<kind>post-lead|author-card)\b[^"]*"[^>]*)>'
    r"([\s\S]*?)</aside>",
    re.IGNORECASE,
)
_DEFAULT_ARIA: dict[str, str] = {
    "post-lead": "Article summary",
    "author-card": "About the author",
}


def _promote_narrative_asides(body: str) -> str:
    """Convert ``.post-lead`` and ``.author-card`` from ``<aside>`` to ``<section>``."""

    def _replace(match: re.Match[str]) -> str:
        attrs, kind, inner = match.group(1), match.group("kind").lower(), match.group(3)
        if "aria-label=" not in attrs.lower() and "aria-labelledby=" not in attrs.lower():
            attrs = f'{attrs} aria-label="{_DEFAULT_ARIA[kind]}"'
        return f"<section{attrs}>{inner}</section>"

    return _NARRATIVE_ASIDE_RE.sub(_replace, body)


def find_report_article_span(html_text: str) -> tuple[re.Match[str], int, int] | None:
    """Locate ``<article class="report-article">`` and its balanced ``</article>``."""
    open_match = _REPORT_OPEN_RE.search(html_text)
    if open_match is None:
        return None
    depth = 1
    for tag in _ARTICLE_TAG_RE.finditer(html_text, open_match.end()):
        depth += -1 if tag.group(1) == "/" else 1
        if depth == 0:
            return open_match, tag.start(), tag.end()
    return None


def optimise_reader_view_dom(html_text: str) -> str:
    """Keep ``<article class="report-article">`` free of non-narrative blocks."""
    span = find_report_article_span(html_text)
    if span is None:
        return html_text

    open_match, close_start, close_end = span
    open_tag, attrs, close_angle = open_match.groups()
    if "itemprop=" not in attrs.lower():
        attrs = f'{attrs} itemprop="articleBody"'

    body = html_text[open_match.end() : close_start]
    close_tag = html_text[close_start:close_end]

    cleaned_body = _POST_LEAD_RELATED_RE.sub("", body)
    hoisted: list[str] = []

    def _collect(item: re.Match[str]) -> str:
        hoisted.append(item.group(0).strip())
        return ""

    cleaned_body = _INTERRUPTIONS_RE.sub(_collect, cleaned_body)
    cleaned_body = _promote_narrative_asides(cleaned_body)
    trailing = "".join(hoisted)
    replacement = f"{open_tag}{attrs}{close_angle}{cleaned_body}{close_tag}{trailing}"
    return html_text[: open_match.start()] + replacement + html_text[close_end:]
