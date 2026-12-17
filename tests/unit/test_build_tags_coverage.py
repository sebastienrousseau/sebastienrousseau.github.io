# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Guard paths of build_tags: no PyYAML, untagged posts, zero-count tags,
missing source, a template without a placeholder and a missing taxonomy."""

from __future__ import annotations

import collections
import importlib.util
import sys
from pathlib import Path

import build_tags as bt
import pytest

_TAXONOMY = {"rust": {"category": "open-source", "name": "Rust", "description": "Rust. "}}


def test_import_without_pyyaml_exits_2(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture
) -> None:
    monkeypatch.setitem(sys.modules, "yaml", None)
    spec = importlib.util.spec_from_file_location("_bt_no_yaml", bt.__file__)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)

    with pytest.raises(SystemExit) as exc:
        spec.loader.exec_module(mod)

    assert exc.value.code == 2
    assert "PyYAML not installed" in capsys.readouterr().err


def test_resolved_tag_counts_skips_untagged_posts(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    posts = tmp_path / "_posts"
    posts.mkdir()
    (posts / "2026-01-01-tagged.md").write_text(
        '---\ntitle: "T"\ntags: "Rust"\n---\n', encoding="utf-8"
    )
    (posts / "2026-01-02-untagged.md").write_text('---\ntitle: "U"\n---\n', encoding="utf-8")
    monkeypatch.setattr(bt, "ROOT", tmp_path)

    assert bt._resolved_tag_counts(_TAXONOMY) == collections.Counter({"rust": 1})


def test_pillar_section_omits_zero_count_tags() -> None:
    html = bt._render_pillar_section(
        "open-source", _TAXONOMY, collections.Counter(), {}, {"open-source": ["rust"]}
    )

    assert 'id="pillar-open-source"' in html
    assert "tag-rust" not in html


def test_write_cover_requires_source(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(bt, "SOURCE", tmp_path / "tags.md")

    with pytest.raises(FileNotFoundError, match="missing source"):
        bt._write_cover(tmp_path / "out", _TAXONOMY, collections.Counter(), {})


def test_write_cover_appends_body_without_placeholder(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source = tmp_path / "tags.md"
    source.write_text("---\ntitle: Tags\n---\nIntro", encoding="utf-8")
    monkeypatch.setattr(bt, "SOURCE", source)

    dest = bt._write_cover(tmp_path / "out", _TAXONOMY, collections.Counter({"rust": 1}), {})

    text = dest.read_text(encoding="utf-8")
    assert dest == tmp_path / "out" / "tags.md"
    assert text.startswith("---\ntitle: Tags\n---\nIntro\n\n")
    assert 'id="tag-rust"' in text


def test_main_skips_without_taxonomy(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture
) -> None:
    monkeypatch.setattr(bt, "TAXONOMY", tmp_path / "taxonomy.yml")
    monkeypatch.setattr(sys, "argv", ["build_tags.py"])

    assert bt.main() == 0
    assert "no taxonomy" in capsys.readouterr().err
