# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""backfill_news_date + backfill_permalink: front-matter edge cases and the
CLI entry points (--dir handling, missing directory, summary line)."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "postbuild"))

import backfill_news_date as bnd
import backfill_permalink as bpl


@pytest.mark.parametrize("mod", [bnd, bpl])
def test_no_opening_delimiter_means_no_field(mod) -> None:
    probe = mod._frontmatter_has_news_date if mod is bnd else mod._frontmatter_has_permalink
    assert probe("") is False
    assert probe("title: x\n") is False
    # An unterminated block that never declares the key.
    assert probe("---\ntitle: x\n") is False


def test_news_date_key_after_closing_delimiter_is_ignored() -> None:
    text = '---\ntitle: "T"\n---\nnews_publication_date: "x"\n'
    assert bnd._frontmatter_has_news_date(text) is False


def test_permalink_key_after_closing_delimiter_is_ignored() -> None:
    text = '---\ntitle: "T"\n---\npermalink: "x"\n'
    assert bpl._frontmatter_has_permalink(text) is False


def test_news_date_main_rejects_missing_dir(tmp_path: Path, monkeypatch, capsys) -> None:
    monkeypatch.setattr(sys, "argv", ["bnd", "--dir", str(tmp_path / "nope")])
    assert bnd.main() == 1
    assert "is not a directory" in capsys.readouterr().err


def test_news_date_main_stamps_and_reports_unparseable(tmp_path: Path, monkeypatch, capsys) -> None:
    good = tmp_path / "2026-01-02-good.md"
    good.write_text('---\ntitle: "G"\ndate: "2026-01-02"\n---\nBody\n', encoding="utf-8")
    bad = tmp_path / "2026-01-03-bad.md"
    bad_text = '---\ntitle: "B"\ndate: "someday"\n---\nBody\n'
    bad.write_text(bad_text, encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["bnd", "--dir", str(tmp_path)])

    assert bnd.main() == 0
    out = capsys.readouterr().out
    assert "stamped 1 post(s)" in out
    assert "1 left alone (unparseable date)" in out
    assert "news_publication_date:" in good.read_text(encoding="utf-8")
    assert bad.read_text(encoding="utf-8") == bad_text


def test_news_date_main_summary_has_no_tail_when_all_parse(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    (tmp_path / "2026-01-02-good.md").write_text('---\ndate: "2026-01-02"\n---\n', encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["bnd", "--dir", str(tmp_path)])
    assert bnd.main() == 0
    out = capsys.readouterr().out
    assert out.strip() == f"backfill_news_date: stamped 1 post(s) in {tmp_path}"


def test_permalink_main_rejects_missing_dir(tmp_path: Path, monkeypatch, capsys) -> None:
    monkeypatch.setattr(sys, "argv", ["bpl", "--dir", str(tmp_path / "nope")])
    assert bpl.main() == 1
    assert "is not a directory" in capsys.readouterr().err


def test_permalink_main_adds_and_reports(tmp_path: Path, monkeypatch, capsys) -> None:
    post = tmp_path / "fr" / "2026-01-02-bonjour.md"
    post.parent.mkdir()
    post.write_text('---\ntitle: "B"\n---\nBody\n', encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["bpl", "--dir", str(tmp_path)])

    assert bpl.main() == 0
    assert f"added permalink to 1 post(s) in {tmp_path}" in capsys.readouterr().out
    assert f'permalink: "{bpl.BASE_URL}/fr/2026-01-02-bonjour"' in post.read_text(encoding="utf-8")
