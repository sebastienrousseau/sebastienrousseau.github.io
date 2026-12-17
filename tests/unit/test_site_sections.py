# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Breadcrumbs and the active menu link follow the primary navigation
(scripts/postbuild/postbuild_lib/sections.py, navigation.py).

A page's BreadcrumbList is rewritten to Home > section > [parent] > page,
localised, with the section pointing at the locale's hub; duplicates and
stale hub copies are dropped; the visible crumbs render from it on any
page three levels deep; the header marks the page's own link and the
entries above it.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from postbuild_lib import sections
from postbuild_lib.navigation import inject_breadcrumbs, inject_nav_active

BASE = "https://sebastienrousseau.com"


def _ld(*nodes: dict) -> str:
    return f'<script type="application/ld+json">{json.dumps({"@graph": list(nodes)})}</script>'


def _crumb(*items: tuple[str, str]) -> dict:
    return {
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": i, "name": n, "item": BASE + u}
            for i, (n, u) in enumerate(items, start=1)
        ],
    }


def _page(body: str, lang: str = "en-GB") -> str:
    return (
        f'<html lang="{lang}"><head>{body}</head><body>'
        '<section class="ap-hero"><h1>Page <em>title</em></h1></section></body></html>'
    )


def _trail(html: str) -> list[tuple[str, str]]:
    for m in re.finditer(r'<script type="application/ld\+json">(.*?)</script>', html, re.S):
        try:
            data = json.loads(m.group(1))
        except ValueError:
            continue
        for node in sections._breadcrumb_nodes(data):
            return [(i["name"], i["item"][len(BASE) :]) for i in node["itemListElement"]]
    return []


def _p(rel: str) -> Path:
    return Path("public") / rel / "index.html"


def test_research_sits_under_insights() -> None:
    html = _page(_ld({"@type": "WebPage"}, _crumb(("Home", "/"), ("Long SEO title", "/research"))))
    out = sections.sectionise_breadcrumbs(html, _p("research"))
    assert _trail(out) == [("Home", "/"), ("Insights", "/insights/"), ("Research", "/research/")]


def test_dated_article_sits_under_insights_and_articles() -> None:
    html = _page(
        _ld(
            _crumb(("Home", "/"), ("Articles", "/articles/"), ("My post", "/2026-01-02-my-post/")),
        )
    )
    out = sections.sectionise_breadcrumbs(html, _p("2026-01-02-my-post"))
    assert _trail(out) == [
        ("Home", "/"),
        ("Insights", "/insights/"),
        ("Articles", "/articles/"),
        ("My post", "/2026-01-02-my-post/"),
    ]


def test_french_pillar_page_is_localised() -> None:
    html = _page(_ld(_crumb(("Home", "/"), ("Tags", "/tags"))), lang="fr-FR")
    out = sections.sectionise_breadcrumbs(html, _p("fr/categories/payments"))
    assert _trail(out) == [
        ("Accueil", "/fr/"),
        ("Sujets", "/fr/sujets/"),
        ("Paiements & monnaie", "/fr/categories/payments/"),
    ]


def test_page_outside_the_menu_falls_back_to_its_h1() -> None:
    html = _page(_ld(_crumb(("Home", "/"), ("Articles", "/articles/"))))
    out = sections.sectionise_breadcrumbs(html, _p("case-studies/pain001"))
    assert _trail(out)[-2:] == [
        ("Case studies", "/case-studies/"),
        ("Page title", "/case-studies/pain001/"),
    ]


def test_duplicate_and_standalone_lists_are_dropped() -> None:
    standalone = (
        '<script type="application/ld+json">'
        + json.dumps(_crumb(("Home", "/"), ("Articles", "/articles/")))
        + "</script>"
    )
    html = _page(_ld(_crumb(("Home", "/"), ("Glossary", "/glossary/"))) + standalone)
    out = sections.sectionise_breadcrumbs(html, _p("glossary"))
    assert out.count('"BreadcrumbList"') == 1
    assert _trail(out)[-1] == ("Glossary", "/glossary/")


def test_top_level_list_graph_is_rewritten() -> None:
    block = json.dumps([_crumb(("Home", "/"), ("x", "/contact/")), {"@type": "WebPage"}])
    html = _page(f'<script type="application/ld+json">{block}</script>')
    out = sections.sectionise_breadcrumbs(html, _p("contact"))
    assert [n for n, _u in _trail(out)] == ["Home", "About", "Contact"]


def test_left_alone_when_no_trail_applies() -> None:
    html = _page(_ld(_crumb(("Home", "/"), ("Editorial", "/editorial/"))))
    assert sections.sectionise_breadcrumbs(html, _p("editorial")) == html
    assert sections.sectionise_breadcrumbs(html, Path("public/feed.json")) == html
    assert sections.sectionise_breadcrumbs(html, Path("public/index.html")) == html


def test_malformed_and_unrelated_blocks_survive() -> None:
    bad = '<script type="application/ld+json">{"@type":"BreadcrumbList",</script>'
    other = _ld({"@type": "WebPage", "name": "x"})
    scalar = '<script type="application/ld+json">{"@graph":"BreadcrumbList"}</script>'
    html = _page(bad + other + scalar)
    out = sections.sectionise_breadcrumbs(html, _p("glossary"))
    assert bad in out and other in out and scalar in out


