# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""gen_articles: already-listed posts are not re-discovered, a missing
post leaves its tuple untouched, and a source without frontmatter fails."""

from __future__ import annotations

from pathlib import Path

import gen_articles as ga
import pytest


def _art(date: str, slug: str) -> tuple:
    return (date, date, "AI", slug, "b.webp", "alt", "x", f"/{slug}/index.html")


def test_discover_skips_posts_already_listed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # The curated list carries a newer post out of order, below the head.
    monkeypatch.setattr(
        ga, "ARTICLES", [_art("2026-01-01", "2026-01-01-a"), _art("2026-02-01", "2026-02-01-b")]
    )
    dated = [
        ("2026-02-01", tmp_path / "2026-02-01-b.md"),
        ("2026-03-01", tmp_path / "2026-03-01-c.md"),
        ("2025-12-01", tmp_path / "2025-12-01-old.md"),
    ]
    monkeypatch.setattr(ga, "_dated_posts", lambda: dated)
    seen: list[str] = []

    def _tuple(date_str: str, path: Path) -> tuple:
        seen.append(path.stem)
        return _art(date_str, path.stem)

    monkeypatch.setattr(ga, "_tuple_from_post", _tuple)

    found = ga._discover_missing_articles()

    assert [a[7] for a in found] == ["/2026-03-01-c/index.html"]
    assert seen == ["2026-03-01-c"]


def test_refresh_banner_passes_through_missing_post(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(ga, "POSTS", tmp_path)
    art = _art("2026-01-01", "2026-01-01-gone")

    assert ga._refresh_banner_from_frontmatter(art) is art


def test_main_requires_frontmatter(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    src = tmp_path / "articles.md"
    src.write_text("no frontmatter here\n", encoding="utf-8")
    home = tmp_path / "index.md"
    home.write_text("home\n", encoding="utf-8")
    monkeypatch.setattr(ga, "SRC", src)
    monkeypatch.setattr(ga, "HOME", home)
    monkeypatch.setattr(ga, "POSTS", tmp_path)
    monkeypatch.setattr(ga, "_discover_missing_articles", lambda: [])

    with pytest.raises(SystemExit, match=r"frontmatter delimiters in articles\.md"):
        ga.main()
    assert src.read_text(encoding="utf-8") == "no frontmatter here\n"
    assert home.read_text(encoding="utf-8") == "home\n"
