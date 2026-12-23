# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Hreflang cluster hygiene across built HTML pages.

Google Search Console, Bing Webmaster Tools, and Ahrefs enforce four
invariants on ``<link rel="alternate" hreflang="...">`` tags:

1. A ``noindex`` or ``meta-refresh`` redirect page must never emit
   ``hreflang`` tags (Ahrefs: ``Noindex page has hreflang``).
2. Every ``hreflang`` ``href`` must resolve to an indexable canonical
   URL (Ahrefs/GSC: ``Hreflang to noindex`` / ``Hreflang to redirect`` /
   ``Hreflang to broken page``).
3. Every ``hreflang`` cluster must include a self-referential tag for
   the page's own canonical URL and an ``x-default`` tag.
4. A monolingual page with no indexed translation peer must emit zero
   ``hreflang`` tags rather than a lone ``hreflang="en"`` without
   ``x-default`` or a stale forked shell alternate.
"""

from __future__ import annotations

import re
from pathlib import Path

from postbuild_lib.indexability import is_indexable

SITE = "https://sebastienrousseau.com"

_HREFLANG_TAG_RE = re.compile(
    r"[ \t]*<link\b(?=[^>]*\brel=[\"']?alternate[\"']?[\s/>])"
    r"(?=[^>]*\bhreflang=[\"']?([^\"'\s/>]+))"
    r"(?=[^>]*\bhref=[\"']?([^\"'\s>]+))[^>]*>\n?",
    re.IGNORECASE,
)


def _canonical_url_for_rel(rel: str) -> str:
    if rel == "index.html":
        return f"{SITE}/"
    if rel.endswith("/index.html"):
        return f"{SITE}/{rel[: -len('index.html')]}"
    return f"{SITE}/{rel}"


def _normalise_href(href: str) -> str:
    h = href.strip()
    if h == SITE:
        return f"{SITE}/"
    if h.startswith(f"{SITE}/") and not h.endswith("/"):
        tail = h.rsplit("/", 1)[-1]
        if "." not in tail:
            return f"{h}/"
    return h


def _rewrite_href(tag: str, new_href: str) -> str:
    def _repl(m: re.Match[str]) -> str:
        open_q = m.group(1) if m.group(1) != "href=" else 'href="'
        close_q = m.group(3) or '"'
        return f"{open_q}{new_href}{close_q}"

    return re.sub(
        r'(\bhref=["\']?)([^"\'\s>]+)(["\']?)',
        _repl,
        tag,
        count=1,
        flags=re.IGNORECASE,
    )


def _filter_indexable_page(html: str, indexable_urls: set[str]) -> tuple[str, int]:
    matches = list(_HREFLANG_TAG_RE.finditer(html))
    if not matches:
        return html, 0
    kept_langs: set[str] = set()
    valid_targets: dict[int, str] = {}
    for idx, m in enumerate(matches):
        lang = m.group(1).strip().lower()
        norm_href = _normalise_href(m.group(2))
        if norm_href in indexable_urls:
            valid_targets[idx] = norm_href
            if lang != "x-default":
                kept_langs.add(lang)
    drop_all = len(kept_langs) < 2
    removed = 0
    out_parts: list[str] = []
    cursor = 0
    for idx, m in enumerate(matches):
        out_parts.append(html[cursor : m.start()])
        if drop_all or idx not in valid_targets:
            removed += 1
        else:
            out_parts.append(_rewrite_href(m.group(0), valid_targets[idx]))
        cursor = m.end()
    out_parts.append(html[cursor:])
    return "".join(out_parts), removed


def clean_hreflang(public: Path) -> int:
    """Enforce hreflang cluster hygiene across ``public/``. Returns tags removed."""
    pages = sorted(public.rglob("*.html"))
    indexable_urls: set[str] = set()
    page_entries: list[tuple[Path, bool]] = []
    for page in pages:
        rel = page.relative_to(public).as_posix()
        if rel.startswith("labs/"):
            continue
        own_url = _canonical_url_for_rel(rel)
        ok = is_indexable(own_url, public)
        page_entries.append((page, ok))
        if ok:
            indexable_urls.add(own_url)

    removed_total = 0
    for page, ok in page_entries:
        html = page.read_text(encoding="utf-8")
        if not ok:
            new_html, n = _HREFLANG_TAG_RE.subn("", html)
        else:
            new_html, n = _filter_indexable_page(html, indexable_urls)
        if new_html != html:
            page.write_text(new_html, encoding="utf-8")
        removed_total += n
    return removed_total