def test_a_page_without_a_name_keeps_its_trail() -> None:
    html = '<html lang="en-GB"><head>' + _ld(_crumb(("Home", "/"))) + "</head></html>"
    assert sections.sectionise_breadcrumbs(html, _p("case-studies/x")) == html


def test_json_is_safe_inside_a_script_element() -> None:
    html = _page(_ld(_crumb(("Home", "/")))).replace("Page <em>title</em>", "a&lt;/script&gt;b")
    out = sections.sectionise_breadcrumbs(html, _p("case-studies/x"))
    assert '"name":"a<\\/script>b"' in out


# --- visible crumbs ---------------------------------------------------------


def test_visible_crumbs_render_on_any_page_three_levels_deep() -> None:
    html = sections.sectionise_breadcrumbs(
        _page(_ld(_crumb(("Home", "/"), ("x", "/research/")))), _p("research")
    )
    out = inject_breadcrumbs(html)
    assert '<li><a href="/insights/">Insights</a></li>' in out
    assert '<a href="/research/" aria-current="page">Research</a>' in out


def test_four_level_trail_marks_the_last_crumb() -> None:
    html = sections.sectionise_breadcrumbs(
        _page(_ld(_crumb(("Home", "/"), ("Articles", "/articles/"), ("P", "/2026-01-02-p/")))),
        _p("2026-01-02-p"),
    )
    out = inject_breadcrumbs(html)
    assert out.count('aria-current="page"') == 1
    assert '<a href="/2026-01-02-p/" aria-current="page">P</a>' in out


def test_topic_pages_keep_their_own_trail() -> None:
    html = _page(_ld(_crumb(("Home", "/"), ("Topics", "/topics/"), ("X", "/topics/x/"))))
    html = html.replace("<body>", '<body><nav class="topic-breadcrumb"></nav>')
    assert 'class="crumbs"' not in inject_breadcrumbs(html)


# --- active menu link -------------------------------------------------------

_HEADER = (
    "<header>"
    '<a href="/topics/">Topics</a><a href="/categories/ai/">AI</a><a href="/topics/">All</a>'
    '<a href="/insights/" class="active" aria-current="page">Insights</a>'
    '<a href="/articles/">Articles</a><a href="/insights/#newsletter">Newsletter</a>'
    '<a class="ap-feat-title" href="/iso20022-mcp/">MCP</a><a href=/iso20022-mcp-docs/>Docs</a>'
    '</header><main><a href="/articles/">body link</a></main>'
)


def test_dated_article_marks_insights_and_articles() -> None:
    out = inject_nav_active(_HEADER, _p("2026-01-02-p"))
    assert '<a href="/insights/" class="active" aria-current="true">Insights</a>' in out
    assert '<a href="/articles/" class="active" aria-current="true">Articles</a>' in out
    assert 'aria-current="page"' not in out
    assert '<main><a href="/articles/">body link</a></main>' in out


def test_hub_marks_the_first_link_only() -> None:
    out = inject_nav_active(_HEADER, _p("topics"))
    assert out.count('aria-current="page"') == 1
    assert '<a href="/topics/" class="active" aria-current="page">Topics</a>' in out
    assert "Insights</a>" in out and 'class="active" aria-current="page">Insights' not in out


def test_featured_link_keeps_its_class() -> None:
    out = inject_nav_active(_HEADER, _p("iso20022-mcp-docs"))
    assert '<a class="ap-feat-title active" href="/iso20022-mcp/" aria-current="true">MCP' in out
    assert '<a href=/iso20022-mcp-docs/ class="active" aria-current="page">Docs</a>' in out


def test_marking_is_idempotent() -> None:
    once = inject_nav_active(_HEADER, _p("categories/ai"))
    assert inject_nav_active(once, _p("categories/ai")) == once
    assert '<a href="/categories/ai/" class="active" aria-current="page">AI</a>' in once


def test_active_links_for_a_locale_page() -> None:
    assert sections.active_links(_p("fr/recherche")) == ("/fr/recherche/", {"/fr/analyses/"})
    assert sections.active_links(Path("public/feed.json")) is None
    assert sections.active_links(_p("editorial")) is None


def test_pages_without_a_hero_get_the_trail_above_main() -> None:
    html = _ld(_crumb(("Home", "/"), ("Topics", "/topics/"), ("AI", "/categories/ai/")))
    html += '</header> <main id="main" class="content"><h1>AI</h1></main>'
    out = inject_breadcrumbs(html)
    assert '</ol></nav><main id="main" class="content">' in out
    assert out.count('class="crumbs"') == 1


def test_case_studies_keep_their_own_trail() -> None:
    html = _ld(_crumb(("Home", "/"), ("Insights", "/insights/"), ("X", "/case-studies/x/")))
    html += '<main><nav class="cs-breadcrumb" aria-label="Home"></nav></main>'
    assert inject_breadcrumbs(html) == html


def test_name_lookup_skips_malformed_and_scalar_blocks() -> None:
    bad = '<script type="application/ld+json">{"@type":</script>'
    scalar = '<script type="application/ld+json">"BreadcrumbList"</script>'
    own = _ld(_crumb(("Home", "/"), ("Kept name", "/case-studies/x/")))
    out = sections.sectionise_breadcrumbs(_page(bad + scalar + own), _p("case-studies/x"))
    assert _trail(out)[-1] == ("Kept name", "/case-studies/x/")
    assert bad in out and scalar in out
