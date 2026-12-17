# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Unit coverage for gen_projects render helpers — Phase 1.3.

gen_projects.py builds the /projects newsroom page. It was untested. Cover the
logo heuristic and the featured/card block renderers, which decide the media
CSS class and assemble the card markup.
"""

from __future__ import annotations

import re

import gen_projects as gp

_ITEM = (
    "Eyebrow Tag",  # eyebrow
    "PainLib",  # title
    "brand-logo.webp",  # image
    "PainLib logo",  # alt
    "A payments library.",  # summary
    "/projects/painlib/",  # href
)


# --- _is_logo --------------------------------------------------------------


def test_is_logo_webp_with_logo_or_github() -> None:
    assert gp._is_logo("brand-logo.webp") is True
    assert gp._is_logo("github-avatar.webp") is True


def test_is_logo_plain_webp_is_photo() -> None:
    assert gp._is_logo("hero-photo.webp") is False


def test_is_logo_non_webp_is_true() -> None:
    assert gp._is_logo("banner.png") is True
    assert gp._is_logo("shot.jpg") is True


# --- featured_block --------------------------------------------------------


def test_featured_block_logo_media_class_and_fields() -> None:
    out = gp.featured_block(_ITEM)
    assert 'class="newsroom-featured-media logo"' in out  # logo image
    assert "PainLib" in out and "/projects/painlib/" in out
    assert "A payments library." in out
    assert 'alt="PainLib logo"' in out
    assert "Eyebrow Tag" in out  # eyebrow shown on featured


def test_featured_block_photo_has_no_logo_class() -> None:
    item = (*_ITEM[:2], "hero-photo.webp", *_ITEM[3:])
    out = gp.featured_block(item)
    assert 'class="newsroom-featured-media"' in out
    assert "newsroom-featured-media logo" not in out


# --- card_block ------------------------------------------------------------


def test_card_block_omits_eyebrow_and_renders_fields() -> None:
    out = gp.card_block(_ITEM)
    assert 'class="newsroom-card-media logo"' in out
    assert "PainLib" in out and "A payments library." in out
    assert "Eyebrow Tag" not in out  # eyebrow intentionally unused on cards


# --- store shelves ----------------------------------------------------------


def test_catalogue_shelf_is_a_region_named_by_its_heading() -> None:
    html = gp.section_block_anchored(gp.CATEGORIES[0])
    heading = re.search(r'<h2 id="([^"]+)" class="cat-headline">', html)
    assert heading, html[:200]
    name = heading.group(1)
    assert f'<section class="store-shelf" aria-labelledby="{name}">' in html
    assert (
        f'class="newsroom-grid cat-grid store-track" role="region" tabindex="0" '
        f'aria-labelledby="{name}"'
    ) in html
    # Every product card is still the unchanged card block, which the 34
    # locale catalogues match by position (build_translations/_projects.py).
    for item in gp.CATEGORIES[0]["items"]:
        assert gp.card_block(item) in html


def test_shelf_headings_are_unique() -> None:
    ids = [
        re.search(r'<h2 id="([^"]+)"', gp.section_block_anchored(c)).group(1) for c in gp.CATEGORIES
    ]
    assert len(ids) == len(set(ids))


def test_area_shelf_is_a_named_scrolling_region() -> None:
    html = gp.setup_three_block()
    assert '<section class="setup-three store-shelf" aria-labelledby="setup-three-heading">' in html
    assert (
        'class="areas-grid store-track store-track-feature" role="region" tabindex="0" '
        'aria-labelledby="setup-three-heading"'
    ) in html
    assert html.count('<article class="area-card">') == len(gp.AREAS)
