# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Unit tests for the ``build_translations`` package internals.

The integration smoke (test_build_translations_smoke.py) drives
``main()`` against the real public/ tree and covers the happy paths
end-to-end. These tests pin the branch-level behaviours that the smoke
can't reach deterministically: malformed JSON-LD handling, RTL
attribute stamping, link/date rewrite edge cases, and the per-language
state rebinding contract.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT / "scripts" / "generators"))

import build_translations as bt
from build_translations import _article, _chrome, _maps, _pages, _run, _search
from build_translations import _state as st


@pytest.fixture(autouse=True)
def _fr_bound(monkeypatch):
    """Pin the per-language state to FR for every test (an earlier
    smoke-test main() leaves the last rendered language bound), and
    run from the repo root like the CLI does."""
    monkeypatch.chdir(ROOT)
    st.bind_lang("fr")
    yield
    st.bind_lang("fr")


# ---------------------------------------------------------------------------
# _chrome: JSON-LD patch passes
# ---------------------------------------------------------------------------

BREADCRUMB = (
    '<script type="application/ld+json">'
    '{"@type":"BreadcrumbList","itemListElement":['
    '{"@type":"ListItem","position":1,"name":"Home","item":"https://sebastienrousseau.com/"},'
    '{"@type":"ListItem","position":2,"name":"Articles","item":"https://sebastienrousseau.com/articles/"},'
    '{"@type":"ListItem","position":3,"name":"Old","item":"https://sebastienrousseau.com/x/"},'
    "null]}"
    "</script>"
)


def test_swap_breadcrumb_localises_items():
    out = _chrome._swap_breadcrumb(f"<html>{BREADCRUMB}</html>", "mon-slug", "Titre FR")
    assert '"name":"Accueil"' in out
    assert '"item":"https://sebastienrousseau.com/fr/"' in out
    assert '"name":"Titre FR"' in out
    assert '"item":"https://sebastienrousseau.com/fr/mon-slug/"' in out


def test_swap_breadcrumb_home_label_follows_bound_language():
    """Regression: the Home crumb was hardcoded to French "Accueil" for
    every locale: de/ja/ar pages shipped a French breadcrumb name."""
    st.bind_lang("de")
    out = _chrome._swap_breadcrumb(f"<html>{BREADCRUMB}</html>", "mein-slug", "Titel DE")
    assert '"name":"Startseite"' in out
    assert '"name":"Accueil"' not in out


def test_swap_breadcrumb_malformed_json_warns_and_keeps_html(capsys):
    """Task-2 regression: a malformed BreadcrumbList block must leave
    the HTML byte-identical AND print a one-line stderr warning naming
    the page: silent failure is how /he/ shipped a broken breadcrumb."""
    html = (
        '<html><script type="application/ld+json">'
        '{"@type":"BreadcrumbList","itemListElement":[{oops]}'
        "</script></html>"
    )
    out = _chrome._swap_breadcrumb(html, "broken-slug", "T")
    assert out == html
    err = capsys.readouterr().err
    assert "WARNING" in err
    assert "malformed JSON-LD" in err
    assert "/fr/broken-slug/" in err
    assert err.count("\n") == 1  # one line, not a traceback


def test_swap_breadcrumb_ignores_blocks_without_breadcrumb(capsys):
    html = '<script type="application/ld+json">{"@type":"WebSite"}</script>'
    assert _chrome._swap_breadcrumb(html, "s", "t") == html
    assert capsys.readouterr().err == ""


def test_patch_jsonld_scripts_malformed_without_context_is_silent(capsys):
    html = '<script type="application/ld+json">{nope}</script>'
    out = _chrome._patch_jsonld_scripts(html, lambda node: True)
    assert out == html
    assert capsys.readouterr().err == ""


def test_patch_jsonld_scripts_non_dict_top_level_unchanged():
    html = '<script type="application/ld+json">[1,2,3]</script>'
    assert _chrome._patch_jsonld_scripts(html, lambda node: True) == html


def test_patch_jsonld_scripts_graph_nodes_are_patched():
    html = (
        '<script type="application/ld+json">'
        '{"@graph":[{"@type":"WebSite","inLanguage":"en"},"str",'
        '{"@type":"Person"}]}'
        "</script>"
    )

    def patch(node: dict) -> bool:
        if node.get("@type") == "WebSite":
            node["inLanguage"] = "fr"
            return True
        return False

    out = _chrome._patch_jsonld_scripts(html, patch)
    assert '"inLanguage":"fr"' in out


def test_patch_blogposting_jsonld_rewrites_fields():
    html = (
        '<script type="application/ld+json">'
        '{"@type":"BlogPosting","headline":"EN","description":"EN d",'
        '"inLanguage":"en-GB","url":"https://sebastienrousseau.com/x/",'
        '"mainEntityOfPage":"https://sebastienrousseau.com/x/",'
        '"isPartOf":{"@id":"https://sebastienrousseau.com/#blog"}}'
        "</script>"
    )
    out = _chrome._patch_blogposting_jsonld(
        html,
        title="T",
        description="D",
        keywords="k1, k2",
        url_fr="https://sebastienrousseau.com/fr/x/",
        banner="https://cdn/x.webp",
        banner_alt="alt",
    )
    assert '"headline":"T"' in out
    assert '"keywords":"k1, k2"' in out
    assert '"mainEntityOfPage":"https://sebastienrousseau.com/fr/x/"' in out
    assert '"inLanguage":"fr"' in out
    assert "Articles (français)" in out


def test_patch_blogposting_jsonld_dict_main_entity():
    html = (
        '<script type="application/ld+json">'
        '{"@type":"BlogPosting","mainEntityOfPage":{"@id":"https://sebastienrousseau.com/x/"}}'
        "</script>"
    )
    out = _chrome._patch_blogposting_jsonld(
        html, title="T", description="D", keywords="", url_fr="U", banner="", banner_alt=""
    )
    assert '"@id":"U"' in out


