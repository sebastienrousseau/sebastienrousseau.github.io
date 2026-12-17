# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Coverage for build_oembed's file writer and ``main`` entry point."""

from __future__ import annotations

import json
from pathlib import Path

import build_oembed as oe
import pytest


@pytest.fixture
def tree(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[Path, Path]:
    posts = tmp_path / "_posts"
    public = tmp_path / "public"
    posts.mkdir()
    monkeypatch.setattr(oe, "POSTS", posts)
    monkeypatch.setattr(oe, "PUBLIC", public)
    return posts, public


def test_write_oembed_files_skips_undated_and_untitled(tree: tuple[Path, Path]) -> None:
    posts, public = tree
    (posts / "2026-01-02-hello.md").write_text(
        '---\ntitle: "Hello"\nexcerpt: "An excerpt"\nbanner: "https://cdn/x.png"\n---\nbody\n',
        encoding="utf-8",
    )
    (posts / "2026-01-03-untitled.md").write_text("---\nexcerpt: x\n---\n", encoding="utf-8")
    (posts / "about.md").write_text('---\ntitle: "About"\n---\n', encoding="utf-8")

    assert oe._write_oembed_files() == 1

    files = sorted(p.name for p in (public / "oembed").iterdir())
    assert files == ["2026-01-02-hello.json"]
    raw = (public / "oembed" / "2026-01-02-hello.json").read_text(encoding="utf-8")
    assert raw.endswith("\n")
    doc = json.loads(raw)
    assert doc["title"] == "Hello"
    assert doc["thumbnail_url"] == "https://cdn/x.png"
    assert "An excerpt" in doc["html"]


def test_main_reports_count(tree: tuple[Path, Path], capsys: pytest.CaptureFixture[str]) -> None:
    posts, public = tree
    (posts / "2026-02-01-a.md").write_text("---\ntitle: A\n---\n", encoding="utf-8")
    assert oe.main() == 0
    assert "wrote 1 static oEmbed JSON file(s)" in capsys.readouterr().out
    doc = json.loads((public / "oembed" / "2026-02-01-a.json").read_text(encoding="utf-8"))
    assert doc["thumbnail_url"] == oe._DEFAULT_THUMBNAIL
