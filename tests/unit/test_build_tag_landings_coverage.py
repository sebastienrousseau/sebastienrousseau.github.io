# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Guard paths of build_tag_landings: no PyYAML, untagged posts, missing
or malformed slug maps, unbuilt locales, missing template and taxonomy."""

from __future__ import annotations

import collections
import importlib.util
import sys
from pathlib import Path

import build_tag_landings as btl
import pytest


def test_import_without_pyyaml_exits_2(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture
) -> None:
    monkeypatch.setitem(sys.modules, "yaml", None)
    spec = importlib.util.spec_from_file_location("_btl_no_yaml", btl.__file__)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)

    with pytest.raises(SystemExit) as exc:
        spec.loader.exec_module(mod)

    assert exc.value.code == 2
    assert "PyYAML not installed" in capsys.readouterr().err


def test_ingest_post_ignores_untagged_post(tmp_path: Path) -> None:
    post = tmp_path / "2026-01-01-untagged.md"
    post.write_text("---\ntitle: Untagged\n---\nbody\n", encoding="utf-8")
    posts: dict = collections.defaultdict(list)
    cooccur: dict = collections.defaultdict(collections.Counter)

    btl._ingest_post(post, {}, {}, posts, cooccur)

    assert posts == {}
    assert cooccur == {}


@pytest.fixture
def root(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setattr(btl, "ROOT", tmp_path)
    return tmp_path


def test_slug_maps_missing_file(root: Path) -> None:
    assert btl._load_locale_article_slugs("fr") == {}
    assert btl._load_fr_to_en_slug_map("fr") == {}
    assert btl._load_locale_post_index("fr") == {}


def test_slug_maps_malformed_file(root: Path) -> None:
    slugs = root / "_data" / "i18n" / "fr" / "slugs.json"
    slugs.parent.mkdir(parents=True)
    slugs.write_text("{broken", encoding="utf-8")

    assert btl._load_locale_article_slugs("fr") == {}
    assert btl._load_fr_to_en_slug_map("fr") == {}


def test_writers_return_zero_without_template(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture
) -> None:
    monkeypatch.setattr(btl, "TEMPLATE_PATH", tmp_path / "missing.html")

    assert btl._write_category_pages({}, {}) == (0, 0)
    assert btl._write_landings({}, {}, {}) == (0, 0)
    assert "missing template" in capsys.readouterr().err


def test_main_skips_without_taxonomy(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture
) -> None:
    monkeypatch.setattr(btl, "TAXONOMY", tmp_path / "taxonomy.yml")
    monkeypatch.setattr(sys, "argv", ["build_tag_landings.py"])

    assert btl.main() == 0
    assert "no taxonomy" in capsys.readouterr().err
