# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Breadcrumb trails that follow the primary navigation.

Every layout and generator writes its own ``BreadcrumbList`` (mostly
Home > Title, some with a stale hub copied from the shell they forked).
This pass rewrites each one from the nav table in ``_site_nav``, so a
page's trail names the menu it sits under, in its own language, with the
section pointing at that language's hub:

    Home > Insights > Research
    Home > Insights > Articles > <article title>
    Home > Topics > <pillar>
    Home > Open source > ISO 20022 MCP > Docs
    Home > About > Glossary

A page outside every menu keeps the trail it was built with. The visible
crumbs (``navigation.inject_breadcrumbs``) and the active menu link
(``navigation.inject_nav_active``) read the trail this pass writes, so
structured data, crumbs and menu agree.
"""

from __future__ import annotations

import json
import re
import sys
from html import unescape
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "lib"))
import _site_nav as nav
from postbuild_lib._i18n import _all_active_non_en_langs, _labels, _slug_maps
from postbuild_lib.article_furniture import BASE_URL, LDJSON_BLOCK_RE, PUBLIC

_H1_RE = re.compile(r"<h1\b[^>]*>(.*?)</h1>", re.IGNORECASE | re.DOTALL)
_TAG_RE = re.compile(r"<[^>]+>")


def page_location(page: Path) -> tuple[str, str, str] | None:
    """``(lang, English path, own path)`` of a built ``index.html`` page."""
    rel = page.relative_to(PUBLIC).parts
    if rel[-1] != "index.html":
        return None
    parts = list(rel[:-1])
    own = "/" + "".join(f"{p}/" for p in parts)
    if parts and parts[0] in _all_active_non_en_langs():
        lang = parts[0]
        return lang, nav.english_path(parts[1:], _slug_maps(lang)["statics_lang_to_en"]), own
    return "en", nav.english_path(parts, {}), own


def _local(lang: str, path: str) -> str:
    if lang == "en":
        return path
    return nav.localise_path(path, lang, _slug_maps(lang)["statics_en_to_lang"])


def _pretty(url: str) -> str:
    path = url.removeprefix(BASE_URL).removesuffix("index.html")
    return path if path.endswith("/") else f"{path}/"


def _breadcrumb_nodes(data: object) -> list[dict]:
    nodes = data.get("@graph", [data]) if isinstance(data, dict) else data
    if not isinstance(nodes, list):
        return []
    return [n for n in nodes if isinstance(n, dict) and n.get("@type") == "BreadcrumbList"]


def _existing_name(html: str, own: str) -> str | None:
    """The page's own name in a trail it already carries."""
    for m in LDJSON_BLOCK_RE.finditer(html):
        try:
            data = json.loads(m.group(1))
        except ValueError:
            continue
        for node in _breadcrumb_nodes(data):
            last = (node.get("itemListElement") or [None])[-1]
            if isinstance(last, dict) and _pretty(str(last.get("item", ""))) == own:
                return str(last.get("name") or "") or None
    return None


def _page_name(html: str, own: str) -> str | None:
    name = _existing_name(html, own)
    if name:
        return name
    m = _H1_RE.search(html)
    text = " ".join(unescape(_TAG_RE.sub("", m.group(1))).split()) if m else ""
    return text or None


def trail(html: str, page: Path) -> list[tuple[str, str]] | None:
    """``[(name, absolute URL), ...]`` from Home to the page, or None when
    the page sits under no menu (or is a home page)."""
    loc = page_location(page)
    if loc is None:
        return None
    lang, en_path, own = loc
    chain, in_menu = nav.lineage(en_path)
    if not chain:
        return None
    lb = nav.labels(lang)
    items = [(_labels(html).get("Home", "Home"), "/" if lang == "en" else f"/{lang}/")]
    items += [(lb[key], _local(lang, path)) for key, path in chain]
    if in_menu:
        items[-1] = (items[-1][0], own)
    else:
        name = _page_name(html, own)
        if name is None:
            return None
        items.append((name, own))
    return [(name, BASE_URL + url) for name, url in items]


def _rewrite(data: object, element: list[dict], seen: list[bool]) -> object | None:
    """Give the first BreadcrumbList the new trail and drop any later one.
    Returns None when the whole block was a duplicate list."""
    if isinstance(data, dict) and data.get("@type") == "BreadcrumbList":
        if seen[0]:
            return None
        seen[0] = True
        return {**data, "itemListElement": element}
    graph = data.get("@graph") if isinstance(data, dict) else data
    if not isinstance(graph, list):
        return data
    kept = [_rewrite(node, element, seen) for node in graph]
    kept = [node for node in kept if node is not None]
    if isinstance(data, dict):
        return {**data, "@graph": kept}
    return kept


def _dump(data: object) -> str:
    return json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")


def sectionise_breadcrumbs(html: str, page: Path) -> str:
    """Rewrite the page's BreadcrumbList JSON-LD to follow the menus."""
    items = trail(html, page)
    if not items:
        return html
    element = [
        {"@type": "ListItem", "position": i, "name": name, "item": url}
        for i, (name, url) in enumerate(items, start=1)
    ]
    seen = [False]

    def fix(m: re.Match[str]) -> str:
        raw = m.group(1)
        if '"BreadcrumbList"' not in raw:
            return m.group(0)
        try:
            data = json.loads(raw)
        except ValueError:
            return m.group(0)
        new = _rewrite(data, element, seen)
        if new is None:
            return ""
        return m.group(0)[: m.start(1) - m.start(0)] + _dump(new) + "</script>"

    return LDJSON_BLOCK_RE.sub(fix, html)


def active_links(page: Path) -> tuple[str, set[str]] | None:
    """``(own path, ancestor paths)`` to mark in the menu: the page's own
    link, and the menu entries above it."""
    loc = page_location(page)
    if loc is None:
        return None
    lang, en_path, own = loc
    chain, in_menu = nav.lineage(en_path)
    if not chain:
        return None
    above = chain[:-1] if in_menu else chain
    return own, {_local(lang, path) for _key, path in above}
