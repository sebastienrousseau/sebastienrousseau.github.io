# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""tag_landing_render._rewrite_hreflang_to_category leaves alternates that
point at neither a locale tags cover nor the EN /tags cover untouched,
and maps a locale tags cover onto its category page."""

from __future__ import annotations

import tag_landing_render as tlr


def test_rewrite_hreflang_keeps_unrelated_alternate() -> None:
    other = '<link rel="alternate" hreflang="x-default" href="https://example.test/about/" />'
    en = f'<link rel="alternate" hreflang="en" href="{tlr._BASE_URL}/tags/" />'

    out = tlr._rewrite_hreflang_to_category(other + en, "ai")

    assert other in out
    assert f'href="{tlr._BASE_URL}/categories/ai/"' in out


def test_rewrite_hreflang_maps_locale_tags_cover() -> None:
    fr_tags = tlr.LOCALE_TAGS_PATH["fr"]
    fr = f'<link rel="alternate" hreflang="fr" href="{tlr._BASE_URL}/fr/{fr_tags}/" />'

    out = tlr._rewrite_hreflang_to_category(fr, "payments")

    assert out == (
        f'<link rel="alternate" hreflang="fr" href="{tlr._BASE_URL}/fr/categories/payments/" />'
    )
