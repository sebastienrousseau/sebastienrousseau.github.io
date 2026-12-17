# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""The site's primary navigation, in one table.

Four menus: Topics, Insights, Open source, About. The same table drives
the header menu, the footer columns and the announcement bar
(``scripts/generators/sync_site_chrome.py`` writes them into the twelve
``_layouts``), the locale patches that translate their labels
(:func:`chrome_patches`, run by ``build_translations``), and the
breadcrumb trail and active-link marker (``postbuild_lib/sections.py``).
So the header, the footer, the crumbs and the active marker cannot
disagree about where a page sits.

Labels live in ``_data/i18n/<lang>/nav.json``; English is the reference
and a missing locale key falls back to it. Paths are the English ones;
:func:`localise_path` maps them into a locale through its slug map.
"""

from __future__ import annotations

import html
import json
import re
from dataclasses import dataclass
from functools import cache
from pathlib import Path

from _core import DATED_SLUG_RE

I18N_DIR = Path(__file__).resolve().parents[2] / "_data" / "i18n"

# Mirrors scripts/generators/build_tags.py PILLAR_ORDER (a test pins it).
PILLARS = ("ai", "payments", "infra", "policy", "open-source", "leadership", "culture")


@dataclass(frozen=True)
class Item:
    """One link: a label key in nav.json and an English path.

    ``parent`` names the item this one sits under in the breadcrumb (the
    ISO 20022 MCP docs sit under ISO 20022 MCP). ``divider`` draws a rule
    above the item in the dropdown.
    """

    key: str
    path: str
    parent: str = ""
    divider: bool = False


@dataclass(frozen=True)
class Section:
    """A top-level menu: its hub link, its items and an optional featured card."""

    key: str
    path: str
    items: tuple[Item, ...]
    featured: Item | None = None
    featured_links: tuple[Item, ...] = ()


SECTIONS: tuple[Section, ...] = (
    Section(
        "topics",
        "/topics/",
        (
            *(Item(f"pillar-{p}", f"/categories/{p}/") for p in PILLARS),
            Item("playlists", "/playlists/", divider=True),
            Item("all-topics", "/topics/"),
        ),
    ),
    Section(
        "insights",
        "/insights/",
        (
            Item("articles", "/articles/"),
            Item("research", "/research/"),
            Item("case-studies", "/case-studies/"),
            Item("talks", "/speaking/"),
            Item("checklists", "/insights/#checklists"),
            Item("newsletter", "/insights/#newsletter"),
        ),
    ),
    Section(
        "open-source",
        "/suite/",
        (
            Item("payments", "/projects-payments/"),
            Item("post-quantum", "/projects-post-quantum/"),
            Item("developer-platform", "/projects-developer-platform/"),
            Item("trust", "/trust/"),
            Item("all-projects", "/projects/"),
        ),
        featured=Item("iso20022-mcp", "/iso20022-mcp/"),
        featured_links=(
            Item("docs", "/iso20022-mcp-docs/", parent="iso20022-mcp"),
            Item("api", "/iso20022-mcp-reference/", parent="iso20022-mcp"),
        ),
    ),
    Section(
        "about",
        "/about/",
        (
            Item("biography", "/about/"),
            Item("glossary", "/glossary/"),
            Item("contact", "/contact/"),
        ),
    ),
)

# Pages outside the menus that belong under an entry in them, by English
# path. Any other page climbs its own path (/case-studies/x/ sits under
# /case-studies/) and a dated article sits under /articles/.
ADOPTED: dict[str, str] = {
    "/iso20022-mcp-recipes/": "/iso20022-mcp/",
    "/resources-pacs008-checklist/": "/insights/",
    "/resources-quantum-safe-readiness-checklist/": "/insights/",
    "/papers/": "/research/",
    "/tags/": "/topics/",
}

ANNOUNCE_PATH = "/iso20022-mcp/"


def _all_items(section: Section) -> tuple[Item, ...]:
    featured = (section.featured,) if section.featured else ()
    return (*featured, *section.featured_links, *section.items)


def _build_index() -> dict[str, tuple[Section, Item | None]]:
    index: dict[str, tuple[Section, Item | None]] = {}
    for section in SECTIONS:
        index[section.path] = (section, None)
    for section in SECTIONS:
        for item in _all_items(section):
            if "#" not in item.path:
                index.setdefault(item.path, (section, item))
    return index


_INDEX = _build_index()
_ITEMS = {item.key: item for s in SECTIONS for item in _all_items(s)}


# ---------------------------------------------------------------------------
# Labels
# ---------------------------------------------------------------------------


@cache
def labels(lang: str) -> dict[str, str]:
    """Every nav label for ``lang``, English for any key the locale lacks."""
    en = _load("en")
    if lang == "en":
        return en
    return {**en, **_load(lang)}


def _load(lang: str) -> dict[str, str]:
    path = I18N_DIR / lang / "nav.json"
    if not path.is_file():
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    return {k: v for k, v in data.items() if not k.startswith("_")}


# ---------------------------------------------------------------------------
# Markup (English source, written into the layouts)
# ---------------------------------------------------------------------------

_CHEVRON = (
    '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false" width="24" height="24" '
    'fill="none" stroke="currentColor" stroke-width="2"><path d="M6 9l6 6 6-6"/></svg>'
)


def href(path: str) -> str:
    """The layout form of an English path: ``/x/`` becomes ``/x/index.html``."""
    page, _, fragment = path.partition("#")
    out = f"{page}index.html"
    return f"{out}#{fragment}" if fragment else out


def _a(path: str, text: str, cls: str = "") -> str:
    klass = f'class="{cls}" ' if cls else ""
    return f'<a {klass}href="{href(path)}">{html.escape(text, quote=False)}</a>'


def _featured_li(section: Section, lb: dict[str, str]) -> list[str]:
    if section.featured is None:
        return []
    links = " ".join(_a(i.path, lb[i.key]) for i in section.featured_links)
    return [
        '                <li class="ap-feat">',
        f'                  <span class="ap-feat-badge">{html.escape(lb["featured"])}</span>',
        f"                  {_a(section.featured.path, lb[section.featured.key], 'ap-feat-title')}",
        f'                  <span class="ap-feat-desc">{html.escape(lb["featured-desc"])}</span>',
        f'                  <span class="ap-feat-links">{links}</span>',
        "                </li>",
    ]


def _item_li(item: Item, lb: dict[str, str]) -> str:
    cls = ' class="ap-sub-divider"' if item.divider else ""
    return f"                <li{cls}>{_a(item.path, lb[item.key])}</li>"


def render_menu(lb: dict[str, str]) -> str:
    """The primary ``<nav>``: four top-level links, each with a dropdown."""
    out = ['        <nav aria-label="Primary navigation">', '          <ul class="ap-menu">']
    for s in SECTIONS:
        name = lb[s.key]
        toggle = html.escape(lb["toggle"].format(label=name), quote=True)
        out += [
            f'            <li class="has-sub">{_a(s.path, name)}',
            f'              <button type="button" class="ap-sub-toggle" aria-expanded="false" '
            f'aria-controls="sub-{s.key}" aria-label="{toggle}">{_CHEVRON}</button>',
            f'              <ul id="sub-{s.key}" class="ap-sub">',
            *_featured_li(s, lb),
            *(_item_li(i, lb) for i in s.items),
            "              </ul>",
            "            </li>",
        ]
    out += ["          </ul>", "        </nav>"]
    return "\n".join(out)


def render_footer_columns(lb: dict[str, str]) -> str:
    """The footer's four columns: the same menus, the same links."""
    out = ['        <div class="cols">']
    for s in SECTIONS:
        out += [
            "          <div>",
            f'            <h2 class="ap-foot-title">{html.escape(lb[s.key])}</h2>',
            "            <ul>",
            *(f"              <li>{_a(i.path, lb[i.key])}</li>" for i in _all_items(s)),
            "            </ul>",
            "          </div>",
        ]
    out.append("        </div>")
    return "\n".join(out)


