# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""One article entity per page (plan F54, WP-I7).

Article pages used to declare the same article twice or three times, as
separate BlogPosting, TechArticle/ScholarlyArticle and NewsArticle nodes.
``validate_jsonld`` calls :func:`article_entity_errors` on every page so a
second article node fails the build.

An *entity* is a node typed in the Article family that carries properties
of its own. A bare ``{"@type": ..., "@id": ...}`` pointer (for example a
``translationOfWork`` reference) is a reference, not a second entity. A
single node with several types (``["BlogPosting", "NewsArticle"]``) is one
entity.
"""

from __future__ import annotations

import json

ARTICLE_TYPES = frozenset(
    {"Article", "BlogPosting", "NewsArticle", "Report", "ScholarlyArticle", "TechArticle"}
)
_POINTER_KEYS = frozenset({"@type", "@id", "@context"})


def _types(node: dict) -> tuple[str, ...]:
    raw = node.get("@type")
    values = raw if isinstance(raw, list) else [raw]
    return tuple(t for t in values if isinstance(t, str) and t in ARTICLE_TYPES)


def count_article_entities(data: object) -> list[tuple[str, ...]]:
    """The Article-family types of every entity in ``data``, in document order."""
    found: list[tuple[str, ...]] = []
    if isinstance(data, list):
        for item in data:
            found += count_article_entities(item)
    elif isinstance(data, dict):
        types = _types(data)
        if types and set(data) - _POINTER_KEYS:
            found.append(types)
        for value in data.values():
            found += count_article_entities(value)
    return found


def article_entity_errors(blocks: list[str]) -> list[str]:
    """One error when the page's JSON-LD blocks hold more than one article entity.

    Blocks that are not valid JSON are skipped: the JSON check reports them.
    """
    found: list[tuple[str, ...]] = []
    for raw in blocks:
        try:
            found += count_article_entities(json.loads(raw))
        except ValueError:
            continue
    if len(found) < 2:
        return []
    names = ", ".join("/".join(types) for types in found)
    return [f"{len(found)} article entities ({names}); one expected"]
