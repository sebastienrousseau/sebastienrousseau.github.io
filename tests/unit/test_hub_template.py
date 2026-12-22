# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Unit tests for WP-G1 pillar hub template sections and validation gate."""

from __future__ import annotations

from pathlib import Path

import build_topics as bt
import pillar_hub_sections as phs
import test_hub_template as gate

SHELL = (
    '<!DOCTYPE html><html lang="en-GB"><head>'
    "<title>Articles | Sebastien Rousseau</title>"
    '<meta name="description" content="Placeholder">'
    '<meta property="og:title" content="Articles">'
    '<meta property="og:description" content="Placeholder">'
    '<meta property="og:url" content="https://sebastienrousseau.com/articles/">'
    '<link rel="canonical" href="https://sebastienrousseau.com/articles/">'
    '</head><body><main class="content"><div class="wrap report-wrap">OLD</div></main></body></html>'
)


def test_pillar_hub_slugs_match_existing_frozen_topic_urls() -> None:
    assert set(phs.PILLAR_HUB_SLUGS) == set(gate.PILLAR_SLUGS)
    assert set(phs.PILLAR_HUB_SLUGS) <= set(bt.TOPICS.keys())


def test_legacy_untemplated_hub_fails_validation_gate() -> None:
    legacy = (
        "<html><body><main><h1>ISO 20022</h1>"
        '<div class="newsroom-grid"><article class="newsroom-card"></article></div>'
        "</main></body></html>"
    )
    defects = gate.hub_defects(legacy)
    assert any("pillar-answer-summary" in d for d in defects)
    assert any("pillar-key-dates" in d for d in defects)
    assert any("pillar-faq" in d for d in defects)


def test_faqpage_jsonld_is_rejected_by_validation_gate() -> None:
    _rel, rendered = bt.render_topic("iso-20022-payments", bt.TOPICS["iso-20022-payments"], SHELL)
    polluted = rendered.replace(
        "</body>",
        '<script type="application/ld+json">{"@context":"https://schema.org","@type":"FAQPage"}</script></body>',
    )
    defects = gate.hub_defects(polluted)
    assert any("FAQPage" in d for d in defects)


def test_summary_word_count_bounds_enforced() -> None:
    short_html = '<h1>T</h1><p class="pillar-answer-summary">Too short summary here.</p>'
    defects = gate.hub_defects(short_html)
    assert any("words (expected 40..60)" in d for d in defects)


def test_all_four_pillar_hubs_render_and_pass_validation_gate(tmp_path: Path) -> None:
    for slug in gate.PILLAR_SLUGS:
        rel, html_out = bt.render_topic(slug, bt.TOPICS[slug], SHELL)
        dst = tmp_path / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_text(html_out, encoding="utf-8")
        assert gate.hub_defects(html_out) == [], f"{slug} had defects"
    assert gate.main(tmp_path) == 0


def test_non_pillar_topic_still_renders_cleanly() -> None:
    rel, html_out = bt.render_topic("culture-society", bt.TOPICS["culture-society"], SHELL)
    assert rel == "topics/culture-society/index.html"
    assert "<h1>Culture &amp; Society</h1>" in html_out
    assert "pillar-key-dates" not in html_out