def test_localize_inlanguage_globally_walks_every_node():
    html = (
        '<script type=application/ld+json>{"@type":"WebSite","inLanguage":"en-GB",'
        '"publisher":{"inLanguage":"en-GB"},"keywords":["a"],"n":1}</script>'
    )
    out = _chrome._localize_inlanguage_globally(html, "fr")
    assert out.count('"inLanguage":"fr"') == 2


def test_localize_inlanguage_globally_skips_malformed_and_absent():
    bad = '<script type="application/ld+json">{"inLanguage": broken}</script>'
    assert _chrome._localize_inlanguage_globally(bad) == bad
    none = '<script type="application/ld+json">{"@type":"WebSite"}</script>'
    assert _chrome._localize_inlanguage_globally(none) == none


# ---------------------------------------------------------------------------
# _chrome: lang attribute, dates, links
# ---------------------------------------------------------------------------


def test_set_html_lang_fr_strips_rtl_dir():
    out = _chrome._set_html_lang('<html lang="en-GB" dir="rtl"><body></body></html>')
    assert 'lang="fr-FR"' in out
    assert 'dir="rtl"' not in out


def test_set_html_lang_rtl_language_adds_dir():
    st.bind_lang("ar")
    out = _chrome._set_html_lang('<html lang="en-GB"><body></body></html>')
    assert 'dir="rtl"' in out


def test_is_rtl_cached_per_code():
    assert st._is_rtl("ar") is True
    assert st._is_rtl("fr") is False
    st.bind_lang("he")
    assert st._is_current_rtl() is True


def test_localize_en_dates_full_short_and_year_month():
    html = "<p>May 19, 2026 and Sep 3, 2025 and November 2024</p>"
    out = _chrome.localize_en_dates(html)
    assert "19 mai 2026" in out
    assert "3 sept. 2025" in out
    assert "novembre 2024" in out


def test_translate_chrome_applies_patches_and_links():
    html = '<a href="/about/">About</a> <time>May 19, 2026</time>'
    out = _chrome.translate_chrome(html)
    assert 'href="/fr/a-propos/"' in out
    assert "19 mai 2026" in out


def test_concise_submenu_labels_translate_with_or_without_main_fragment():
    html = (
        '<li><a href="/about/index.html">Biography</a></li>'
        '<li><a href="/about/index.html#main">Biography</a></li>'
        '<li><a href="/case-studies/index.html">Case studies</a></li>'
    )
    out = _chrome.translate_chrome(html)
    assert out.count(">Biographie</a>") == 2
    assert ">Études de cas</a>" in out


def test_rewrite_static_links_variants():
    html = (
        '<a href="/privacy/">p</a> '
        '<a href="https://sebastienrousseau.com/contact/index.html">c</a> '
        '<a href="/fr/privacy/">legacy</a> '
        '<a href="/fr/articles/">same</a> '
        '<a href="/topics/payments/">t</a>'
    )
    out = _chrome.rewrite_static_links(html)
    assert 'href="/fr/confidentialite/"' in out
    assert 'href="/fr/contact/index.html"' in out
    assert out.count("confidentialite") == 2  # /privacy/ + legacy /fr/privacy/
    assert 'href="/fr/articles/"' in out
    assert 'href="/fr/sujets/payments/"' in out


def test_rewrite_static_links_keeps_a_fragment():
    out = _chrome.rewrite_static_links('<a href="/insights/index.html#checklists">c</a>')
    slug = st.STATIC_SLUG_FR["insights"]
    assert f'href="/fr/{slug}/index.html#checklists"' in out


def test_menu_pillar_links_move_into_the_locale_but_hreflang_stays():
    html = (
        '<a href="/categories/ai/index.html">a</a> <a href=/categories/infra/>b</a>'
        '<link rel="alternate" hreflang="en" href="/categories/ai/">'
    )
    out = _chrome.rewrite_static_links(html)
    assert 'href="/fr/categories/ai/index.html"' in out
    assert 'href="/fr/categories/infra/"' in out
    assert '<link rel="alternate" hreflang="en" href="/categories/ai/">' in out


def test_menu_labels_translate_through_translate_chrome():
    html = '<li class="has-sub"><a href="/insights/index.html">Insights</a></li>'
    out = _chrome.translate_chrome(html)
    assert f'<a href="/fr/{st.STATIC_SLUG_FR["insights"]}/index.html">Analyses</a>' in out


def test_localize_feed_links_absolute_and_relative():
    html = '<link href="https://sebastienrousseau.com/atom.xml"><link href="/rss.xml">'
    out = _chrome.localize_feed_links(html)
    assert 'href="/fr/atom.xml"' in out
    assert 'href="/fr/rss.xml"' in out


def test_date_today_is_iso():
    assert len(_chrome._date_today()) == 10


# ---------------------------------------------------------------------------
# _state: bind_lang contract
# ---------------------------------------------------------------------------


def test_bind_lang_rebinds_slug_maps_and_out_dir():
    st.bind_lang("de")
    assert st.LANG_CODE == "de"
    assert st.OUT.as_posix() == "public/de"
    assert st.SRC.as_posix() == "_posts/de"
    assert st.LANG_BCP47.startswith("de")
    st.bind_lang("fr")
    assert st.STATIC_SLUG_FR.get("privacy") == "confidentialite"


def test_fr_slug_falls_back_to_en():
    assert bt.fr_slug("not-a-known-slug") == "not-a-known-slug"


# ---------------------------------------------------------------------------
# _maps: EN URL canonicalisation + title/desc maps
# ---------------------------------------------------------------------------


def test_rewrite_en_urls_routes_known_article_slugs():
    en = next(iter(st.EN_TO_FR))
    fr = st.EN_TO_FR[en]
    html = f'<a href="/{en}/">x</a> <a href="https://sebastienrousseau.com/{en}/index.html">y</a>'
    out = _maps.rewrite_en_urls(html)
    assert f"/fr/{fr}/" in out


def test_rewrite_en_urls_no_known_slug_passthrough():
    html = '<a href="/totally-unknown-page/">x</a>'
    assert _maps.rewrite_en_urls(html) == html


