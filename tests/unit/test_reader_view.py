# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Unit tests for ``postbuild_lib.reader_view``."""

from __future__ import annotations

from postbuild_lib.reader_view import optimise_reader_view_dom


def test_non_report_or_unclosed_page_passes_through_unchanged() -> None:
    raw = "<main><section><h1>Listing</h1><p>Body.</p></section></main>"
    assert optimise_reader_view_dom(raw) == raw
    unclosed = '<main><article class="report-article"><p>Unclosed</p></main>'
    assert optimise_reader_view_dom(unclosed) == unclosed


def test_hoists_nested_related_cards_and_preserves_author_bio_inside_article() -> None:
    raw = (
        '<div class="wrap report-wrap">'
        '<article class="report-article">'
        '<aside class="post-lead"><p class="post-lead-tldr">TL;DR.</p>'
        '<p class="post-lead-related"><a href="/a/">A</a></p></aside>'
        "<p>Core linear narrative paragraph.</p>"
        '<aside class="article-cta"><p>Work together</p></aside>'
        '<form class="ap-newsletter"><button type="submit">Sub</button></form>'
        '<aside class="author-card"><span>Sebastien Rousseau</span></aside>'
        '<p class="post-reviewed">Last reviewed 2026-12-21.</p>'
        '<aside class="related-posts"><h2>Related</h2>'
        '<div class="related-grid"><article class="related-card"><h3>Card 1</h3></article>'
        '<article class="related-card"><h3>Card 2</h3></article></div></aside>'
        '<nav class="cluster-links"><h2>Cluster</h2></nav>'
        "</article>"
        '<details class="cite-popover"><summary>Cite</summary></details>'
        "</div>"
    )
    out = optimise_reader_view_dom(raw)
    assert 'itemprop="articleBody"' in out
    assert "post-lead-related" not in out
    assert '<aside class="post-lead"' not in out
    assert '<aside class="author-card"' not in out
    assert '<section class="post-lead" aria-label="Article summary">' in out
    assert '<section class="author-card" aria-label="About the author">' in out
    # Outer </article> immediately follows post-reviewed, before hoisted blocks
    outer_close = out.index('</p></article><aside class="article-cta">')
    assert out.index('class="post-lead"') < outer_close
    assert out.index('class="author-card"') < outer_close
    assert out.index('class="post-reviewed"') < outer_close
    assert out.index('class="article-cta"') > outer_close
    assert out.index('class="ap-newsletter"') > outer_close
    assert out.index('class="related-posts"') > outer_close
    assert out.index('class="cluster-links"') > outer_close
    assert out.index('class="cluster-links"') < out.index('class="cite-popover"')
    # Idempotence when itemprop is already present and interruptions are outside
    assert optimise_reader_view_dom(out) == out


def test_preserves_existing_localised_aria_labels_on_promoted_sections() -> None:
    raw = (
        '<article class="report-article">'
        '<aside class="post-lead" aria-label="Résumé de l\'article">'
        '<p class="post-lead-tldr"><strong>TL;DR.</strong> Résumé concis.</p></aside>'
        "<p>Corps de l'article.</p>"
        '<aside class="author-card" aria-label="À propos de l\'auteur">'
        "<span>Sebastien Rousseau</span></aside>"
        "</article>"
    )
    out = optimise_reader_view_dom(raw)
    assert '<section class="post-lead" aria-label="Résumé de l\'article">' in out
    assert '<section class="author-card" aria-label="À propos de l\'auteur">' in out
    assert "Article summary" not in out
    assert "About the author" not in out
