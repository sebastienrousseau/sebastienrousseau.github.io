# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""regen_homepage + regen_slug_maps: the main() branches, run against
synthetic _posts/ and _data/i18n/ trees under tmp_path."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "postbuild"))

import regen_homepage as rh
import regen_slug_maps as rsm

GRID = (
    "# Home\n\n"
    '<div class="newsroom-grid feat-latest-grid">\nOLD\n</div>\n'
    '<div class="feat-cta-row">cta</div>\n'
)


def _post(posts: Path, name: str, title: str | None) -> None:
    fm = f'title: "{title}"\n' if title else ""
    (posts / name).write_text(
        f'---\n{fm}banner: "https://cloudcdn.pro/x.webp"\ntags: "ai"\n---\nBody.\n',
        encoding="utf-8",
    )


def _run_homepage(monkeypatch, posts: Path) -> int:
    monkeypatch.setattr(rh, "POSTS", rh.POSTS)
    monkeypatch.setattr(rh, "INDEX", rh.INDEX)
    monkeypatch.setattr(sys, "argv", ["regen_homepage", "--dir", str(posts)])
    return rh.main()


def test_homepage_missing_index_is_a_noop(tmp_path: Path, monkeypatch, capsys) -> None:
    assert _run_homepage(monkeypatch, tmp_path) == 0
    assert "index.md not found; nothing to do" in capsys.readouterr().out


def test_homepage_skips_untitled_posts_and_needs_one(tmp_path: Path, monkeypatch, capsys) -> None:
    (tmp_path / "index.md").write_text(GRID, encoding="utf-8")
    _post(tmp_path, "2026-01-01-untitled.md", None)
    assert _run_homepage(monkeypatch, tmp_path) == 0
    assert "no dated EN posts found" in capsys.readouterr().out
    assert (tmp_path / "index.md").read_text(encoding="utf-8") == GRID


def test_homepage_missing_grid_fails(tmp_path: Path, monkeypatch, capsys) -> None:
    (tmp_path / "index.md").write_text("# Home, no grid\n", encoding="utf-8")
    _post(tmp_path, "2026-01-01-a.md", "Alpha")
    assert _run_homepage(monkeypatch, tmp_path) == 1
    assert "newsroom-grid block not found" in capsys.readouterr().err


def test_homepage_rewrites_then_is_stable(tmp_path: Path, monkeypatch, capsys) -> None:
    index = tmp_path / "index.md"
    index.write_text(GRID, encoding="utf-8")
    _post(tmp_path, "2026-01-01-a.md", "Alpha")
    _post(tmp_path, "2026-02-01-untitled.md", None)
    _post(tmp_path, "notes.md", "Undated")

    assert _run_homepage(monkeypatch, tmp_path) == 0
    assert "rewrote 1-card grid with Alpha on top" in capsys.readouterr().out
    text = index.read_text(encoding="utf-8")
    assert "OLD" not in text
    assert 'href="/2026-01-01-a/index.html"' in text
    assert "Undated" not in text

    assert _run_homepage(monkeypatch, tmp_path) == 0
    assert "1 cards rendered, no change." in capsys.readouterr().out
    assert index.read_text(encoding="utf-8") == text


def test_slug_index_empty_without_posts_dir(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(rsm, "POSTS", tmp_path / "missing")
    assert rsm._index_en_slugs_by_date() == {}


def test_slug_main_without_i18n_dir(tmp_path: Path, monkeypatch, capsys) -> None:
    monkeypatch.setattr(rsm, "I18N", tmp_path / "missing")
    assert rsm.main() == 0
    assert "_data/i18n/ missing" in capsys.readouterr().out


def test_slug_main_without_en_posts(tmp_path: Path, monkeypatch, capsys) -> None:
    (tmp_path / "i18n").mkdir()
    (tmp_path / "posts").mkdir()
    monkeypatch.setattr(rsm, "I18N", tmp_path / "i18n")
    monkeypatch.setattr(rsm, "POSTS", tmp_path / "posts")
    assert rsm.main() == 0
    assert "no dated EN posts found" in capsys.readouterr().out


def test_slug_main_regenerates_locale_maps(tmp_path: Path, monkeypatch, capsys) -> None:
    posts = tmp_path / "posts"
    (posts / "fr").mkdir(parents=True)
    (posts / "2026-01-02-hello.md").write_text("x", encoding="utf-8")
    (posts / "fr" / "2026-01-02-bonjour.md").write_text("x", encoding="utf-8")
    i18n = tmp_path / "i18n"
    (i18n / "fr").mkdir(parents=True)
    (i18n / "de").mkdir()
    slugs = i18n / "fr" / "slugs.json"
    slugs.write_text(json.dumps({"static": {"about": "a-propos"}}), encoding="utf-8")
    monkeypatch.setattr(rsm, "I18N", i18n)
    monkeypatch.setattr(rsm, "POSTS", posts)

    assert rsm.main() == 0
    assert "2 locale(s); de=0 fr=1(+1)" in capsys.readouterr().out
    data = json.loads(slugs.read_text(encoding="utf-8"))
    assert data == {
        "static": {"about": "a-propos"},
        "articles": {"2026-01-02-hello": "2026-01-02-bonjour"},
    }
