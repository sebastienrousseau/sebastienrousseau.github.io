# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""jsonld_articles: one article entity per page (plan F54, WP-I7)."""

from __future__ import annotations

import json
from pathlib import Path

import jsonld_articles as ja
import validate_jsonld as vj

POSTING = {
    "@type": "BlogPosting",
    "@id": "https://sebastienrousseau.com/x/#article",
    "headline": "H",
    "author": {"@id": "https://sebastienrousseau.com/#person"},
    "datePublished": "2026-01-01",
}
TECH = {"@type": "TechArticle", "headline": "H", "author": "A", "datePublished": "2026-01-01"}


def _block(data: object) -> str:
    return json.dumps(data)


def test_one_entity_in_a_graph_passes() -> None:
    assert ja.article_entity_errors([_block({"@graph": [POSTING, {"@type": "Person"}]})]) == []


def test_two_entities_across_blocks_fail() -> None:
    errors = ja.article_entity_errors([_block({"@graph": [POSTING]}), _block(TECH)])
    assert errors == ["2 article entities (BlogPosting, TechArticle); one expected"]


def test_references_are_not_entities() -> None:
    node = dict(POSTING, translationOfWork={"@id": "https://sebastienrousseau.com/en/#article"})
    refs = {"@type": "BlogPosting", "@id": "https://sebastienrousseau.com/y/#article"}
    assert ja.article_entity_errors([_block(node), _block(refs)]) == []


def test_a_multi_typed_node_is_one_entity() -> None:
    node = dict(POSTING, **{"@type": ["BlogPosting", "NewsArticle"]})
    assert ja.count_article_entities(node) == [("BlogPosting", "NewsArticle")]


def test_nested_entities_are_counted() -> None:
    page = {"@type": "WebPage", "mainEntity": TECH, "hasPart": [POSTING]}
    assert len(ja.count_article_entities(page)) == 2


def test_malformed_blocks_are_left_to_the_json_check() -> None:
    assert ja.article_entity_errors(["{not json", _block(POSTING)]) == []


def test_non_article_pages_pass() -> None:
    assert ja.article_entity_errors([_block({"@type": "WebSite", "name": "S"})]) == []


def test_validate_page_reports_the_duplicate(tmp_path: Path) -> None:
    csp = '<meta http-equiv="Content-Security-Policy" content="script-src \'sha256-abc=\'">'
    page = tmp_path / "index.html"
    page.write_text(
        f"<html><head>{csp}"
        f'<script type="application/ld+json">{_block(POSTING)}</script>'
        f'<script type="application/ld+json">{_block(TECH)}</script>'
        "</head></html>",
        encoding="utf-8",
    )
    errors, _warnings = vj.validate_page(page)
    assert "2 article entities (BlogPosting, TechArticle); one expected" in errors