def render_announce(lb: dict[str, str]) -> str:
    """The one-line announcement above the header."""
    return (
        f'    <aside class="ap-announce" aria-label="{html.escape(lb["announce-aria"])}">'
        f'<div class="wrap"><a class="ap-announce-link" href="{href(ANNOUNCE_PATH)}">'
        f'<span class="ap-announce-badge">{html.escape(lb["announce-badge"])}</span> '
        f'<span class="ap-announce-text">{html.escape(lb["announce-text"])}</span> '
        '<span aria-hidden="true">→</span></a></div></aside>'
    )


# ---------------------------------------------------------------------------
# Locale patches
# ---------------------------------------------------------------------------


def _q(attr_value: str) -> str:
    """Regex for a quoted attribute value the minifier may have unquoted."""
    return f'"?{re.escape(attr_value)}"?'


def _text(text: str) -> str:
    """Regex for escaped label text, tolerant of a decoded ampersand."""
    return re.escape(html.escape(text, quote=False)).replace("\\&amp;", "(?:&amp;|&)")


def _sub(pattern: str, en_text: str, text: str) -> tuple[str, str] | None:
    """A patch that swaps ``en_text`` for ``text`` between the pattern's
    two groups, or None when the locale keeps the English label."""
    if text == en_text:
        return None
    return pattern.format(_text(en_text)), rf"\g<1>{html.escape(text, quote=False)}\g<2>"


