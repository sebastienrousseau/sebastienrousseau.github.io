# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Templated listing copy on locale listings (scripts/generators/listing_locale_copy.py).

The English input is rendered by build_listings itself, so a copy change
there that stops a swap fails here instead of shipping English on
/fr/articles/<year>/.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "lib"))
sys.path.insert(0, str(ROOT / "scripts" / "generators"))

import _lang_registry  # type: ignore[import-not-found]
import build_listings  # type: ignore[import-not-found]
import listing_locale_copy as llc  # type: ignore[import-not-found]
import pytest

POST = ("Title", "2018-03-01", "2018-03-01-title", "Excerpt", ["infra"], "b.webp", "Alt")
SHELL = '<title>x</title><meta name="description" content="d"><main>x</main>'


def _fr() -> tuple[dict[str, str], dict[str, str]]:
    return _lang_registry.load_listings("fr")["ui"], _lang_registry.listings_reference()["ui"]


def test_year_archive_is_fully_localised() -> None:
    ui, ref = _fr()
    page = build_listings._swap_head(
        SHELL,
        build_listings._listing_copy.YEAR_HEADING.format(year="2018"),
        build_listings._listing_copy.YEAR_DESCRIPTION.format(year="2018", count=2),
        "c",
    )
    page = page.replace(
        "<main>x</main>", build_listings._render_year_body("2018", [POST, POST], ["2018"])
    )
    out = llc.localise(page, ui, ref)
    assert "<title>Articles de 2018</title>" in out
    assert "<h1>Articles de 2018</h1>" in out
    assert "&larr; Tous les articles</a>" in out
    assert '<p class="tag-landing-meta">2 articles publiés</p>' in out
    assert 'aria-label="Articles publiés en 2018"' in out
    assert "en 2018 : 2 articles sur l&#x27;IA" in out
    assert "All articles" not in out and "published" not in out


def test_paged_listing_description_is_localised() -> None:
    ui, ref = _fr()
    page = build_listings._render_page_html(SHELL, 2, 6, [POST], "c", "/articles", "T", ["2018"])
    out = llc.localise(page, ui, ref)
    assert "technologie au service de la banque. Page 2 sur 6." in out
    assert "Articles by" not in out


def test_pillar_label_falls_back_without_a_catalogue(monkeypatch: pytest.MonkeyPatch) -> None:
    assert llc.pillar_label("fr", "infra", "Infra") == "Infrastructure & cryptographie"
    assert llc.pillar_label("fr", "nope", "Fallback") == "Fallback"

    def missing(code: str) -> dict:
        raise _lang_registry.LanguageError(code)

    monkeypatch.setattr(llc._lang_registry, "load_listings", missing)
    llc._pillars.cache_clear()
    try:
        assert llc.pillar_label("xx", "infra", "Infra") == "Infra"
    finally:
        llc._pillars.cache_clear()


def test_locale_card_eyebrow_uses_the_locale_pillar() -> None:
    card = build_listings._localised_card(POST, "fr", {})
    assert "INFRASTRUCTURE &AMP; CRYPTOGRAPHIE" in card
    bare = build_listings._localised_card((*POST[:4], [], *POST[5:]), "fr", {})
    assert "EDITORIAL" in bare
