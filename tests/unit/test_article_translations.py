# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""postbuild_lib.article_translations: one article entity, linked to its
translations (plan F54, WP-I7)."""

from __future__ import annotations

import json
import re

import pytest
from postbuild_lib import article_translations as at

SITE = "https://sebastienrousseau.com"
EN = f"{SITE}/2026-01-01-slug/"
FR = f"{SITE}/fr/2026-01-01-titre/"
DE = f"{SITE}/de/2026-01-01-titel/"


def _page(lang: str, canonical: str, node: dict, *, alternates: bool = True) -> str:
    links = (
        f'<link rel="alternate" hreflang="en" href="{EN}" />'
        f'<link rel="alternate" hreflang="fr" href="{FR}" />'
        f'<link rel="alternate" hreflang="de" href="{DE}" />'
        f'<link rel="alternate" hreflang="x-default" href="{EN}" />'
        if alternates
        else ""
    )
    graph = {"@context": "https://schema.org", "@graph": [{"@type": "Person"}, node]}
    return (
        f'<html lang="{lang}"><head><link rel="canonical" href="{canonical}" />{links}'
        f'<script type="application/ld+json">{json.dumps(graph, separators=(",", ":"))}'
        "</script></head><body></body></html>"
    )


def _posting(html: str) -> dict:
    raw = re.search(r'<script type="application/ld\+json">(.*?)</script>', html).group(1)
    return json.loads(raw)["@graph"][1]


@pytest.fixture(autouse=True)
def _indexed(monkeypatch) -> None:
    monkeypatch.setattr(at, "indexed_codes", lambda: frozenset({"en", "fr"}))


def test_english_page_lists_indexable_translations_only() -> None:
    out = at.link_translations(_page("en-GB", EN, {"@type": "BlogPosting", "headline": "H"}))
    node = _posting(out)
    assert node["@id"] == f"{EN}#article"
    assert node["workTranslation"] == [{"@id": f"{FR}#article"}]
    assert "translationOfWork" not in node


def test_english_page_without_indexable_translation_gets_none() -> None:
    out = at.link_translations(
        _page(
            "en-GB",
            EN,
            {"@type": "BlogPosting", "workTranslation": [{"@id": "x"}]},
            alternates=False,
        )
    )
    node = _posting(out)
    assert node["@id"] == f"{EN}#article"
    assert "workTranslation" not in node


def test_translation_points_at_the_english_article() -> None:
    stale = {"@type": "BlogPosting", "workTranslation": [{"@id": "x"}]}
    node = _posting(at.link_translations(_page("fr", FR, stale)))
    assert node["@id"] == f"{FR}#article"
    assert node["translationOfWork"] == {"@id": f"{EN}#article"}
    assert "workTranslation" not in node


def test_translation_without_an_english_alternate_gets_no_link() -> None:
    node = _posting(
        at.link_translations(_page("fr", FR, {"@type": "BlogPosting"}, alternates=False))
    )
    assert node["@id"] == f"{FR}#article"
    assert "translationOfWork" not in node


def test_idempotent_and_byte_stable() -> None:
    once = at.link_translations(_page("en-GB", EN, {"@type": "BlogPosting"}))
    assert at.link_translations(once) == once


def test_pages_without_blogposting_or_canonical_pass_through() -> None:
    listing = _page("en-GB", EN, {"@type": "ItemList"})
    assert at.link_translations(listing) == listing
    no_canonical = _page("en-GB", EN, {"@type": "BlogPosting"}).replace('rel="canonical"', "")
    assert at.link_translations(no_canonical) == no_canonical


def test_malformed_json_is_left_alone() -> None:
    html = (
        f'<html lang="en"><head><link rel="canonical" href="{EN}" />'
        '<script type="application/ld+json">{"@type":"BlogPosting",</script></head></html>'
    )
    assert at.link_translations(html) == html


def test_hreflang_may_be_a_bcp47_tag(monkeypatch) -> None:
    html = _page("en-GB", EN, {"@type": "BlogPosting"}).replace('hreflang="fr"', 'hreflang="fr-FR"')
    assert _posting(at.link_translations(html))["workTranslation"] == [{"@id": f"{FR}#article"}]