def _attr(en_value: str, value: str) -> tuple[str, str] | None:
    """A patch for an ``aria-label`` value, or None when unchanged."""
    if value == en_value:
        return None
    return f"aria-label={_q(en_value)}", f'aria-label="{html.escape(value, quote=True)}"'


def _link_patches(en: dict[str, str], lb: dict[str, str]) -> list[tuple[str, str] | None]:
    out: list[tuple[str, str] | None] = []
    for s in SECTIONS:
        for key, path in ((s.key, s.path), *((i.key, i.path) for i in _all_items(s))):
            pat = rf"(<a\b[^>]*\bhref={_q(href(path))}[^>]*>){{}}(</a>)"
            out.append(_sub(pat, en[key], lb[key]))
    return out


def _section_patches(en: dict[str, str], lb: dict[str, str]) -> list[tuple[str, str] | None]:
    out: list[tuple[str, str] | None] = []
    for s in SECTIONS:
        out.append(
            _attr(en["toggle"].format(label=en[s.key]), lb["toggle"].format(label=lb[s.key]))
        )
        out.append(_sub(rf"(<h2 class={_q('ap-foot-title')}>){{}}(</h2>)", en[s.key], lb[s.key]))
    return out


def _span_patches(en: dict[str, str], lb: dict[str, str]) -> list[tuple[str, str] | None]:
    span = "(<span class={}>){{}}(</span>)"
    return [
        _sub(span.format(_q("ap-feat-badge")), en["featured"], lb["featured"]),
        _sub(span.format(_q("ap-feat-desc")), en["featured-desc"], lb["featured-desc"]),
        _sub(span.format(_q("ap-announce-badge")), en["announce-badge"], lb["announce-badge"]),
        _sub(span.format(_q("ap-announce-text")), en["announce-text"], lb["announce-text"]),
        _attr(en["announce-aria"], lb["announce-aria"]),
        _attr(en["rss"], lb["rss"]),
    ]


@cache
def chrome_patches(lang: str) -> tuple[tuple[str, str], ...]:
    """``(regex, replacement)`` pairs that translate the menu, the footer
    columns and the announcement into ``lang``. Hrefs stay English here;
    ``rewrite_static_links`` moves them into the locale afterwards. Labels
    the locale leaves as in English produce no patch."""
    if lang == "en":
        return ()
    en, lb = labels("en"), labels(lang)
    pairs = [*_link_patches(en, lb), *_section_patches(en, lb), *_span_patches(en, lb)]
    return tuple(p for p in pairs if p is not None)


# ---------------------------------------------------------------------------
# Where a page sits
# ---------------------------------------------------------------------------


def localise_path(path: str, lang: str, statics: dict[str, str]) -> str:
    """The ``lang`` URL path of the English ``path``. A page without a
    translation in ``lang`` keeps its English path, as its links do."""
    if lang == "en":
        return path
    page, _, fragment = path.partition("#")
    segs = page.strip("/").split("/")
    if segs[0] == "categories":
        out = f"/{lang}{page}"
    elif segs[0] in statics:
        out = "/" + "/".join([lang, statics[segs[0]], *segs[1:]]) + "/"
    else:
        out = page
    return f"{out}#{fragment}" if fragment else out


def english_path(parts: list[str], statics_to_en: dict[str, str]) -> str:
    """The English path of a locale page, from its path segments after the
    locale prefix. Dated articles keep their slug: only their date is read."""
    head = statics_to_en.get(parts[0], parts[0]) if parts else ""
    return "/" + "/".join([head, *parts[1:]]) + "/" if parts else "/"


def _parent_path(path: str) -> str | None:
    segs = path.strip("/").split("/")
    if len(segs) == 1 and DATED_SLUG_RE.match(segs[0]):
        return "/articles/"
    if path in ADOPTED:
        return ADOPTED[path]
    if len(segs) > 1:
        return "/" + "/".join(segs[:-1]) + "/"
    return None


def lineage(path: str) -> tuple[list[tuple[str, str]], bool]:
    """``([(label key, English path), ...], in_menu)`` from the section down
    to the page's nearest menu entry. ``in_menu`` is True when the last
    entry is the page itself. Empty when the page sits under no menu."""
    hit = _INDEX.get(path)
    if hit is None:
        parent = _parent_path(path)
        return (lineage(parent)[0], False) if parent else ([], False)
    section, item = hit
    chain = [(section.key, section.path)]
    if item is not None:
        if item.parent:
            chain.append((item.parent, _ITEMS[item.parent].path))
        chain.append((item.key, item.path))
    return chain, True
