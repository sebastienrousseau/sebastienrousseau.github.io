# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""The primary navigation table (scripts/lib/_site_nav.py) and the layouts
it is written into (scripts/generators/sync_site_chrome.py).

1. Structure: the four menus the owner chose, in order, with the links he
   listed; pillars match build_tags; every label key exists in English.
2. Labels: each active locale's nav.json carries the English key set,
   translates what must be translated, and the pillar names match the
   category page headings (listings.json).
3. Patches: translate the English markup into each locale, tolerate the
   minifier's unquoted attributes, and leave unchanged labels alone.
4. Layouts: all twelve shells carry the rendered menu, footer columns,
   announcement and social row (a hand edit to one copy fails here).
5. Lineage: where a page sits, for the breadcrumbs and the active marker.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import _lang_registry
import _site_nav as nav
import pytest
import sync_site_chrome as sync

ROOT = Path(__file__).resolve().parents[2]
I18N = ROOT / "_data" / "i18n"
ACTIVE = [lang.code for lang in _lang_registry.active() if lang.code != "en"]
EM_DASH = "\u2014"


# --- 1. Structure -----------------------------------------------------------


def test_four_menus_in_the_owners_order() -> None:
    assert [s.key for s in nav.SECTIONS] == ["topics", "insights", "open-source", "about"]
    assert [s.path for s in nav.SECTIONS] == ["/topics/", "/insights/", "/suite/", "/about/"]


def test_menu_items_are_the_ones_listed() -> None:
    items = {s.key: [(i.key, i.path) for i in s.items] for s in nav.SECTIONS}
    assert items["insights"] == [
        ("articles", "/articles/"),
        ("research", "/research/"),
        ("case-studies", "/case-studies/"),
        ("talks", "/speaking/"),
        ("checklists", "/insights/#checklists"),
        ("newsletter", "/insights/#newsletter"),
    ]
    assert items["topics"][-2:] == [("playlists", "/playlists/"), ("all-topics", "/topics/")]
    assert [p for _k, p in items["topics"][:7]] == [f"/categories/{p}/" for p in nav.PILLARS]
    assert items["about"] == [
        ("biography", "/about/"),
        ("glossary", "/glossary/"),
        ("contact", "/contact/"),
    ]
    assert [p for _k, p in items["open-source"]] == [
        "/projects-payments/",
        "/projects-post-quantum/",
        "/projects-developer-platform/",
        "/trust/",
        "/projects/",
    ]


def test_open_source_features_iso20022_mcp_with_docs_and_api() -> None:
    section = nav.SECTIONS[2]
    assert section.featured is not None and section.featured.path == "/iso20022-mcp/"
    assert [i.path for i in section.featured_links] == [
        "/iso20022-mcp-docs/",
        "/iso20022-mcp-reference/",
    ]


def test_pillars_match_build_tags() -> None:
    import build_tags

    assert nav.PILLARS == build_tags.PILLAR_ORDER


def test_every_key_has_an_english_label() -> None:
    en = nav.labels("en")
    keys = {s.key for s in nav.SECTIONS} | {i.key for s in nav.SECTIONS for i in nav._all_items(s)}
    keys |= {"toggle", "featured", "featured-desc", "rss"}
    keys |= {"announce-aria", "announce-badge", "announce-text"}
    assert keys == set(en), sorted(keys ^ set(en))


# --- 2. Labels ----------------------------------------------------------------


@pytest.mark.parametrize("lang", ACTIVE)
def test_locale_nav_json_has_the_english_keys(lang: str) -> None:
    data = json.loads((I18N / lang / "nav.json").read_text(encoding="utf-8"))
    keys = {k for k in data if not k.startswith("_")}
    assert keys == set(nav.labels("en")), sorted(keys ^ set(nav.labels("en")))
    assert all(isinstance(v, str) and v.strip() for k, v in data.items() if k in keys)
    assert "{label}" in data["toggle"]
    assert not any(EM_DASH in v for v in data.values())


@pytest.mark.parametrize("lang", ACTIVE)
def test_locale_translates_the_menu_names(lang: str) -> None:
    en, lb = nav.labels("en"), nav.labels(lang)
    for key in ("topics", "insights", "about", "biography", "glossary", "announce-text"):
        assert lb[key] != en[key], (lang, key)


