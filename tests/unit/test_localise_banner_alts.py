# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Translated card alt text on locale pages (scripts/postbuild/localise_banner_alts.py)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "postbuild"))

import localise_banner_alts as lba  # type: ignore[import-not-found]


def _post(path: Path, alt: str | None) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    line = f"banner_alt: {json.dumps(alt)}\n" if alt else ""
    path.write_text(f"---\ntitle: x\n{line}---\nbody\n", encoding="utf-8")


@pytest.fixture
def tree(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    posts, i18n = tmp_path / "_posts", tmp_path / "i18n"
    _post(posts / "2026-01-01-towers.md", 'Glass towers, "seen" from the street')
    _post(posts / "fr" / "2026-01-01-tours.md", "Tours de verre, vues depuis la rue")
    _post(posts / "2026-01-02-same.md", "Same text")
    _post(posts / "fr" / "2026-01-02-meme.md", "Same text")
    _post(posts / "2026-01-03-bare.md", None)
    _post(posts / "fr" / "2026-01-03-nu.md", "Nu")
    (i18n / "fr").mkdir(parents=True)
    slugs = {
        "articles": {
            "2026-01-01-towers": "2026-01-01-tours",
            "2026-01-02-same": "2026-01-02-meme",
            "2026-01-03-bare": "2026-01-03-nu",
            "2026-01-04-missing": "2026-01-04-absent",
        }
    }
    (i18n / "fr" / "slugs.json").write_text(json.dumps(slugs), encoding="utf-8")
    monkeypatch.setattr(lba, "POSTS", posts)
    monkeypatch.setattr(lba, "I18N", i18n)
    monkeypatch.setattr(lba.alt_map, "__defaults__", (posts, i18n))
    monkeypatch.setattr(lba.href_map, "__defaults__", (posts, i18n))
    return tmp_path


def test_alt_map_pairs_only_translated_distinct_alts(tree: Path) -> None:
    assert lba.alt_map("fr") == {
        'Glass towers, "seen" from the street': "Tours de verre, vues depuis la rue"
    }


def test_localise_matches_escaped_values_and_counts(tree: Path) -> None:
    mapping = lba.alt_map("fr")
    src = (
        '<img alt="Glass towers, &quot;seen&quot; from the street" src="a">'
        '<img alt="Untranslated" src="b">'
    )
    out, count = lba.localise(src, mapping)
    assert count == 1
    assert '<img alt="Tours de verre, vues depuis la rue" src="a">' in out
    assert '<img alt="Untranslated" src="b">' in out
    assert lba.localise(out, mapping) == (out, 0)  # idempotent


def test_process_rewrites_locale_pages_only(tree: Path) -> None:
    public = tree / "public"
    page = public / "fr" / "x" / "index.html"
    page.parent.mkdir(parents=True)
    page.write_text('<img alt="Glass towers, &quot;seen&quot; from the street">', "utf-8")
    other = public / "fr" / "y" / "index.html"
    other.parent.mkdir(parents=True)
    other.write_text('<img alt="Nothing to do">', "utf-8")
    assert lba.process(public, ("fr",)) == (1, 1)
    assert "Tours de verre" in page.read_text("utf-8")
    assert other.read_text("utf-8") == '<img alt="Nothing to do">'


def test_process_defaults_to_the_active_languages(
    tree: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    seen: list[str] = []
    monkeypatch.setattr(lba, "alt_map", lambda lang: seen.append(lang) or {})
    monkeypatch.setattr(lba, "href_map", lambda lang: {})
    lba.process(tree / "public")
    assert "fr" in seen and "en" not in seen


def test_main(tree: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture) -> None:
    monkeypatch.setattr(lba, "PUBLIC", tree / "absent")
    assert lba.main() == 1
    (tree / "public").mkdir()
    monkeypatch.setattr(lba, "PUBLIC", tree / "public")
    monkeypatch.setattr(lba, "process", lambda: (2, 3))
    assert lba.main() == 0
    assert "translated 3 card alt texts on 2 pages" in capsys.readouterr().out


def test_card_alt_follows_the_linked_article(tree: Path) -> None:
    # A card whose image alt was written by hand (not the English
    # banner_alt) still gets the alt of the translation it links to.
    by_href = lba.href_map("fr")
    assert by_href == {
        "2026-01-01-tours": "Tours de verre, vues depuis la rue",
        "2026-01-02-meme": "Same text",
        "2026-01-03-nu": "Nu",
    }
    src = (
        '<a class="newsroom-card-media" href="/fr/2026-01-03-nu/"> <img alt="Hand written" src="a">'
        '<a href="/fr/2026-01-02-meme/"><img alt="Same text">'
        '<a href="/fr/unknown/"><img alt="Left">'
    )
    out, count = lba.localise_cards(src, "fr", by_href)
    assert count == 1
    assert '<img alt="Nu" src="a">' in out
    assert '<img alt="Left">' in out
    assert lba.localise_cards(out, "fr", by_href) == (out, 0)


def test_process_also_fixes_hand_written_card_alts(tree: Path) -> None:
    page = tree / "public" / "fr" / "r" / "index.html"
    page.parent.mkdir(parents=True)
    page.write_text('<a href="/fr/2026-01-01-tours/index.html"><img alt="Towers">', "utf-8")
    assert lba.process(tree / "public", ("fr",)) == (1, 1)
    assert 'alt="Tours de verre, vues depuis la rue"' in page.read_text("utf-8")
