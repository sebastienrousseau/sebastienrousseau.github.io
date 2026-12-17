# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Fallback paths of build_listings: no PyYAML, missing or malformed slug
maps, EN-only cards on locale forks, missing listing catalogue and a
missing listing template."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import build_listings as bl
import pytest


def test_import_without_pyyaml_degrades_to_empty_taxonomy(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setitem(sys.modules, "yaml", None)
    spec = importlib.util.spec_from_file_location("_bl_no_yaml", bl.__file__)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    assert mod.yaml is None
    assert mod._load_taxonomy() == ({}, {})


def test_load_static_slug_defaults(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(bl, "ROOT", tmp_path)
    assert bl._load_static_slug("fr", "articles", "articles") == "articles"

    slugs = tmp_path / "_data" / "i18n" / "fr" / "slugs.json"
    slugs.parent.mkdir(parents=True)
    slugs.write_text("{not json", encoding="utf-8")
    assert bl._load_static_slug("fr", "articles", "fallback") == "fallback"

    slugs.write_text('{"static": {"articles": "articles-fr"}}', encoding="utf-8")
    assert bl._load_static_slug("fr", "articles", "fallback") == "articles-fr"


def test_localised_card_without_locale_entry_keeps_en_slug_under_lang() -> None:
    card = ("Title", "2026-01-01", "2026-01-01-post", "Excerpt", [], "", "")

    html = bl._localised_card(card, "fr", {})

    assert 'href="/fr/2026-01-01-post/"' in html
    assert "EDITORIAL" in html
    assert "Title" in html


def test_translate_listing_body_keeps_english_without_catalogue(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def _raise(lang: str) -> dict:
        raise bl._lang_registry.LanguageError(lang)

    monkeypatch.setattr(bl._lang_registry, "load_listings", _raise)
    html = "<main>Page 1 of 3</main>"

    assert bl._translate_listing_body("xx", html) == html


def test_write_listings_without_template(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture
) -> None:
    monkeypatch.setattr(bl, "TEMPLATE_PATH", tmp_path / "missing.html")

    assert bl._write_listings() == (0, 0, 0, 0)
    assert "missing template" in capsys.readouterr().err