@pytest.mark.parametrize("lang", ACTIVE)
def test_pillar_labels_match_category_headings(lang: str) -> None:
    listings = json.loads((I18N / lang / "listings.json").read_text(encoding="utf-8"))
    for pillar in nav.PILLARS:
        assert nav.labels(lang)[f"pillar-{pillar}"] == listings["pillars"][pillar]


def test_missing_locale_file_falls_back_to_english(monkeypatch, tmp_path) -> None:
    (tmp_path / "en").mkdir()
    (tmp_path / "en" / "nav.json").write_text('{"_c": "x", "topics": "Topics"}')
    monkeypatch.setattr(nav, "I18N_DIR", tmp_path)
    nav.labels.cache_clear()
    try:
        assert nav.labels("xx") == {"topics": "Topics"}
    finally:
        nav.labels.cache_clear()


# --- 3. Patches ---------------------------------------------------------------


def _apply(lang: str, html: str) -> str:
    for pattern, repl in nav.chrome_patches(lang):
        html = re.sub(pattern, repl, html)
    return html


def _chrome() -> str:
    en = nav.labels("en")
    return (
        nav.render_announce(en)
        + nav.render_menu(en)
        + nav.render_footer_columns(en)
        + sync.render_social(en)
    )


@pytest.mark.parametrize("lang", ACTIVE)
def test_patches_translate_every_label(lang: str) -> None:
    out = _apply(lang, _chrome())
    lb, en = nav.labels(lang), nav.labels("en")
    for key, value in en.items():
        if key == "toggle" or lb[key] == value:
            continue
        assert ">" + value.replace("&", "&amp;") + "<" not in out, (lang, key)
        assert f'aria-label="{value}"' not in out, (lang, key)
    assert lb["toggle"].format(label=lb["topics"]).replace("'", "&#x27;") in out
    assert 'aria-label="Toggle ' not in out


def test_patches_tolerate_unquoted_attributes_and_decoded_ampersands() -> None:
    minified = (
        "<a href=/categories/payments/index.html>Payments & money</a>"
        "<h2 class=ap-foot-title>Topics</h2>"
        "<span class=ap-feat-badge>Featured</span>"
    )
    out = _apply("fr", minified)
    assert ">Paiements &amp; monnaie</a>" in out
    assert ">Sujets</h2>" in out
    assert ">À la une</span>" in out


def test_unchanged_labels_produce_no_patch() -> None:
    patterns = [p for p, _r in nav.chrome_patches("fr")]
    assert not any("Playlists" in p for p in patterns)
    assert nav.chrome_patches("en") == ()


def test_href_layout_form() -> None:
    assert nav.href("/research/") == "/research/index.html"
    assert nav.href("/insights/#newsletter") == "/insights/index.html#newsletter"


# --- 4. Layouts ---------------------------------------------------------------

LAYOUTS = sync.layouts()


def test_every_layout_with_a_header_is_synced() -> None:
    assert len(LAYOUTS) == 12


@pytest.mark.parametrize("path", LAYOUTS, ids=lambda p: p.name)
def test_layout_carries_the_current_chrome(path: Path) -> None:
    text = path.read_text(encoding="utf-8")
    assert sync.sync(text) == text, f"{path.name}: run scripts/generators/sync_site_chrome.py"
    en = nav.labels("en")
    assert nav.render_menu(en) in text
    assert nav.render_footer_columns(en) in text
    assert nav.render_announce(en) in text
    assert sync.render_social(en) in text


def test_sync_moves_the_social_row_out_of_the_legal_row() -> None:
    old = (
        '    <header class="ap-nav">\n'
        '        <nav aria-label="Primary navigation">\n        old\n        </nav>\n'
        "    </header>\n"
        '<footer class="ap-foot">\n'
        '        <div class="cols">\n        old\n        </div>\n'
        '        <div class="legal">\n'
        '          <nav class="social" aria-label="Social links">\n            x\n          </nav>\n'
        "        </div>\n</footer>\n"
    )
    once = sync.sync(old)
    assert sync.sync(once) == once
    assert once.index('<div class="ap-foot-social">') < once.index('<div class="legal">')
    assert once.count('aria-label="Social links"') == 1
    assert once.index('class="ap-announce"') < once.index('<header class="ap-nav"')