def test_rewrite_en_urls_absorbs_an_existing_locale_prefix():
    """A link that already carries the locale prefix must not gain a second.

    The origin group is optional and the pattern unanchored, so on
    "…com/fr/<slug>" the origin matched empty right after "/fr" and the
    replacement re-added the prefix, emitting "/fr/fr/…". 103 links across
    the site 404'd on it: invisible to the internal audit, which treats an
    absolute self-link as external.
    """
    en = next(iter(st.EN_TO_FR))
    fr = st.EN_TO_FR[en]
    for href in (
        f"https://sebastienrousseau.com/fr/{en}/",
        f"/fr/{en}/",
        f"/fr/{en}/index.html",
    ):
        out = _maps.rewrite_en_urls(f'<a href="{href}">x</a>')
        assert "/fr/fr/" not in out, href
        assert f"/fr/{fr}/" in out, href


def test_rewrite_en_urls_repoints_another_locales_prefix():
    """A link to some other locale is routed to the current one, once."""
    en = next(iter(st.EN_TO_FR))
    fr = st.EN_TO_FR[en]
    out = _maps.rewrite_en_urls(f'<a href="https://sebastienrousseau.com/ar/{en}/">x</a>')
    assert f"/fr/{fr}/" in out
    assert "/ar/" not in out


def test_rewrite_en_urls_keeps_the_origin_shape():
    """Absolute stays absolute, root-relative stays root-relative."""
    en = next(iter(st.EN_TO_FR))
    absolute = _maps.rewrite_en_urls(f'<a href="https://sebastienrousseau.com/{en}/">x</a>')
    relative = _maps.rewrite_en_urls(f'<a href="/{en}/">x</a>')
    assert "https://sebastienrousseau.com/fr/" in absolute
    assert 'href="/fr/' in relative


def test_eyebrow_from_locale_tags_prefers_first_tag():
    out = _maps._eyebrow_from_locale_tags("payments, iso 20022")
    assert out  # non-empty label derived from the first tag
    assert _maps._eyebrow_from_locale_tags("") == ""


def test_eyebrow_keeps_the_translators_casing():
    out = _maps._eyebrow_from_locale_tags(
        "cryptographie post-quantique, nist ML-KEM, iso 20022, ignored fourth"
    )
    assert out == "Cryptographie post-quantique · NIST ML-KEM · ISO 20022"
    assert _maps._eyebrow_from_locale_tags("FedNow, uk") == "FedNow · UK"


def test_title_and_description_maps_cache_per_language():
    first = _maps._ensure_fr_title_map()
    assert first is _maps._ensure_fr_title_map()
    descs = _maps._ensure_fr_description_map()
    assert isinstance(descs, dict)
    st.bind_lang("fr")  # rebinding clears (in place) and lazily refills
    assert not st._FR_DESCRIPTION_MAP  # cleared until next _ensure_* call
    assert _maps._ensure_fr_title_map() is first  # same dict object, refilled
    assert first


# ---------------------------------------------------------------------------
# _search: text extraction
# ---------------------------------------------------------------------------


def test_extract_visible_text_strips_scripts_styles_comments():
    html = (
        "<main><script>x()</script><style>.a{}</style><!-- c -->"
        "<p>Hello&nbsp;<b>world</b></p></main><footer>nope</footer>"
    )
    assert _search._extract_visible_text(html) == "Hello world"


def test_extract_visible_text_without_main_uses_whole_doc():
    assert _search._extract_visible_text("<p>Body</p>") == "Body"


def test_extract_headings_skips_empty():
    html = "<main><h1>One</h1><h2> </h2><h3><span>Two</span></h3></main>"
    assert _search._extract_headings(html) == ["One", "Two"]


def test_build_fr_search_index_missing_out_dir(monkeypatch):
    monkeypatch.setattr(st, "OUT", Path("public/__no-such-lang__"))
    assert _search._build_fr_search_index() == []


# ---------------------------------------------------------------------------
# _run: driver edge cases
# ---------------------------------------------------------------------------


def test_render_one_lang_missing_posts_dir(monkeypatch, capsys):
    real_bind = st.bind_lang

    def bind_then_point_away(code: str) -> None:
        real_bind(code)
        st.SRC = Path("_posts/__no-such-lang__")

    monkeypatch.setattr(st, "bind_lang", bind_then_point_away)
    assert _run._render_one_lang("fr") == 0
    assert "nothing to do" in capsys.readouterr().out


def test_render_translation_returns_none_without_en_shell():
    fm = {"title": "T", "description": "D", "date": "May 19, 2026"}
    assert _article.render_translation("9999-01-01-no-such-article", fm, "Body.") is None


def _render_with_shell(tmp_path, monkeypatch, fm):
    shell = tmp_path / "2026-01-01-slug" / "index.html"
    shell.parent.mkdir()
    shell.write_text(
        '<html lang="en-GB"><head><title>EN</title>'
        '<meta property="og:title" content="EN"></head>'
        "<body><main>x</main></body></html>",
        encoding="utf-8",
    )
    monkeypatch.setattr(st, "PUBLIC", tmp_path)
    st.bind_lang("fr")
    html = _article.render_translation("2026-01-01-slug", fm, "Corps.")
    return re.search(r"<title>(.*?)</title>", html).group(1)


def test_render_translation_title_prefers_seo_title(tmp_path, monkeypatch):
    fm = {"title": "Un long titre", "seo_title": "Titre court", "description": "D"}
    assert _render_with_shell(tmp_path, monkeypatch, fm) == "Titre court"


def test_render_translation_title_falls_back_to_title_and_site(tmp_path, monkeypatch):
    fm = {"title": "Un titre", "description": "D"}
    assert _render_with_shell(tmp_path, monkeypatch, fm).startswith("Un titre ")


REPORT_SHELL = (
    '<!DOCTYPE html><html lang="en-GB"><head><title>T</title></head><body>'
    '<main id="main" class="content ap-section"> <div class="wrap report-wrap">'
    '<article class="report-article"><p>English body.</p></article></div></main>'
    "</body></html>"
)


