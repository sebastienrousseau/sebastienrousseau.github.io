# SPDX-FileCopyrightText: 2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Tests for scripts/postbuild/postbuild_lib/pageweight_opt.py (P1.24 / WP-S2.5)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "postbuild"))
sys.path.insert(0, str(ROOT / "scripts" / "lib"))

from postbuild_lib import pageweight_opt as pwo


def test_merge_jsonld_into_single_graph() -> None:
    html = (
        "<html><head>"
        '<script type="application/ld+json">{"@context":"https://schema.org","@type":"WebSite","name":"S"}</script>'
        '<meta name="viewport" content="width=device-width">'
        '<script type="application/ld+json">{"@context":"https://schema.org","@graph":[{"@type":"BlogPosting","headline":"H"},{"@type":"WebSite","name":"S"}]}</script>'
        '<script type="application/ld+json">[{"@context":"https://schema.org","@type":"BreadcrumbList"}]</script>'
        "</head><body>Hi</body></html>"
    )
    merged, count = pwo.merge_jsonld_into_graph(html)
    assert count == 3
    assert merged.count("application/ld+json") == 1
    start = merged.index('application/ld+json">') + len('application/ld+json">')
    end = merged.index("</script>", start)
    payload = json.loads(merged[start:end])
    assert payload["@context"] == "https://schema.org"
    types = [n["@type"] for n in payload["@graph"]]
    assert types == ["BlogPosting", "WebSite", "BreadcrumbList"]


def test_merge_jsonld_places_article_before_list_typed_nodes() -> None:
    html = (
        "<html><head>"
        '<script type="application/ld+json">{"@context":"https://schema.org","@graph":[{"@type":["Organization","Brand"],"name":"S"}]}</script>'
        '<script type="application/ld+json">{"@context":"https://schema.org","@type":"BlogPosting","headline":"Full H1"}</script>'
        "</head><body>Hi</body></html>"
    )
    merged, count = pwo.merge_jsonld_into_graph(html)
    assert count == 2
    start = merged.index('application/ld+json">') + len('application/ld+json">')
    end = merged.index("</script>", start)
    graph = json.loads(merged[start:end])["@graph"]
    assert graph[0]["@type"] == "BlogPosting"
    assert graph[1]["@type"] == ["Organization", "Brand"]


def test_merge_jsonld_noop_for_zero_or_one_or_malformed() -> None:
    single = '<html><head><script type="application/ld+json">{"@context":"https://schema.org","@type":"WebSite"}</script></head></html>'
    out, count = pwo.merge_jsonld_into_graph(single)
    assert count == 0
    assert out == single

    none_html = "<html><head></head></html>"
    assert pwo.merge_jsonld_into_graph(none_html) == (none_html, 0)

    malformed = (
        '<script type="application/ld+json">{not-json}</script>'
        '<script type="application/ld+json">123</script>'
    )
    assert pwo.merge_jsonld_into_graph(malformed) == (malformed, 0)

    non_dict_item = (
        '<script type="application/ld+json">[123]</script>'
        '<script type="application/ld+json">{"@type":"WebSite"}</script>'
    )
    assert pwo.merge_jsonld_into_graph(non_dict_item) == (non_dict_item, 0)


def test_prune_unused_class_rules_preserves_elements_at_rules_and_used_classes() -> None:
    css = (
        "@charset 'UTF-8';"
        "/* comment */"
        ":root{--ink:#000}"
        "body,p{margin:0}"
        ".article-body p{line-height:1.6}"
        ".cs-unused{display:grid;padding:20px}"
        ".cs-unused,.article-body{color:red}"
        "@media (min-width:768px){.cs-only{width:50%}.article-body{max-width:70ch}}"
        "@keyframes spin{from{opacity:0}to{opacity:1}}"
        "@font-face{font-family:'X';src:url('/a.woff2')}"
        ".is-open{display:block}"
        "stray-unclosed"
    )
    pruned = pwo.prune_css_for_classes(css, {"article-body"})
    assert ":root{--ink:#000}" in pruned
    assert "body,p{margin:0}" in pruned
    assert ".article-body p{line-height:1.6}" in pruned
    assert ".cs-unused{display:grid" not in pruned
    assert ".cs-unused,.article-body{color:red}" in pruned
    assert ".cs-only{width:50%}" not in pruned
    assert "@keyframes spin" in pruned
    assert "@font-face" in pruned
    assert ".is-open{display:block}" in pruned
    assert "stray-unclosed" in pruned
    assert pwo.prune_css_for_classes(".broken{color:red", set()) == ".broken{color:red"


def test_extract_html_classes_and_rewrite_article_bundle(tmp_path: Path) -> None:
    pub = tmp_path / "public"
    (pub / "_csp").mkdir(parents=True)
    (pub / "2026-12-01-post").mkdir()
    (pub / "fr" / "2026-12-01-article").mkdir(parents=True)
    (pub / "about").mkdir()

    big_unused = "".join(f".cs-card-{i}{{padding:{i}px;margin:{i}px}}" for i in range(100))
    css_src = f"body{{margin:0}}.post-lead{{font-weight:700}}{big_unused}"
    (pub / "_csp" / "main1234.css").write_text(css_src, encoding="utf-8")
    (pub / "_csp" / "tiny.css").write_text("body{color:#000}", encoding="utf-8")

    art_html = (
        '<html><head><link rel="stylesheet" href="/_csp/main1234.css" integrity="sha256-old">'
        '<link rel="stylesheet" href="/_csp/tiny.css"></head>'
        '<body><main class="post-lead">Hello</main></body></html>'
    )
    (pub / "2026-12-01-post" / "index.html").write_text(art_html, encoding="utf-8")
    (pub / "fr" / "2026-12-01-article" / "index.html").write_text(art_html, encoding="utf-8")
    (pub / "about" / "index.html").write_text(art_html, encoding="utf-8")

    rewritten = pwo.split_article_stylesheets(pub)
    assert rewritten == 2
    # Idempotent second run skips already-created article-*.css and non-matching links
    assert pwo.split_article_stylesheets(pub) == 0
    en_after = (pub / "2026-12-01-post" / "index.html").read_text(encoding="utf-8")
    assert "/_csp/article-" in en_after
    assert "sha256-old" not in en_after
    # Non-dated /about/ keeps its full stylesheet untouched
    assert "main1234.css" in (pub / "about" / "index.html").read_text(encoding="utf-8")
    # Missing _csp or no articles returns 0 cleanly
    empty = tmp_path / "empty"
    empty.mkdir()
    assert pwo.split_article_stylesheets(empty) == 0
