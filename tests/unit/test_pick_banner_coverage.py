# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""pick_banner's CLI: ``--check``, ``--list``, the default pick and the
empty-inventory error, run against a tmp inventory and a tmp ``_posts``.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pick_banner as pb
import pytest

_URL = "https://cloudcdn.pro/stocks/images/"


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """An inventory of three stub WebPs, one already used by a post."""
    inv = tmp_path / "inv"
    inv.mkdir()
    for name in ("alpha.webp", "beta.webp", "quantum-gamma.webp"):
        (inv / name).write_bytes(b"stub")
    posts = tmp_path / "_posts"
    posts.mkdir()
    (posts / "2026-01-01-a.md").write_text(f'banner: "{_URL}alpha.webp"\n', encoding="utf-8")
    monkeypatch.setattr(pb, "ROOT", tmp_path)
    return tmp_path


def _run(monkeypatch: pytest.MonkeyPatch, repo: Path, *args: str) -> int:
    monkeypatch.setattr(sys, "argv", ["pick_banner", "--inventory", str(repo / "inv"), *args])
    return pb.main()


def test_used_banners_skips_an_unreadable_markdown_path(tmp_path: Path) -> None:
    (tmp_path / "dir.md").mkdir()  # rglob matches it; reading it raises OSError
    (tmp_path / "ok.md").write_text(f'banner: "{_URL}one.webp"\n', encoding="utf-8")
    assert pb.collect_used_banners(tmp_path) == {"one.webp"}


def test_main_empty_inventory_exits_1(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    missing = tmp_path / "nowhere"
    monkeypatch.setattr(sys, "argv", ["pick_banner", "--inventory", str(missing)])
    assert pb.main() == 1
    assert f"empty inventory at {missing}" in capsys.readouterr().err


def test_check_accepts_an_unused_inventory_name(
    repo: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _run(monkeypatch, repo, "--check", "beta.webp") == 0
    assert capsys.readouterr().out.strip() == f"{_URL}beta.webp"


def test_check_rejects_a_name_not_in_inventory(
    repo: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _run(monkeypatch, repo, "--check", "nope.webp") == 1
    assert "nope.webp not in inventory" in capsys.readouterr().err


def test_check_rejects_a_banner_already_in_use(
    repo: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _run(monkeypatch, repo, "--check", "alpha.webp") == 1
    assert "alpha.webp already used as a banner" in capsys.readouterr().err


def test_list_prints_unused_names_up_to_the_limit(
    repo: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _run(monkeypatch, repo, "--list", "1") == 0
    assert capsys.readouterr().out.splitlines() == ["beta.webp"]
    assert _run(monkeypatch, repo, "--list", "10") == 0
    assert capsys.readouterr().out.splitlines() == ["beta.webp", "quantum-gamma.webp"]


def test_default_pick_follows_the_hint(
    repo: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _run(monkeypatch, repo, "--hint", " quantum , ", "--seed", "1") == 0
    assert capsys.readouterr().out.strip() == f"{_URL}quantum-gamma.webp"


def test_default_pick_without_seed_returns_an_unused_banner(
    repo: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _run(monkeypatch, repo) == 0
    out = capsys.readouterr().out.strip()
    assert out in {f"{_URL}beta.webp", f"{_URL}quantum-gamma.webp"}


def test_default_pick_with_every_banner_used_exits_1(
    repo: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    (repo / "_posts" / "2026-01-02-b.md").write_text(
        f'banner: "{_URL}beta.webp"\nbanner: "{_URL}quantum-gamma.webp"\n', encoding="utf-8"
    )
    assert _run(monkeypatch, repo) == 1
    assert "no unused inventory image found" in capsys.readouterr().err