@pytest.mark.parametrize("wrapped", [True, False])
def test_render_translation_keeps_the_report_article(tmp_path, monkeypatch, wrapped):
    # The English report layout wraps the body in article.report-article, and
    # the article spacing rules hang off it: a translation must keep it.
    slug = "2026-01-01-report"
    shell = (
        REPORT_SHELL
        if wrapped
        else REPORT_SHELL.replace('<article class="report-article">', "").replace("</article>", "")
    )
    (tmp_path / slug).mkdir()
    (tmp_path / slug / "index.html").write_text(shell, encoding="utf-8")
    monkeypatch.setattr(st, "PUBLIC", tmp_path)
    fm = {"title": "Titre", "description": "Description.", "date": "May 19, 2026"}
    out = _article.render_translation(slug, fm, "Corps de l'article.")
    assert out is not None
    assert "English body." not in out
    assert ('<article class="report-article">' in out) is wrapped
    if wrapped:
        start = out.index('<article class="report-article">')
        assert out.index("Corps de l", start) < out.index("</article>", start)


def test_render_one_lang_legacy_en_stem_and_unrenderable_post(tmp_path, monkeypatch):
    # A dated post whose stem is NOT in FR_TO_EN takes the legacy
    # EN-slug branch; render_translation returning None skips the page.
    src = tmp_path / "_posts" / "fr"
    src.mkdir(parents=True)
    (src / "2026-01-01-not-in-slug-map.md").write_text(
        '---\ntitle: "Legacy"\n---\nBody\n', encoding="utf-8"
    )
    out = tmp_path / "public" / "fr"
    out.mkdir(parents=True)
    real_bind = st.bind_lang

    def bind_then_repoint(code: str) -> None:
        real_bind(code)
        st.SRC = src
        st.OUT = out

    monkeypatch.setattr(st, "bind_lang", bind_then_repoint)
    monkeypatch.setattr(_run, "render_translation", lambda en, fm, body: None)
    monkeypatch.setattr(_run, "render_home", lambda: None)
    monkeypatch.setattr(_run, "write_static_translations", lambda: 0)
    monkeypatch.setattr(_run, "_build_fr_search_index", lambda: [])
    assert _run._render_one_lang("fr") == 0
    assert (out / "search-index.json").is_file()


def test_render_static_translation_unknown_slug_returns_none():
    assert bt.render_static_translation("__not-a-static-page__") is None


# ---------------------------------------------------------------------------
# _article: lead / takeaway derivation edge cases
# ---------------------------------------------------------------------------


def test_french_lead_fallback_empty_and_nonempty():
    assert _article._french_lead_fallback("") == ""
    out = _article._french_lead_fallback("Une description.")
    assert "TL;DR" in out
    assert "Une description." in out


def test_collect_paragraph_skips_and_breaks_on_link_definitions():
    # Leading link-definition is skipped; one inside a paragraph ends it.
    lines = ["[1]: https://example.com", "Première phrase.", "[2]: https://example.org", "Suite."]
    assert _article._collect_paragraph(lines, 0) == ["Première phrase."]


def test_collect_paragraph_ends_at_a_list():
    lines = ["- intro bullet", "Première phrase.", "- puce", "Suite."]
    assert _article._collect_paragraph(lines, 0) == ["Première phrase."]


def test_collect_paragraph_breaks_on_a_list_item():
    # A list item skipped before the paragraph, and one after it ends it.
    lines = ["- intro bullet", "Première phrase.", "* puce", "Suite."]
    assert _article._collect_paragraph(lines, 0) == ["Première phrase."]


def test_collect_paragraph_breaks_on_a_heading_or_a_list_after_text():
    # A heading or a list item right after text ends the paragraph; one
    # before any text is skipped. Do not rely on a post happening to do so.
    lines = ["## Titre", "Première phrase.", "## Suite"]
    assert _article._collect_paragraph(lines, 0) == ["Première phrase."]
    lines = ["- point", "Première phrase.", "- autre point"]
    assert _article._collect_paragraph(lines, 0) == ["Première phrase."]


def test_french_body_uses_shell_lead_when_no_takeaways():
    out = _article._french_body("<p>corps</p>", "desc", "<aside>EN LEAD</aside>", "", body_md="")
    assert "EN LEAD" in out
    # And the fallback path when no shell lead either:
    out2 = _article._french_body("<p>corps</p>", "desc", "", "", body_md="")
    assert "TL;DR" in out2


def test_strip_postbuild_furniture_removes_en_crumb_trail_from_shell():
    """The CI smoke re-renders locale pages from already-postbuilt EN
    shells; the visible EN breadcrumb nav must be stripped so the
    follow-up postbuild run re-injects a localized trail (its
    idempotency gate would otherwise keep the English one)."""
    shell = (
        '<body><nav class="crumbs" aria-label="Breadcrumb"><ol>'
        '<li><a href="/">Home</a></li></ol></nav>'
        '<section class="ap-hero"><h1>T</h1></section></body>'
    )
    out = _article._strip_postbuild_furniture(shell)
    assert 'class="crumbs"' not in out
    assert out == '<body><section class="ap-hero"><h1>T</h1></section></body>'
    # No-op on shells that never had a trail (pre-postbuild builds).
    assert _article._strip_postbuild_furniture(out) == out


def test_strip_postbuild_furniture_removes_en_ws2_components():
    """WS2 added 4 more postbuild-injected blocks that must NOT leak
    into the 27 locale trees: the FT eyebrow above the hero h1, the
    ``.deck`` class on the existing ``<p class="sub">``, the share
    rail at the top of main, and the byline strap before ``</main>``.
    Each gets stripped so postbuild re-runs with locale-correct
    labels.json strings on the localized shell."""
    shell = (
        "<body>"
        '<section class="ap-hero">'
        '<p class="eyebrow">AI</p>'
        "<h1>T</h1>"
        '<p class="sub deck">Standfirst.</p>'
        "</section>"
        '<main id="main"><div class="wrap">'
        '<nav class="share-rail share-rail--sticky" aria-label="Share">'
        '<ul><li><a href="https://twitter.com/intent/tweet?text=...">X</a></li></ul>'
        "</nav>"
        "<p>body</p>"
        '<p class="byline-strap" aria-label="Byline">'
        '<a href="/about/index.html">SEBASTIEN ROUSSEAU</a>'
        ' <span class="sep">·</span> <span>FOUNDER · ENGINEER</span></p>'
        "</div></main>"
        "</body>"
    )
    out = _article._strip_postbuild_furniture(shell)
    assert 'class="eyebrow"' not in out
    assert 'class="sub deck"' not in out
    assert '<p class="sub">' in out  # deck demoted, not removed
    assert 'class="share-rail' not in out
    assert 'class="byline-strap"' not in out
    # Idempotent: second pass produces the same byte stream.
    assert _article._strip_postbuild_furniture(out) == out


