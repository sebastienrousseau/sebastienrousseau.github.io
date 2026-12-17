# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Branch coverage for build_lang_feeds: slug resolution in collect_entries,
news keywords, the build_for_lang no-op paths and main's empty run."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

import build_lang_feeds as blf
import pytest


def _post(path: Path, title: str = "T", date: str = "2026-01-01") -> None:
    title_line = f"title: {title}\n" if title else ""
    path.write_text(f"---\n{title_line}date: {date}\n---\nbody\n", encoding="utf-8")


def test_collect_entries_resolves_en_named_files_and_skips_unknown(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    src = tmp_path / "_posts" / "fr"
    src.mkdir(parents=True)
    # Locale-named file, EN-named file (mapped), unmapped file, untitled file.
    _post(src / "2026-01-02-bonjour.md", "Bonjour", "2026-01-02")
    _post(src / "2026-01-03-hello-en.md", "Hello", "2026-01-03")
    _post(src / "2026-01-04-orphan.md", "Orphan")
    _post(src / "2026-01-05-untitled.md", "")
    _post(src / "notes.md", "Not dated")
    monkeypatch.chdir(tmp_path)
    slugs = {
        "2026-01-01-hello": "2026-01-02-bonjour",
        "2026-01-03-hello-en": "2026-01-03-salut",
        "2026-01-05-untitled": "2026-01-05-sans-titre",
    }
    monkeypatch.setattr(blf._lang_registry, "load_slugs", lambda code: {"articles": slugs})

    entries = blf.collect_entries("fr")

    assert [e["slug"] for e in entries] == ["2026-01-03-salut", "2026-01-02-bonjour"]
    assert entries[0]["url"] == f"{blf.BASE}/fr/2026-01-03-salut/"


def test_news_sitemap_emits_keywords_escaped() -> None:
    now = datetime(2026, 1, 2, tzinfo=UTC)
    entry = {
        "url": "https://example.test/fr/a/",
        "title": "A",
        "date": datetime(2026, 1, 1, 6, 6, 6, tzinfo=UTC),
        "keywords": "R&D, AI",
    }

    xml = blf.render_news_sitemap([entry], "fr-FR", now=now)

    assert "<news:keywords>R&amp;D, AI</news:keywords>" in xml


def test_build_for_lang_noop_for_en_and_unknown() -> None:
    assert blf.build_for_lang("en") == 0
    assert blf.build_for_lang("zz-not-a-language") == 0


def test_build_for_lang_noop_without_entries(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(blf, "collect_entries", lambda code: [])
    monkeypatch.setattr(blf, "PUBLIC", tmp_path / "public")

    assert blf.build_for_lang("fr") == 0
    assert not (tmp_path / "public").exists()


def test_main_reports_nothing_to_do(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture
) -> None:
    monkeypatch.setattr(blf, "build_for_lang", lambda code: 0)

    blf.main()

    assert "nothing to do" in capsys.readouterr().out
