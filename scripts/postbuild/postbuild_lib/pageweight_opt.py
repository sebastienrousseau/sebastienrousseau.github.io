# SPDX-FileCopyrightText: 2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Consolidate JSON-LD blocks into one @graph and split article CSS (P1.24 / WP-S2.5).

1. ``merge_jsonld_into_graph(html)`` combines multiple ``application/ld+json``
   script tags on a page into a single Schema.org ``@graph`` block, removing
   duplicate nodes and saving multiple per-page CSP SHA-256 hash tokens.
2. ``split_article_stylesheets(public_dir)`` emits a shared, SRI-hashed
   ``/_csp/article-<hash>.css`` stripped of page-specific rules (case studies,
   speaking, project shelf, MCP hub) that never appear on dated articles,
   bringing gzipped article + CSS weight under the 45 KiB budget.
"""

from __future__ import annotations

import base64
import hashlib
import json
import re
from pathlib import Path

JSONLD_RE = re.compile(
    r'<script\b[^>]*type=["\']?application/ld\+json["\']?[^>]*>([\s\S]*?)</script>',
    re.IGNORECASE,
)
DATED_ARTICLE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}-")
CLASS_ATTR_RE = re.compile(r'\bclass=["\']([^"\']+)["\']', re.IGNORECASE)
CSS_CLASS_RE = re.compile(r"\.([A-Za-z_-][A-Za-z0-9_-]*)")
CSS_COMMENT_RE = re.compile(r"/\*[\s\S]*?\*/")
CSP_LINK_RE = re.compile(
    r'<link\b([^>]*?)href=["\']/_csp/([^"\']+\.css)["\']([^>]*?)>',
    re.IGNORECASE,
)
INTEGRITY_ATTR_RE = re.compile(r'\s*integrity=["\'][^"\']*["\']', re.IGNORECASE)
SAFE_PREFIXES = (
    "is-",
    "has-",
    "theme",
    "dark",
    "light",
    "active",
    "open",
    "show",
    "hidden",
    "sr-",
    "mermaid",
    "cite",
    "toc",
    "copy",
    "search",
    "ap-lang",
    "nav",
    "focus",
)
_READABILITY_ARTICLE_TYPES = frozenset(
    {
        "Article",
        "NewsArticle",
        "BlogPosting",
        "TechArticle",
        "ScholarlyArticle",
        "Report",
    }
)


def _node_graph_priority(node: dict[str, object]) -> int:
    """Sort primary Article nodes first and multi-type array nodes last.

    Mozilla Readability 0.6.0 walks ``@graph`` with
    ``(it["@type"] || "").match(...)``, which throws ``TypeError`` if it
    encounters a list-valued ``@type`` (such as ``["Organization", "Brand"]``)
    before finding the page's ``BlogPosting`` / ``Article`` node.
    """
    node_type = node.get("@type")
    if isinstance(node_type, str) and node_type in _READABILITY_ARTICLE_TYPES:
        return 0
    if isinstance(node_type, list):
        return 2
    return 1


def _nodes_from_item(item: dict[str, object]) -> list[dict[str, object]]:
    graph = item.get("@graph")
    sub_items = graph if isinstance(graph, list) else [item]
    nodes: list[dict[str, object]] = []
    for sub in sub_items:
        if isinstance(sub, dict):
            clean = {k: v for k, v in sub.items() if k != "@context"}
            if clean:
                nodes.append(clean)
    return nodes


def _extract_nodes(raw_json: str) -> list[dict[str, object]] | None:
    try:
        parsed = json.loads(raw_json)
    except json.JSONDecodeError:
        return None
    items = parsed if isinstance(parsed, list) else [parsed]
    nodes: list[dict[str, object]] = []
    for item in items:
        if not isinstance(item, dict):
            return None
        nodes.extend(_nodes_from_item(item))
    return nodes


def merge_jsonld_into_graph(html: str) -> tuple[str, int]:
    """Merge 2+ JSON-LD script blocks in ``html`` into a single ``@graph`` block."""
    matches = list(JSONLD_RE.finditer(html))
    if len(matches) <= 1:
        return html, 0
    all_nodes: list[dict[str, object]] = []
    seen_keys: set[str] = set()
    for m in matches:
        nodes = _extract_nodes(m.group(1))
        if nodes is None:
            return html, 0
        for node in nodes:
            canonical = json.dumps(node, sort_keys=True, ensure_ascii=False)
            if canonical not in seen_keys:
                seen_keys.add(canonical)
                all_nodes.append(node)
    all_nodes.sort(key=_node_graph_priority)
    payload = json.dumps(
        {"@context": "https://schema.org", "@graph": all_nodes},
        ensure_ascii=False,
        separators=(",", ":"),
    )
    merged_tag = f'<script type="application/ld+json">{payload}</script>'
    parts: list[str] = []
    cursor = 0
    for idx, m in enumerate(matches):
        parts.append(html[cursor : m.start()])
        if idx == 0:
            parts.append(merged_tag)
        cursor = m.end()
    parts.append(html[cursor:])
    return "".join(parts), len(matches)


def _selector_is_kept(selector_group: str, used_classes: set[str]) -> bool:
    for selector in selector_group.split(","):
        classes = CSS_CLASS_RE.findall(selector)
        if not classes:
            return True
        if all(c in used_classes or c.startswith(SAFE_PREFIXES) for c in classes):
            return True
    return False


def _find_matching_brace(text: str, open_pos: int) -> int:
    depth = 0
    for idx in range(open_pos, len(text)):
        ch = text[idx]
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return idx
    return -1


def _render_css_block(prelude: str, body: str, used_classes: set[str]) -> str:
    if prelude.startswith("@"):
        low = prelude.lower()
        if low.startswith(("@keyframes", "@-webkit-keyframes", "@font-face", "@property")):
            return f"{prelude}{{{body}}}"
        inner = prune_css_for_classes(body, used_classes).strip()
        return f"{prelude}{{{inner}}}" if inner else ""
    return f"{prelude}{{{body}}}" if _selector_is_kept(prelude, used_classes) else ""


def prune_css_for_classes(css: str, used_classes: set[str]) -> str:
    """Drop CSS selector blocks whose classes are all absent from ``used_classes``."""
    stripped = CSS_COMMENT_RE.sub("", css)
    out: list[str] = []
    i = 0
    n = len(stripped)
    while i < n:
        semi = stripped.find(";", i)
        brace = stripped.find("{", i)
        if brace == -1:
            out.append(stripped[i:])
            break
        if semi != -1 and semi < brace:
            out.append(stripped[i : semi + 1])
            i = semi + 1
            continue
        close = _find_matching_brace(stripped, brace)
        if close == -1:
            out.append(stripped[i:])
            break
        rendered = _render_css_block(
            stripped[i:brace].strip(), stripped[brace + 1 : close], used_classes
        )
        if rendered:
            out.append(rendered)
        i = close + 1
    return "".join(out)


def _dated_article_pages(public_dir: Path) -> list[Path]:
    pages: list[Path] = []
    for html_file in sorted(public_dir.rglob("index.html")):
        rel = html_file.relative_to(public_dir).parts
        is_en = len(rel) == 2 and bool(DATED_ARTICLE_RE.match(rel[0]))
        is_loc = len(rel) == 3 and len(rel[0]) in (2, 3) and bool(DATED_ARTICLE_RE.match(rel[1]))
        if is_en or is_loc:
            pages.append(html_file)
    return pages


def _collect_used_classes(pages: list[Path]) -> set[str]:
    used: set[str] = set()
    for page in pages:
        text = page.read_text(encoding="utf-8", errors="ignore")
        for m in CLASS_ATTR_RE.finditer(text):
            used.update(m.group(1).split())
    return used


def _sri_sha256(data: bytes) -> str:
    return "sha256-" + base64.b64encode(hashlib.sha256(data).digest()).decode("ascii")


def _rewrite_page_css_links(page: Path, bundle_map: dict[str, tuple[str, str]]) -> bool:
    html = page.read_text(encoding="utf-8", errors="ignore")
    changed = False

    def _replace(match: re.Match[str]) -> str:
        nonlocal changed
        name = match.group(2)
        if name not in bundle_map:
            return match.group(0)
        new_name, sri = bundle_map[name]
        pre = INTEGRITY_ATTR_RE.sub("", match.group(1))
        post = INTEGRITY_ATTR_RE.sub("", match.group(3))
        changed = True
        return f'<link{pre}href="/_csp/{new_name}" integrity="{sri}"{post}>'

    new_html = CSP_LINK_RE.sub(_replace, html)
    if changed:
        page.write_text(new_html, encoding="utf-8")
    return changed


def split_article_stylesheets(public_dir: Path) -> int:
    """Create pruned article-only CSS bundles and repoint dated articles to them."""
    csp_dir = public_dir / "_csp"
    pages = _dated_article_pages(public_dir)
    if not csp_dir.is_dir() or not pages:
        return 0
    used_classes = _collect_used_classes(pages)
    bundle_map: dict[str, tuple[str, str]] = {}
    for css_path in sorted(csp_dir.glob("*.css")):
        if css_path.name.startswith("article-"):
            continue
        orig = css_path.read_text(encoding="utf-8", errors="ignore")
        pruned = prune_css_for_classes(orig, used_classes)
        if len(pruned.encode("utf-8")) >= int(len(orig.encode("utf-8")) * 0.9):
            continue
        raw = pruned.encode("utf-8")
        digest = hashlib.sha256(raw).hexdigest()[:16]
        new_name = f"article-{digest}.css"
        (csp_dir / new_name).write_text(pruned, encoding="utf-8")
        bundle_map[css_path.name] = (new_name, _sri_sha256(raw))
    return sum(1 for p in pages if _rewrite_page_css_links(p, bundle_map))