def test_derive_fr_takeaways_h2_then_h3():
    md = (
        "## Introduction\n\nGeneric: skipped.\n\n"
        "## Vrai sujet\n\nPremière **phrase** du sujet. Deuxième.\n\n"
        "### Sous-sujet\n\nDétail [lien](https://x) ici.\n"
    )
    out = _article._derive_fr_takeaways(md)
    assert ("Vrai sujet", "Première phrase du sujet.") in out
    assert any(h == "Sous-sujet" for h, _ in out)


# ---------------------------------------------------------------------------
# _maps: empty-state and miss branches
# ---------------------------------------------------------------------------


def test_build_en_url_rewriter_empty_map(monkeypatch):
    monkeypatch.setattr(st, "EN_TO_FR", {})
    assert _maps._build_en_url_rewriter().search("/anything/") is None


def test_map_builders_with_missing_src_dir(monkeypatch):
    monkeypatch.setattr(st, "SRC", Path("_posts/__no-such-lang__"))
    assert _maps._build_fr_title_map() == {}
    assert _maps._build_fr_description_map() == {}
    assert _maps._build_fr_excerpt_map() == {}
    assert _maps._build_fr_eyebrow_map() == {}


def test_eyebrow_map_falls_back_to_keywords_without_tags(tmp_path, monkeypatch):
    # The EN card eyebrow comes from the first three keywords when a post
    # has no tags; a FR post with keywords only must still get a FR one.
    (tmp_path / "2026-01-01-mots-cles.md").write_text(
        '---\nkeywords: "ingénierie agentique, banques, IA, extra"\n---\nx\n',
        encoding="utf-8",
    )
    (tmp_path / "2026-01-02-etiquettes.md").write_text(
        '---\ntags: "paiements, ISO 20022"\nkeywords: "ignored"\n---\nx\n',
        encoding="utf-8",
    )
    monkeypatch.setattr(st, "SRC", tmp_path)
    monkeypatch.setattr(st, "FR_TO_EN", {})
    assert _maps._build_fr_eyebrow_map() == {
        "2026-01-01-mots-cles": "Ingénierie agentique · Banques · IA",
        "2026-01-02-etiquettes": "Paiements · ISO 20022",
    }


def test_en_subst_passes_with_no_posts(tmp_path, monkeypatch):
    # No _posts/ in cwd → empty desc/title tables → passthrough branches.
    monkeypatch.chdir(tmp_path)
    st.bind_lang("fr")  # clear the lazy caches
    html = "<p>untouched</p>"
    assert _maps.rewrite_en_descs_in_text(html) == html
    assert _maps.rewrite_en_titles_in_text(html) == html
    st.bind_lang("fr")


def test_en_subst_passes_skip_posts_without_fields(tmp_path, monkeypatch):
    posts = tmp_path / "_posts"
    posts.mkdir()
    (posts / "2026-01-01-no-fields.md").write_text("---\nlayout: post\n---\nbody\n")
    monkeypatch.chdir(tmp_path)
    st.bind_lang("fr")
    html = "<p>untouched</p>"
    assert _maps.rewrite_en_descs_in_text(html) == html
    assert _maps.rewrite_en_titles_in_text(html) == html
    st.bind_lang("fr")


def test_en_subst_passes_skip_posts_without_fr_mapping(tmp_path, monkeypatch):
    # EN post has title + description but no FR counterpart exists, so
    # the FR lookup misses and the post is skipped from both maps.
    posts = tmp_path / "_posts"
    posts.mkdir()
    (posts / "2026-01-01-unmapped.md").write_text(
        '---\ntitle: "Unmapped Title"\ndescription: "Unmapped desc"\n---\nbody\n',
        encoding="utf-8",
    )
    monkeypatch.chdir(tmp_path)
    st.bind_lang("fr")  # clear the lazy caches
    html = "<p>untouched</p>"
    assert _maps.rewrite_en_descs_in_text(html) == html
    assert _maps.rewrite_en_titles_in_text(html) == html
    st.bind_lang("fr")


def test_rewrite_fr_link_titles_missing_title_passthrough(monkeypatch):
    fr = next(iter(st.FR_TO_EN))
    html = f'<a href="/fr/{fr}/" title="EN">x</a>'
    # Non-empty title map that lacks this article → return-original branch.
    st._FR_TITLE_MAP.clear()
    st._FR_TITLE_MAP["__sentinel__"] = "x"
    try:
        assert _maps.rewrite_fr_link_titles(html) == html
    finally:
        st._FR_TITLE_MAP.clear()


def test_rewrite_newsroom_card_unknown_slug_passthrough():
    # Slug matches the href grammar but has no EN counterpart.
    html = (
        '<article class="newsroom-card"><a href="/fr/zz-unknown-slug/">x</a>'
        '<h3><a href="/fr/zz-unknown-slug/">T</a></h3></article>'
    )
    assert _maps.rewrite_newsroom_card_titles(html) == html
    # And a card with no article href at all.
    no_href = '<article class="newsroom-card"><p>no link</p></article>'
    assert _maps.rewrite_newsroom_card_titles(no_href) == no_href


