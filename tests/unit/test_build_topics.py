# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Unit coverage for build_topics — Phase 1.3.

build_topics.py generates the /topics/ hub + per-topic cluster pages. It was
largely untested. Cover the pure date/field/card-render/shell-surgery helpers.
"""

from __future__ import annotations

import re

import build_topics as bt

# --- _field ----------------------------------------------------------------


def test_field_default_on_missing_or_empty() -> None:
    assert bt._field({"a": "x"}, "a") == "x"
    assert bt._field({}, "a", "def") == "def"
    assert bt._field({"a": ""}, "a", "def") == "def"  # empty → default


# --- _format_date ----------------------------------------------------------


def test_format_date_various_inputs() -> None:
    assert bt._format_date("Jun 29, 2026") == "2026-06-29"
    assert bt._format_date("June 29, 2026") == "2026-06-29"
    assert bt._format_date("2026-06-29") == "2026-06-29"


def test_format_date_passthrough_unparseable() -> None:
    assert bt._format_date("not a date") == "not a date"


# --- _human_date -----------------------------------------------------------


def test_human_date_formats_iso() -> None:
    assert bt._human_date("2026-06-29") == "Jun 29, 2026"


def test_human_date_passthrough_on_bad_input() -> None:
    assert bt._human_date("2026/06/29") == "2026/06/29"


# --- render_card -----------------------------------------------------------


def test_render_card_structure_and_escaping() -> None:
    fm = {
        "title": "Quantum & <Risk>",
        "description": "A <deck>",
        "keywords": "post-quantum, cryptography, banking, extra",
        "date": "2026-06-29",
        "banner": "https://cdn/b.webp",
    }
    out = bt.render_card("2026-06-29-x", fm)
    assert 'href="/2026-06-29-x/index.html"' in out
    assert "Quantum &amp; &lt;Risk&gt;" in out  # title escaped
    assert "A &lt;deck&gt;" in out  # desc escaped
    assert '<time datetime="2026-06-29">Jun 29, 2026</time>' in out
    # eyebrow = first 3 keywords, title-cased, ' · '-joined
    assert "Post-Quantum · Cryptography · Banking" in out
    assert "extra" not in out.split("newsroom-eyebrow")[1][:80]  # 4th keyword dropped


# --- _swap_main_body -------------------------------------------------------


def test_swap_main_body_wrap_div() -> None:
    shell = '<html><main class="m"><div class="wrap report-wrap">OLD</div></main></html>'
    out = bt._swap_main_body(shell, "NEW")
    assert "OLD" not in out
    assert '<div class="wrap report-wrap">NEW</div>' in out


# --- _strip_extra_jsonld ---------------------------------------------------


def test_strip_extra_jsonld_removes_itemlist_only() -> None:
    shell = (
        '<script type="application/ld+json">{"@type":"ItemList","itemListElement":[]}</script>'
        '<script type="application/ld+json">{"@type":"WebPage"}</script>'
    )
    out = bt._strip_extra_jsonld(shell)
    assert "ItemList" not in out  # ItemList block stripped
    assert "WebPage" in out  # other JSON-LD preserved


def test_strip_extra_jsonld_noop_without_blocks() -> None:
    assert bt._strip_extra_jsonld("<html>no jsonld</html>") == "<html>no jsonld</html>"


def test_every_dated_article_has_a_valid_topic() -> None:
    dated = {p.stem for p in bt.POSTS.glob("????-??-??-*.md")}
    assigned = {slug for spec in bt.TOPICS.values() for slug in spec["slugs"]}
    assert dated <= assigned
    assert assigned <= dated
    assert all(key in bt.TOPICS for key in bt._discover_frontmatter_topic_assignments())


def test_hub_groups_every_topic_once_and_counts_unique_articles() -> None:
    grouped = [slug for pillar in bt.PILLARS for slug in pillar["topics"]]
    assert len(grouped) == len(set(grouped))
    assert set(grouped) == set(bt.TOPICS)
    count = len({slug for spec in bt.TOPICS.values() for slug in spec["slugs"]})
    _, hub = bt.render_hub('<html><main><div class="wrap report-wrap">OLD</div></main></html>')
    assert (
        f'<span class="kpi-cell-value">{count}</span><span class="kpi-cell-label">Articles in topics</span>'
        in hub
    )


def test_topic_photographs_are_distinct_cdn_images() -> None:
    import re

    banners = [str(spec["banner"]) for spec in bt.TOPICS.values()]
    assert all(
        url.startswith("https://cloudcdn.pro/stocks/images/") and url.endswith(".webp")
        for url in banners
    )
    originals = [re.sub(r"-(?:320|640|1200|1920)(?=\.webp$)", "", url) for url in banners]
    assert len(originals) == len(set(originals))


def test_topic_image_link_is_hidden_and_the_heading_names_the_card() -> None:
    # HTML_CodeSniffer (pa11y H30.2) rejects a link whose only content is
    # an image with empty alt, even when the link has an aria-label.
    card = bt._render_topic_card("quantum-computing-science")
    media = re.search(r'<a class="newsroom-card-media"[^>]*>', card).group(0)
    assert 'aria-hidden="true"' in media
    assert 'tabindex="-1"' in media
    assert "aria-label" not in media
    assert 'alt=""' in card
    assert re.search(r"<h3><a [^>]*>Quantum Computing &amp; Science</a></h3>", card)


def test_corrected_topics_do_not_misclassify_science_and_culture() -> None:
    nuclear = "2026-09-15-two-nuclear-clocks-vienna-and-beijing-haven-t-beaten-atomic-clocks-yet"
    robot = "2026-10-13-moving-past-moores-law-in-memory-compute-edge-robotics"
    assert nuclear in bt.TOPICS["quantum-computing-science"]["slugs"]
    assert nuclear not in bt.TOPICS["post-quantum-cryptography"]["slugs"]
    assert robot in bt.TOPICS["physical-ai-robotics"]["slugs"]
    assert robot not in bt.TOPICS["cloud-native-banking"]["slugs"]
    assert robot not in bt.TOPICS["applied-ai-banking"]["slugs"]


def test_music_article_tags_do_not_include_unrelated_finance_terms() -> None:
    import json

    slug = "2026-05-22-uk-acid-jazz-renewal-artists-concerts-albums-2026"
    originals = [bt.POSTS / f"{slug}.md"]
    for mapping in bt.Path("_data/i18n").glob("*/slugs.json"):
        translated = json.loads(mapping.read_text())["articles"].get(slug)
        if translated:
            originals.append(bt.POSTS / mapping.parent.name / f"{translated}.md")
    for post in originals:
        tags = bt._core_read_frontmatter(post).get("tags", "")
        assert "ISO 20022" not in tags, post
        assert "DORA" not in tags, post


def test_hub_links_the_glossary() -> None:
    _, hub = bt.render_hub('<html><main><div class="wrap report-wrap">OLD</div></main></html>')
    assert '<p class="topic-glossary">' in hub
    assert '<a href="/glossary/index.html">glossary</a>' in hub


def test_hub_glossary_line_is_translated_in_every_active_locale() -> None:
    import _lang_registry

    _, hub = bt.render_hub('<html><main><div class="wrap report-wrap">OLD</div></main></html>')
    line = re.search(r'<p class="topic-glossary">.*?</p>', hub).group(0)
    for lang in _lang_registry.active():
        if lang.code == "en":
            continue
        out = line
        for pattern, repl in _lang_registry.load_static_patches(lang.code):
            out = re.sub(pattern, repl, out)
        assert "Unfamiliar term" not in out, lang.code
        assert '<a href="/glossary/index.html">' in out, lang.code
