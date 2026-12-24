# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Per-page navigation furniture: anchor links + table of contents,
breadcrumbs, active-nav marking, and prev/next pagination (with the
post-nav index it walks).

Split from article_furniture (Phase 4.1). Imports shared constants + slugify
from article_furniture, _DATED_SLUG_RE from _core, and _labels from _i18n
(one-directional: article_furniture does not import this module).
"""

from __future__ import annotations

import json as _json
import re
import sys
from html import escape as _esc
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "lib"))
from _core import DATED_SLUG_RE as _DATED_SLUG_RE
from postbuild_lib import sections as _sections
from postbuild_lib._i18n import _all_active_non_en_langs, _labels, _slug_maps
from postbuild_lib.article_furniture import (
    BASE_URL,
    H1_RE,
    HEADING_RE,
    LDJSON_BLOCK_RE,
    MAIN_RE,
    slugify,
)


def _relativize(url: str) -> str:
    if url.startswith(BASE_URL):
        return url[len(BASE_URL) :] or "/"
    return url


# 38 older posts set ``url: .../index.html``, so their BreadcrumbList item
# was a second URL for the page, filed by Search Console under "Alternate
# page with proper canonical tag" (F52). Internal items take the pretty form.
_INDEX_ITEM_RE = re.compile(
    r'("item"\s*:\s*"https://sebastienrousseau\.com/(?:[^"]*/)?)index\.html"'
)


def _trail_from_node(node: object) -> list[tuple[str, str]]:
    """Extract a ``(name, root-relative href)`` trail of three or more
    levels from one JSON-LD node; empty list when the node isn't a
    well-formed ``BreadcrumbList`` that deep. A two-level trail (Home >
    a section hub) shows nothing: the menu already says where you are."""
    if not isinstance(node, dict) or node.get("@type") != "BreadcrumbList":
        return []
    raw = node.get("itemListElement")
    if not isinstance(raw, list) or len(raw) < 3:
        return []
    items: list[tuple[str, str]] = []
    for entry in raw:
        if not isinstance(entry, dict):
            return []
        name, url = entry.get("name"), entry.get("item")
        if not (isinstance(name, str) and isinstance(url, str)):
            return []
        items.append((name, _relativize(url)))
    return items


def _breadcrumb_items(html: str) -> list[tuple[str, str]]:
    """Return the page's ``BreadcrumbList`` as ``[(name, href), …]``
    with hrefs made root-relative. Empty list when no trail of three or
    more levels is found or the JSON-LD is malformed."""
    for m in LDJSON_BLOCK_RE.finditer(html):
        if '"BreadcrumbList"' not in m.group(1):
            continue
        try:
            data = _json.loads(m.group(1))
        except ValueError:
            continue
        nodes = data.get("@graph", [data]) if isinstance(data, dict) else []
        for node in nodes:
            items = _trail_from_node(node)
            if items:
                return items
    return []


_OWN_TRAILS = ('class="crumbs"', "topic-breadcrumb", "cs-breadcrumb")
_MAIN_OPEN_RE = re.compile(r"<main\b")


def inject_breadcrumbs(html: str) -> str:
    """Render a visible breadcrumb trail mirroring the page's
    ``BreadcrumbList`` JSON-LD (Home > Insights > Articles > Title, as
    ``sections.sectionise_breadcrumbs`` wrote it), inserted directly above
    the H1 hero, or above ``<main>`` on a page without one. Names and URLs
    come from the JSON-LD, already localised, so the visible UI can never
    drift from the structured-data markup. Pages that draw their own trail
    (the topic pages and case studies) are left alone.
    Every page's BreadcrumbList items take their pretty URL first
    (the 404 page named ``/404/index.html``)."""
    html = _INDEX_ITEM_RE.sub(r'\1"', html)
    if any(mark in html for mark in _OWN_TRAILS):
        return html
    items = _breadcrumb_items(html)
    if not items:
        return html
    aria = _esc(_labels(html).get("Breadcrumb", "Breadcrumb"), quote=True)
    parts = []
    for i, (name, url) in enumerate(items):
        current = ' aria-current="page"' if i == len(items) - 1 else ""
        parts.append(f'<li><a href="{_esc(url, quote=True)}"{current}>{_esc(name)}</a></li>')
    nav = f'<nav class="crumbs" aria-label="{aria}"><ol>{"".join(parts)}</ol></nav>'
    if '<section class="ap-hero">' in html:
        return html.replace('<section class="ap-hero">', f'{nav}<section class="ap-hero">', 1)
    return _MAIN_OPEN_RE.sub(lambda m: nav + m.group(0), html, count=1)


_HEADING_ANCHOR_RE = re.compile(
    r'\s*<a\s+class="heading-anchor"[\s\S]*?</a>',
    re.IGNORECASE,
)


def inject_anchor_links_and_toc(html: str) -> str:
    """Add id="…" + a click-to-copy anchor link icon to every H2/H3 inside
    <main>. If the post has ≥5 H2 headings, build a table-of-contents card
    and insert it at the top of <main>.

    Idempotent: if a previous run already injected a ``.article-toc`` or
    any ``.heading-anchor`` link inside <main>, the function no-ops.
    Without this guard, re-running the pass (e.g. when a stale ``public/``
    tree carries last build's HTML) compounds anchors on each H2 and
    stacks N copies of the TOC, and because each rerun strips tags
    rather than the prior anchor's "#" text content, the TOC labels
    accumulate trailing " # # # #" tokens that contaminate every entry.
    """
    if '"@type":"BlogPosting"' not in html:
        return html
    m = MAIN_RE.search(html)
    if not m:
        return html
    pre, body, post = m.group(1), m.group(2), m.group(3)
    # Idempotency guard: either marker means a previous run already
    # owned this <main>. Skipping returns the HTML untouched.
    if 'class="article-toc"' in body or 'class="heading-anchor"' in body:
        return html
    h2_titles: list[tuple[str, str]] = []
    labels = _labels(html)
    # Track slugs already emitted on this page; append -2, -3… on
    # collision. Non-ASCII scripts (Arabic, Cyrillic, CJK) often
    # slugify to the same Latin fragment (e.g. "FHE", "2026") for
    # multiple headings, without dedup, pa11y fails on duplicate ids.
    # Every emitted id is recorded, suffixed ones included, so a suffix
    # never repeats a slug another heading produced on its own (a
    # Korean title slugifying to "ai-3" next to a third "ai").
    seen: dict[str, int] = {}

    def _unique(slug: str, idx: int) -> str:
        if not slug:
            slug = f"section-{idx}"
        n = seen.get(slug, 0) + 1
        candidate = slug if n == 1 else f"{slug}-{n}"
        while candidate in seen:
            n += 1
            candidate = f"{slug}-{n}"
        seen[slug] = n
        seen.setdefault(candidate, 1)
        return candidate

    heading_idx = 0

    def patch_heading(hm: re.Match[str]) -> str:
        nonlocal heading_idx
        heading_idx += 1
        level = hm.group(1).lower()
        inner = hm.group(2)
        # Drop any prior anchor-link markup from the inner content
        # before computing the heading text. The top-level idempotency
        # guard makes this defensive rather than hot-path: kept so
        # narrow regression cases (e.g. tests that hand-craft a partial
        # state) still degrade safely.
        clean_inner = _HEADING_ANCHOR_RE.sub("", inner)
        text = re.sub(r"<[^>]+>", "", clean_inner).strip()
        if not text:
            return hm.group(0)
        slug = _unique(slugify(text), heading_idx)
        if level == "h2":
            h2_titles.append((slug, text))
        return (
            f'<{level} id="{slug}">{clean_inner} '
            f'<a class="heading-anchor" href="#{slug}" aria-label="{labels["Link to"]} {text}">#</a>'
            f"</{level}>"
        )

    new_body = HEADING_RE.sub(patch_heading, body)
    toc_html = ""
    if len(h2_titles) >= 5:
        items = "".join(f'<li><a href="#{slug}">{text}</a></li>' for slug, text in h2_titles)
        toc_html = (
            f'<aside class="article-toc" aria-label="{labels["Table of contents"]}">'
            f"<h2>{labels['Contents']}</h2>"
            f"<ol>{items}</ol></aside>"
        )
    return html[: m.start()] + pre + toc_html + new_body + post + html[m.end() :]


def build_post_nav_index(
    pages: list[Path],
) -> dict[str, tuple[tuple[str, str] | None, tuple[str, str] | None]]:
    """Build a slug -> (prev, next) lookup over every dated post in pages.

    A dated post is one whose parent directory name matches ``YYYY-MM-DD-…``.
    Order is chronological (oldest first); 'prev' is older, 'next' is newer.
    Each entry is (slug, title) so the renderer can localize labels per
    target page.
    """
    dated: list[tuple[str, str, str]] = []
    for p in pages:
        slug = p.parent.name
        if not _DATED_SLUG_RE.match(slug):
            continue
        # Skip non-EN translations: they share the (EN-)slug with the English
        # original at the data level, but live under /<lang>/<lang-slug>/.
        # Including them would double-count and yield wrong nav.
        if p.parent.parent.name in _all_active_non_en_langs():
            continue
        html = p.read_text(encoding="utf-8", errors="ignore")
        if '"@type":"BlogPosting"' not in html:
            continue
        m = H1_RE.search(html)
        title = m.group(1).strip() if m else slug
        dated.append((slug[:10], slug, title))
    dated.sort(key=lambda t: (t[0], t[1]))
    out: dict[str, tuple[tuple[str, str] | None, tuple[str, str] | None]] = {}
    for i, entry in enumerate(dated):
        prev_e = (dated[i - 1][1], dated[i - 1][2]) if i > 0 else None
        next_e = (dated[i + 1][1], dated[i + 1][2]) if i < len(dated) - 1 else None
        out[entry[1]] = (prev_e, next_e)
    return out


_HEADER_RE = re.compile(r"<header\b[^>]*>([\s\S]*?)</header>", re.IGNORECASE)
_ANCHOR_RE = re.compile(r"<a\b[^>]*>", re.IGNORECASE)
_HREF_RE = re.compile(r"""\bhref=["']?([^"'\s>]+)""", re.IGNORECASE)
_CLASS_RE = re.compile(r"""\sclass=(["']?)([^"'>]*)\1""", re.IGNORECASE)


def _clear_marks(tag: str) -> str:
    tag = re.sub(r"""\s+aria-current=["']?[^"'\s>]+["']?""", "", tag)
    m = _CLASS_RE.search(tag)
    if not m:
        return tag
    rest = " ".join(c for c in m.group(2).split() if c != "active")
    return tag.replace(m.group(0), f' class="{rest}"' if rest else "", 1)


def _mark(tag: str, current: str) -> str:
    m = _CLASS_RE.search(tag)
    if m:
        tag = tag.replace(m.group(0), f' class="{m.group(2)} active"', 1)
    else:
        tag = tag[:-1] + ' class="active">'
    return tag[:-1] + f' aria-current="{current}">'


def _pretty_href(href: str) -> str:
    return href.split("#", 1)[0].removesuffix("index.html")


def inject_nav_active(html: str, page: Path) -> str:
    """Mark where the page sits in the header menu: its own link gets
    ``aria-current="page"``, and the menu entries above it (the section,
    and the Articles link for a dated article) get ``aria-current="true"``;
    both get ``class="active"``. The first link to each target is marked,
    so the top-level link wins over a dropdown item with the same href.
    Positions come from ``sections.active_links``, the same lookup the
    breadcrumbs use. Idempotent: earlier markers in the header are
    cleared first."""
    targets = _sections.active_links(page)
    header_m = _HEADER_RE.search(html)
    if not targets or not header_m:
        return html
    own, above = targets
    pending = {own: "page", **{path: "true" for path in above if path != own}}

    def repl(m: re.Match[str]) -> str:
        tag = _clear_marks(m.group(0))
        href = _HREF_RE.search(tag)
        state = pending.pop(_pretty_href(href.group(1)), None) if href else None
        return _mark(tag, state) if state else tag

    body = _ANCHOR_RE.sub(repl, header_m.group(1))
    start, end = header_m.span(1)
    return html[:start] + body + html[end:]


def inject_prev_next_nav(
    html: str,
    slug: str,
    nav_index: dict[str, tuple[tuple[str, str] | None, tuple[str, str] | None]],
    is_fr: bool = False,
    fr_titles: dict[str, str] | None = None,
    *,
    page_lang: str = "en",
) -> str:
    """Inject a ``<nav class="post-pagination">`` with prev/next links
    just before the closing ``</div></main>`` of any dated BlogPosting
    page. Localised via ``_labels(html)``; non-EN pages get translated
    labels and links pointing to the matching translation under
    ``/<lang>/<lang-slug>/``.
    """
    if '"@type":"BlogPosting"' not in html:
        return html
    # Resolve the EN slug regardless of which lang we're patching.
    if page_lang != "en":
        maps = _slug_maps(page_lang)
        lookup_slug = maps["articles_lang_to_en"].get(slug, slug)
    else:
        lookup_slug = slug
    if 'class="post-pagination"' in html:
        return html
    labels = _labels(html)
    # Pages that ship BlogPosting JSON-LD but aren't in the dated nav chain
    # (landing pages with frontmatter schema=Article, dateless reports) get
    # an empty stub block so validate_jsonld's furniture contract holds.
    if lookup_slug not in nav_index:
        stub = (
            f'<nav class="post-pagination" aria-label="{labels["Article pagination"]}">'
            f'<span class="post-pagination-stub" aria-hidden="true"></span>'
            f'<span class="post-pagination-stub" aria-hidden="true"></span>'
            f"</nav>"
        )
        return re.sub(
            r"(</div>)(\s*(?:<aside\b[^>]*>[\s\S]*?</aside>\s*)*</main>)",
            stub + r"\1\2",
            html,
            count=1,
        )
    prev_e, next_e = nav_index[lookup_slug]
    if not prev_e and not next_e:
        return html
    fr_titles = fr_titles or {}

    def render(entry: tuple[str, str] | None, direction: str, label: str) -> str:
        if not entry:
            return '<span class="post-pagination-stub" aria-hidden="true"></span>'
        s, t = entry
        title_attrs = ""
        if page_lang != "en":
            articles_map = _slug_maps(page_lang)["articles_en_to_lang"]
            if s in articles_map:
                href = f"/{page_lang}/{articles_map[s]}/"
                if page_lang == "fr":
                    t = fr_titles.get(s, t)
            else:
                href = f"/{s}/"
                title_attrs = ' lang="en" translate="no"'
        else:
            href = f"/{s}/"
        return (
            f'<a class="post-pagination-{direction}" href="{href}">'
            f'<span class="post-pagination-label">{label}</span>'
            f'<span class="post-pagination-title"{title_attrs}>{t}</span>'
            f"</a>"
        )

    inner = render(prev_e, "prev", labels["Previous"]) + render(next_e, "next", labels["Next"])
    nav = f'<nav class="post-pagination" aria-label="{labels["Article pagination"]}">{inner}</nav>'
    # The anchor used to be `</div>\s*</main>` (the wrap-div directly closing
    # the main element). But the sigstore-attestation pass runs earlier and
    # may have inserted `<aside class="article-sigstore">...</aside>` between
    # `</div>` and `</main>`. Allow an optional aside (or chain of asides) in
    # between, so pagination still anchors against the wrap-div even after
    # sigstore has run. Without this, translated pages with sigstore bundles
    # silently lost prev/next nav.
    patched = re.sub(
        r"(</div>)(\s*(?:<aside\b[^>]*>[\s\S]*?</aside>\s*)*</main>)",
        nav + r"\1\2",
        html,
        count=1,
    )
    return patched
