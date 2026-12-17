# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Locale entry selection in build_news_sitemap: EN-named files resolve
through the slug map; undated, unmapped and untitled files are skipped."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

import build_news_sitemap as bns
import pytest


def test_slug_for_locale_maps_en_stem_and_disowns_unknown() -> None:
    en_to_lang = {"2026-01-01-hello": "2026-01-01-bonjour"}
    lang_to_en = {"2026-01-01-bonjour": "2026-01-01-hello"}

    assert bns._slug_for_locale("2026-01-01-hello", "fr", en_to_lang, lang_to_en) == (
        "2026-01-01-bonjour"
    )
    assert bns._slug_for_locale("2026-01-01-other", "fr", en_to_lang, lang_to_en) is None


def test_iter_locale_entries_filters(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    src = tmp_path / "_posts" / "fr"
    src.mkdir(parents=True)
    (src / "2026-01-01-hello.md").write_text("---\ntitle: Bonjour\n---\n", encoding="utf-8")
    (src / "2026-01-01-orphan.md").write_text("---\ntitle: Orphan\n---\n", encoding="utf-8")
    (src / "2026-01-01-untitled.md").write_text("---\ndate: x\n---\n", encoding="utf-8")
    (src / "readme.md").write_text("---\ntitle: Readme\n---\n", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    slugs = {
        "2026-01-01-hello": "2026-01-01-bonjour",
        "2026-01-01-untitled": "2026-01-01-sans-titre",
    }
    monkeypatch.setattr(bns._lang_registry, "load_slugs", lambda code: {"articles": slugs})
    now = datetime(2026, 1, 1, 12, tzinfo=UTC)

    entries = list(bns._iter_locale_entries("fr", now))

    assert [e["url"] for e in entries] == [f"{bns.BASE}/fr/2026-01-01-bonjour/"]
    assert entries[0]["title"] == "Bonjour"