@pytest.mark.parametrize(
    "html, message",
    [
        ("no nav here", "region not found"),
        ('        <nav aria-label="Primary navigation">\n        </nav>\n', "no <header"),
        (
            '    <header class="ap-nav">\n'
            '        <nav aria-label="Primary navigation">\n        </nav>\n',
            "no <footer",
        ),
        (
            '    <header class="ap-nav">\n'
            '        <nav aria-label="Primary navigation">\n        </nav>\n'
            '<footer class="ap-foot">\n        <div class="cols">\n        </div>\n',
            "no legal row",
        ),
    ],
)
def test_sync_refuses_a_shell_it_does_not_recognise(html: str, message: str) -> None:
    with pytest.raises(ValueError, match=message):
        sync.sync(html)


def test_main_check_and_write(tmp_path, monkeypatch, capsys) -> None:
    good = next(iter(LAYOUTS)).read_text(encoding="utf-8")
    stale = good.replace(">Insights</a>", ">Old</a>", 1)
    (tmp_path / "a.html").write_text(stale, encoding="utf-8")
    (tmp_path / "b.html").write_text(good, encoding="utf-8")
    (tmp_path / "c.html").write_text("<p>no header</p>", encoding="utf-8")
    monkeypatch.setattr(sync, "LAYOUTS", tmp_path)
    assert sync.main(["--check"]) == 1
    assert "1 layout(s) out of date: a.html" in capsys.readouterr().out
    assert sync.main([]) == 0
    assert (tmp_path / "a.html").read_text(encoding="utf-8") == good
    assert sync.main(["--check"]) == 0


# --- 5. Lineage ---------------------------------------------------------------


@pytest.mark.parametrize(
    "path, chain, in_menu",
    [
        ("/insights/", ["insights"], True),
        ("/research/", ["insights", "research"], True),
        ("/2026-01-02-a-post/", ["insights", "articles"], False),
        ("/articles/page/2/", ["insights", "articles"], False),
        ("/case-studies/pain001/", ["insights", "case-studies"], False),
        ("/resources-pacs008-checklist/", ["insights"], False),
        ("/categories/ai/", ["topics", "pillar-ai"], True),
        ("/topics/", ["topics"], True),
        ("/topics/agentic-ai-banking/", ["topics"], False),
        ("/tags/stablecoins/", ["topics"], False),
        ("/iso20022-mcp-docs/", ["open-source", "iso20022-mcp", "docs"], True),
        ("/iso20022-mcp-recipes/", ["open-source", "iso20022-mcp"], False),
        ("/glossary/", ["about", "glossary"], True),
        ("/about/", ["about"], True),
        ("/", [], False),
        ("/labs/demo/", [], False),
        ("/editorial/", [], False),
    ],
)
def test_lineage(path: str, chain: list[str], in_menu: bool) -> None:
    got, got_in_menu = nav.lineage(path)
    assert [k for k, _p in got] == chain
    assert got_in_menu is in_menu


def test_localise_and_english_paths() -> None:
    statics = {"research": "recherche", "topics": "sujets", "insights": "analyses"}
    back = {v: k for k, v in statics.items()}
    assert nav.localise_path("/research/", "en", statics) == "/research/"
    assert nav.localise_path("/research/", "fr", statics) == "/fr/recherche/"
    assert nav.localise_path("/topics/x/", "fr", statics) == "/fr/sujets/x/"
    assert nav.localise_path("/categories/ai/", "fr", statics) == "/fr/categories/ai/"
    assert nav.localise_path("/insights/#checklists", "fr", statics) == "/fr/analyses/#checklists"
    assert nav.localise_path("/trust/", "fr", statics) == "/trust/"
    assert nav.english_path(["recherche"], back) == "/research/"
    assert nav.english_path(["sujets", "x"], back) == "/topics/x/"
    assert nav.english_path([], back) == "/"