def test_rewrite_related_card_unknown_and_untitled_slugs():
    unknown = '<article class="related-card"><a href="/fr/zz-unknown-slug/">x</a></article>'
    assert _maps.rewrite_related_card_titles(unknown) == unknown
    fr = next(iter(st.FR_TO_EN))
    known = f'<article class="related-card"><a href="/fr/{fr}/">x</a></article>'
    st._FR_TITLE_MAP.clear()
    st._FR_TITLE_MAP["__sentinel__"] = "x"
    try:
        assert _maps.rewrite_related_card_titles(known) == known
    finally:
        st._FR_TITLE_MAP.clear()


# ---------------------------------------------------------------------------
# _pages: shell-missing and JSON-LD branches
# ---------------------------------------------------------------------------


def test_render_home_without_shell(monkeypatch, tmp_path):
    monkeypatch.setattr(st, "PUBLIC", tmp_path)
    assert bt.render_home() is None


HOME_SHELL = (
    '<html lang="en-GB"><head><title>EN</title>'
    '<script type="application/ld+json">'
    '{"@graph":[{"@type":"WebSite","url":"https://sebastienrousseau.com/",'
    '"name":"EN","description":"EN d","inLanguage":"en-GB"},'
    '{"@type":"WebPage","url":"https://sebastienrousseau.com/",'
    '"name":"EN","description":"EN d","inLanguage":"en-GB"}]}'
    "</script></head><body><main></main></body></html>"
)


def test_render_home_patches_website_and_webpage_jsonld(monkeypatch, tmp_path):
    shell = HOME_SHELL.replace(
        "<main></main>",
        '<main><img class="feat-bg" src="/photo.webp" alt="London at dusk"></main>',
    )
    (tmp_path / "index.html").write_text(shell)
    monkeypatch.setattr(st, "PUBLIC", tmp_path)
    out = bt.render_home()
    assert out is not None
    assert '<img class="feat-bg" src="/photo.webp" alt="">' in out
    assert '"url":"https://sebastienrousseau.com/fr/"' in out
    assert out.count('"inLanguage":"fr"') == 2
    # render_home no longer emits its own hreflang block: the canonical
    # full 35-locale reciprocal set is added by the postbuild hreflang
    # pass. Emitting a 3-entry en/self/x-default block here duplicated
    # those three on every localized home (see _pages.render_home).
    assert 'hreflang="x-default"' not in out


STATIC_SHELL = (
    '<html lang="en-GB"><head><title>EN</title>'
    '<script type="application/ld+json">'
    '{"@type":"BreadcrumbList","itemListElement":['
    '{"@type":"ListItem","position":1,"name":"Home","item":"https://sebastienrousseau.com/"},'
    '{"@type":"ListItem","position":2,"name":"About","item":"https://sebastienrousseau.com/about/"},'
    "null]}"
    "</script></head><body><main></main></body></html>"
)


def test_render_static_translation_breadcrumb_with_non_dict_item(monkeypatch, tmp_path):
    (tmp_path / "about").mkdir()
    (tmp_path / "about" / "index.html").write_text(STATIC_SHELL)
    monkeypatch.setattr(st, "PUBLIC", tmp_path)
    out = bt.render_static_translation("about")
    assert out is not None
    assert '"name":"Accueil"' in out
    assert "null" in out  # the non-dict item is preserved untouched


def test_write_static_translations_topic_subpages(monkeypatch, tmp_path, capsys):
    topics = tmp_path / "topics"
    (topics / "empty-topic").mkdir(parents=True)  # no index.html → skipped
    (topics / "some-topic").mkdir()
    (topics / "some-topic" / "index.html").write_text(
        '<html lang="en-GB"><head><title>EN</title>'
        '<script type="application/ld+json">'
        '{"@type":"BreadcrumbList","itemListElement":[null,'
        '{"@type":"ListItem","position":1,"name":"Home","item":"https://sebastienrousseau.com/"},'
        '{"@type":"ListItem","position":2,"name":"Topics","item":"https://sebastienrousseau.com/topics/"},'
        '{"@type":"ListItem","position":3,"name":"Some Topic","item":"https://sebastienrousseau.com/topics/some-topic/"}]}'
        "</script></head><body><main><h1>Some Topic</h1></main></body></html>"
    )
    (topics / "stray-file.txt").write_text("not a dir")
    monkeypatch.setattr(st, "PUBLIC", tmp_path)
    monkeypatch.setattr(st, "OUT", tmp_path / "fr")
    n = bt.write_static_translations()
    assert n == 1  # only the topic sub-page with a shell got written
    rendered = (tmp_path / "fr" / "sujets" / "some-topic" / "index.html").read_text()
    assert '"name":"Sujets"' in rendered
    assert "skip static" in capsys.readouterr().out


# ---------------------------------------------------------------------------
# _chrome: breadcrumb items not a list
# ---------------------------------------------------------------------------


def test_swap_breadcrumb_item_list_not_a_list():
    html = (
        '<script type="application/ld+json">'
        '{"@type":"BreadcrumbList","itemListElement":"oops"}'
        "</script>"
    )
    assert _chrome._swap_breadcrumb(html, "s", "t") == html


# ---------------------------------------------------------------------------
# _run: skip-no-title branch
# ---------------------------------------------------------------------------


def test_render_one_lang_skips_posts_without_title(monkeypatch, tmp_path, capsys):
    src = tmp_path / "_posts" / "fr"
    src.mkdir(parents=True)
    (tmp_path / "out").mkdir()  # the driver assumes OUT exists (build.sh order)
    (src / "2026-01-01-untitled.md").write_text("---\nlayout: post\n---\nbody\n")
    (src / "not-dated.md").write_text('---\ntitle: "x"\n---\nbody\n')
    real_bind = st.bind_lang

    def bind_then_redirect(code: str) -> None:
        real_bind(code)
        st.SRC = src
        st.OUT = tmp_path / "out"
        st.PUBLIC = tmp_path  # no EN shells → home/static all skip

    monkeypatch.setattr(st, "bind_lang", bind_then_redirect)
    monkeypatch.setattr(st, "PUBLIC", tmp_path)
    written = _run._render_one_lang("fr")
    out = capsys.readouterr().out
    assert "skip 2026-01-01-untitled: no title" in out
    assert written == 0
    assert (tmp_path / "out" / "search-index.json").is_file()


