# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""translate_frontmatter end to end over a tmp ``_posts`` tree: slug-map
lookup, batching, the dry run and main(). The ``claude -p`` call is
replaced by a stub that records each batch it is handed.
"""

from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace

import pytest
import translate_frontmatter as tf

EN_SLUG = "2026-05-20-sample"
EN_TEXT = '---\ntitle: "T"\ndescription: "English description"\nsubtitle: "English sub"\n---\n'
LOC_TEXT = EN_TEXT  # a fresh locale copy still holds the English values


@pytest.fixture
def tree(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    posts = tmp_path / "_posts"
    posts.mkdir()
    (posts / f"{EN_SLUG}.md").write_text(EN_TEXT, encoding="utf-8")
    for lang in ("fr", "de", "es", "it"):
        (posts / lang).mkdir()
    # fr is mapped to a localised slug; the others fall back to the EN slug.
    (posts / "fr" / "2026-05-20-exemple.md").write_text(LOC_TEXT, encoding="utf-8")
    for lang in ("de", "es", "it"):
        (posts / lang / f"{EN_SLUG}.md").write_text(LOC_TEXT, encoding="utf-8")
    slug_maps = {"fr": {"articles": {EN_SLUG: "2026-05-20-exemple"}}}
    monkeypatch.setattr(tf, "POSTS", posts)
    monkeypatch.setattr(tf, "_slug_cache", {})
    monkeypatch.setattr(tf._lang_registry, "load_slugs", lambda lang: slug_maps.get(lang, {}))
    langs = ("en", "fr", "de", "es", "it", "nl")
    monkeypatch.setattr(
        tf._lang_registry, "active", lambda: tuple(SimpleNamespace(code=c) for c in langs)
    )
    return posts


def _translator(monkeypatch: pytest.MonkeyPatch) -> list[dict[str, list[str]]]:
    batches: list[dict[str, list[str]]] = []

    def fake(en_fields, batch):  # type: ignore[no-untyped-def]
        batches.append(dict(batch))
        out = {
            lang: {f: f"{lang}:{en_fields[f]}" for f in fields} for lang, fields in batch.items()
        }
        out["zz"] = {"description": "orphan"}  # a language nobody asked for
        return out

    monkeypatch.setattr(tf, "_translate_batch", fake)
    return batches


def test_slug_map_is_loaded_once_and_cached(tree: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[str] = []
    monkeypatch.setattr(
        tf._lang_registry, "load_slugs", lambda lang: calls.append(lang) or {"articles": {"a": "b"}}
    )
    assert tf._slug_map("fr") == {"a": "b"}
    assert tf._slug_map("fr") == {"a": "b"}
    assert calls == ["fr"]


def test_find_locale_file_uses_the_slug_map_then_the_en_slug(tree: Path) -> None:
    assert tf._find_locale_file(EN_SLUG, "fr") == tree / "fr" / "2026-05-20-exemple.md"
    assert tf._find_locale_file(EN_SLUG, "de") == tree / "de" / f"{EN_SLUG}.md"
    assert tf._find_locale_file(EN_SLUG, "nl") is None


def test_process_article_translates_in_batches_of_three(
    tree: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    batches = _translator(monkeypatch)
    n = tf._process_article(EN_SLUG, tree / f"{EN_SLUG}.md", langs_filter=None, dry_run=False)
    assert n == 4
    assert [sorted(b) for b in batches] == [["de", "es", "fr"], ["it"]]
    fr = (tree / "fr" / "2026-05-20-exemple.md").read_text(encoding="utf-8")
    assert 'description: "fr:English description"' in fr
    assert 'subtitle: "fr:English sub"' in fr
    out = capsys.readouterr().out
    assert f"{EN_SLUG}: 4 locales, 8 field-translations needed" in out
    assert "[it] updated: description, subtitle" in out
    assert "[zz]" not in out


def test_run_batches_counts_only_files_that_changed(
    tree: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    de = tree / "de" / f"{EN_SLUG}.md"
    monkeypatch.setattr(tf, "_translate_batch", lambda en, batch: {"de": {"description": ""}})
    assert tf._run_batches({"description": "x"}, {"de": ["description"]}, {"de": de}) == 0
    assert de.read_text(encoding="utf-8") == LOC_TEXT
    assert capsys.readouterr().out == ""


def test_process_article_dry_run_writes_nothing(
    tree: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def must_not_run(*_a: object) -> dict[str, dict[str, str]]:
        raise AssertionError("dry run called the translator")

    monkeypatch.setattr(tf, "_translate_batch", must_not_run)
    n = tf._process_article(EN_SLUG, tree / f"{EN_SLUG}.md", langs_filter=["fr"], dry_run=True)
    assert n == 0
    assert (tree / "fr" / "2026-05-20-exemple.md").read_text(encoding="utf-8") == LOC_TEXT
    assert "[fr] would translate: description, subtitle" in capsys.readouterr().out


def test_process_article_skips_an_en_post_with_no_fields(tree: Path) -> None:
    bare = tree / "2026-05-21-bare.md"
    bare.write_text('---\ntitle: "T"\n---\n', encoding="utf-8")
    assert tf._process_article("2026-05-21-bare", bare, langs_filter=None, dry_run=False) == 0


def test_process_article_skips_when_every_locale_is_done(tree: Path) -> None:
    for p in tree.glob("*/*.md"):
        p.write_text('---\ndescription: "Traduit"\nsubtitle: "Traduit"\n---\n', encoding="utf-8")
    n = tf._process_article(EN_SLUG, tree / f"{EN_SLUG}.md", langs_filter=None, dry_run=False)
    assert n == 0


def test_main_reports_a_missing_slug(
    tree: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(sys, "argv", ["translate_frontmatter", "--slug", "2026-01-01-nope"])
    assert tf.main() == 1
    assert "2026-01-01-nope.md not found" in capsys.readouterr().err


def test_main_with_slug_and_langs_updates_only_those(
    tree: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _translator(monkeypatch)
    monkeypatch.setattr(
        sys, "argv", ["translate_frontmatter", "--slug", EN_SLUG, "--langs", "de", "it"]
    )
    assert tf.main() == 0
    assert "updated 2 locale files" in capsys.readouterr().out
    assert (tree / "fr" / "2026-05-20-exemple.md").read_text(encoding="utf-8") == LOC_TEXT
    assert "de:English" in (tree / "de" / f"{EN_SLUG}.md").read_text(encoding="utf-8")


def test_main_dry_run_over_every_dated_post(
    tree: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    (tree / "notes.md").write_text(EN_TEXT, encoding="utf-8")  # undated: not an article
    monkeypatch.setattr(sys, "argv", ["translate_frontmatter", "--dry-run"])
    assert tf.main() == 0
    out = capsys.readouterr().out
    assert f"{EN_SLUG}: 4 locales" in out
    assert "notes" not in out
    assert "translate_frontmatter (dry-run): updated 0 locale files" in out
