# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Unit tests for tests/validation/test_indexed_locales_reviewed.py."""

from __future__ import annotations

import json
from pathlib import Path

from tests.validation import test_indexed_locales_reviewed as gate

REAL_ROOT = Path(__file__).resolve().parents[2]


def _make_repo_fixture(root: Path, indexed: list[str], de_reviewed: bool = False) -> Path:
    (root / "_data" / "seo").mkdir(parents=True)
    (root / "_data" / "seo" / "locale-indexing.json").write_text(
        json.dumps({"indexed": indexed}), encoding="utf-8"
    )
    (root / "_posts" / "fr").mkdir(parents=True)
    (root / "_posts" / "de").mkdir(parents=True)
    slug = "2026-12-01-sample-article"
    (root / "_posts" / f"{slug}.md").write_text("---\ntitle: Sample\n---\nBody\n", encoding="utf-8")
    (root / "_posts" / "fr" / "2026-12-01-article-exemple.md").write_text(
        "---\ntitle: Exemple\n---\nCorps\n", encoding="utf-8"
    )
    (root / "_posts" / "de" / "2026-12-01-beispiel-artikel.md").write_text(
        "---\ntitle: Beispiel\n---\nInhalt\n", encoding="utf-8"
    )

    for lang, native_slug, reviewed in (
        ("fr", "2026-12-01-article-exemple", True),
        ("de", "2026-12-01-beispiel-artikel", de_reviewed),
    ):
        lang_dir = root / "_data" / "i18n" / lang
        lang_dir.mkdir(parents=True)
        (lang_dir / "slugs.json").write_text(
            json.dumps({"static": {}, "articles": {slug: native_slug}}), encoding="utf-8"
        )
        (lang_dir / "tags.json").write_text(
            json.dumps({"ai": {"name": "IA", "description": "Desc", "reviewed": reviewed}}),
            encoding="utf-8",
        )
    return root


def test_passes_when_indexed_locales_are_reviewed_and_complete(tmp_path: Path) -> None:
    repo = _make_repo_fixture(tmp_path, ["en", "fr"])
    assert gate.check_indexed_locales(repo) == []
    assert gate.main(["--root", str(repo)]) == 0


def test_fails_when_unreviewed_de_locale_is_added_to_indexed(tmp_path: Path) -> None:
    repo = _make_repo_fixture(tmp_path, ["en", "fr", "de"], de_reviewed=False)
    defects = gate.check_indexed_locales(repo)
    assert any("de" in d and "reviewed" in d for d in defects)
    assert gate.main(["--root", str(repo)]) == 1


def test_fails_when_indexed_locale_lacks_translated_article_or_is_stub(tmp_path: Path) -> None:
    repo = _make_repo_fixture(tmp_path, ["en", "fr"])
    fr_post = repo / "_posts" / "fr" / "2026-12-01-article-exemple.md"
    fr_post.write_text("---\ntitle: Stub\n---\n<!-- translation-stub -->\n", encoding="utf-8")
    defects = gate.check_indexed_locales(repo)
    assert any("stub" in d for d in defects)

    fr_post.unlink()
    defects_missing = gate.check_indexed_locales(repo)
    assert any("missing" in d for d in defects_missing)


def test_real_repository_indexed_locales_pass_gate() -> None:
    assert gate.check_indexed_locales(REAL_ROOT) == []