def test_main_module_entrypoint_importable():
    import importlib

    mod = importlib.import_module("build_translations.__main__")
    assert callable(mod.main)


# ---------------------------------------------------------------------------
# Package surface: the smoke-test import contract
# ---------------------------------------------------------------------------


def test_public_api_names_resolve():
    for name in (
        "parse_frontmatter",
        "render_translation",
        "fr_slug",
        "render_static_translation",
        "render_home",
        "main",
    ):
        assert callable(getattr(bt, name)), name


def test_parse_frontmatter_is_canonical():
    import _frontmatter

    assert bt.parse_frontmatter is _frontmatter.parse_frontmatter


# ---------------------------------------------------------------------------
# Curated bodies and story heroes on static pages
# ---------------------------------------------------------------------------


def test_static_body_swaps_main_without_a_wrap_div():
    shell = '<main id="main" class="content"><div class="speaking-page">EN</div></main>'
    out = _pages._replace_static_main_body(shell, "<p>FR</p>")
    assert out == '<main id="main" class="content"><p>FR</p></main>'


def test_static_body_swaps_only_the_wrap_when_present():
    shell = '<main><div class="wrap">EN</div></main>'
    assert (
        _pages._replace_static_main_body(shell, "FR") == '<main><div class="wrap">FR</div></main>'
    )


STORY_HERO = (
    '<section class="story-hero"><img class="story-hero-img" src="x.webp" alt="EN alt" '
    'loading="eager"><div class="story-hero-inner"><h1>EN title.</h1>'
    '<p class="story-hero-sub">EN sub.</p></div></section>'
)


def test_story_hero_is_localised_from_config():
    cfg = {"h1": "Titre & co.", "hero_sub": "Sous-titre.", "hero_alt": 'Vue "aérienne"'}
    out = _pages._retitle_story_hero(STORY_HERO, cfg)
    assert "<h1>Titre &amp; co.</h1>" in out
    assert '<p class="story-hero-sub">Sous-titre.</p>' in out
    assert 'alt="Vue &quot;aérienne&quot;"' in out
    assert "EN" not in out


def test_story_hero_without_config_keys_is_unchanged():
    assert _pages._retitle_story_hero(STORY_HERO, {"title": "T"}) == STORY_HERO


def test_curated_body_links_to_en_articles_are_localised(monkeypatch, tmp_path):
    en = next(iter(st.EN_TO_FR))
    (tmp_path / "about").mkdir()
    (tmp_path / "about" / "index.html").write_text(
        '<html lang="en-GB"><head><title>EN</title></head><body>'
        '<main><div class="wrap">EN</div></main></body></html>'
    )
    monkeypatch.setattr(st, "PUBLIC", tmp_path)
    monkeypatch.setitem(st.STATIC_BODIES_FR, "about", f'<a href="/{en}/">x</a>')
    out = bt.render_static_translation("about")
    assert f'href="/fr/{st.EN_TO_FR[en]}/' in out
    assert f'href="/{en}/"' not in out


def test_legal_page_h1_prefers_the_configured_heading():
    shell = '<section class="ap-hero"><h1>Glossary</h1></section>'
    cfg = {"title": "Glossaire : sebastienrousseau.com", "description": "d", "h1": "Glossaire"}
    out = _pages._retitle_static_shell(shell, "glossary", cfg, "https://x/fr/glossaire/")
    assert "<h1>Glossaire</h1>" in out


@pytest.mark.parametrize(
    ("slug", "english", "cfg", "expected"),
    [
        ("contact", "Let's talk.", {"title": "Contact", "h1": "Parlons-en."}, "Parlons-en."),
        ("accessibility", "Accessibility Statement", {"title": "Accessibilité"}, "Accessibilité"),
    ],
)
def test_contact_and_accessibility_hero_h1_is_localised(slug, english, cfg, expected):
    shell = f'<section class="ap-hero"><h1>{english}</h1></section>'
    out = _pages._retitle_static_shell(shell, slug, {"description": "d", **cfg}, "https://x/")
    assert f"<h1>{expected}</h1>" in out


APP_TITLE = '<meta name="apple-mobile-web-app-title" content="Search">'


@pytest.mark.parametrize(
    ("cfg", "expected"),
    [
        ({"title": "Rechercher : sebastienrousseau.com"}, "Rechercher"),
        ({"title": "À propos \u2014 Sebastien Rousseau"}, "À propos"),
        ({"title": "Suite ISO 20022 MCP : documentation", "h1": "Documentation."}, "Documentation"),
    ],
)
def test_app_title_is_the_localised_short_title(cfg, expected):
    out = _pages._retitle_app_title(APP_TITLE, cfg)
    assert out == f'<meta name="apple-mobile-web-app-title" content="{expected}">'


def test_static_link_to_a_page_this_language_lacks_stays_english(monkeypatch):
    monkeypatch.delitem(st.STATIC_SLUG_FR, "glossary")
    out = _chrome.rewrite_static_links('<a href="/glossary/">g</a> <a href="/about/">a</a>')
    assert 'href="/glossary/"' in out
    assert f'href="/fr/{st.STATIC_SLUG_FR["about"]}/"' in out


def test_topics_hub_uses_current_translated_taxonomy():
    import build_topics

    _, hub = build_topics.render_hub(
        '<html><main><div class="wrap report-wrap">OLD</div></main></html>'
    )
    out = _pages._localise_topics_hub(hub)
    assert "Finance ouverte et identité numérique" in out
    assert "Sciences et culture" in out
    assert "Articles dans les sujets" in out
    assert "Four pillars" not in out
    assert 'href="/topics/open-finance-digital-identity/index.html"' in out


def test_topic_subpage_breadcrumb_uses_bound_language():
    st.bind_lang("de")
    shell = (
        "<html><head><title>Old</title></head><body>"
        '<nav aria-label="Breadcrumb" class="topic-breadcrumb">old</nav>'
        '<h1>Old</h1><p class="topic-lede">Old</p></body></html>'
    )
    out = _pages._render_topic_subpage_fr("physical-ai-robotics", shell)
    assert "Startseite" in out
    assert st.I18N_FR["Topics"] in out
    assert "Accueil" not in out
    assert "Sujets" not in out


