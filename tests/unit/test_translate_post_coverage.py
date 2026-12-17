# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""translate_post: the slug re-derivation command, the stub finder's
fallbacks and label localisation for a locale without a glossary. Every
path is re-anchored at tmp_path; ``git`` is never consulted.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest
import translate_post as tp

EN_SLUG = "2026-05-19-global-payments"
_EN = '---\ntitle: "Global payments"\n---\n\n# Global payments\n\nBody.\n'


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    posts = tmp_path / "_posts"
    i18n = tmp_path / "_data" / "i18n"
    (posts / "fr").mkdir(parents=True)
    (i18n / "fr").mkdir(parents=True)
    monkeypatch.setattr(tp, "ROOT", tmp_path)
    monkeypatch.setattr(tp, "POSTS", posts)
    monkeypatch.setattr(tp, "I18N", i18n)
    monkeypatch.setattr(tp, "active_non_en_locales", lambda: ["fr", "de"])
    monkeypatch.setattr(tp, "_is_published", lambda path: False)
    return tmp_path


def _map(repo: Path, lang: str, target: str) -> Path:
    path = repo / "_data" / "i18n" / lang / "slugs.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"articles": {EN_SLUG: target}}), encoding="utf-8")
    return path


def _locale_post(repo: Path, lang: str, slug: str, title: str, *, stub: bool = True) -> Path:
    p = repo / "_posts" / lang / f"{slug}.md"
    p.parent.mkdir(parents=True, exist_ok=True)
    marker = f"{tp.STUB_MARKER}\n" if stub else ""
    p.write_text(
        f'---\ntitle: "{title}"\nurl: "https://sebastienrousseau.com/{lang}/{slug}"\n---\n\n'
        f"{marker}Corps.\n",
        encoding="utf-8",
    )
    return p


def test_localise_labels_leaves_the_body_for_a_locale_without_labels() -> None:
    body = '<aside class="post-lead" aria-label="Article summary">x</aside>'
    assert tp.localise_furniture_labels(body, "no-such-locale") == body


def test_slug_map_is_empty_when_the_file_is_missing(repo: Path) -> None:
    path, data = tp._slug_map("de")
    assert path == repo / "_data" / "i18n" / "de" / "slugs.json"
    assert data == {}


def test_rederive_skips_a_locale_with_no_mapped_post(repo: Path) -> None:
    assert tp.rederive_slug(EN_SLUG, "de", dry_run=False) == (
        f"  [de] skip: no locale post mapped for {EN_SLUG}"
    )


def test_rederive_reports_a_title_that_derives_no_slug(repo: Path) -> None:
    _map(repo, "fr", "2026-05-19-old")
    post = _locale_post(repo, "fr", "2026-05-19-old", "!!! ???")
    status = tp.rederive_slug(EN_SLUG, "fr", dry_run=False)
    assert "] error: title derives no slug" in status
    assert post.is_file()


def test_rederive_dry_run_names_the_rename_without_doing_it(repo: Path) -> None:
    slugs = _map(repo, "fr", "2026-05-19-old")
    post = _locale_post(repo, "fr", "2026-05-19-old", "Paiements mondiaux")
    before = slugs.read_text(encoding="utf-8")
    target = "2026-05-19-" + tp.derive_slug("Paiements mondiaux", "fr", "2026")
    status = tp.rederive_slug(EN_SLUG, "fr", dry_run=True)
    assert status == f"  [fr] would rename: 2026-05-19-old -> {target}"
    assert post.is_file()
    assert slugs.read_text(encoding="utf-8") == before


def test_find_stub_locales_falls_back_to_the_dictionary_slug(repo: Path) -> None:
    """No EN file (so no title) and no slug map: localized_slug names the file."""
    fr_slug = tp.localized_slug(EN_SLUG, "fr")
    assert fr_slug == "2026-05-19-mondiaux-paiements"
    stub = _locale_post(repo, "fr", fr_slug, "x")
    _locale_post(repo, "de", tp.localized_slug(EN_SLUG, "de"), "x", stub=False)
    assert tp.find_stub_locales(EN_SLUG) == [("fr", stub)]


def test_cmd_rederive_prints_each_status_and_fails_on_an_error(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _map(repo, "fr", "2026-05-19-old")
    _locale_post(repo, "fr", "2026-05-19-old", "!!!")
    assert tp._cmd_rederive(EN_SLUG, ["fr", "de"], dry_run=False) == 1
    lines = capsys.readouterr().out.splitlines()
    assert lines[0].startswith("  [fr] error:")
    assert lines[1].startswith("  [de] skip:")


def test_main_rederive_slugs_renames_and_exits_0(
    repo: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    (repo / "_posts" / f"{EN_SLUG}.md").write_text(_EN, encoding="utf-8")
    slugs = _map(repo, "fr", "2026-05-19-old")
    old = _locale_post(repo, "fr", "2026-05-19-old", "Paiements mondiaux")
    target = "2026-05-19-" + tp.derive_slug("Paiements mondiaux", "fr", "2026")
    monkeypatch.setattr(
        sys, "argv", ["translate_post", EN_SLUG, "--rederive-slugs", "--langs", "fr"]
    )
    assert tp.main() == 0
    assert f"  [fr] renamed: 2026-05-19-old -> {target}" in capsys.readouterr().out
    assert not old.exists()
    moved = repo / "_posts" / "fr" / f"{target}.md"
    assert f"https://sebastienrousseau.com/fr/{target}" in moved.read_text(encoding="utf-8")
    assert json.loads(slugs.read_text(encoding="utf-8"))["articles"][EN_SLUG] == target