def test_all_locales_have_labels_for_current_topic_taxonomy():
    import _lang_registry
    import build_topics

    for language in _lang_registry.LANGUAGES:
        if language.code == "en":
            continue
        cfg = _lang_registry.load_topics(language.code)
        assert set(build_topics.TOPICS) <= set(cfg), language.code
        assert len(cfg["_pillars"]) == len(build_topics.PILLARS), language.code
        assert all(cfg[slug]["title"] and cfg[slug]["lede"] for slug in build_topics.TOPICS)


def test_offer_link_labels_translate_in_every_locale():
    import _lang_registry

    source = (
        '<span class="link-label">Explore the ISO 20022 libraries</span>'
        '<span class="link-label">See the post-quantum primitives</span>'
        '<span class="link-label">View the tooling</span>'
    )
    for language in _lang_registry.LANGUAGES:
        if language.code == "en":
            continue
        st.bind_lang(language.code)
        result = source
        for pattern, replacement in st._HOME_FR_COMPILED:
            result = pattern.sub(replacement, result)
        assert "Explore the ISO 20022 libraries" not in result, language.code
        assert "See the post-quantum primitives" not in result, language.code
        assert "View the tooling" not in result, language.code


def test_mcp_docs_link_the_glossary_in_every_active_locale():
    import _lang_registry

    en = (Path(__file__).resolve().parents[2] / "_posts" / "iso20022-mcp-docs.md").read_text()
    assert '<a href="/glossary/index.html">glossary</a>' in en
    for lang in _lang_registry.active():
        if lang.code != "en":
            body = _lang_registry.load_static_bodies(lang.code)["iso20022-mcp-docs"]
            assert '<p class="docs-glossary">' in body, lang.code
            assert '<a href="/glossary/index.html">' in body, lang.code


def test_insights_hub_is_localised_with_its_own_heading():
    import _lang_registry

    for lang in _lang_registry.active():
        if lang.code == "en":
            continue
        cfg = _lang_registry.load_static_pages(lang.code)["insights"]
        assert 140 <= len(cfg["description"]) <= 160 or lang.code == "ja", lang.code
        body = _lang_registry.load_static_bodies(lang.code)["insights"]
        for anchor in ('id="checklists"', 'id="newsletter"', 'id="insights-newsletter-email"'):
            assert anchor in body, (lang.code, anchor)
        assert _lang_registry.load_slugs(lang.code)["static"]["insights"]
    shell = '<section class="ap-hero"><h1>Insights</h1></section><p class="sub">x</p>'
    cfg = st.STATIC_PAGES_FR["insights"]
    out = _pages._retitle_static_shell(shell, "insights", cfg, "https://x/fr/analyses/")
    assert "<h1>Analyses</h1>" in out


def test_french_body_drops_a_legacy_lead_aside():
    # Some translated sources still carry the old hand-written
    # <aside class="lead"> summary; the page builds its own post-lead, so
    # keeping the old one shows the summary twice.
    body = '<aside class="lead" aria-label="En bref"><p>Ancien résumé.</p></aside><p>Corps.</p>'
    out = _article._french_body(body, "Description.", "", "", body_md="")
    assert "Ancien résumé" not in out
    assert "<p>Corps.</p>" in out
    assert out.count('class="post-lead"') == 1


# ---------------------------------------------------------------------------
# _article: hand-written leads
# ---------------------------------------------------------------------------

_WRITTEN_LEAD = (
    '<aside class="post-lead" aria-label="Résumé">\n'
    '<p class="post-lead-tldr"><strong>En bref.</strong> Résumé écrit à la main.</p>\n'
    "</aside>"
)


@pytest.mark.parametrize(
    ("marker", "kept"), [("<!-- lead-start: manual -->", True), ("<!-- lead-start -->", False)]
)
def test_french_body_keeps_only_a_marked_lead(marker, kept):
    """A lead marked manual is published as written; an unmarked one is rebuilt."""
    body_md = (
        f"# Titre\n\n{marker}\n{_WRITTEN_LEAD}\n<!-- lead-end -->\n\n## Contexte\n\nUne phrase.\n"
    )
    out = _article._french_body(
        _article.render_markdown(body_md), "La description.", "", "", body_md=body_md
    )
    assert out.count('class="post-lead"') == 1
    assert ("Résumé écrit à la main." in out) is kept
    assert ("La description." in out) is not kept


def test_french_body_rebuilds_the_lead_when_a_marker_has_no_aside():
    body_md = "<!-- lead-start: manual -->\n\n## Contexte\n\nUne phrase.\n"
    out = _article._french_body(
        _article.render_markdown(body_md), "La description.", "", "", body_md=body_md
    )
    assert "La description." in out


def test_every_marked_translation_publishes_its_written_lead():
    """Corpus guard: each marked lead reaches the page, with links in its own language."""
    checked = 0
    for code in ("fr", "de", "es", "ja"):
        st.bind_lang(code)
        for post in sorted((ROOT / "_posts" / code).glob("20*.md")):
            _fm, body_md = _article_source(post)
            if not _article._MANUAL_LEAD_RE.search(body_md):
                continue
            out = _article._french_body(
                _maps.rewrite_en_urls(_article.render_markdown(body_md)), "D", "", "", body_md
            )
            lead = _article._LEAD_ASIDE_RE.findall(out)
            assert len(lead) == 1, post
            assert _words(lead[0]) == _words(_article._LEAD_ASIDE_RE.search(body_md)[0]), post
            assert not re.search(r'href="(?:https://sebastienrousseau\.com)?/20\d\d-', lead[0]), (
                post
            )
            checked += 1
    assert checked >= 200


def _article_source(post: Path) -> tuple[dict[str, str], str]:
    return _maps.parse_frontmatter(post.read_text(encoding="utf-8"))


def _words(fragment: str) -> str:
    return re.sub(r"\s+", "", re.sub(r"<[^>]+>", "", fragment))
